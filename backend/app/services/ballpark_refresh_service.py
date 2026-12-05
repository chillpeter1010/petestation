"""D3/D4 offline source publication. HTTP readers never invoke these jobs."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from uuid import uuid4

import duckdb

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, sql_values
from app.services.pipeline_reliability_service import utc_now, write_json_atomic
from app.services.pitch_refresh_service import mlb_source_date
from app.services.ballpark_svg_geometry import ray_anchors, source_feet_path

NORMALIZER = 'official_spray_2021_plus_v2'


def write_derived_cache(path,payload):
    """Separate temp names for the API worker and offline pipeline process."""
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(f'{path.name}.{uuid4().hex}.tmp')
    try:
        temporary.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8')) if Path(path).exists() else {}


def recent(stamp, days):
    try:
        return datetime.now(timezone.utc)-datetime.fromisoformat(stamp) < timedelta(days=days)
    except (TypeError, ValueError):
        return False


def outline_anchors(path):
    return ray_anchors(path)


def geometry_catalog(manifest, script, source, geometry_year):
    paths={int(i):p for i,p in re.findall(r'e===(\d+)\?`(M[^`]+)`',script)
           if re.fullmatch(r'[MmLlHhVvCcSsQqTtAaZz0-9., eE+\-]+',p)}
    artwork={}
    # Parse the official oZ stadium object as static text; do not execute JS/React.
    for venue,grass,outfield,other,flag in re.findall(r'(\d+):\{grass:`([^`]+)`,outfield:`([^`]+)`(.*?)hasTransform:(![01])\}',script,re.S):
        try:artwork[int(venue)]=source_feet_path(outfield,flag=='!0')
        except ValueError:continue
    catalog={}
    for year,season in manifest['years'].items():
        dims={int(row['venue_id']):row for row in season.get('dimensions',[])}
        ids=set(dims)|{int(g['venue_id']) for g in season['games'].values() if g.get('venue_id')}
        entries=[]
        for venue in sorted(ids):
            dimension=dims.get(venue);path=paths.get(venue);reference=artwork.get(venue)
            def residuals(candidate):
                try:anchors=outline_anchors(candidate) if candidate else {}
                except ValueError:anchors={}
                return {key:None if not dimension or radius is None else radius-float(dimension['distance_'+key]) for key,radius in anchors.items()}
            checks=residuals(path);family='native_feet_helper'
            anchor_ok=lambda values:len(values)==3 and all(v is not None and abs(v)<1 for v in values.values())
            reference_checks=residuals(reference)
            if not anchor_ok(checks) and anchor_ok(reference_checks):path=reference;checks=reference_checks;family='official_svg_aZ_transform'
            if not path and reference:path=reference;checks=reference_checks;family='official_svg_aZ_transform'
            state=('historical_geometry_unverified' if int(year)!=geometry_year else
                   'outline_source_missing' if not path else 'dimensions_source_missing' if not dimension else
                   'source_anchor_mismatch' if not anchor_ok(checks) else 'source_checked_pending_user_alignment')
            enabled=state=='source_checked_pending_user_alignment'
            name=(dimension or {}).get('venue_name_short') or next((g['venue_name'] for g in season['games'].values() if g.get('venue_id')==venue),str(venue))
            entries.append(dict(venue_id=venue,name=name,year=int(year),enabled=enabled,state=state,
                outline_path=path if enabled else None,dimensions=dimension,units='feet',
                geometry_year=geometry_year,source=source,anchor_residuals_ft=checks,
                source_family=family,reference_outline_path=reference,
                reference_anchor_residuals_ft=reference_checks,
                reference_max_anchor_error_ft=max(abs(v) for v in reference_checks.values()) if len(reference_checks)==3 and all(v is not None for v in reference_checks.values()) else None,
                reference_scope='current_official_artwork_not_certified_historical_configuration',
                reference_transform='official aZ: optional(x*.98+250,-y*.98+420); then ((x-125)*2.42,(y-202)*-2.42)',
                gap_angles='not specified by source; not used as matching anchors',manual_acceptance='pending'))
        catalog[year]=entries
    return catalog


def refresh_ballpark_sources(year, force=False):
    # Reuse the D1 acquisition, raw hashing, annual schedule conflict rules and URLs.
    from scripts.collect_ballpark_sources import ROOT, HOST, acquire, year_sources, atomic_json
    if not 2021<=year<=min(2026,mlb_source_date().year):raise ValueError('Unsupported source year')
    pointer=read_json(ROOT/'current.json');old=read_json(ROOT/pointer['snapshot_path']) if pointer else {}
    attempt=ROOT/'last_attempt.json'
    try:
        if not old:raise ValueError('Run the D1 collector before incremental updates')
        manifest=dict(old);manifest.pop('version',None)
        season=old['years'].get(str(year),{})
        if force or not season or not recent(season.get('sources',{}).get('schedule',{}).get('fetched_at'),1):
            _,season=year_sources(year,True)
        manifest['years']={**old['years'],str(year):season}
        page_meta=read_json(ROOT/'sources/d3_player_page.json')
        refresh_asset=force or not recent(page_meta.get('fetched_at'),7)
        page,html=acquire('d3_player_page',HOST+'/savant-player/henry-davis-680779?stats=statcast-r-hitting-mlb','html',refresh=refresh_asset)
        urls=re.findall(r'<script[^>]*src=["\x27]([^"\x27]+)',html.decode('utf-8'))
        if not urls or not urls[-1].startswith('https://builds.mlbstatic.com/'):raise ValueError('Unrecognized official geometry asset')
        asset,raw=acquire('d3_player_asset',urls[-1],'js',refresh=refresh_asset)
        manifest['geometries']=geometry_catalog(manifest,raw.decode('utf-8'),asset,2026)
        manifest['geometry_page_source']=page
        manifest['warnings']=['Source-checked geometry and explicitly uncalibrated official artwork are separate; only absent artwork uses generic references.',
            'Actual venue comes from game_pk schedule, never from home team. Conflicting resumed games remain unassigned.',
            'Official feet points are event-validated, not inferred from legacy hc coordinates.']
        version=sha256(json.dumps(manifest,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        manifest['version']=version;snapshot=ROOT/'snapshots'/f'{version}.json'
        if not snapshot.exists():atomic_json(snapshot,manifest)
        atomic_json(ROOT/'current.json',dict(schema=manifest['schema'],version=version,snapshot_path=snapshot.relative_to(ROOT).as_posix()))
        entries=manifest['geometries'][str(year)]
        result=dict(status='current',version=version,year=year,enabled_venues=sum(r['enabled'] for r in entries),
            total_venues=len(entries),generated_at=utc_now(),source_through=None,outputs=[str(snapshot)])
        write_json_atomic(attempt,result);return result
    except Exception as exc:
        write_json_atomic(attempt,dict(status='stale' if pointer else 'failed',year=year,error=str(exc),fetched_at=utc_now(),preserved_previous_snapshot=bool(pointer)))
        raise


def player_source_path(player, data_dir=None):
    return Path(data_dir or settings.data_dir)/'Batter/spray/players'/str(int(player))/'current.json'


@lru_cache(maxsize=32)
def _read_player(path,mtime,size):
    meta=read_json(path);snapshot=Path(path).parent/meta['snapshot_path']
    payload=read_json(snapshot)
    if payload['version']!=meta['version']:raise ValueError('Spray player snapshot mismatch')
    return payload


def read_player_source(player,data_dir=None):
    path=player_source_path(player,data_dir)
    if not path.exists():return None
    stat=path.stat();return _read_player(str(path),stat.st_mtime_ns,stat.st_size)


def normalize_points(rows):
    if not isinstance(rows,list):raise ValueError('Official spray source is not an event list')
    identities=set();normalized=[]
    for row in rows:
        if not {'play_id','year','game_date','events','hc_x_ft','hc_y_ft','hc_x','hc_y'}.issubset(row):raise ValueError('Official spray schema changed')
        # full_spray includes older careers; retain raw, publish only requested 2021+ scope.
        if int(row['year'])<2021:continue
        row=dict(row)
        if not re.fullmatch(r'[0-9a-fA-F-]{36}',str(row['play_id'])):raise ValueError('Invalid play UUID')
        if int(row['year'])>mlb_source_date().year:raise ValueError('Spray year outside source date cap')
        key=(int(row['year']),row['play_id'])
        if key in identities:raise ValueError('Duplicate official spray event')
        identities.add(key)
        for field in ['hc_x','hc_y','hc_x_ft','hc_y_ft']:
            if row[field] is not None and not math.isfinite(float(row[field])):row[field]=None
        normalized.append(row)
    return normalized


def source_targets(year,data_dir=None):
    with duckdb.connect(str(get_season_duckdb_path(year,Path(data_dir or settings.data_dir))),read_only=True) as conn:
        table=resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        rows=conn.execute(f"SELECT batter,count(*),max(game_date) FROM {table} WHERE game_type='R' AND batter>0 AND description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) GROUP BY batter ORDER BY batter").fetchall()
    return {int(pid):dict(bbe=int(n),data_through=str(through)[:10]) for pid,n,through in rows}


def collect_player(player,target,year,force=False):
    from scripts.collect_ballpark_sources import acquire,HOST
    path=player_source_path(player);previous=read_json(path)
    old=read_player_source(player) if previous else None
    inputs_current=bool(old and old.get('local_inputs',{}).get(str(year))==target and recent(old['source'].get('fetched_at'),7))
    if old and old.get('normalizer')==NORMALIZER and not force and inputs_current:
        return 'reused'
    source,raw=acquire(f'full_spray_{player}',f'{HOST}/player/full_spray?playerId={player}&playerType=2','json',refresh=force or bool(old and not inputs_current))
    rows=normalize_points(json.loads(raw))
    if old and old['rows'] and not rows:raise ValueError('Empty response would erase prior spray points')
    inputs={**(old or {}).get('local_inputs',{}),str(year):target}
    payload=dict(schema='official_spray_player_v1',normalizer=NORMALIZER,player_id=player,source=source,rows=rows,local_inputs=inputs,source_through=None)
    version=sha256(json.dumps(payload,sort_keys=True,allow_nan=False).encode()).hexdigest();payload['version']=version
    relative=f'snapshots/{version}.json';snapshot=path.parent/relative
    if not snapshot.exists():write_json_atomic(snapshot,payload)
    write_json_atomic(path,dict(version=version,snapshot_path=relative))
    return 'updated'


def refresh_batter_spray_sources(year,force=False,players=None):
    if not 2021<=year<=min(2026,mlb_source_date().year):raise ValueError('Unsupported source year')
    targets=source_targets(year)
    if players is not None:targets={p:t for p,t in targets.items() if p in set(players)}
    root=settings.data_dir/'Batter/spray';failures=[];counts={'updated':0,'reused':0};completed=0
    prior_failed={row['player_id'] for row in read_json(root/f'{year}.status.json').get('failures',[])}
    print(f'Spray {year}: {len(targets)} player sources, 3 bounded workers',flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={pool.submit(collect_player,p,t,year,force or p in prior_failed):p for p,t in targets.items()}
        for future in as_completed(futures):
            pid=futures[future];completed+=1
            try:counts[future.result()]+=1
            except Exception as exc:
                failures.append(dict(player_id=pid,error=str(exc)))
                print(f'Spray {year}: player {pid} failed: {exc}',flush=True)
            if completed%10==0 or completed==len(targets):print(f'Spray {year}: {completed}/{len(targets)} updated={counts["updated"]} reused={counts["reused"]} failed={len(failures)}',flush=True)
    result=dict(year=year,status='stale' if failures else 'current',generated_at=utc_now(),source_through=None,
        local_through=max((t['data_through'] for t in targets.values()),default=None),players=len(targets),**counts,failed_count=len(failures),failures=failures,
        preserved_previous_snapshot=True,source_date_cap=mlb_source_date().isoformat())
    write_json_atomic(root/f'{year}.status.json',result)
    if failures:raise RuntimeError(f'{len(failures)} spray sources failed; good player snapshots retained, rerun resumes')
    return result


def refresh_batter_research(year):
    from app.services.batter_regression_service import get_batter_regression
    from app.services.batter_batted_ball_service import get_batted_ball_dataset
    from app.services.batter_spray_service import get_batter_spray
    started=datetime.now(timezone.utc)
    regression=get_batter_regression(year);bbe=get_batted_ball_dataset(year)
    targets=source_targets(year)
    # Small deterministic cache warmer; no full-league points in one response.
    sample=sorted(targets,key=lambda pid:targets[pid]['bbe'],reverse=True)[:3]
    coverage={str(pid):get_batter_spray(year,pid)['coverage'] for pid in sample}
    result=dict(status='current',year=year,generated_at=utc_now(),source_through=None,
        regression_version=regression.dataset_version,bbe_version=bbe['version'],spray_sample=coverage,
        seconds=round((datetime.now(timezone.utc)-started).total_seconds(),3))
    write_json_atomic(settings.data_dir/'Batter/research_refresh'/f'{year}.json',result)
    return result


def refresh_batter_supplements(year):
    from app.services.batter_supplement_source_service import refresh_supplement_source
    kinds=['batted_ball']+(['bat_tracking'] if year>=2023 else [])
    results={};errors={}
    for kind in kinds:
        try:results[kind]=refresh_supplement_source(kind,year)
        except Exception as exc:errors[kind]=str(exc)
    if errors:raise RuntimeError(f'Batter supplement update failed; previous snapshots retained: {errors}')
    return dict(status='current',year=year,sources=results,source_through=None,generated_at=utc_now())


def refresh_batter_directions(year):
    from scripts.collect_batter_directions import collect
    collect(year)
    return dict(status='current',year=year,generated_at=utc_now(),source_through=None)
