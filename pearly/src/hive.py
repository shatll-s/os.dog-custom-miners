#!/usr/bin/env python3
"""HiveOS callbacks for the combined binary. No shell evaluation or GPU writes."""
import argparse
import csv
import ctypes
import fcntl
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import selectors
import shlex
import signal
import socket
import subprocess as sp
import sys
import tempfile
import time
import urllib.request
import urllib.parse

ROOT = Path(__file__).resolve().parent
SCHEMA = 1
MAX_JSON = 2 * 1024 * 1024


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as out:
            json.dump(value, out, separators=(',', ':'), allow_nan=False)
            out.write('\n')
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def read(path):
    with Path(path).open('rb') as f:
        data = f.read(MAX_JSON + 1)
    if len(data) > MAX_JSON: raise ValueError('oversized status/configuration')
    return json.loads(data)


def scalar(value, name):
    if not value or any(c in value for c in '\0\r\n'):
        raise ValueError(name + ' must contain one nonempty value')
    return value


def selection(extra):
    ids = None
    for i, item in enumerate(extra):
        if item == '--gpu-id' or item.startswith('--gpu-id='):
            if ids is not None: raise ValueError('duplicate --gpu-id')
            value = item.split('=', 1)[1] if '=' in item else extra[i+1]
            parts = value.split(',')
            if not all(re.fullmatch(r'[0-9]+', v) for v in parts):
                raise ValueError('--gpu-id requires comma-separated CUDA IDs')
            ids = [int(v) for v in parts]
            if len(ids) != len(set(ids)) or len(ids) > 64:
                raise ValueError('duplicate or excessive GPU IDs')
    return ids


def configure(env):
    algo = env.get('CUSTOM_ALGO', '').strip().lower()
    if algo in ('pearl', 'pearlhash'): coin = 'pearl'
    elif algo in ('ycash', 'equihash192', 'equihash192_7', 'equihash192,7'): coin = 'ycash'
    else: raise ValueError('Hash algorithm must be pearlhash or equihash192 (Ycash)')
    url = scalar(env.get('CUSTOM_URL', '').strip(), 'Pool URL')
    parsed = urllib.parse.urlsplit(url if '://' in url else '//'+url)
    if (parsed.scheme not in ('', 'stratum+tcp', 'stratum+ssl', 'stratum+tls', 'tcp', 'ssl', 'tls')
            or not parsed.hostname or parsed.port is None or not 0 < parsed.port < 65536
            or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment
            or any(c.isspace() for c in url)):
        raise ValueError('Pool URL must be one host:port, optionally with a stratum TLS scheme')
    wallet = scalar(env.get('CUSTOM_TEMPLATE', '').strip(), 'Wallet and worker template')
    password = env.get('CUSTOM_PASS') or 'x'
    scalar(password, 'Password')
    if re.search(r'%[A-Z_]+%', wallet): raise ValueError('HiveOS has not expanded the wallet/worker template')
    extra = shlex.split(env.get('CUSTOM_USER_CONFIG', ''), posix=True)
    reserved = {'--algorithm', '--algorithm-gpu', '-a', '-ag', '--pool', '-o', '--url',
                '--wallet', '-u', '--user', '--password', '-p', '--api-port', '--stats-dir',
                '--no-stats', '--log-dir', '--dashboard', '--fee-worker', '--list-devices',
                '--help', '-h', '--version', '-V'}
    if any(v.split('=', 1)[0] in reserved for v in extra):
        raise ValueError('Extra arguments cannot replace flight-sheet fields or the managed statistics interface')
    ids = selection(extra)
    if coin == 'pearl':
        argv = ['--algorithm', 'pearlhash', '--pool', url, '--wallet', wallet,
                '--password', password, '--disable-cpu', '--dashboard', 'off', *extra]
    else:
        # The combined Ycash frontend runs one GPU. Select by physical UUID in
        # each child's CUDA visibility, leaving its existing engine/fee intact.
        keep = []
        i = 0
        while i < len(extra):
            flag = extra[i].split('=', 1)[0]
            if flag == '--gpu-id': i += 1 if '=' in extra[i] else 2
            elif flag == '--tls-insecure': keep.append(extra[i]); i += 1
            elif flag == '--stall-seconds':
                keep.append(extra[i]); i += 1
                if '=' not in keep[-1]: keep.append(extra[i]); i += 1
            else: raise ValueError('Unsupported Ycash extra argument: ' + flag)
        argv = ['ycash', 'pool', '--url', url, '--user', wallet, '--password', password, *keep]
    return dict(schema=SCHEMA, coin=coin, argv=argv, devices=ids)


