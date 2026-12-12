"""Synthetic inputs have no MLB identity or measured support counts."""
from typing import Annotated,Literal
import math
from pydantic import BaseModel,ConfigDict,Field,model_validator
from app.services.similarity_core import convert_unit
from app.services.similarity_data import PITCH_NAMES
from app.services.similarity_matching import FEATURE_SETS
from app.api.schemas.similarity import FeatureSet,MatchMode,HandMode

Number=Annotated[float,Field(strict=True,allow_inf_nan=False)]

class ManualPitch(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    pitch_type:str=Field(min_length=1,max_length=3)
    hb:Number
    ivb:Number
    velocity:Number
    usage_pct:Number|None=None
    rpm:Number|None=Field(None,ge=0,le=6000)
    spin_direction:Number|None=None
    direction_deviation:Number|None=Field(None,ge=0,le=180)
    arm_angle:Number|None=Field(None,ge=-90,le=180)
    extension:Number|None=None

    @model_validator(mode='after')
    def pitch_known(self):
        if self.pitch_type not in PITCH_NAMES:raise ValueError('Unknown pitch type')
        if self.usage_pct is not None and not 0<self.usage_pct<=100:raise ValueError('Usage must be >0 and <=100')
        if self.spin_direction is not None and not -720<=self.spin_direction<=720:raise ValueError('Direction must be between -720 and 720 degrees')
        return self

class ManualShapeRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    year:int=Field(2026,ge=2021,le=2026,strict=True)
    hand:Literal['R','L']='R'
    feature_set:FeatureSet='core'
    match_mode:MatchMode='shape'
    hand_mode:HandMode='same'
    length_unit:Literal['in','cm']='in'
    speed_unit:Literal['mph','kmh']='mph'
    extension_unit:Literal['ft','cm']='ft'
    spin_convention:Literal['savant','statcast_axis']='savant'
    usage_mode:Literal['equal','explicit']='equal'
    pitches:list[ManualPitch]=Field(min_length=1,max_length=8)

    @model_validator(mode='after')
    def validate_complete_arsenal(self):
        if len({p.pitch_type for p in self.pitches})!=len(self.pitches):raise ValueError('Pitch types must be unique')
        if self.usage_mode=='explicit':
            if any(p.usage_pct is None for p in self.pitches):raise ValueError('Every pitch needs explicit usage')
            if not math.isclose(sum(p.usage_pct for p in self.pitches),100.,rel_tol=0,abs_tol=1e-6):raise ValueError('Explicit usage must sum to 100%; never silently renormalized')
        elif any(p.usage_pct is not None for p in self.pitches):raise ValueError('Equal usage mode must omit individual usage')
        for p in self.pitches:
            if not -60-1e-8<=convert_unit(p.hb,self.length_unit,'in')<=60+1e-8 or not -60-1e-8<=convert_unit(p.ivb,self.length_unit,'in')<=60+1e-8:raise ValueError('HB/IVB input bounds are -60 to 60 inches')
            if not 20-1e-8<=convert_unit(p.velocity,self.speed_unit,'mph')<=120+1e-8:raise ValueError('Velocity input bounds are 20 to 120 mph')
            if p.extension is not None and not 0<=convert_unit(p.extension,self.extension_unit,'ft')<=12+1e-8:raise ValueError('Extension input bounds are 0 to 12 ft')
            for key in FEATURE_SETS[self.feature_set]['keys']:
                if key in {'hb_in','ivb_in','velocity'}:continue
                if getattr(p,key,None) is None:raise ValueError(f'{p.pitch_type}: selected feature set requires {key}')
        return self

class ShapeGeometryRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    hb:Number
    ivb:Number
    length_unit:Literal['in','cm']='in'
    spin_direction:Number|None=None
    spin_convention:Literal['savant','statcast_axis']='savant'

    @model_validator(mode='after')
    def bounds(self):
        if abs(convert_unit(self.hb,self.length_unit,'in'))>60+1e-8 or abs(convert_unit(self.ivb,self.length_unit,'in'))>60+1e-8:raise ValueError('HB/IVB input bounds are -60 to 60 inches')
        if self.spin_direction is not None and not -720<=self.spin_direction<=720:raise ValueError('Direction must be between -720 and 720 degrees')
        return self
