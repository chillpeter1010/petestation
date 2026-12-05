---
name: petehub-research-display
description: Build or review Petehub leaderboards and research charts using the shared percentile, performance-color, missing-data and evidence-display contracts. Use for player/team rankings, statistical plots and research result tables.
---

# Petehub Research Display

Read `docs/RESEARCH_DISPLAY_CONTRACT.md` from the repository root and the active project's canonical document. Use the API's units and eligibility definitions.

## Leaderboards

- Define the reference population, season, role, sample threshold and metric direction before calculating PR. Compute PR before search/team display filters. Conditions that change the statistical question may change the population and must be disclosed.
- Reuse `frontend/utils/leaderboardDisplay.ts`, `frontend/utils/performanceColor.ts`, `frontend/components/tables/LeaderboardDisplayControls.vue` and the existing `DataTable` when appropriate.
- `buildLeaderboardPercentiles` supplies average ranks for ties, PR50 for a single valid observation, and reverses lower-is-better metrics. PR-mode sorting uses PR values. Actual/PR switching shares the same heatmap basis.
- Samples, IDs, coverage, dates, uncertainty and reliability retain their own units. Register only measures with an explicit favorable direction as performance metrics. Check each source definition rather than inferring direction from the label.
- Preserve nulls and eligibility. Show missing results with the established placeholder. Player rows use Personal links and the established avatar fallback. Include loading/empty/error states and keyboard-accessible expand controls.

## Research charts

Read [chart and table decisions](references/display-decisions.md) when selecting a chart, adding uncertainty, or combining retrospective events and predictions. Use the existing chart implementation and shared data contract where applicable.

## Verification and delivery

Check PR range/ties/direction, population stability under display filters, units, nulls and scope using existing helpers/tests. Run source checks proportional to changed contracts. Follow `AGENTS.md` for user-owned browser and visual acceptance. Report the route and up to five manual checks when UI changes.

Deliver the metric/population definition, affected consumers, source-check results and any pending user acceptance. Historical adoption counts in the display contract refer to their stated date.