def pci(value):
    match = re.fullmatch(r'([0-9a-fA-F]{4,8}):([0-9a-fA-F]{2}):([0-9a-fA-F]{2})\.([0-7])', value)
    if not match: raise ValueError('unrecognized PCI address')
    domain, bus, slot, function = [int(x, 16) for x in match.groups()]
    if domain > 65535 or slot > 31: raise ValueError('invalid PCI address')
    return '%04x:%02x:%02x.%x' % (domain, bus, slot, function)


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= 0 else None
    except (ValueError, TypeError): return None


def inventory(binary, env):
    listing = sp.check_output([str(binary), 'devices'], env=env, text=True, timeout=30)
    raw = sp.check_output(['nvidia-smi', '--query-gpu=pci.bus_id,uuid', '--format=csv,noheader'],
                          env=env, text=True, timeout=15)
    physical = {}
    for bus, uuid in csv.reader(io.StringIO(raw)):
        key = pci(bus.strip())
        if key in physical: raise ValueError('ambiguous NVML PCI identity')
        physical[key] = uuid.strip()
    devices = []
    for line in listing.splitlines():
        match = re.fullmatch(r'(\d+): (.+) \(PCI ([^)]+)\)', line)
        if not match: continue
        key = pci(match[3])
        if key not in physical: raise ValueError('CUDA/NVML identity mismatch')
        devices.append(dict(device=int(match[1]), name=match[2], pci=key, uuid=physical[key]))
    if not devices or len({d['uuid'] for d in devices}) != len(devices):
        raise ValueError('no unique visible NVIDIA devices')
    return devices


def process_start(pid):
    try:
        # The comm field may itself contain spaces or parentheses.
        text = Path('/proc/%d/stat' % pid).read_text()
        fields = text[text.rfind(')')+2:].split()
        return fields[19] if fields[0] != 'Z' else None
    except (OSError, IndexError): return None


def live(identity):
    return identity.get('start') is not None and process_start(identity['pid']) == identity['start']


def parent_guard(parent):
    # No threads exist when Popen calls this. If the Hive wrapper disappears,
    # ask only its own child to stop; the rig then drains its worker pipes.
    def prepare():
        libc = ctypes.CDLL(None, use_errno=True)
        # The wrapper turns a hangup into a graceful TERM for both engines.
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        if libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != parent:
            os._exit(125)
    return prepare


def runtime(config):
    return config.parent / '.pearly-hive'


def stop(config, timeout=60):
    path = runtime(config) / 'state.json'
    if not path.exists(): return 0
    state = read(path)
    owner = state.get('owner', {})
    if not live(owner):
        if any(live(c) for c in state.get('children', [])):
            raise RuntimeError('previous miner is still cleaning up; restart refused')
        return 0
    os.kill(owner['pid'], signal.SIGTERM)
    until = time.monotonic() + timeout
    while live(owner) and time.monotonic() < until: time.sleep(.1)
    if live(owner): raise RuntimeError('miner cleanup is still running; no forced kill issued')
    return 0


def free_port(used=()):
    for _ in range(64):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
            if port not in used: return port
    raise RuntimeError('no distinct local statistics port available')


