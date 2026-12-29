# Qwen4-35B-A3B on wave83

Qwen4 runs on wave83 at 8-bit, split between the graphics card (VRAM) and system RAM, and can work through tasks with
tools. When the model doesn't fit in VRAM, system RAM holds the rest. Both example workloads passed every time, in 18
runs: with the whole RTX A6000 (48 GB), and with the server limited to 24 GB of it (the size of an RTX A5000), 12 GB and
8 GB. On the whole A6000 it writes about twice as fast as the DGX Spark does.

Measured on 2026-12-28 and 29 with the A6000 in wave83's PCIe gen4 x16 slot.

## Memory used, memory needed, and traffic between them

| | Whole card, 48 GB | Limited to 24 GB | Limited to 12 GB | Limited to 8 GB |
|---|---|---|---|---|
| VRAM the model uses | 37.9 GiB | 21.4 GiB | 9.2 GiB | 5.2 GiB |
| RAM it uses when there is plenty | 3 to 9 GiB | 37 to 42 GiB | 37 to 38 GiB | 37 to 39 GiB |
| **RAM it needs for full speed** | **4 GiB** | **40 GiB** | not measured | not measured |
| **RAM to card**, per token written | 2.5 MB | 30 to 37 MB | 47 to 53 MB | 92 MB |
| **Card to RAM**, per token written | 1.9 MB | 5 to 6 MB | 7 MB | 11 MB |
| Writing | 103 to 105 tokens/s | 52 to 56 tokens/s | 34 to 36 tokens/s | 24 tokens/s |
| Reading new text, 2,048 tokens at once * | 4,500 tokens/s | 1,000 tokens/s | 760 tokens/s | 680 tokens/s |

\* From a short speed test. The other figures come from the workloads.

With less than 48 GB, 32 GiB of the RAM is the part of the model that doesn't fit on the card. The rest is the server and
the parts of the lookup table in use, which vary from run to run.

At 24 GB of VRAM the model also runs with less RAM, but slower, because experts then have to come from the SSD: 10% slower
writing with 32 GiB, about 40% slower with 24 or 16 GiB.

Totals for whole tasks:

| Workload | Card | Result | Time | Tokens written | RAM to card | Card to RAM |
|---|---|---|---|---|---|---|
| `bugfix` | 48 GB | passed | 162 s | 16,398 | 41 GB | 34 GB |
| `incident` | 48 GB | passed | 44 s | 4,078 | 11 GB | 11 GB |
| `bugfix` | 24 GB | passed | 160 s | 7,598 | 391 GB | 58 GB |
| `incident` | 24 GB | passed | 114 s | 5,078 | 265 GB | 41 GB |
| `bugfix` | 12 GB | passed | 197 s | 6,183 | 485 GB | 65 GB |
| `incident` | 12 GB | passed | 90 s | 2,149 | 323 GB | 41 GB |
| `bugfix` | 8 GB | passed | 367 s | 8,251 | 929 GB | 116 GB |
| `incident` | 8 GB | passed | 150 s | 2,974 | 465 GB | 58 GB |

The model takes a different route each time: `bugfix` on the whole card took 162 s in this run and 44 s in another. So
compare speeds rather than times. Full numbers and transcripts are in `results/`. The other 10 runs were the 48 and 24 GB
ones with RAM limited to what the first table says is needed, and 6 repeats without that limit.

## What sits where

| | Size | Whole card | Limited to 24 GB |
|---|---|---|---|
| Experts: most of the weights, of which each token uses a few | 32.7 GiB | VRAM | RAM, with about half also cached in VRAM |
| Other weights | 2.4 GiB | VRAM | VRAM |
| One conversation of up to 65,536 tokens | 1.6 GiB | VRAM | VRAM |
| Work buffers | 1 GiB | VRAM | VRAM |
| Lookup table | 20.3 GiB | SSD; the parts in use are kept in RAM, 2 to 6 GiB in the workloads | same |
| Server and saved conversations | 2 to 4 GiB | RAM | RAM |

At 24 GB, 94% of the experts a token needs are already on the card. The rest are copied over or computed by the CPU.

## When the RTX A5000 arrives

The 24 GB column is the forecast. The A5000 has the same memory speed as the A6000 but 24% fewer cores, so expect
somewhat less speed than shown.

