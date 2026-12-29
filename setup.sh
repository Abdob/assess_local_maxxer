#!/usr/bin/env bash
# One-time setup for wave83. No root needed; everything stays inside this folder.
#   1. Python venv with the OpenAI client (used by the example agents)
#   2. llama.cpp built for this CPU and for Ampere GPUs (RTX A2000, A5000 and A6000 are all compute capability 8.6)
#   3. Qwen4-35B-A3B at 8-bit, 60 GB, resumable
# Re-running skips whatever is already done.
set -euo pipefail
cd "$(dirname "$0")"

CUDA_HOME=${CUDA_HOME:-/usr/local/cuda-13.1}      # matches driver 590 (CUDA 13.1)
JOBS=${JOBS:-16}                                  # leaves cores free for the VST camera recorder
RT=$PWD/runtime

echo "== 1/3 python environment"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check openai nvidia-ml-py

echo "== 2/3 llama.cpp"
fetch() {   # name, pool directory, sha256
  local f=$RT/src/$1
  [ -f "$f" ] || for base in https://deb.debian.org/debian https://snapshot.debian.org/archive/debian/20261222T000000Z; do
    curl -fsSL --retry 3 -o "$f.tmp" "$base/pool/main/$2/$1" && mv "$f.tmp" "$f" && break
  done
  echo "$3  $f" | sha256sum -c --quiet
}
if [ ! -x "$RT/bin/llama-server" ]; then
  mkdir -p "$RT/src/ggml" "$RT/src/llama"
  # Debian's source packages: checksummed, and reachable when github.com is not
  fetch ggml_1.3.0.orig.tar.gz              g/ggml      90563b6879ea2de2ade84c7d7864c79be9f855709a9931913a7c7543ae8fe1f8
  fetch llama.cpp_1.2.0+dfsg.orig.tar.xz    l/llama.cpp 4c2a6eaa24ab410867db328ebe21eeb2478699b50f5f6581b6cd7f9ddc862b4b
  tar xf "$RT/src/ggml_1.3.0.orig.tar.gz"           -C "$RT/src/ggml"  --strip-components=1
  tar xf "$RT/src/llama.cpp_1.2.0+dfsg.orig.tar.xz" -C "$RT/src/llama" --strip-components=1

  export PATH=$CUDA_HOME/bin:$PATH
  nice cmake -S "$RT/src/ggml" -B "$RT/build/ggml" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$RT" \
    -DGGML_CUDA=ON -DGGML_NATIVE=ON -DCMAKE_CUDA_ARCHITECTURES=86 -DCMAKE_CUDA_COMPILER="$CUDA_HOME/bin/nvcc" \
    -DGGML_BUILD_TESTS=OFF -DGGML_BUILD_EXAMPLES=OFF -DCMAKE_INSTALL_RPATH="\$ORIGIN;\$ORIGIN/../lib;$CUDA_HOME/lib64"
  nice cmake --build "$RT/build/ggml" -j "$JOBS"
  cmake --install "$RT/build/ggml" > /dev/null

  nice cmake -S "$RT/src/llama" -B "$RT/build/llama" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$RT" \
    -DLLAMA_USE_SYSTEM_GGML=ON -DCMAKE_PREFIX_PATH="$RT" -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_USE_PREBUILT_UI=OFF \
    -DCMAKE_INSTALL_RPATH="\$ORIGIN;\$ORIGIN/../lib;$CUDA_HOME/lib64"
  nice cmake --build "$RT/build/llama" -j "$JOBS"
  cmake --install "$RT/build/llama" > /dev/null
fi
"$RT/bin/llama-server" --version

echo "== 3/3 model (60 GB; safe to interrupt and re-run)"
[ "${SKIP_MODEL:-0}" = 1 ] || .venv/bin/python scripts/download_model.py
echo "Setup complete. Start the model with ./serve.sh"
