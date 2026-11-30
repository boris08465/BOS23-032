#!/bin/bash
set -euo pipefail
if [[ ${1:-} != inner ]]; then exec unshare --mount --net --fork "$0" inner "$@"; fi
shift
INPUT=$(realpath "$1"); OUTPUT=$(realpath "$2"); shift 2
APP=/home/user/bos41-revision-tools/app
[[ "$INPUT" == /home/user/bos41-revision-input/* && "$OUTPUT" == /home/user/bos41-revision-output/* ]] || exit 91
mount --make-rprivate /
ROOT=$(mktemp -d /tmp/bos41-isolate.XXXXXX)
cleanup() { umount -R "$ROOT" 2>/dev/null || true; rmdir "$ROOT" 2>/dev/null || true; }
trap cleanup EXIT
mount -t tmpfs -o size=64m,nosuid,nodev tmpfs "$ROOT"
mkdir -p "$ROOT"/{usr/bin,usr/lib64,usr/lib/python3,app,input,output,tmp}
chmod 1777 "$ROOT/tmp"
ln -s usr/lib64 "$ROOT/lib64"
ln -s usr/bin "$ROOT/bin"
touch "$ROOT/usr/bin/python3.12"
for PAIR in "/usr/bin/python3.12:usr/bin/python3.12" "/usr/lib64:usr/lib64" "/usr/lib/python3:usr/lib/python3" "$APP:app" "$INPUT:input"; do
  FROM=${PAIR%%:*}; TO=${PAIR#*:}
  mount --bind "$FROM" "$ROOT/$TO"
  mount -o remount,bind,ro,nosuid,nodev "$ROOT/$TO"
done
mount --bind "$OUTPUT" "$ROOT/output"
chown 65534:65534 "$OUTPUT"
chmod 0755 "$OUTPUT"
env -i HOME=/output PATH=/usr/bin:/usr/sbin:/bin:/sbin LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONPATH=/app:/app/deps \
  timeout 1200 setpriv --no-new-privs chroot --userspec=65534:65534 "$ROOT" /usr/bin/python3.12 /app/entry.py "$@"

