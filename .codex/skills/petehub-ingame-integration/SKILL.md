---
name: petehub-ingame-integration
description: Add Petehub Game or Personal In game analysis, pitch-linked charts, heatmaps, video and research overlays through the shared replay components and identity contracts.
---

# Petehub In Game Integration

Read `docs/GAME_CENTER_ANALYSIS_MODULES.md`, the relevant sections of `docs/API_CONTRACTS.md`, and current replay types. Find the active route's consumers before modifying shared behavior.

- Game and Pitcher Personal share `frontend/components/charts/PitchReplayPanel.vue` and `PitchReplayChart.vue`. Video uses `PitchVideoPlayer.vue`. Extend these owners for shared behavior and preserve direct-link/query semantics.
- Match selections using the actual game, pitcher, PA and pitch identities. Verify official-event-to-pitch mappings before joining research overlays. Event index and pitch number need an explicit validated mapping.
- Historical trajectory data remains immutable. Apply camera/view transforms to presentation coordinates. Motion/handedness changes route to the existing `petehub-baseball-motion` skill and the active Ballpark contract.
- For prediction overlays derive the historical cutoff from the selected point. Own-slot forecasts and actual future identities have distinct meanings. Past-only context includes the exact preceding pitch from unfiltered rows.
- Reuse existing payload/scoring loaders, units, sample thresholds and missing states. Identify PR versus conditional absolute-rate color scales from the API definitions.
- Cache keys include all inputs that change results and the source/model version where available. Bound caches, coalesce equivalent requests, guard stale responses, and make retry bypass stale failures. Cancel pending playback on pause, selection changes and unmount.
- Keep existing lazy loading and scene cleanup. Inspect current controls and feature flags before activating an optional analysis or scene.

Check changed identity, cutoff, cache and type contracts using focused source tests. Follow `AGENTS.md` for browser ownership. Deliver the shared consumers affected, route, source checks and manual interaction checklist.
