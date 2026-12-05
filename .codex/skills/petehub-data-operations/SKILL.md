---
name: petehub-data-operations
description: Diagnose and recover Petehub daily data stages, freshness reports, timezone limits and historical backfills using the existing resumable pipeline and logs.
---

# Petehub Data Operations

Read Daily Data Reliability in `docs/PROJECT_TRACKER.json`, the requested operation, and the current pipeline entrypoint before running updates.

## Locate and diagnose

- `backend/scripts/daily_update.py` owns CLI orchestration. `backend/app/services/admin_service.py` declares stages and work. `pipeline_reliability_service.py` owns atomic settings/state/lock helpers. `data_freshness_service.py` reports freshness.
- Inspect stage identity, selected year, PID/heartbeat, attempts, dependency status and durable UTF-8 stdout/stderr. Identify interrupted/dead workers using process evidence before recovering their state. Avoid exposing environment credentials in logs.
- Official coverage and legacy source requests respect the `America/New_York` source-date cap. Store audit timestamps with explicit timezone. Distinguish scheduled off-season choices from explicitly requested manual work.

## Recover within the requested operation

- Inspect `python backend/scripts/daily_update.py --help` for current stage names. Use the appropriate year with `--step` for targeted recovery or `--retry-failed` for the latest failed/interrupted/blocked stages.
- Review stage dependencies and side effects before invoking a retry. Preserve completed independent stages and use the pipeline's atomic writes, locks and heartbeat. The existing CLI records resumable progress.
- For historical backfills identify year, existing model/reference version and resume/cache semantics. Inspect partial artifacts before choosing a retry. A repair to original observations may require a separately versioned downstream rebuild.
- Tie freshness to source coverage and downstream artifact/model version. Treat stale, unavailable and retired/manual reference outputs according to their contract.

Stop and report repeated failures with the stage, error evidence and remaining dependency. Follow the workspace time limit for silent tools. Skill invocation covers the requested operation only; scheduled-job configuration, unrelated years and remote publication require task scope supporting those changes.

Deliver completed/retried/skipped/failed stages, source-through date, relevant log/artifact paths and next recoverable operation when any remain.
