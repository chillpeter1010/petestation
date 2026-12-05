from typing import Literal
from pydantic import Field, model_validator
from app.api.schemas.research_workbench import ContractModel


class ModelFitRequest(ContractModel):
    role: Literal['batter','pitcher']
    year: int = Field(ge=2021,le=2026)
    dataset_version: str = Field(min_length=1,max_length=128)
    observation_ids: list[str] = Field(min_length=1,max_length=2000)
    feature_keys: list[str] = Field(min_length=1,max_length=8)
    target_key: str
    method: Literal['ols','ridge','elastic_net','spline','binomial','poisson','negative_binomial']='ols'
    alpha: float = Field(default=1,gt=0,le=1000)
    trials_key: str|None=None

    @model_validator(mode='after')
    def unique_keys(self):
        if len(set(self.feature_keys))!=len(self.feature_keys) or len(set(self.observation_ids))!=len(self.observation_ids):raise ValueError('Duplicate features/observations')
        if self.target_key in self.feature_keys or self.trials_key in self.feature_keys:raise ValueError('Outcome/exposure cannot also be a feature')
        return self


class MLJobRequest(ContractModel):
    role: Literal['batter','pitcher']
    task: Literal['next_season_woba']='next_season_woba'
    feature_keys: list[str] = Field(min_length=1,max_length=8)
    seed: Literal[42]=42

    @model_validator(mode='after')
    def unique(self):
        if len(set(self.feature_keys))!=len(self.feature_keys):raise ValueError('Duplicate features')
        return self
