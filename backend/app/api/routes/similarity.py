from typing import Literal
from fastapi import APIRouter,HTTPException,Query
from app.api.schemas.similarity import FeatureSet,MatchMode,HandMode,SimilaritySearchResponse
from app.services import similarity_service as service
from app.services import similarity_manual as manual,similarity_conversion as conversion
from app.api.schemas.similarity_manual import ManualShapeRequest,ShapeGeometryRequest
from app.services import batter_similarity_service as batter_similarity

router = APIRouter()
BatterMode=Literal['discipline','contact','trajectory','direction','bat_tracking','timing','performance']


def respond(call):
    try:return call()
    except service.SnapshotUnavailable as error:raise HTTPException(409,str(error)) from error
    except KeyError as error:raise HTTPException(404,str(error)) from error
    except ValueError as error:raise HTTPException(422,str(error)) from error
    except FileNotFoundError as error:raise HTTPException(503,'研究摘要暫時無法讀取，請稍後重試。') from error

@router.get('/options')
def options(year:int=Query(2026,ge=2021,le=2026)):
    return respond(lambda:service.get_options(year))

@router.get('/search',response_model=SimilaritySearchResponse)
def search_similar_pitchers(year:int=Query(2026,ge=2021,le=2026),pitcher_id:int=Query(...,gt=0),
    feature_set:FeatureSet='core',match_mode:MatchMode='shape',hand_mode:HandMode='same',
    limit:int=Query(30,ge=1,le=1000),team:str=Query('All',max_length=16),role:Literal['All','SP','RP','Mixed']='All',find:str=Query('',max_length=100)):
    return respond(lambda:service.search(year,pitcher_id,feature_set,match_mode,hand_mode,limit=limit,team=team,role=role,find=find))

@router.get('/comparison')
def comparison(year:int=Query(2026,ge=2021,le=2026),pitcher_id:int=Query(...,gt=0),candidate_id:int=Query(...,gt=0),
    feature_set:FeatureSet='core',match_mode:MatchMode='shape',hand_mode:HandMode='same',expected_version:str|None=Query(None,max_length=64)):
    return respond(lambda:service.comparison(year,pitcher_id,candidate_id,feature_set,match_mode,hand_mode,expected_version=expected_version))

@router.get('/subtypes')
def subtypes(year:int=Query(2026,ge=2021,le=2026),subtype:str=Query('All',max_length=80),hand:Literal['All','L','R']='All',
    team:str=Query('All',max_length=16),find:str=Query('',max_length=100),offset:int=Query(0,ge=0,le=5000),limit:int=Query(100,ge=1,le=100)):
    return respond(lambda:service.subtypes(year,subtype,hand,team,find,offset,limit))

@router.post('/manual-shape')
def manual_shape(request:ManualShapeRequest):
    return respond(lambda:manual.search(request))

@router.post('/manual-comparison')
def manual_comparison(request:ManualShapeRequest,candidate_id:int=Query(...,gt=0),expected_version:str|None=Query(None,max_length=64)):
    return respond(lambda:manual.comparison(request,candidate_id,expected_version))

@router.get('/conversion-options')
def conversion_options():
    return respond(conversion.options)

@router.post('/shape-geometry')
def shape_geometry(request:ShapeGeometryRequest):
    return respond(lambda:manual.geometry(request))

@router.get('/batters/options')
def batter_options(year:int=Query(2026,ge=2021,le=2026),minimum_pa:int=Query(100,ge=50,le=700)):
    return respond(lambda:batter_similarity.options(year,minimum_pa))

@router.get('/batters/core-gmm')
def batter_core_gmm(year:int=Query(2026,ge=2026,le=2026)):
    from app.services.batter_core_gmm_service import public_study
    return respond(lambda:public_study(year))

@router.get('/batters/search')
def batter_search(year:int=Query(2026,ge=2021,le=2026),batter_id:int=Query(...,gt=0),mode:BatterMode='discipline',minimum_pa:int=Query(100,ge=50,le=700)):
    return respond(lambda:batter_similarity.search(year,batter_id,mode,minimum_pa))

@router.get('/batters/comparison')
def batter_comparison(year:int=Query(2026,ge=2021,le=2026),batter_id:int=Query(...,gt=0),candidate_id:int=Query(...,gt=0),mode:BatterMode='discipline',minimum_pa:int=Query(100,ge=50,le=700),expected_version:str|None=Query(None,max_length=64)):
    return respond(lambda:batter_similarity.comparison(year,batter_id,candidate_id,mode,minimum_pa,expected_version))
