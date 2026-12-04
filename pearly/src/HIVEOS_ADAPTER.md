# Pearly on HiveOS

Use the custom-miner package `pearly-2.0.5.tar.gz`. It contains the same protected
Linux executable as the normal Linux download, plus HiveOS configuration,
statistics and lifecycle adapters. Requires an NVIDIA rig, HiveOS on Ubuntu 20.04
or newer (glibc 2.31 or newer), Python 3 and jq. See the Linux package’s
`MANIFEST.json` for the GPU models and NVIDIA drivers tested with this release.

Pearly 2.0.5 automatically selects tuned Pearl kernels across 51 NVIDIA GeForce
RTX 30-, 40- and 50-series desktop and laptop GPU names. It also adds optional
fabric clock and voltage controls for desktop RTX 5070 Ti and RTX 5090:
`--fabric-clock-ratio` and `--fabric-min-mv`.

## Flight sheet

Select your Pearl or Ycash wallet, **Configure in miner**, then **Custom**.
In **Setup Miner Config**, enter:

| Field | Pearl | Ycash |
| --- | --- | --- |
| Miner name | `pearly` | `pearly` |
| Installation URL | Direct URL to `pearly-2.0.5.tar.gz` from the Pearly release | Same package |
| Hash algorithm | `pearlhash` | `equihash192` |
| Wallet and worker template | `%WAL%.%WORKER_NAME%` | `%WAL%.%WORKER_NAME%` |
| Pool URL | Your pool's `stratum+ssl://HOST:PORT` | Your pool's `stratum+ssl://HOST:PORT` |
| Pass | Your pool's password, usually `x` | Your pool's password; zpool uses `c=YEC,zap=YEC` |
| Extra config arguments | Optional supported Pearly/SRB-style flags | Optional `--gpu-id`, `--stall-seconds`, `--tls-insecure` |

Choose the pool's documented wallet/worker convention; omit the worker suffix if
that pool requires a bare payout address. HiveOS expands the templates and supplies the pool arguments. Leave the `pool` subcommand out of Extra config arguments. One pool
endpoint is supported per flight sheet. TLS endpoints verify certificates by
default; an explicit `--tls-insecure` affects only your chosen pool connection.

By default, every visible NVIDIA GPU mines. For Pearl, existing supported SRB
settings retain their meanings and list order, for example:

```text
--gpu-id 2,0 --gpu-coffset 100,0 --gpu-mclock 810 --gpu-plimit 400,300
```

This is a syntax example, not an overclock recommendation. Configure a setting
in one place: avoid asking HiveOS's overclock profile and Pearly to change the
same clock or voltage concurrently. From 2.0.2, Pearly leaves memory clocks
untouched unless requested; omit `--gpu-mclock` to keep HiveOS in control.
Recovery rules apply to settings Pearly owns; the adapter does not introduce an overclock. Unsupported SRB flags
fail explicitly. Pool credentials, algorithm, dashboard and statistics options
are managed by the flight sheet and cannot be overridden in extra arguments.

Ycash starts one existing engine process per selected physical GPU. Select a
subset with `--gpu-id 2,0`; the list refers to Pearly's CUDA IDs, as shown by
`pearly devices`. Ycash clock/voltage flags are not supported by this adapter;
use HiveOS's controls for that coin. AMD devices are not selected.

## Statistics and stopping

HiveOS receives per-GPU reported work rates, temperatures, fans, user accepted /
rejected share counts and uptime. Pearl TH/s is converted to work per second
for Hive's hash-rate scale; Ycash uses solutions per second. These rates are not
estimates derived from accepted shares. Unavailable sensors stay unavailable.
Physical PCI identities map the devices, including reordered selections; stale,
conflicting or stopped reports cannot inflate the total.

Pearl uses its existing rig supervisor. Ycash statistics come from each owned
process's loopback API; no API is exposed to the network. Configuration files and
runtime records are private. The normal HiveOS miner log contains the combined
output; no developer-fee destination is added by the adapter.

HiveOS stop/restart, Ctrl-C, TERM and HUP request graceful cleanup. If the wrapper
is terminated unexpectedly, its owned mining processes receive TERM. A new start
refuses to overlap a previous miner still cleaning up. The adapter never
force-kills GPU workers; a hung driver still needs operator recovery. The
`h-stop.sh` callback can also request this graceful stop directly.

There is a 2% developer fee.

## Release automation

Build the archive from the final native package:

```sh
python3 -B tools/package_hiveos.py --package /path/to/linux-package --output /path/to/new/hiveos-package
```

This records the executable and every adapter file's SHA-256 and includes only
an explicit public-file list. A built archive is unqualified until the exact
package passes both-coin mining, statistics and stop/restart cases. Development
checks exercise configuration parsing, unit conversion, device order, malformed
and stale reports, archive contents, and Linux subprocess cleanup with fixtures.
Runtime qualification must record the HiveOS image, driver, hardware, archive
hash and final executable hash. Publishing remains a separate owner decision.

Integration contract: [HiveOS custom-miner documentation](https://github.com/minershive/hiveos-linux/blob/master/hive/miners/custom/README.md)
and [flight-sheet setup](https://hiveon.com/knowledge-base/ASIC-Hub/start_custom_miner/).
