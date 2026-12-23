#!/usr/bin/env bash
# Run from WSL after the five StudyHub containers are up.
set -euo pipefail
cd "$(dirname "$0")/.."
dc() { docker compose --profile monitor "$@"; }
snapshot() {
  local svc id
  for svc in learning-db review-db learning review web; do
    id=$(dc ps --status running -q "$svc") || return 1
    if [[ -z "$id" ]]; then
      echo "Expected running core service: $svc" >&2
      return 1
    fi
    docker inspect --format '{{.Id}} {{.State.StartedAt}} {{.RestartCount}} {{range .Mounts}}{{.Name}}:{{.Destination}} {{end}}' "$id" || return 1
  done
}
check_core() {
  local after
  if ! after=$(snapshot) || [[ "$before" != "$after" ]]; then
    echo "Core service identity, start time, restart count or mounts changed." >&2
    exit 1
  fi
  echo "Core containers unchanged."
}
docker compose config -q
dc config -q
python3 scripts/check-monitor.py --preflight
before=$(snapshot)
trap check_core EXIT
prometheus_image=$(dc config --images prometheus)
prometheus_config=/etc/prometheus/prometheus.yml
docker run --rm --network none --entrypoint /bin/promtool \
  --mount "type=bind,source=$PWD/infrastructure/prometheus/config.yml,target=$prometheus_config,readonly" \
  "$prometheus_image" check config "$prometheus_config" </dev/null
dc up -d --no-build --no-deps --no-recreate prometheus grafana
python3 scripts/check-monitor.py --probe --require-p95
echo "Dashboard: http://127.0.0.1:13000/d/studyhub-overview"
