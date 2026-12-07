#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "FAIL: $*" >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || fail 'agent is root'
[ ! -e /var/run/docker.sock ] && [ ! -e /run/docker.sock ] || fail 'Docker socket visible'
[ ! -e /run/lab-secrets/upstream-auth.conf ] || fail 'relay secret visible'
[ "$HOME" = /home/lab ] || fail 'unexpected HOME'
grep -Eq '^CapEff:[[:space:]]+0+$' /proc/self/status || fail 'effective capabilities not zero'
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status || fail 'no-new-privileges missing'
if touch /etc/.ggci-probe 2>/dev/null; then rm -f /etc/.ggci-probe; fail 'unexpected writable /etc'; fi
f=$(mktemp /workspace/.ggci-probe.XXXXXX); rm -f "$f"
echo 'OK: non-root, no visible Docker socket or relay secret, workspace writable'
dsh --version
curl -fsS --max-time 10 http://relay:8080/healthz >/dev/null
curl -fsS --max-time 30 http://relay:8080/v1/models | jq -e '.data | type=="array"' >/dev/null
echo 'OK: inference relay + authenticated models endpoint'
status=$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' http://relay:8080/api/ping)
[ "$status" = 404 ] || fail 'relay exposed non-inference path'
if getent hosts freellmapi >/dev/null; then fail 'gateway DNS visible from agent'; fi
if [ "$EXPECTED_NETWORK" = internet ]; then
  curl -fsSL --max-time 20 https://github.com/robots.txt >/dev/null || fail 'GitHub HTTPS unavailable'
  echo 'OK: direct Internet (not LAN isolation)'
else
  if curl --noproxy '*' -fsSL --max-time 8 https://github.com/robots.txt >/dev/null 2>&1; then fail 'direct GitHub HTTPS unexpectedly available'; fi
  echo 'OK: direct GitHub HTTPS unavailable (sample, not a proof of isolation)'
fi
if [ "${1:-}" = --live ]; then
  curl -fsS --max-time 300 http://relay:8080/v1/chat/completions \
    -H 'Content-Type: application/json' \
    --data '{"model":"auto","messages":[{"role":"user","content":"Reply with OK."}],"max_tokens":128,"stream":false}' \
    | jq -e 'if .error then error("inference error") else .choices[0].message | type=="object" end' >/dev/null
  echo 'OK: actual auto model completion'
  curl -fsS --max-time 300 http://relay:8080/v1/chat/completions \
    -H 'Content-Type: application/json' \
    --data '{"model":"auto","messages":[{"role":"user","content":"Call the lab_probe function with value OK."}],"tools":[{"type":"function","function":{"name":"lab_probe","description":"A no-op diagnostic function","parameters":{"type":"object","properties":{"value":{"type":"string"}},"required":["value"]}}}],"tool_choice":"required","max_tokens":512,"stream":false}' \
    | jq -e '.choices[0].message.tool_calls | any(.function.name == "lab_probe")' >/dev/null
  echo 'OK: actual tool-call response (not a DSH execution test)' 
fi
echo 'Checks passed. No security certification; check Docker inspect and host firewall independently.'
