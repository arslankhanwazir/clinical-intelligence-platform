# M11 target-hardware benchmark runbook

**Status: FIRST OWNER RUN CAPTURED; REPEAT RUNS AND TARGET-HOST RESTORE REMAIN OPEN.** One owner-run v2 benchmark has been captured on the intended Windows demo laptop. The raw reports are preserved below. The repeatability gate is not closed: the runbook recommends three same-configuration runs where practical.

## Purpose

Record the real hardware and local-model performance of the intended demonstration machine using a fixed synthetic, non-clinical prompt. The report captures:

- Host OS, CPU, memory, storage capacity/free space and detectable GPU.
- Exact Ollama model name, model digest and model size.
- First request latency, with prior model residency explicitly marked unknown.
- Concurrent request count, throughput, request timeouts/errors and p50/p90/p95/p99/mean latency.
- CPU utilisation and available-memory samples during the workload.

The benchmark does not use patient data, evaluate clinical accuracy or claim a cold start. It does not pull models automatically.

## Preconditions

1. Use the actual intended target/demo machine, connected to its local Ollama instance.
2. Ensure the Ollama service is running and that ollama list shows the exact model to be measured.
3. Record the Ollama version and the exact model digest returned by the script. Do not substitute a different model between repeat runs.
4. Keep model storage and Python/cache files on a drive with sufficient free space. Do not pull a multi-gigabyte model onto a nearly full system drive.
5. Use Python 3.13 and install the pinned API dependencies from services/api/requirements.txt.
6. Do not run the benchmark while other model-heavy workloads are using the same machine.

If the selected model is absent, the script records not_installed and does not produce latency measurements. Install/locate the model deliberately, then rerun; do not treat a report without latency percentiles as a completed performance benchmark.

## Windows CMD example

Replace the Python executable and repository root with the paths on the target machine. The virtual environment and output report are placed inside the repository so the run can be reproduced.

```cmd
set TEMP=F:\Temp
set TMP=F:\Temp
set PIP_CACHE_DIR=F:\Temp\pip-cache
if not exist F:\Temp mkdir F:\Temp
if not exist F:\Temp\pip-cache mkdir F:\Temp\pip-cache

cd /d F:\clinical-intelligence-platform\services\api
F:\path\to\python313\python.exe -m venv ..\..\.venv-m11
..\..\.venv-m11\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt

ollama list
..\..\.venv-m11\Scripts\python.exe scripts\run_m11_hardware_benchmark.py --model llama3.2:3b --runs 20 --concurrency 2 --sample-interval-ms 250 --output ..\..\artifacts\m11-hardware-benchmark.json
```

If the machine is memory constrained, first run with concurrency 1 and retain that configuration in the report; do not silently compare it with a concurrency-2 result. The example uses llama3.2:3b because that is the model used in the current accepted-limitation record. The model must already be available through Ollama.

## Owner-run target-PC evidence (12 Dec 2026, Asia/Karachi)

The first owner-run target-machine measurement is captured. The v2 report was generated at `2026-12-11T19:25:56.372116+00:00` (12 Dec 2026 local time, Asia/Karachi). It uses only the fixed synthetic, non-clinical prompt.

### Hardware inventory

The following details were collected from Windows PowerShell WMI immediately after the benchmark. Values below are reported inventory, not a hardware certification.

| Component | Owner-reported result |
|---|---|
| Operating system | Windows 10, build 19041 (`Windows-10-10.0.19041-SP0` in benchmark JSON) |
| CPU | Intel Core i5-6300U @ 2.40 GHz; WMI maximum clock 2501 MHz |
| CPU topology | 2 physical cores, 4 logical processors |
| Integrated graphics | Intel HD Graphics 520; driver `21.20.16.4542` |
| Graphics memory field | WMI reports `AdapterRAM=1,073,741,824` bytes. This WMI field does not establish 1 GB of dedicated VRAM; HD Graphics 520 is integrated graphics. |
| System memory | 8 GB total; WMI enumerated one SK Hynix module, part `HMA81GS6AFR8N-UH`, speed 2133 MHz |
| Storage used for benchmark environment | F: drive, 130.2 GB total, 11.2 GB free at inventory capture |
| AVX2 / AVX-512 | Not determined by the benchmark on Windows; do not infer support from this report |
| NVIDIA tooling | `nvidia-smi` not found. This does not mean the laptop has no GPU; the Intel integrated adapter was identified separately through WMI. |
| Ollama version | Not captured in this run |

