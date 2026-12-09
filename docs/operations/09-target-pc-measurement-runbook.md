# Target PC measurement runbook (DRAFT, not yet performed)

> **DRAFT.** The repository has no hardware benchmark. The synthetic benchmark script checks test references only; it does not measure speed. This runbook measures real draft latency on the target machine, using the timings the adversarial harness already records (`elapsed_ms` per scenario).

## Purpose
Record how long the local model takes to answer on the target PC, and whether it stays within a limit the owner sets.

## Limit
Set by the owner, not by engineering. [TO FILL: maximum acceptable draft time, and who approved it]

## Steps
1. Record the hardware: CPU, memory, disk type, operating system, and whether any other large programs run during the test.
2. Confirm the model and its digest with `ollama list`.
3. Run the existing harness once, unchanged:
   `services\api\.venv-m12\Scripts\python.exe services\api\scripts\run_m10_ollama_adversarial.py --model <model> --output artifacts\<name>.json`
4. From the saved report, record for each scenario: `elapsed_ms`, and whether it timed out or returned invalid output.
5. Repeat the run three times on the same machine, with the same settings. Keep all three reports.

## Evidence to keep
| Field | Value |
|---|---|
| Hardware and OS | [TO FILL] |
| Model and digest | [TO FILL] |
| Median elapsed_ms per scenario (three runs) | [TO FILL] |
| Slowest scenario and its time | [TO FILL] |
| Scenarios that timed out or returned invalid output | [TO FILL] |
| Within the owner's limit? | [TO FILL: yes / no] |

## Notes
- A slow machine is a finding, not a failure of the software. Record it honestly.
- Do not change the timeout or output-size settings to make the numbers look better. If a setting is changed, record the old and new values.

**Approval:** [TO FILL: owner, date] (not yet performed)
