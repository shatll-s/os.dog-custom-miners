# Custom Miners Collection

Collection of custom miners for various cryptocurrency and blockchain projects.

## Available Miners

**8infinity** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/8infinity/8infinity-1.06.tar.gz`

**Aleo F2Pool** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/aleo-f2pool/aleominer-3.0.14.tar.gz`

**Aleo zk.work** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/zk.work/zk.work-0.2.5-hotfix2.tar.gz`

**Aleo zk.work AMD** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/aleo-zk.work-amd/aleo-zk.work-amd-0.2.4.tar.gz`

**ChipiCoin** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/chapa/chipi-miner-1.4.tar.gz`

**Gpool** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/gpool-miner/gpool-miner-2025.15.1.tar.gz`

**GPU** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/gpu/gpu-miner-0.3.tar.gz`

**Harbi** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/harbi/harbi-miner-0.3.tar.gz`

**Jupiter** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/jptr/jptr-miner-1.3.tar.gz`

**Lumoz zk.work** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/zk.work-moz/zk.work-moz-1.0.2.tar.gz`

**Martis** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/martis/martis-miner-0.32.tar.gz`

**Meridian** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/mrdn/mrdn-miner-1.0.tar.gz`

**Neptune** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/neptune/neptune-0.4.tar.gz`

**Nock** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/nock/nock-0.6.tar.gz`

**Pearly (Pearl / Ycash)** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/pearly/pearly-2.0.4a.tar.gz`

**Orion** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/orion/orion-0.3.tar.gz`

**Qubic** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/qubic/qubic-miner-2.2.1.0.tar.gz`

**Qubic APool** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/qubic-apool/qubic-apoolminer-autoupdate.tar.gz`

**Qubic CPU** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/qubic-cpu/qubic-cpu-miner-2.2.1.0.tar.gz`

**Qubic MinerLab** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/qubic-minerlab/qubic-minerlab-0.9.tar.gz`

**QubitCoin** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/qubitcoin-miner/qubitcoin-miner-5.01.tar.gz`

**Tari** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/tari/tari-0.3.tar.gz`

**Upowai** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/upowai/upowai-miner-3c.tar.gz`

**VIP NFT** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/vipnft/vipnft-miner-0.5.tar.gz`

**Xelis** `https://raw.githubusercontent.com/shatll-s/os.dog-custom-miners/main/xelis/xelis-miner-0.7.1.tar.gz`

Only the current versions are presented here. For previous versions, check the repository

**Create custom miner archive**
`rm -f files.md5 miner.tar.gz; find . -type f ! -name "files.md5" -exec md5sum {} \; > files.md5; tar -zcf miner.tar.gz *; rm -f files.md5`
