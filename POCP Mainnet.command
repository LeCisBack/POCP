#!/bin/zsh
set -eu
umask 077
cd "${0:A:h}"
home="$PWD/.local/core-mainnet-982000"
bin="$PWD/.local/core/30.2/bitcoin-30.2/bin"
python="$PWD/.local/marketenv/bin/python"
[[ -x "$python" ]] || python="$(command -v python3)"
case "${1:-status}" in
  start)
    mkdir -p "$home"
    [[ ! -L "$home" && ! -L .local && ! -L "$home/pocp.conf" ]]
    [[ -e "$home/pocp.conf" ]] || cp -n mainnet/pocp.conf "$home/pocp.conf"
    cmp mainnet/pocp.conf "$home/pocp.conf"
    exec "$bin/bitcoind" -chain=main -disablewallet=1 -listen=0 -datadir="$home" -conf=pocp.conf -daemonwait ;;
  status) set -- ;;
  --watch|--index) ;;
  *) exit 2 ;;
esac
exec "$python" -I -B -c 'import sys,runpy;sys.path.insert(0,".");runpy.run_module("mainnet.registry",run_name="__main__")' "$@"
