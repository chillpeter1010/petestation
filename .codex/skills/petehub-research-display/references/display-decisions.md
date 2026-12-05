# Chart and table decisions

Resolve paths below from the repository root.

| Information | Presentation and contract |
| --- | --- |
| Player or team ranking | Sortable table, stable eligible population, direction-aware PR and shared performance colors |
| Coverage or model diagnostics | Raw counts/rates, denominator and reason codes, explicit missingness |
| Paired model comparison | Same target, cases, training/validation split and score definition; expose paired differences and uncertainty |
| Trajectory or historical replay | Event identity and time/order axis, gaps, actual-event markers and predecision prediction anchors |
| Conditional association | Named axes with units, reference population, sample size and interval; regression only with sufficient variation |

Show Plus100 and zero/reference lines where statistically meaningful. Keep the same measure's axis consistent when panels are intended for direct comparison. Explain independent axes where different units require them. Color has a text/shape counterpart.

Intervals identify their method and contents. MC intervals, fixed-model bootstrap intervals and causal uncertainty answer different questions. Overlapping decision points share games/players and require appropriate dependence handling for aggregate claims.

Historical markers are linked by game/team/appearance/event identities. A research alert's prediction inputs use its anchor clock. Actual future outcomes belong to the retrospective layer. Unknown outcomes retain their missing status in rate denominators.

Useful implementations

- `frontend/components/charts/DecisionResearchTimeline.vue` and `frontend/types/decisionResearch.ts` provide prediction anchors, event rails and actual-history WE traces.
- `frontend/components/charts/DecisionSignalLights.vue` provides unknown/calibrated/demo signal states.
- `frontend/pages/leaderboards.vue` and `frontend/pages/batters/leaderboard.vue` show shared leaderboard controls.

Canonical references are `docs/RESEARCH_DISPLAY_CONTRACT.md`, `docs/API_CONTRACTS.md` and the current project's document. Preserve project-specific thresholds there rather than copying them into a new global rule.
