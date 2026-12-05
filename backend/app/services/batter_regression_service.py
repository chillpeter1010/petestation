"""B2: versioned compatible batter-season observations, without source downloads."""
from __future__ import annotations

import hashlib
import json
import math
import logging
from functools import lru_cache
from pathlib import Path
from threading import Lock
from uuid import uuid4

import duckdb

from app.api.schemas.research_workbench import ResearchDataset
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_expected_stats_service import snapshot_path
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, SWING_DESCRIPTIONS, sql_values
from app.services.batter_metric_inventory import metric_catalog, BASE
from app.services.batter_service import list_batter_leaderboard
from app.services.batter_swing_regression_service import _cached_regression_axes
from app.services.batter_swing_timing_service import load_batter_timing_cache, timing_cache_path, _aggregate_batters, _read_meta
from app.services.batter_supplement_source_service import read_supplement_source,source_directory,BATTED_RATES

VERSION = "batter_regression_b2_v4"
SEASON_AXES = {'swings','batted_balls','zone_swing_pct','rv_per_100_seen','adjusted_rv_per_100_seen','avg_attack_direction'}
EXTRA_AXES = {'ev50','avg_hyper_speed','avg_intercept_x','avg_intercept_y'}
EVENT_RATES = {'iso','babip'}
BAT_REFERENCE_FIELDS = {'squared_up_pct':'squared_up_per_swing','blast_pct':'blast_per_swing','swords':'swords'}
DEFERRED_AXES = {
    'season_bat_speed': 'Alias of avg_bat_speed in whole-season mode; not a second independent axis',
    'bat_speed_delta': 'Requires a filtered window/pitch-type scope; whole-season minus itself is identically zero',
}
_CACHE_LOCK = Lock()


def _bat_reference_cell(reference, key):
    """Admit exported rates only when their competitive/contact counts reconcile."""
    if not reference:
        return None,0,'No player row in the official Bat Tracking snapshot'
    value=reference.get(BAT_REFERENCE_FIELDS[key])
    if key=='swords':
        if value is not None and math.isfinite(value) and value>=0 and value==int(value):
            return value,1,None
        return None,0,'No valid official Swords count'
    n=reference.get('swings_competitive',0)
    contact=reference.get('contact',0)
    whiffs=reference.get('whiffs',0)
    if not n or value is None:
        return None,0,'No supported official competitive-swing rate/denominator'
    other=reference.get('squared_up_per_bat_contact' if key=='squared_up_pct' else 'blast_per_bat_contact')
    numerator=value*n
    if (contact+whiffs!=n or not 0<=value<=1 or abs(numerator-round(numerator))>1e-6
        or (contact>0 and (other is None or abs(other*contact-numerator)>1e-6))):
        return None,0,'Official competitive/contact denominator identity failed validation'
    return value*100,int(n),None


@lru_cache(maxsize=1)
def _implementation_fingerprint():
    services = Path(__file__).parent
    paths = [services / name for name in (
        "batter_regression_service.py", "batter_metric_inventory.py", "batter_metric_contract.py",
        "batter_service.py", "batter_expected_stats_service.py", "batter_swing_regression_service.py",
        "batter_stuff_attack_service.py", "batter_swing_timing_service.py", "batter_supplement_source_service.py")]
    paths.append(services.parent / "api/schemas/research_workbench.py")
    return hashlib.sha256(b"".join(p.read_bytes() for p in paths)).hexdigest()


def dataset_cache_path(year):
    return settings.data_dir / "Batter/regression_cache" / f"{year}.json"


