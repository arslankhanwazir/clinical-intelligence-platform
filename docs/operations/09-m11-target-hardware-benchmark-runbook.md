# M11 target-hardware benchmark runbook

**Status: READY FOR OWNER RUN.** No new target-PC benchmark result is included in the repository. The benchmark tooling is implemented and tested; a GitHub-hosted runner result is not a substitute for the actual target/demo machine.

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

**Current status:** tooling and tests are proven in CI; actual target-PC numbers remain **OPEN / BLOCKED-OWNER**.