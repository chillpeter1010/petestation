# Batter Personal repair — 2026-12-01

Scope: existing Batter leaderboard/personal metrics, player-season navigation, overview latency, and reuse of the existing Catcher descriptive API. Browser and interaction acceptance remain with the user.

## Metrics

- Average bat speed now uses non-bunt tracked swings and the player-season 10th-percentile cutoff, retaining swings at least 60 mph with EV at least 90 mph. Bunt identification includes pitch description, sacrifice-bunt events, and play text so bunt singles/popouts are also excluded.
- Average exit velocity excludes bunt batted balls. Other BBE metrics retain their existing denominators pending source-specific reconciliation.
- Whiff numerator now includes foul tips, matching the shared discipline taxonomy.
- The delta_run_exp sum is explicitly labeled Local Batting RE24 rather than official Batting Run Value.
- Personal PR uses the fixed local season population with at least 50 PA, average ranks for ties, higher-is-favorable direction, PR50 for a singleton, and null PR for ineligible selected players. It is not official Savant qualification/PR.
- CSV fallback now preserves bat speed, sweet-spot and chase fields when available. The old 2026 CSV is not substituted for the newer DuckDB snapshot.

Henry Davis (680779), local 2026 snapshot through September 26: bat speed 74.2188 mph, EV 90.3005 mph, Whiff 25.5892%. These round to the supplied screenshot's 74.2 / 90.3 / 25.6. Remaining x-stat, hard-hit, sweet-spot and official BRV differences are not claimed reconciled.

## Navigation and latency

GET /api/batters/personal/seasons?batter_id=680779 returns available_years and catcher_years from regular-season rows. Both return 2026, 2025, 2024, 2023 for Davis. The selector follows player-specific seasons, selects the newest valid year for an invalid incoming year, and preserves player identity instead of silently selecting the first player in another season.

Overview game logs use grouped aggregation; overview no longer loads unused per-pitch Stuff+/Location+ scores. A bounded overview cache invalidates on season DB/summary file modification. Client request generations prevent stale option/overview/timing/discipline responses from replacing newer contexts.

Measured service time on this machine: previous overview approximately 5.394 s; repaired cold overview 1.382 s and repeated overview 0.002 s. Season discovery 0.488 s. These are service measurements, not browser acceptance or latency guarantees.

## Catcher integration

The conditional Catcher Defense tab reuses /api/catchers/descriptive/{id}?year=... and links to the existing Catcher Lab. It shows catcher games/IP, FRV, Throwing, Blocking, Framing, DRS, and separately labeled descriptive battery results and reliability/coverage. Nulls stay unavailable. FRV and DRS are not added together. Davis 2026 has FRV +3, Throwing +2, Blocking +1, Framing 0, DRS +8.

## Downloaded fielder CSV inspection

Both files were read as UTF-8 with optional BOM, without modifying/importing them:

- 672695_data.csv: 21,951 pitches, 119 columns, 157 games; every row has fielder_6 = 672695.
- 543510_data (1).csv: 6,083 pitches, 119 columns, 45 games; every row has fielder_2 = 543510.

These are pitches while the player occupies the specified defensive position, not only plays fielded by that player. They contain fielder IDs and team alignment categories, not exact defensive starting coordinates, catcher crouch, throw speed, exchange time or Pop Time. release_pos and arm_angle describe the pitcher; intercept_ball_minus_batter_pos describes the batter-side contact/intercept geometry, not a fielder's position.

## Verification

Targeted backend suite: 10 tests passed, including the new bunt/competitive-swing/foul-tip regression and player-season availability check. UTF-8 checker, scoped git diff --check, and direct vue-tsc against the generated Nuxt tsconfig passed. UI acceptance is pending user testing at /batter-personal?year=2026&batter_id=680779.
