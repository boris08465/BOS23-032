set -eu
umask 077
P="$HOME/bos41-preflight-20261120"
mkdir -p "$P"
if test ! -e "$P/baseline.txt"; then rpm -qa > "$P/baseline.txt"; fi
if test ! -e "$P/host.txt"; then
 { hostname; uname -a; cat /proc/version; date --iso-8601=ns; date -u --iso-8601=ns; cat /etc/os-release; ip -br a; timedatectl; } > "$P/host.txt"
fi
cat "$P/host.txt"
printf '\nTOOLS\n'
command -v tmux screen curl wget python3 ssh gcc go pip3 rpm2cpio cpio || true
printf '\nBASELINE\n'
wc -l "$P/baseline.txt"
printf '\nPREVIOUS RUN FILES\n'
find "$HOME" -maxdepth 4 -type f \( -iname '*bos41*' -o -name baseline.txt -o -name 'demo-journal*' -o -name 'demo-history*' \) -printf '%p %s bytes\n' 2>/dev/null
printf '\nNETWORK\n'
ping -c 2 -W 2 192.168.41.10
ping -c 2 -W 2 192.168.41.20
ss -tnlp