def _paths(year):
    db = get_season_duckdb_path(year, settings.data_dir)
    pointer=source_directory('batted_ball',year)/'current.json'
    snapshot=Path(json.loads(pointer.read_text(encoding='utf-8'))['snapshot_path']) if pointer.exists() else pointer
    bat_pointer=source_directory('bat_tracking',year)/'current.json'
    bat_snapshot=Path(json.loads(bat_pointer.read_text(encoding='utf-8'))['snapshot_path']) if bat_pointer.exists() else bat_pointer
    return [db, db.with_suffix(db.suffix + ".wal"), snapshot_path(year), timing_cache_path(year), timing_cache_path(year).with_suffix(".meta.json"),pointer,snapshot,source_directory('batted_ball',year)/'last_attempt.json',
        bat_pointer,bat_snapshot,source_directory('bat_tracking',year)/'last_attempt.json']


def _signature(year):
    return tuple((str(p.resolve()), p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else (str(p.resolve()), 0, 0) for p in _paths(year))


@lru_cache(maxsize=12)
def _file_hash(path, modified_at, size):
    if not modified_at:
        return "not_collected"
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_batter_regression(year: int) -> ResearchDataset:
    signature = _signature(year)
    result = _build_cached(year, signature)
    if _signature(year) != signature:
        raise RuntimeError("Source changed while building Regression dataset; retry the request")
    return result.model_copy(deep=True)


@lru_cache(maxsize=3)
def _build_cached(year: int, signature: tuple) -> ResearchDataset:
    # Persist complete aggregates across worker restarts; source or code changes invalidate them.
    with _CACHE_LOCK:
        path = dataset_cache_path(year)
        implementation = _implementation_fingerprint()
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
            if cached["signature"] == [list(s) for s in signature] and cached["implementation"] == implementation:
                return ResearchDataset.model_validate(cached["dataset"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
        result = _compute_dataset(year, signature)
        if _signature(year) != signature:
            raise RuntimeError("Source changed while building Regression dataset; retry the request")
        temporary = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(dict(signature=signature, implementation=implementation,
                dataset=result.model_dump(mode="json")), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            temporary.replace(path)
        except OSError as error:
            logging.getLogger(__name__).warning("Regression disk cache could not be saved: %s", error)
        finally:
            temporary.unlink(missing_ok=True)
        return result


def _compute_dataset(year: int, signature: tuple) -> ResearchDataset:
    scope = dict(role="batter", grain="player_season", season=year, start_date=None, end_date=None, filters={})
    db = Path(signature[0][0])
    fingerprints = [_file_hash(*entry) for entry in signature]
    scope_id = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()[:24]
    version = hashlib.sha256(json.dumps([VERSION, _implementation_fingerprint(), scope, fingerprints], sort_keys=True).encode()).hexdigest()
    support = {}
    through = None
    if db.exists():
        with duckdb.connect(str(db), read_only=True) as conn:
            table = resolve_pitch_table({r[0] for r in conn.execute("SHOW TABLES").fetchall()})
            columns = {r[0] for r in conn.execute(f"DESCRIBE {table}").fetchall()}
            age = "age_bat" if "age_bat" in columns else "NULL"
            support_frame = conn.execute(f"""
                WITH season AS (
                    SELECT * FROM {table} WHERE game_type='R' AND batter IS NOT NULL
                    QUALIFY row_number() OVER (PARTITION BY game_pk,at_bat_number,pitch_number ORDER BY batter)=1
                ), tagged AS (
                    SELECT *, events IS NOT NULL AND events NOT IN ('','truncated_pa')
                        AND row_number() OVER(PARTITION BY game_pk,at_bat_number ORDER BY pitch_number DESC)=1 AS terminal
                    FROM season
                ) SELECT batter, count(*) AS pitches,
                    count(*) FILTER(WHERE description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})) AS bbe,
                    count(launch_angle) FILTER(WHERE description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})) AS la_n,
                    count(launch_speed) FILTER(WHERE description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})) AS ev_n,
                    count(*) FILTER(WHERE description IN ({sql_values(SWING_DESCRIPTIONS)})) AS swings,
                    count(*) FILTER(WHERE zone NOT BETWEEN 1 AND 9) AS outside,
                    sum(woba_denom) FILTER(WHERE terminal AND woba_denom>0) AS woba_n,
                    count(*) FILTER(WHERE terminal AND events NOT IN ('sac_bunt','catcher_interf')) AS obp_n,
                    count(delta_run_exp) AS rv_n, max(game_date) AS through, max({age}) AS age,
                    count(*) FILTER(WHERE terminal AND events NOT IN ('walk','intent_walk','hit_by_pitch','sac_bunt','sac_bunt_double_play','sac_fly','sac_fly_double_play','catcher_interf','truncated_pa')) AS local_ab,
                    count(*) FILTER(WHERE terminal AND events IN ('single','double','triple','home_run')) AS local_h,
                    count(*) FILTER(WHERE terminal AND events='home_run') AS local_hr,
                    count(*) FILTER(WHERE terminal AND events IN ('strikeout','strikeout_double_play')) AS local_k,
                    count(*) FILTER(WHERE terminal AND events IN ('sac_fly','sac_fly_double_play')) AS local_sf,
                    sum(CASE WHEN terminal THEN CASE events WHEN 'single' THEN 1 WHEN 'double' THEN 2 WHEN 'triple' THEN 3 WHEN 'home_run' THEN 4 ELSE 0 END ELSE 0 END) AS local_tb,
                    list(DISTINCT batter_team) FILTER(WHERE batter_team IS NOT NULL) AS teams
                FROM tagged GROUP BY batter
            """).fetchdf()
            for record in support_frame.to_dict("records"):
                support[int(record["batter"])] = record
            through = str(support_frame["through"].max())[:10] if not support_frame.empty else None
    season_rows = list_batter_leaderboard(year) if db.exists() else []
    axes = _cached_regression_axes(*signature[0], signature[1][1], (), "All", "All", "All", "All") if db.exists() else {}
    timing_frame = load_batter_timing_cache(year)
    timing_rows = {r.batter_id: r.model_dump() for r in _aggregate_batters(timing_frame)}
    timing_meta = _read_meta(year, "All", settings.data_dir)
    official = json.loads(Path(signature[2][0]).read_text(encoding="utf-8")) if signature[2][1] else {}
    batted=read_supplement_source('batted_ball',year)
    batted_rows={r['player_id']:r['values'] for r in batted['rows']} if batted else {}
    bat_tracking=read_supplement_source('bat_tracking',year)
    bat_rows={r['player_id']:r['values'] for r in bat_tracking['rows']} if bat_tracking else {}

    def source(kind, locator, fingerprint, source_version, cutoff=None, fetched=None):
        return dict(kind=kind, locator=locator, input_fingerprint=fingerprint, version=source_version,
                    source_through=cutoff, fetched_at=fetched, scope=scope)

    sources = dict(
        local=source("local_derived", str(db), fingerprints[0], VERSION, through),
        timing=source("official_summary", signature[3][0], fingerprints[3], "savant_timing_summary_v1", fetched=timing_meta.get("generated_at")),
        candidate=source("local_derived", "docs/RESEARCH_WORKBENCH_ROADMAP.md", VERSION, "candidate_not_admitted_v1"),
    )
    if official:
        sources["expected"] = source("official_summary", official["source_url"], fingerprints[2], official["snapshot_id"], fetched=official["fetched_at"])
    if batted:
        sources['batted_ball']=source('official_summary',batted['source_url'],fingerprints[6],batted['snapshot_id'],fetched=batted['fetched_at'])
    if bat_tracking:
        sources['bat_tracking_reference']=source('official_summary',bat_tracking['source_url'],fingerprints[9],bat_tracking['snapshot_id'],fetched=bat_tracking['fetched_at'])
    definitions, bindings = [], {}
    for entry in metric_catalog():
        key = entry["key"]
        base = key in BASE
        axis = next((b["field"] for b in entry["bindings"] if b["surface"] == "local_axes"), None)
        if key in SEASON_AXES | EXTRA_AXES:
            axis=key
        timing = next((b["field"] for b in entry["bindings"] if b["surface"] == "timing_summary"), None)
        origin = 'bat_tracking_reference' if key in BAT_REFERENCE_FIELDS and bat_tracking else 'batted_ball' if key.replace('_pct','_rate') in BATTED_RATES and batted else "expected" if key in {"xba", "xslg", "xwoba"} and official else "local" if base or axis or key in EVENT_RATES | {"age", "context_pa", "k_bb_pct"} else "timing" if timing else "candidate"
        # Counters/contexts and native signed differences must not be bounded to 0..100.
        unit = entry["unit"]
        count = key in {"games", "plate_appearances", "pitches", "at_bats", "hits", "home_runs", "walks", "strikeouts", "n_swings", "context_pa", "age"}
        count = count or key in {'swings','batted_balls','swords'}
        scale = "fraction_1" if base and unit == "%" else "percent_100" if unit == "%" and not key.startswith("adjusted_") and key != "k_bb_pct" else "native"
        support_unit = entry["denominator"]
        if key=='babip':
            scale='fraction_1'
        if origin == "expected":
            support_unit = "official PA (AB/wOBA denominator not exposed by export)"
        if origin == 'batted_ball':
            entry={**entry,'formula':f'100 * official {key.replace("_pct","_rate")} / native fraction scale; ALL BBE denominator',
                'denominator':'official all BBE','source_fields':[key.replace('_pct','_rate'),'bbe'],
                'family':'Batted ball · official season'}
            support_unit='official all BBE'
        if key in SEASON_AXES:
            entry={**entry,'label':{'swings':'Swings','batted_balls':'BBE · local',
                'zone_swing_pct':'Zone Swing%','rv_per_100_seen':'RV / 100 seen',
                'adjusted_rv_per_100_seen':'Adjusted RV / 100 seen','avg_attack_direction':'Avg Bat Attack Direction'}[key], 'formula':{
                'swings':'Count all local regular-season swing events, including bunts',
                'batted_balls':'Count all local regular-season fair BBE, including bunts; distinct from official-summary BBE',
                'zone_swing_pct':'100 * swings in geometric zone / pitches located in geometric zone; sz bounds with existing fallback',
                'rv_per_100_seen':'100 * mean observed delta_run_exp over pitches with known run value',
                'adjusted_rv_per_100_seen':'100 * (mean(observed RV - in-sample context mean RV) + league observed RV mean); paired known-RV support',
                'avg_attack_direction':'Mean attack_direction on non-bunt swings with a known measurement; native signed degrees',
            }[key], 'family':'Local season · audited binding'}
            if key in {'swings','batted_balls'}:
                entry={**entry,'denominator':'local pitches seen (event-classification support)'}
                support_unit=entry['denominator']
        if key=='season_bat_speed':
            entry={**entry,'aliases':[*entry['aliases'],'alias_of:avg_bat_speed']}
        if key in EVENT_RATES | EXTRA_AXES:
            label,formula,denominator={
                'iso':('ISO · local','(terminal total bases - terminal hits) / terminal AB; no rounded AVG/SLG subtraction','local terminal AB'),
                'babip':('BABIP · local','(terminal H-HR)/(terminal AB-K-HR+SF); zero denominator remains missing','local terminal AB-K-HR+SF'),
                'ev50':('EV50 · local top half','Mean hardest ceil(n/2) finite non-bunt BBE exit velocities; odd-size ceiling and rank ties explicit','selected top-half tracked non-bunt BBE'),
                'avg_hyper_speed':('Avg Hyper Speed · source','Mean supplied hyper_speed over finite non-bunt BBE; native source values, not replaced by a reconstructed formula','non-bunt BBE with supplied hyper_speed'),
                'avg_intercept_x':('Avg Intercept X · source','Mean supplied intercept_ball_minus_batter_pos_x_inches on non-bunt swings; no mirroring, timing or fielding conversion','non-bunt swings with supplied intercept X'),
                'avg_intercept_y':('Avg Intercept Y · source','Mean supplied intercept_ball_minus_batter_pos_y_inches on non-bunt swings; inches, not milliseconds or fielder positioning','non-bunt swings with supplied intercept Y'),
            }[key]
            entry={**entry,'label':label,'formula':formula,'denominator':denominator,'family':'Local season · derived'}
            support_unit=denominator
        if origin=='bat_tracking_reference':
            unit='count' if key=='swords' else '%'
            scale='native' if key=='swords' else 'percent_100'
            entry={**entry,'label':{'squared_up_pct':'Squared-Up% · official swings','blast_pct':'Blast% · official swings','swords':'Swords · official count'}[key],
                'formula':'Official exported Swords count (not a rate)' if key=='swords' else f'100 * official {BAT_REFERENCE_FIELDS[key]}; validated competitive/contact denominator identity',
                'denominator':'official player-season record' if key=='swords' else 'official competitive swings',
                'family':'Bat Tracking · official season',
                'source_fields':[BAT_REFERENCE_FIELDS[key]] if key=='swords' else [BAT_REFERENCE_FIELDS[key],'swings_competitive','contact','whiffs']}
            support_unit=entry['denominator']
        definitions.append(dict(key=key, aliases=entry["aliases"], label=entry["label"], description=entry["formula"], category=entry["family"],
            role="batter", unit=unit, scale=scale, kind="count" if count else "delta" if "delta" in key or key.startswith("adjusted_") or key=="k_bb_pct" else "angle" if unit=="deg" else "rate",
            numerator=entry["formula"], denominator=entry["denominator"], formula=entry["formula"], formula_version=VERSION,
            grains=["player_window","player_pitch_type"] if key=='bat_speed_delta' else ["player_window"] if entry["family"]=="spatial_cell" else ["player_season"], aggregation=entry["aggregation"],
            supported_filters=[], support_unit=support_unit, minimum_support=1, source_id=origin,
            favorable_direction=None, lineage=entry["source_fields"], research_only=True))
        bindings[key] = (entry, origin, axis, timing)
    rows = []
    for player in season_rows:
        player_id = player["player_id"]
        n = support.get(player_id, {})
        axis_values, axis_samples = axes.get(player_id, ({}, {}))
        timing = timing_rows.get(player_id, {})
        cells = {}
        for metric in definitions:
            key = metric["key"]
            entry, origin, axis_key, timing_key = bindings[key]
            value, count_n, reason = None, None, None
            status = "missing"
            if origin=='bat_tracking_reference':
                value,count_n,reason=_bat_reference_cell(bat_rows.get(player_id),key)
                if value is not None and bat_tracking['collection_state']['status']=='stale':
                    status,reason='stale','Previous official Bat Tracking snapshot retained after failed collection'
            elif origin == 'batted_ball':
                reference=batted_rows.get(player_id,{})
                value=reference.get(key.replace('_pct','_rate'))
                value=value*100 if value is not None else None
                count_n=reference.get('bbe')
                if batted['collection_state']['status']=='stale' and value is not None:
                    status,reason='stale','Previous official snapshot retained after failed collection'
            elif key in DEFERRED_AXES:
                status,reason=('missing' if key=='season_bat_speed' else 'incompatible_scope'),DEFERRED_AXES[key]
            elif entry["family"] == "spatial_cell":
                status, reason = "incompatible_scope", "Spatial cell values are not one player-season scalar"
            elif origin == "candidate":
                status = "not_collected"
                reason = ("既有其他頁面欄位，整季 adapter 尚未接入／口徑待統一" if entry["state"] == "implemented"
                    else "可推算，但計算與驗證尚未實作" if entry["state"] == "computable_not_implemented"
                    else "官方來源尚未收集，不能用本地近似值代替")
                if key=='swords_pct' and bat_tracking:
                    status='missing'
                    reason='Official Swords count is available as swords; rate denominator is not verified, so no guessed percentage'
                elif key=='official_batting_run_value' and bat_tracking:
                    reason='Collected Bat Tracking batter_run_value is not certified as full-season official Batting Run Value'
            elif origin == "timing":
                value = timing.get(timing_key)
                raw_key = entry["source_fields"][0] if entry["source_fields"] else None
                selected = timing_frame[timing_frame.player_id.eq(player_id)] if not timing_frame.empty else timing_frame
                count_n = selected.loc[selected[raw_key].notna(), "n_swings"].sum() if raw_key in selected else 0
                if entry["unit"] in {"in", "ms"} and value is not None:
                    value = abs(value)
            elif origin == "expected":
                meta = player.get("expected_stats_source")
                if meta and key in meta["fields"]:
                    value, count_n = player.get(key), meta["official_pa"]
            elif key in EVENT_RATES:
                ab=n.get('local_ab',0)
                count_n=ab if key=='iso' else ab-n.get('local_k',0)-n.get('local_hr',0)+n.get('local_sf',0)
                numerator=n.get('local_tb',0)-n.get('local_h',0) if key=='iso' else n.get('local_h',0)-n.get('local_hr',0)
                value=numerator/count_n if count_n>0 else None
            elif key in BASE:
                value = player.get(key)
                if key in {"avg", "slg", "xba", "xslg"}: count_n = player.get("at_bats")
                elif key == "obp": count_n = n.get("obp_n")
                elif key in {"woba", "xwoba"}: count_n = n.get("woba_n")
                elif key in {"strikeout_rate", "walk_rate", "ops"}: count_n = player.get("plate_appearances")
                elif key in {"hard_hit_rate", "barrel_rate"}: count_n = n.get("bbe")
                elif key == "max_ev": count_n = n.get("ev_n")
                elif key == "avg_ev": count_n = axis_samples.get("avg_exit_velocity")
                elif key == "avg_bat_speed": count_n = axis_samples.get("avg_bat_speed")
                elif key == "whiff_rate": count_n = n.get("swings")
                elif key == "chase_rate": count_n = n.get("outside")
                elif key == "sweet_spot_rate": count_n = n.get("la_n")
                elif key == "batting_run_value": count_n = n.get("rv_n")
                else: count_n = n.get("pitches")
            elif axis_key:
                value, count_n = axis_values.get(axis_key), axis_samples.get(axis_key)
            elif key == "context_pa":
                value, count_n = player.get("plate_appearances"), n.get("pitches")
            elif key == "k_bb_pct":
                k, bb = player.get("strikeout_rate"), player.get("walk_rate")
                value = (k-bb)*100 if k is not None and bb is not None else None
                count_n = player.get("plate_appearances")
            elif key == "age":
                value, count_n = n.get("age"), 1
            try:
                value = float(value) if value is not None and math.isfinite(float(value)) else None
            except (TypeError, ValueError):
                value = None
            try:
                count_n = int(count_n) if count_n is not None and math.isfinite(float(count_n)) else 0
            except (TypeError, ValueError):
                count_n = 0
            if value is not None:
                if status!='stale':
                    status = "available" if count_n >= metric["minimum_support"] else "limited"
                    reason = None if status == "available" else "Insufficient known source support"
            elif not reason:
                reason = "No supported value in selected source snapshot"
            cells[key] = dict(value=value, status=status, supported_n=count_n, reason=reason)
        rows.append(dict(observation_id=f"batter:{year}:{player_id}", player_id=player_id, name=player["name"],
            teams=list(n["teams"]) if n.get("teams") is not None else [player["team"]], pitch_type=None, values=cells))
    return ResearchDataset.model_validate(dict(contract_version="research_workbench_v1", purpose="production", dataset_version=version,
        scope_id=scope_id, scope=scope, sources=sources, metrics=definitions, rows=rows,
        warnings=["Whole-season, one player per row; no Stuff+ threshold. Research filters change the sample, not the underlying season values.",
            "Official expected/Timing summaries retain their own support and revisions; fetch time is not source-through.",
            "Adjusted fields use descriptive in-sample context adjustment. Components/shared denominators can create algebraic associations."]))
