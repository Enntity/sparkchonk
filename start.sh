#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [[ ${1:-} == --version ]]; then exec python3 "$root/install/engine.py" --version; fi
if [[ -f "$root/.env" ]]; then
  set -a
  # shellcheck source=/dev/null
  . "$root/.env"
  set +a
fi
export SPARKCHONK_HOME=${SPARKCHONK_HOME:-"$root/.work"}
work=$SPARKCHONK_HOME
weights=${SPARKCHONK_WEIGHTS:-"${MODEL_ROOT:-$HOME/models/sparkchonk}/NemoChonk-Nano-95B-A7B-Preview"}
drafter=${SPARKCHONK_DRAFTER:-"${MODEL_ROOT:-$HOME/models/sparkchonk}/NemoChonk-Nano-95B-A7B-DFlash2-tlwu"}
atlas=${ATLAS_SOURCE:-"$work/atlas"}
export MODE=${MODE:-spark} PROFILE=${PROFILE:-auto} PORT=${PORT:-8893}
export PYTHONPATH="$root/install"
export ATLAS_TARGET_HW=gb10 ATLAS_TARGET_MODEL=nemochonk-nano ATLAS_TARGET_QUANT=mxfp4
export CUDARC_CUDA_VERSION=13000 CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-4}
export CUDA_HOME=${CUDA_HOME:-/usr/local/cuda}
export PATH="$CUDA_HOME/bin:$PATH"
export LIBRARY_PATH="/usr/lib/wsl/lib:$CUDA_HOME/lib64/stubs:${LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="/usr/lib/wsl/lib:$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"
py="$work/.venv/bin/python"
bin="$atlas/target/release/examples/nemochonk"
usage() {
  cat <<'EOF'
./start.sh [--model nano] [--mode spark|strict] [--profile auto|1x32k|1x128k|1x1m|4x64k|16x64k|32x32k]
           [up|stop|status|logs|build|download|verify|test|serve|ask "prompt" [--image FILE]]
           [bench|vision|batch-images|context|compare|sweep|prose|regression|lanes|full_session|session_speed]
./start.sh --version
[--prefix-cache-dir DIR --prefix-cache-gb N] up [--kv-pool-tokens N]
Default: up, spark, auto on 127.0.0.1:8893. See ./start.sh serve --help for engine flags.
EOF
}
# As in SparkQwen, the model and precision flags may precede the action.
while (($#)); do
  case "$1" in
    --model) SPARKCHONK_MODEL=${2:?missing model}; shift 2 ;;
    --mode) MODE=${2:?missing mode}; shift 2 ;;
    --profile) PROFILE=${2:?missing profile}; shift 2 ;;
    --prefix-cache-dir) export PREFIX_CACHE_DIR=${2:?missing path}; shift 2 ;;
    --prefix-cache-gb) export PREFIX_CACHE_GB=${2:?missing budget}; shift 2 ;;
    --port) PORT=${2:?missing port}; shift 2 ;;
    --version) exec python3 "$root/install/engine.py" --version ;;
    -h|--help|help) usage; exit 0 ;;
    *) break ;;
  esac
done
case ${SPARKCHONK_MODEL:-nano} in
  nano|nemochonk-nano|sparkchonk-nano|nemochonk-nano-95b-a7b) ;;
  *) echo 'Use --model nano or nemochonk-nano' >&2; exit 2 ;;
esac
action=${1:-up}
shift || true
case "$action" in
  status|stop) python3 "$root/install/engine.py" --version; exec python3 "$root/install/service.py" "$action" ;;
  logs) exec tail -n 100 "$work/service.log" ;;
esac
[[ $MODE == strict || $MODE == spark ]] || { echo 'Use --mode strict or spark' >&2; exit 2; }
case "$PROFILE" in
  auto)
    case "$action" in up|serve|full_session|session_speed) ;; *) PROFILE=1x32k ;; esac ;;
  1x32k|1x128k|1x1m|4x64k|16x64k|32x32k) ;;
  *) echo 'Invalid PROFILE' >&2; exit 2 ;;
esac
build_engine() (
  GIT_LFS_SKIP_SMUDGE=1 python3 "$root/install/engine.py" "$atlas"
  python3 -m venv "$work/.venv"
  "$py" -m pip install -r "$root/install/requirements.txt"
  cd "$atlas"
  cargo build --locked --release -p spark-runtime --example nemochonk
  cp "$root/install/atlas-source.json" "$bin.json"
)
# The stamp sits beside the engine, so it cannot vouch for another ATLAS_SOURCE.
engine_ready() { [[ -x "$bin" && -x "$py" ]] && cmp -s "$bin.json" "$root/install/atlas-source.json"; }
case "$action" in
  build) build_engine ;;
  fetch|download|verify)
    flag=()
    if [[ "$action" == verify ]]; then flag=(--check); fi
    if [[ "${NO_DRAFTER:-0}" != "1" ]]; then flag+=(--drafter "$drafter"); fi
    python3 "$root/install/fetch.py" "$weights" "${flag[@]}"
    ;;
  test)
    "$py" -m unittest discover -s "$root/tests"
    cd "$atlas"
    cargo test --locked --release -p spark-runtime --example nemochonk -- --include-ignored --test-threads=1
    ;;
  up)
    engine_ready || build_engine
    fetch_args=()
    no_drafter=${NO_DRAFTER:-0}
    for opt in "$@";do
      case "$opt" in
        --port*|--prompt*|--weights*|--binary*) echo 'Set PORT, MODEL_ROOT or ATLAS_SOURCE before up. Use ask for prompts.' >&2;exit 2;;
        --no-drafter) no_drafter=1 ;;
      esac
    done
    if [[ "$no_drafter" != "1" ]]; then fetch_args=(--drafter "$drafter"); fi
    python3 "$root/install/fetch.py" "$weights" "${fetch_args[@]}"
    exec python3 "$root/install/service.py" up "$py" "$root/install/run.py" --binary "$bin" --weights "$weights" "$@"
    ;;
  serve|ask|bench|vision|batch-images|context|compare|sweep|prose|regression|lanes|full_session|session_speed)
    engine_ready || { echo "No engine built for this release in $atlas. Run ./start.sh build" >&2; exit 2; }
    case "$action" in
      ask) script=install/run.py; set -- --prompt "${1:?supply a prompt}" "${@:2}" ;;
      serve) script=install/run.py ;;
      bench) script=bench/qualify.py ;;
      vision) script=bench/vision_check.py ;;
      batch-images) script=tests/batch_images.py ;;
      *) script=bench/$action.py ;;
    esac
    exec "$py" "$root/$script" --binary "$bin" --weights "$weights" "$@"
    ;;
  *) usage >&2;exit 2 ;;
esac
