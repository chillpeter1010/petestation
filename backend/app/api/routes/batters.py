from typing import Literal
from datetime import date

from fastapi import APIRouter, Query, Request, HTTPException
from app.api.schemas.research_workbench import ResearchDataset
from app.services.batter_regression_service import get_batter_regression
from app.services.batter_batted_ball_service import get_batted_ball_dataset
from app.services.batter_swing_path_source_service import read as read_swing_path
from app.api.schemas.batter_zone_rates import BatterZoneRatesResponse
from app.api.schemas.pitch_scout import PitchScoutResponse
from app.services.batter_zone_rates_service import get_batter_zone_rates

from app.api.schemas.batter_swing_timing import SwingTimingPlayerDetailResponse, SwingTimingResponse
from app.api.schemas.batter_stuff_attack import StuffAttackResponse
from app.api.schemas.common import AnalysisResponse, BatterLeaderboardRow, BatterOption
from app.services.batter_swing_timing_service import get_batter_swing_timing, get_batter_swing_timing_player
from app.services.batter_stuff_attack_service import get_batter_stuff_attack
from app.services.batter_service import (
    get_batter_personal_discipline,
    get_batter_personal_overview,
    list_batter_leaderboard,
    list_batter_options,
    get_batter_seasons,
)

router = APIRouter()


@router.get('/personal/period-report/options')
def read_batter_report_options(year: int = Query(2026, ge=2021, le=2026)):
    from duckdb import Error as DuckDBError
    from app.services.batter_report_service import ReportDataError, ReportSourceChanged, report_options

    try:
        return report_options(year)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (DuckDBError, OSError, ReportDataError, ReportSourceChanged) as error:
        raise HTTPException(status_code=503, detail='週月報資料暫時無法讀取，請重試。') from error


@router.get('/personal/period-report')
def read_batter_report(
    year: int = Query(2026, ge=2021, le=2026),
    batter_id: int = Query(..., gt=0),
    period: Literal['week','month'] = Query('week'),
    anchor: date | None = Query(None),
    baseline: Literal['season_through','season_before','previous_period'] = Query('season_through'),
    hand: Literal['All','L','R'] = Query('All'),
    family: Literal['all','fastball','breaking','offspeed','other'] = Query('all'),
    count: Literal['all','first','pre2','two'] = Query('all'),
    source_version: str | None = Query(None, min_length=64, max_length=64, pattern='^[0-9a-f]+$'),
):
    from duckdb import Error as DuckDBError
    from app.services.batter_report_service import ReportDataError, ReportSourceChanged, get_batter_report

    if anchor is not None and anchor.year!=year:
        raise HTTPException(status_code=422, detail='日期錨點須位於所選球季年度。')
    try:
        return get_batter_report(year,batter_id,period,anchor,baseline,hand,family,count,source_version)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ReportSourceChanged as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (DuckDBError, OSError, ReportDataError) as error:
        raise HTTPException(status_code=503, detail='週月報資料暫時無法讀取，請重試。') from error


@router.get('/lab/scouting')
def read_batter_scout(request: Request, year: int = Query(2026, ge=2021, le=2026),
                      batter_id: int | None = Query(None, gt=0)):
    from app.services.batter_scout_service import read_scout
    if set(request.query_params) - {'year','batter_id'}:
        raise HTTPException(status_code=422, detail='僅支援凍結整季情蒐；沒有任意日期或對手篩選。')
    try:
        return read_scout(year,batter_id)
    except (FileNotFoundError,KeyError) as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=503, detail='情蒐快照無法讀取，請檢查離線匯出版本。') from error


@router.get('/personal/standard')
def read_batter_standard(year: int = Query(2026, ge=2021, le=2026), batter_id: int = Query(..., gt=0)):
    from app.services.batter_standard_service import get_batter_standard
    return get_batter_standard(batter_id, year)


