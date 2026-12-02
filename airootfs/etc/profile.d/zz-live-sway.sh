if [ "$(id -un)" = "live" ] &&
  [ "$(tty)" = "/dev/tty1" ] &&
  [ -z "${WAYLAND_DISPLAY:-}" ]; then
  exec sway
fi
