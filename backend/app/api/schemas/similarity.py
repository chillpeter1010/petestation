from typing import Any,Literal
from pydantic import BaseModel

FeatureSet=Literal['core','spin','pose','spin_pose']
MatchMode=Literal['named','shape']
HandMode=Literal['same','arm_side']

class SimilarityPlayer(BaseModel):
    player_id:int
    name:str
    teams:list[str]
    latest_team:str|None
    hand:str|None
    role:str
    games:int
    starts:int
    pitches:int
    core_n:int
    source_through:str
    eligible_core:bool

class SimilarityCandidate(SimilarityPlayer):
    rank:int
    score:float
    distance:float
    query_coverage:float
    candidate_coverage:float
    shared_mass:float
    decomposition:dict[str,float]
    matched_pairs:int
    unmatched_query_types:list[str]
    unmatched_candidate_types:list[str]

class SimilaritySearchResponse(BaseModel):
    year:int
    dataset_version:str
    algorithm_version:str
    result_version:str|None
    state:Literal['available','unavailable']
    reason:str|None
    query_player:SimilarityPlayer
    feature_set:str
    match_mode:str
    hand_mode:str
    source_through:str|None
    thresholds:dict[str,Any]
    score_semantics:str
    warnings:list[str]
    candidates:list[SimilarityCandidate]
    exclusions:dict[str,int]
    reference:dict[str,Any]|None
    total_candidates:int
    display_count:int
    display_filters:dict[str,str]
    limit:int
    compute_ms:float|None=None
