---
name: petehub-research-evaluation
description: Design, implement or review Petehub predictive research, temporal validation, offline decision evaluation and model publication across Pitcher Decision, Stamina and Performance State labs.
---

# Petehub Research Evaluation

Read the active project in `docs/PROJECT_TRACKER.json`, its canonical document and relevant versioned protocol. Determine the requested target, population, decision clock, action and outcome horizon before changing a model or evaluation.

## Data and study design

- Record feature availability and label availability separately. Fit preprocessing, priors and calibration within the permitted development window. Respect the project's existing holdout policy and disclose prior diagnostic exposure.
- Reconstruct features at the actual evaluation anchor. Actor-specific attributes belong to that pitcher/batter. Replacement pitchers use their own history. Preserve source age, history coverage and unavailable live measurements.
- Keep train/calibration/evaluation games separated where the design calls for game-level splits. Compare models on common cases and targets. Define exclusion counts and missing outcomes explicitly.
- Use model regularization, pooling and meaningful baselines suited to the declared task. Select settings on development folds and retain the selection record before later diagnostics.

## Decision evaluation

- Specify continue/change, replacement selection and subsequent action rules through a common endpoint. Separate the historical policy's observed outcomes from any model-generated alternative.
- Diagnose action/candidate overlap, measured balance, weights and effective sample sizes for the actual target population. Predictive accuracy alone does not identify policy benefit.
- Evaluate direct/SNIPS/DR only for the compatible estimand and supported action probabilities. Record unidentified or unavailable estimates with reasons. Keep a permissible exploratory analysis moving when a formal estimate lacks support.
- Identify what each uncertainty calculation includes, with appropriate game/player dependence. Report the supported population, effect interval, practical threshold and sensitivity. Keep simulations conditional on explicit runner, lineup, availability and bullpen-resource assumptions.

## Version and publish

Use a new version or preserve an explicit failed attempt when correcting frozen study logic. Keep inputs, code identity, protocol, split/selection records and output hashes together. Reuse the study's save/export/audit helpers.

For new scoring surfaces read `docs/PLUS_METRICS_CONTRACT.md`. For result presentation use `petehub-research-display`. Publish evidence under `data/` and update the existing canonical project document and tracker using its exporters. Treat source verification, research support and manual UI acceptance as separate recorded states.

Decision Support examples include `backend/scripts/build_decision_exploratory.py`, `backend/scripts/build_decision_entry_review.py` and their audits. Their numeric thresholds and current status are version-specific examples. Use the active protocol for the requested study.
