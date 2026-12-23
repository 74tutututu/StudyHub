#!/usr/bin/env bash
# Regression test with real promtool and simulated Compose startup. Run from WSL.
set -euo pipefail
cd "$(dirname "$0")/.."

REAL_DOCKER=$(command -v docker)
TEST_PROMETHEUS_IMAGE=$(docker compose --profile monitor config --images prometheus)
export REAL_DOCKER TEST_PROMETHEUS_IMAGE
test_root=$(mktemp -d)
trap 'rm -r -- "$test_root"' EXIT
export TEST_EVENTS="$test_root/events"
export TEST_CONFIG="$test_root/infrastructure/prometheus/config.yml"
mkdir -p "$test_root/bin" "$test_root/scripts" "$(dirname "$TEST_CONFIG")"
cp scripts/start-monitor.sh "$test_root/scripts/"
cp infrastructure/prometheus/config.yml "$TEST_CONFIG"

cat > "$test_root/bin/docker" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
case "$*" in
  'compose config -q'|'compose --profile monitor config -q') ;;
  'compose --profile monitor config --images prometheus')
    printf '%s\n' "$TEST_PROMETHEUS_IMAGE" ;;
  'compose --profile monitor ps --status running -q '*)
    printf 'mock-%s\n' "${@: -1}" ;;
  'inspect --format '*)
    printf 'snapshot-%s\n' "${@: -1}" ;;
  'compose --profile monitor up -d --no-build --no-deps --no-recreate prometheus grafana')
    echo up >> "$TEST_EVENTS" ;;
  run\ *)
    config=/etc/prometheus/prometheus.yml
    expected=(run --rm --network none --entrypoint /bin/promtool
              --mount "type=bind,source=$TEST_CONFIG,target=$config,readonly"
              "$TEST_PROMETHEUS_IMAGE" check config "$config")
    args=("$@")
    [[ $# -eq ${#expected[@]} ]]
    for arg in "${expected[@]}"; do
      [[ $1 == "$arg" ]]
      shift
    done
    echo promtool >> "$TEST_EVENTS"
    exec "$REAL_DOCKER" "${args[@]}" ;;
  *) echo "Unexpected Docker invocation: $*" >&2; exit 1 ;;
esac
SH

cat > "$test_root/bin/python3" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
case "$*" in
  'scripts/check-monitor.py --preflight') echo preflight >> "$TEST_EVENTS" ;;
  'scripts/check-monitor.py --probe --require-p95') echo probe >> "$TEST_EVENTS" ;;
  *) echo "Unexpected Python invocation: $*" >&2; exit 1 ;;
esac
SH
chmod +x "$test_root/bin/docker" "$test_root/bin/python3"
export PATH="$test_root/bin:$PATH"

bash "$test_root/scripts/start-monitor.sh" > "$test_root/valid.out" 2>&1 || {
  cat "$test_root/valid.out" >&2
  exit 1
}
diff -u <(printf '%s\n' preflight promtool up probe) "$TEST_EVENTS"
grep -Fq 'SUCCESS:' "$test_root/valid.out"
grep -Fq 'Core containers unchanged.' "$test_root/valid.out"
echo 'PASS valid config reaches simulated Compose startup and strict verification'

printf 'scrape_configs: [\n' > "$TEST_CONFIG"
: > "$TEST_EVENTS"
if bash "$test_root/scripts/start-monitor.sh" > "$test_root/invalid.out" 2>&1; then
  echo 'Expected an invalid Prometheus config to fail' >&2
  exit 1
fi
diff -u <(printf '%s\n' preflight promtool) "$TEST_EVENTS"
grep -Fq 'FAILED:' "$test_root/invalid.out"
grep -Fq 'Core containers unchanged.' "$test_root/invalid.out"
echo 'PASS invalid config fails with the core-container guard active'
echo 'PASS invalid config never reaches Compose up or strict verification'
