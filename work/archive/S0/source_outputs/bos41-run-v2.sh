#!/bin/bash
set -eu
test "$(id -un)" = user
exec ssh -tt -o StrictHostKeyChecking=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=5 user@192.168.41.10 'tmux attach-session -t bos41-main-20261120T200042Z'