1. Put it in the A6000's slot, the only x16 one. It takes a PCIe 8-pin power cable; the A6000 takes a CPU 8-pin cable.
   The two are not interchangeable.
2. Run `./serve.sh` and `run_workloads.py` as below. Nothing needs rebuilding, and the results go to `results/rtx-a5000/`.

wave83's network port name is pinned (`scripts/pin_network_name.sh`), so moving cards no longer takes it offline.

## 8-bit here, NVFP4 on the DGX Spark

wave83 uses 8-bit because the speed-up of NVFP4 needs a Blackwell graphics chip, and these RTX cards are Ampere. llama.cpp
can run NVFP4 weights on them without the speed-up; that was not tested with this model.

The DGX Spark has a Blackwell chip and serves the same model in NVFP4 (4-bit experts) with SGLang:

| | A6000, 8-bit | A6000 limited to 24 GB, 8-bit | DGX Spark, NVFP4 |
|---|---|---|---|
| Writing, same 6 prompts | 101 tokens/s | 60 tokens/s | 45 tokens/s |
| Writing, in the workloads | 103 to 105 tokens/s | 52 to 56 tokens/s | 54 to 58 tokens/s |
| Reading 8,000 new tokens | 1.9 s | 6.5 s | 2.1 s |
| `bugfix`, `incident` | both passed | both passed | both passed |
| Memory in use | 38 GiB VRAM, 3 to 9 GiB RAM | 21 GiB VRAM, 37 to 42 GiB RAM | 84.5 GiB, shared by CPU and GPU |

The model itself is smaller on the Spark, 43.4 GiB against 55.0 GiB without the draft layers. The Spark has more memory in
use because its server reserves room for up to 44 conversations at once. The one here holds a single one.

## Run it

```bash
./setup.sh                              # once: builds llama.cpp and downloads the model (60 GB, resumes if stopped)
./serve.sh                              # starts Qwen4 at http://127.0.0.1:8080/v1 (OpenAI-compatible)
.venv/bin/python run_workloads.py       # in a second terminal: both example workloads, with measurements
.venv/bin/python meter.py               # optional: live view of VRAM, RAM and PCIe traffic
VRAM=24564 ./serve.sh                   # use a bigger card as if it had 24 GB
.venv/bin/python run_workloads.py --server dgx-spark=http://ADDRESS:30000/v1      # another machine's server, speed only
```

wave83 restarts every day at 3:30 AM. After that, run `./serve.sh` again; it is ready in about 20 seconds.

## Example workloads

Both give the model three tools (run a command, read a file, write a file) in a container with no network and no
view of the machine beyond its task folder. Both are scored by code, not by the model.

- **`bugfix`**: a small job-queue library with 8 planted bugs. The model reads the spec, runs the failing tests and
  fixes the code. Passes if the 22 original tests and 11 hidden ones pass.
- **`incident`**: a night of camera-recorder logs (6,720 lines) in which some recordings were lost. The model works out
  which cameras, how many segments, when, and which scheduled job caused it. Passes if all 8 facts match.

## How it was measured

- **Traffic**: the card's own PCIe byte counters, minus the background traffic of the camera recorder. They include
  about 7% of packet overhead.
- **RAM needed**: both workloads run at full speed with the server's RAM, model files included, capped at that amount.
- **24, 12 and 8 GB**: the A6000, with the server limited to that much VRAM.
- **The DGX Spark**: its server doesn't report timings, so they come from the reply stream, over the local network. The
  "same 6 prompts" and "8,000 new tokens" rows were timed that way on all three.
- The camera recorder on wave83 kept running throughout, with no gaps in its recordings.

## Files

| | |
|---|---|
| `setup.sh`, `scripts/download_model.py` | build and download, everything inside this folder |
| `serve.sh` | starts the model, sized to the card and slot it finds |
| `agent.py` | the tool-calling loop and its sandbox |
| `run_workloads.py`, `workloads/` | the two workloads and their scoring |
| `results/` | numbers and transcripts of the workload runs, per card or server |
| `meter.py` | reads VRAM, RAM and the GPU's PCIe byte counters |
| `scripts/pin_network_name.sh` | keeps wave83's network port name fixed when cards move |