@router.get('/personal/spray')
def read_batter_spray(year: int = Query(2026, ge=2021, le=2026), batter_id: int = Query(..., gt=0)):
    from app.services.batter_spray_service import get_batter_spray
    try:
        return get_batter_spray(year, batter_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get('/personal/pitch-dataset')
def read_batter_pitch_dataset(year: int = Query(2026, ge=2021, le=2026),
                             batter_id: int = Query(..., gt=0)):
    from app.services.batter_pitch_dataset_service import get_batter_pitch_dataset
    try:
        return get_batter_pitch_dataset(year, batter_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/personal/seasons")
def read_batter_seasons(batter_id: int = Query(..., gt=0)) -> dict[str, list[int]]:
    return get_batter_seasons(batter_id)


@router.get("/personal/pitch-scout", response_model=PitchScoutResponse)
def read_pitch_scout(year: int = Query(2026), batter_id: int = Query(..., gt=0),
                     pitcher_hand: Literal["All", "L", "R"] = Query(...), stand: Literal["L", "R"] = Query(...),
                     before_date: date = Query(...), balls: int = Query(..., ge=0, le=3), strikes: int = Query(..., ge=0, le=2),
                     previous_type: str = Query("__missing__", max_length=32), previous_result: str = Query("__missing__", max_length=64)) -> PitchScoutResponse:
    from app.services.pitch_scout_service import get_pitch_scout
    return get_pitch_scout(year,batter_id,pitcher_hand,stand,before_date,balls,strikes,previous_type,previous_result)


@router.get("/personal/zone-rates", response_model=BatterZoneRatesResponse)
def read_batter_zone_rates(year: int = Query(2026), batter_id: int = Query(..., gt=0), pitcher_hand: Literal["All", "L", "R"] = Query("All")) -> BatterZoneRatesResponse:
    return get_batter_zone_rates(year, batter_id, pitcher_hand)


@router.get("", response_model=list[BatterOption])
def get_batters(year: int = Query(2026), team: str = Query("All")) -> list[dict]:
    return list_batter_options(year, team)


@router.get("/leaderboard", response_model=list[BatterLeaderboardRow])
def get_batter_leaderboard(year: int = Query(2026), team: str = Query("All")) -> list[dict]:
    return list_batter_leaderboard(year, team)


@router.get("/lab/stuff-attack", response_model=StuffAttackResponse)
def read_batter_stuff_attack(
    year: int = Query(2026),
    pitch_group: str = Query("fastballs"),
    pitch_types: str | None = Query(None),
    pitcher_hand: str = Query("All"),
    stuff_bin: str = Query("115_plus"),
    minimum_pitches: int = Query(50, ge=0),
    batter_id: int | None = Query(None),
) -> StuffAttackResponse:
    return get_batter_stuff_attack(
        year=year,
        pitch_group=pitch_group,
        pitch_types=tuple(value.strip().upper() for value in pitch_types.split(",") if value.strip()) if pitch_types else None,
        pitcher_hand=pitcher_hand,
        stuff_bin=stuff_bin,
        minimum_pitches=minimum_pitches,
        batter_id=batter_id,
    )


@router.get("/lab/regression", response_model=ResearchDataset)
def read_batter_regression(request: Request, year: int = Query(2026, ge=2021, le=2026),
                          mode: Literal["player_season"] = Query("player_season")) -> ResearchDataset:
    if set(request.query_params) - {"year", "mode"}:
        raise HTTPException(status_code=422, detail="Only whole-season year/mode are supported; no date/opponent/pitch filters")
    try:
        return get_batter_regression(year)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("/lab/batted-ball")
def read_batter_batted_ball(request: Request,year: int=Query(2026,ge=2021,le=2026)):
    if set(request.query_params)-{'year'}:
        raise HTTPException(status_code=422,detail='Only whole-season year is supported')
    try:
        return get_batted_ball_dataset(year)
    except RuntimeError as error:
        raise HTTPException(status_code=503,detail=str(error)) from error


@router.get('/lab/swing-path')
def get_batter_swing_path(year:int=Query(2026,ge=2021,le=2026),pitcher_hand:Literal['R','L']=Query('R')):
    return read_swing_path(year,pitcher_hand)


@router.get("/lab/swing-timing", response_model=SwingTimingResponse)
def read_batter_swing_timing(
    year: int = Query(2026),
    pitch_group: str = Query("all"),
    pitch_type: str = Query("All"),
    pitcher_hand: str = Query("All"),
    batter_side: str = Query("All"),
    batter_team: str = Query("All"),
    pitcher_team: str = Query("All"),
    minimum_swings: int = Query(50, ge=0),
    minimum_plate_appearances: int = Query(100, ge=5, le=700),
    include_regression: bool = Query(False),
) -> SwingTimingResponse:
    response = get_batter_swing_timing(
        year=year,
        pitch_group=pitch_group,
        pitch_type=pitch_type,
        pitcher_hand=pitcher_hand,
        batter_side=batter_side,
        batter_team=batter_team,
        pitcher_team=pitcher_team,
        minimum_swings=minimum_swings,
        minimum_plate_appearances=minimum_plate_appearances,
    )
    if include_regression:
        from app.services.batter_swing_regression_service import add_swing_timing_regression
        return add_swing_timing_regression(response)
    return response


@router.get("/lab/swing-timing/player", response_model=SwingTimingPlayerDetailResponse)
def read_batter_swing_timing_player(
    year: int = Query(2026),
    batter_id: int = Query(...),
    pitch_group: str = Query("all"),
    pitch_type: str = Query("All"),
    pitcher_hand: str = Query("All"),
    batter_side: str = Query("All"),
    pitcher_team: str = Query("All"),
) -> SwingTimingPlayerDetailResponse:
    return get_batter_swing_timing_player(
        year=year, batter_id=batter_id, pitch_group=pitch_group, pitch_type=pitch_type,
        pitcher_hand=pitcher_hand, batter_side=batter_side, pitcher_team=pitcher_team,
    )


@router.get("/personal/overview", response_model=AnalysisResponse)
def get_batter_overview(year: int = Query(2026), batter_id: int = Query(...)) -> AnalysisResponse:
    return get_batter_personal_overview(year, batter_id)


@router.get("/personal/discipline", response_model=AnalysisResponse)
def get_batter_discipline(
    year: int = Query(2026),
    batter_id: int = Query(...),
    stand: str = Query("All"),
    count: str = Query("All"),
    pitch: str = Query("All"),
    pitch_result: str = Query("All"),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    pitcher_hand: str = Query("All"),
    batted_ball: str = Query("All"),
) -> AnalysisResponse:
    from app.services.batter_direction_service import BATTED_FILTERS
    if set(pitcher_hand.split(',')) - {'All','R','L'} or set(batted_ball.split(',')) - BATTED_FILTERS:
        raise HTTPException(status_code=422,detail='Unsupported pitcher hand or batted-ball event class')
    return get_batter_personal_discipline(
        year=year,
        batter_id=batter_id,
        stand=stand,
        count=count,
        pitch=pitch,
        pitch_result=pitch_result,
        start_date=start_date,
        end_date=end_date,
        pitcher_hand=pitcher_hand,
        batted_ball=batted_ball,
    )
