#!/usr/bin/env bash
# Serve Qwen4-35B-A3B (8-bit) at http://127.0.0.1:8080/v1, split between the graphics card and system RAM.
#   system RAM   the lookup (n-gram) table, 20 GiB, of which only the parts in use are read in, and, if the card is
#                too small for them, all experts (32 GiB). Both are file-backed: the OS can drop them if it must.
#   VRAM         everything else, the context, and either all experts or a cache of some that fills the card
# It sizes itself to the card and slot it finds. VRAM=24564 ./serve.sh uses a bigger card as if it had 24 GB.
set -euo pipefail
cd "$(dirname "$0")"

MODEL=${MODEL:-models/Qwen4-35B-A3B-Q8_0/Qwen4-35B-A3B-Q8_0-00001-of-00002.gguf}
CTX=${CTX:-65536}             # context in tokens; every 1024 cost 25 MiB of VRAM
SPARE=${SPARE:-400}           # MiB of VRAM to leave free for the VST camera recorder
# CPU_SHARE                   # experts missing from VRAM: 1 = the CPU computes them, 0 = copy them to the GPU. The
                              # defaults below were measured on PCIe gen4 x16; a slower slot needs a value closer to 1.

EXPERTS=33800                 # MiB that all experts take, with the draft layer and its context

[ -f "$MODEL" ] || { echo "No model at $MODEL. Run ./setup.sh first." >&2; exit 1; }

# the card with the most free memory
IFS=', ' read -r free total uuid gen lanes name < <(nvidia-smi --format=csv,noheader,nounits \
  --query-gpu=memory.free,memory.total,uuid,pcie.link.gen.max,pcie.link.width.current,name | sort -rn | head -1)
export CUDA_VISIBLE_DEVICES=$uuid
[ "${VRAM:-$total}" -ge "$total" ] || { free=$((free - total + VRAM)); name="$name used as a $VRAM MiB card"; }

# VRAM the model needs before any expert is cached: weights that are not experts, context, work buffers
base=$((3450 + CTX / 1024 * 25))
cache=${CACHE:-$((free - base - SPARE))}
[ "$cache" -gt 0 ] || { echo "Only $free MiB of VRAM free; this needs $((base + SPARE))." >&2; exit 1; }
if [ "$cache" -ge "$EXPERTS" ]; then        # drafting one token ahead writes 16% faster here, but slower with a cache
  split=(--spec-type draft-mtp --spec-draft-n-max 1) where="all experts on the card"
else
  [ "$cache" -ge 10000 ] && share=0.5 || share=0.9
  split=(-cmoe --moe-cache-mib "$cache" --moe-cache-cpu-share "${CPU_SHARE:-$share}") where="$cache MiB of cached experts"
fi

# Prompt batches at least this long are read by copying the experts to the GPU; shorter ones stay on the CPU.
# 2600 tokens is the measured break-even on PCIe gen3 x4 and it shrinks as the link gets faster.
export GGML_OP_OFFLOAD_MIN_BATCH=${GGML_OP_OFFLOAD_MIN_BATCH:-$((10400 / (lanes << (gen - 3))))}

echo "$name on PCIe gen$gen x$lanes: $base MiB for the model and $CTX tokens of context, $where"
echo "Loading. Stop with Ctrl-C. Full log, with the expert cache hit rate at the end: logs/server.log"
mkdir -p logs
# choom/nice: if the machine runs short, the model gives way before the camera recorder does
exec choom -n 800 -- nice -n 5 runtime/bin/llama-server -m "$MODEL" --alias qwen4 --port "${PORT:-8080}" \
  -c "$CTX" -np 1 -b 2048 -ub 2048 -t 8 -tb 16 -ngl all -fit off \
  "${split[@]}" --cache-ram 2048 -lv 4 "$@" > logs/server.log 2>&1