def run(config, binary, log):
    cfg = read(config)
    if cfg.get('schema') != SCHEMA: raise ValueError('unsupported Hive configuration')
    root = runtime(config); root.mkdir(mode=0o700, exist_ok=True); root.chmod(0o700)
    with (root/'run.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        statefile = root/'state.json'
        if statefile.exists() and any(live(c) for c in read(statefile).get('children', [])):
            raise RuntimeError('previous miner is still cleaning up; restart refused')
        env = dict(os.environ)
        devices = inventory(binary, env)
        selected = cfg['devices'] if cfg['devices'] is not None else [d['device'] for d in devices]
        by_id = {d['device']: d for d in devices}
        if not selected or any(d not in by_id for d in selected): raise ValueError('selected GPU is not visible')
        devices = [by_id[d] for d in selected]
        manifest = read(ROOT/'MANIFEST.json')
        if hashlib.sha256(binary.read_bytes()).hexdigest() != manifest['binary_sha256']:
            raise ValueError('packaged executable hash mismatch')
        work = Path(tempfile.mkdtemp(prefix='run-', dir=root))
        env['XDG_CACHE_HOME'] = str(work/'cache')
        state = dict(schema=SCHEMA, coin=cfg['coin'], owner=dict(pid=os.getpid(), start=process_start(os.getpid())),
                     children=[], devices=devices, stats_dir=str(work/'cache/pearly/stats'),
                     version=manifest['version'], status='starting')
        save(statefile, state)
        stopping = False
        def requested(*_):
            nonlocal stopping
            stopping = True
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(sig, requested)
        children = []
        result = 1
        log.parent.mkdir(parents=True, exist_ok=True)
        try:
            commands = [(None, cfg['argv'])] if cfg['coin']=='pearl' else [(d, cfg['argv']) for d in devices]
            with log.open('ab', buffering=0) as output, selectors.DefaultSelector() as selector:
                for device, argv in commands:
                    if stopping: break
                    childenv = dict(env)
                    port = None
                    if device:
                        childenv['CUDA_VISIBLE_DEVICES'] = device['uuid']
                        childenv.pop('PEARLY_CUDA_DEVICE', None)
                        port = free_port([c['port'] for c in state['children']])
                        argv = [*argv, '--api-port', str(port)]
                    child = sp.Popen([str(binary), *argv], env=childenv, stdout=sp.PIPE, stderr=sp.STDOUT,
                                     preexec_fn=parent_guard(os.getpid()))
                    children.append(child)
                    identity = dict(pid=child.pid, start=process_start(child.pid), port=port,
                                    device=device['device'] if device else None)
                    state['children'].append(identity);save(statefile, state)
                    selector.register(child.stdout, selectors.EVENT_READ, child.pid)
                state['status']='running';save(statefile,state)
                signaled = False
                while any(c.poll() is None for c in children) or selector.get_map():
                    if stopping and not signaled:
                        for c in children:
                            if c.poll() is None: c.send_signal(signal.SIGTERM)
                        signaled = True
                    for key, _ in selector.select(.2):
                        data = os.read(key.fd, 65536)
                        if not data: selector.unregister(key.fileobj);key.fileobj.close();continue
                        output.write(data)
                        try: sys.stdout.buffer.write(data);sys.stdout.buffer.flush()
                        except BrokenPipeError: stopping=True
                result = next((c.returncode for c in children if c.returncode), 0)
                if not stopping and any(c.returncode for c in children): result=1
        finally:
            # Error paths use the same graceful drain; never kill GPU workers.
            for c in children:
                if c.poll() is None: c.send_signal(signal.SIGTERM)
            # A startup/logging error may leave unread pipes. Drain them while
            # cleanup runs so a miner cannot block forever writing its exit log.
            with selectors.DefaultSelector() as drain:
                for c in children:
                    if c.stdout and not c.stdout.closed: drain.register(c.stdout, selectors.EVENT_READ)
                while drain.get_map():
                    for key, _ in drain.select(.2):
                        if not os.read(key.fd, 65536): drain.unregister(key.fileobj);key.fileobj.close()
            for c in children: c.wait()
            state.update(status='stopped', exit_code=result, stopped_unix=time.time())
            save(statefile,state)
        return result if result >= 0 else 128-result


def listener_owned(pid, port):
    # Do not mistake another process's API for this miner if a port raced startup.
    try:
        inodes = {line.split()[9] for line in Path('/proc/net/tcp').read_text().splitlines()[1:]
                  if line.split()[1] == '0100007F:%04X' % port and line.split()[3]=='0A'}
        for fd in Path('/proc/%d/fd' % pid).iterdir():
            try:
                if os.readlink(fd) in {'socket:[%s]' % n for n in inodes}: return True
            except OSError: pass
    except OSError: pass
    return False


def statistics(state, pearl=None, ycash=None, sensors=None):
    """Map by physical PCI, never NVML ordinal or file order. Unit: work/s."""
    rows=[]; accepted=rejected=0; uptimes=[]
    devices=state.get('devices', [])
    if state['coin']=='pearl':
        reports={}
        for row in (pearl or {}).get('rows', []):
            sample=row['sample']
            if row['stale'] or row['duplicate_gpu'] or not sample.get('authorized'): continue
            key=pci(sample['pci_bus'])
            if key in reports: raise ValueError('duplicate GPU status')
            reports[key]=sample
        for device in devices:
            sample=reports.get(device['pci'], {})
            rate=number(sample.get('rate_th_s', sample.get('rate_tmac_s')))
            sense=sample.get('sensors', {})
            rows.append((device, (rate or 0)*1e12, sense.get('temperature_c'), sense.get('fan_percent')))
            accepted+=sample.get('accepted',0);rejected+=sample.get('rejected',0)
            if sample: uptimes.append(sample['uptime_s'])
    else:
        for device in devices:
            api=(ycash or {}).get(device['device'], {})
            entries=api.get('devices', [])
            d=entries[0] if len(entries)==1 and entries[0].get('device')==0 else {}
            rate=number(d.get('sol_s')) if not d.get('failed',True) else None
            rows.append((device, rate or 0, d.get('temp_c'), (sensors or {}).get(device['pci'])))
            accepted+=api.get('shares',{}).get('accepted',0);rejected+=api.get('shares',{}).get('rejected',0)
            if api: uptimes.append(api['uptime_s'])
    stats=dict(hs=[r[1] for r in rows],hs_units='hs',temp=[number(r[2]) for r in rows],
               fan=[number(r[3]) for r in rows],uptime=int(min(uptimes,default=0)),ver=state.get('version',''),
               ar=[accepted,rejected],algo='pearlhash' if state['coin']=='pearl' else 'equihash192',
               bus_numbers=[int(r[0]['pci'].split(':')[1],16) for r in rows])
    return dict(khs=sum(stats['hs'])/1000,stats=stats)


def stats(config, binary):
    state=read(runtime(config)/'state.json')
    if state.get('status')!='running' or not live(state['owner']):
        return dict(khs=0,stats=None)
    if state['coin']=='pearl':
        view=json.loads(sp.check_output([str(binary),'dashboard','--json','--stats-dir',state['stats_dir']],timeout=5))
        view['rows']=[r for r in view['rows'] if process_start(r['sample']['pid']) is not None]
        return statistics(state,pearl=view)
    apis={}
    seen_path=runtime(config)/'api-seen.json'
    try: seen=read(seen_path)
    except (OSError,ValueError): seen={}
    current={}
    deadline=time.monotonic()+3
    for child in state['children']:
        if time.monotonic()>=deadline: break
        if not live(child) or not listener_owned(child['pid'],child['port']): continue
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/' % child['port'],timeout=1) as response:
                data=response.read(MAX_JSON+1)
            if len(data)>MAX_JSON: raise ValueError('oversized API response')
            api=json.loads(data)
            key=str(child['pid'])+':'+child['start']
            prior=seen.get(key,{})
            uptime=number(api.get('uptime_s'))
            observed=time.monotonic()
            updated=observed if prior.get('uptime')!=uptime else prior.get('updated',observed)
            current[key]=dict(uptime=uptime,updated=updated)
            if uptime is not None and 0 <= observed-updated <= 45:
                apis[child['device']]=api
        except (OSError,ValueError): pass
    save(seen_path,current)
    raw=sp.check_output(['nvidia-smi','--query-gpu=pci.bus_id,fan.speed','--format=csv,noheader,nounits'],text=True,timeout=3)
    fans={pci(bus.strip()):number(fan.strip()) for bus,fan in csv.reader(io.StringIO(raw))}
    return statistics(state,ycash=apis,sensors=fans)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['configure','run','stats','stop'])
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--binary',type=Path,default=ROOT/'pearly')
    p.add_argument('--log',type=Path)
    a=p.parse_args();config=a.config.resolve()
    try:
        if a.action=='configure': save(config,configure(os.environ));return 0
        if a.action=='run': return run(config,a.binary.resolve(),a.log or ROOT/'pearly.log')
        if a.action=='stop': return stop(config)
        result=stats(config,a.binary.resolve())
    except (OSError,ValueError,KeyError,IndexError,RuntimeError,sp.SubprocessError) as exc:
        print('Pearly HiveOS: '+str(exc),file=sys.stderr)
        if a.action!='stats': return 1
        result=dict(khs=0,stats=None)
    print(json.dumps(result,separators=(',',':'),allow_nan=False));return 0


if __name__=='__main__':raise SystemExit(main())