### v2 benchmark result

| Measurement | Recorded value |
|---|---:|
| Model | `llama3.2:3b` |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Model size | 2,019,393,189 bytes |
| Requested / completed workload requests | 20 / 20 |
| Concurrency | 2 |
| Timeouts / errors | 0 / 0 |
| First request | 15,917.5 ms; status success; model residency state unknown |
| Workload elapsed | 60.818 seconds |
| Successful throughput | 0.33 requests/second |
| p50 / p90 | 6,168.5 / 6,942.5 ms |
| p95 / p99 | 7,007.1 / 7,044.3 ms |
| Mean latency | 5,946.9 ms |
| CPU utilisation mean / maximum | 92.1% / 100.0% |
| Maximum memory load | 93.0% |
| Minimum available memory during sampling | 511 MB |
| Resource samples | 231 at 250 ms intervals |

Request latency includes local queueing and model scheduling. The first request is not labelled a cold start because Ollama's prior model-residency state was not controlled. The CPU and memory samples are whole-host observations, not per-process measurements.

### Earlier legacy report (kept separate; not directly comparable)

An earlier run from the pre-v2 local script is also retained as `artifacts/m11-hardware-benchmark-legacy-2026-12-11.json`. It reports 20/20 requests, zero timeouts/errors, first call 40,860.8 ms, p50 2,883.6 ms, p90 3,719.8 ms, p95 4,065.5 ms, p99 40,860.8 ms and mean 4,871.4 ms. That legacy report does not include an explicit benchmark version, concurrency setting, workload duration or resource-sampling section. Do not compare its percentiles directly with v2 or infer its concurrency from the report.

### Interpretation and remaining work

The v2 run proves that this laptop completed the measured synthetic local-inference workload. It also shows substantial resource pressure at concurrency 2: average CPU utilisation was 92.1%, peak CPU reached 100%, maximum memory load was 93%, and available RAM fell to 511 MB. This is not evidence of production readiness, multi-user capacity, a clinical performance result or an SLA.

Repeat the same v2 configuration up to three runs where practical, retain each raw JSON, record any background workload/thermal effects, and assess whether concurrency 1 is the safer operating point. Do not increase concurrency on the basis of this single run.

Raw evidence files:
- `artifacts/m11-hardware-benchmark-v2-target-pc-2026-12-12.json`
- `artifacts/m11-hardware-benchmark-legacy-2026-12-11.json`

## Linux command

From the repository root, with the API virtual environment activated and Ollama reachable on its configured local URL:

```bash
cd services/api
python -m pip install -r requirements.txt
python scripts/run_m11_hardware_benchmark.py \
  --model llama3.2:3b \
  --runs 20 \
  --concurrency 2 \
  --sample-interval-ms 250 \
  --output ../../artifacts/m11-hardware-benchmark.json
```

## Acceptance and evidence handling

1. Confirm model.status is not not_installed or ollama_unreachable.
2. Confirm the JSON contains the host inventory, model digest, run configuration, concurrency, latency percentiles, throughput and resource samples.
3. Preserve the raw JSON. Do not edit measured values by hand.
4. Repeat the same configuration three times when the machine permits, retaining separate raw files and noting any background workload or thermal throttling.
5. Commit the raw report in a separate evidence PR and update the S9 evidence map only after checking the file and model digest.
6. Report the actual measured values and any timeouts/errors. Do not convert this synthetic workload into a clinical performance or safety claim.

**Current status:** benchmark tooling/tests are proven in CI and one owner-run target-PC v2 measurement is captured. Repeat runs and assessment remain **OPEN / BLOCKED-OWNER**; the separate physical target-host restore and RTO/RPO drill is also open.