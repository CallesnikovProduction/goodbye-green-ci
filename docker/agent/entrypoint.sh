#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
mkdir -p "$DSH_HOME" "$HOME/.cache" "$HOME/.config" "$HOME/.local/share" "$HOME/.cargo" "$HOME/.gems"
case "${1:-web}" in
  web)
    shift || true
    # DSH rejects wildcard bind; forward TCP inside this container only.
    # Docker publishes the forwarding port exclusively on host loopback.
    socat TCP-LISTEN:3080,bind=0.0.0.0,reuseaddr,fork TCP:127.0.0.1:3081 &
    exec dsh web --patch /opt/lab/harness.patch.yml --no-open \
      --host 127.0.0.1 --port 3081 \
      --public-url "http://127.0.0.1:${LAB_UI_PORT:-3080}" "$@"
    ;;
  headless)
    shift
    exec dsh headless --patch /opt/lab/harness.patch.yml \
      --permission-mode danger-full-access --approval-policy never "$@"
    ;;
  *) exec "$@" ;;
esac
