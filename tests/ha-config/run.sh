#!/usr/bin/env bash
set -euo pipefail
results="$PWD/validation-results/ha"
mkdir -p "$results"
work="$(mktemp -d)"
container="ha-validation-${GITHUB_RUN_ID:-local}"
cleanup() {
  docker logs "$container" > "$results/runtime.log" 2>&1 || true
  docker rm -f "$container" >/dev/null 2>&1 || true
  sudo rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -p "$work/runtime/custom_components/entsoe" "$work/runtime/custom_components/entsoe_ci"
unzip -q entsoe.zip -d "$work/runtime/custom_components/entsoe"
cp tests/ha-config/probe.py "$work/runtime/custom_components/entsoe_ci/__init__.py"
echo '{"domain":"entsoe_ci","name":"ENTSO-e CI","version":"1.0.0","codeowners":[],"requirements":[]}' > "$work/runtime/custom_components/entsoe_ci/manifest.json"
printf 'homeassistant:\n  time_zone: Europe/Amsterdam\n  country: NL\nentsoe_ci:\n' > "$work/runtime/configuration.yaml"
docker pull "$HA_IMAGE"
docker run --rm --network none -v "$work/runtime:/config" "$HA_IMAGE" \
  python -m homeassistant --script check_config -c /config 2>&1 | tee "$results/runtime-config.log"
docker run -d --name "$container" --network none -e TZ=Europe/Amsterdam \
  -v "$work/runtime:/config" "$HA_IMAGE"
for attempt in $(seq 1 90); do
  if [[ -s "$work/runtime/result.txt" ]]; then
    cp "$work/runtime/result.txt" "$results/sensors.log"
    cat "$results/sensors.log"
    grep -qx PASS "$results/sensors.log"
    docker logs "$container" > "$results/runtime.log" 2>&1
    if grep -E "ERROR .*custom_components.entsoe|entsoe.*wrong domain" "$results/runtime.log"; then exit 1; fi
    exit 0
  fi
  if ! docker inspect -f '{{.State.Running}}' "$container" | grep -qx true; then break; fi
  sleep 2
done
docker logs --tail 80 "$container"
exit 1
