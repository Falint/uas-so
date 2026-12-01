#!/usr/bin/env bash
set -euo pipefail

if ! id -u live >/dev/null 2>&1; then
  useradd --create-home --user-group --groups wheel --shell /bin/bash live
fi

printf '%s\n' 'live:live' | chpasswd
chmod 0750 /home/live
passwd --lock root
