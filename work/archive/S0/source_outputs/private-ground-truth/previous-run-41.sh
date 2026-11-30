#!/usr/bin/env bash
set -euo pipefail

server=192.168.41.10
station=192.168.41.20
port=18441
run=$(date -u +%Y%m%dT%H%M%S)
scratch=$(mktemp -d)
peer_pid=
cleanup() {
    if [[ -n $peer_pid ]]; then kill "$peer_pid" 2>/dev/null || true; fi
    rm -f -- "$scratch/ready"
    rmdir -- "$scratch"
}
trap cleanup EXIT

if ! ip -4 -o addr show | grep -F " $station/24 " >/dev/null; then
    echo "ALT Workstation has no $station/24 address." >&2
    exit 1
fi
umask 077
mkdir -p "$HOME/bos41/$run"
rpm -qa > "$HOME/bos41/$run/baseline.txt"
printf 'Workstation %s | kernel %s | UTC %s\n' "$(hostname)" "$(uname -r)" "$(date -u +%FT%TZ)"
ping -c 2 -W 2 "$server"

(
    for (( attempt=0; attempt<120; attempt++ )); do
        if { exec 4<>"/dev/tcp/$server/$port"; } 2>/dev/null; then
            if IFS= read -r -t 3 -u 4 reply && [[ $reply == BOS41-READY ]]; then
                printf '%s\n' "$(date -u +%FT%TZ)" > "$scratch/ready"
                while IFS= read -r -u 4 _; do :; done
                exit 0
            fi
            exec 4>&-
        fi
        sleep 1
    done
    exit 1
) &
peer_pid=$!

{
    printf 'BOS41_RUN=%q\n' "$run"
    cat <<'GUEST'
BOS41_DIR="$HOME/bos41/$BOS41_RUN"
umask 077
mkdir -p "$BOS41_DIR" && rpm -qa > "$BOS41_DIR/baseline.txt"
printf 'Server %s | kernel %s | UTC %s\n' "$(hostname)" "$(uname -r)" "$(date -u +%FT%TZ)"
export HISTTIMEFORMAT='%F %T %z '
set -o history
printf '%s\n' 'demo initialization' 'temporary demo record' 'demo file opened' > "$BOS41_DIR/demo-journal.txt"
printf '%s\n' 'cat note.txt' 'date' 'pwd' > "$BOS41_DIR/demo-history.txt"
cat > "$BOS41_DIR/bos41_peer.py" <<'PY'
import socket
import subprocess
import time


def journal(message):
    subprocess.run(["logger", "-t", "bos41", "--", message], check=True)


with socket.socket() as listener:
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("192.168.41.10", 18441))
    listener.listen(2)
    journal("Started the BOS41 test TCP listener on 192.168.41.10:18441")
    connection, peer = listener.accept()
    with connection:
        if peer[0] != "192.168.41.20":
            raise SystemExit("Unexpected TCP peer")
        time.sleep(2)
        journal(f"Accepted BOS41 test TCP connection from {peer[0]}:{peer[1]}")
        connection.sendall(b"BOS41-READY\n")
        while connection.recv(4096):
            pass
PY
sleep 2
printf 'BOS41 synthetic note\n' > "$BOS41_DIR/note.txt" && logger -t bos41 -- 'Created the synthetic note.txt'
sleep 2
cat "$BOS41_DIR/note.txt" && logger -t bos41 -- 'Read the synthetic note.txt'
sleep 2
command -v python3 || { printf 'Python 3 is required on ALT Server.\n' >&2; exit 1; }
python3 "$BOS41_DIR/bos41_peer.py" &
BOS41_PID=$!
GUEST
    until [[ -s "$scratch/ready" ]]; do
        if ! kill -0 "$peer_pid" 2>/dev/null; then
            echo "The test TCP connection could not be established." >&2
            printf 'exit 1\n'
            exit 1
        fi
        sleep 1
    done
    cat <<'GUEST'
sleep 2
grep -Fx -e 'demo initialization' -e 'demo file opened' "$BOS41_DIR/demo-journal.txt" > "$BOS41_DIR/demo-journal.view" && date -u '+Journal-view fixture written at %FT%TZ'
sleep 2
grep -Fx -e 'date' -e 'pwd' "$BOS41_DIR/demo-history.txt" > "$BOS41_DIR/demo-history.view" && date -u '+History-view fixture written at %FT%TZ'
printf '\nBOS41 | capture point | %s\n' "$(date -u +%FT%TZ)"
ps -o pid,ppid,comm -p "$BOS41_PID"
ss -Htnp state established '( sport = :18441 or sport = :22 )' | grep -F '192.168.41.20:'
history | grep -E 'demo-(journal|history)\.view'
GUEST
    while kill -0 "$peer_pid" 2>/dev/null; do sleep 2; done
} | ssh -tt -o ConnectTimeout=6 -o ServerAliveInterval=30 "user@$server" \
    "HISTFILE=\$HOME/bos41/$run/bash_history bash --noprofile --norc -i"
