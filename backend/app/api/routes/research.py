from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from app.api.dependencies.auth import require_user
from app.api.schemas.research_models import ModelFitRequest, MLJobRequest
from app.services.research_model_service import fit_model, BINOMIAL_PAIRS
from app.services.research_prediction_service import task_catalog
from app.services.research_job_service import manager

router=APIRouter()


@router.get('/methods')
def methods():return dict(methods=[dict(key=k,label=label) for k,label in [('ols','多元 OLS · HC3'),('ridge','Ridge'),('elastic_net','Elastic Net'),('spline','Cubic spline + Ridge'),('binomial','Binomial GLM'),('poisson','Poisson · exposure offset'),('negative_binomial','Negative Binomial · fixed alpha=1')]],count_pairs=BINOMIAL_PAIRS,max_features=8,max_rows=2000)


@router.post('/fit')
def fit(request:ModelFitRequest):
    try:return fit_model(request)
    except ValueError as error:raise HTTPException(422,str(error)) from error
    except FileNotFoundError as error:raise HTTPException(404,str(error)) from error
    except RuntimeError as error:raise HTTPException(409,str(error)) from error


@router.get('/tasks')
def tasks(role:Literal['batter','pitcher']='batter'):return task_catalog(role)


@router.post('/jobs',status_code=202)
def submit(request:MLJobRequest,user=Depends(require_user)):
    try:return manager().submit(user.id,request)
    except ValueError as error:raise HTTPException(429,str(error)) from error


@router.get('/jobs')
def jobs(user=Depends(require_user)):return manager().list(user.id)


@router.get('/jobs/{job_id}')
def job(job_id:str,user=Depends(require_user)):
    try:return manager().get(user.id,job_id)
    except KeyError as error:raise HTTPException(404,'Job not found') from error


@router.post('/jobs/{job_id}/cancel')
def cancel(job_id:str,user=Depends(require_user)):
    try:return manager().cancel(user.id,job_id)
    except KeyError as error:raise HTTPException(404,'Job not found') from error


@router.get('/jobs/{job_id}/artifact')
def artifact(job_id:str,user=Depends(require_user)):
    try:return JSONResponse(manager().artifact(user.id,job_id),headers={'Content-Disposition':f'attachment; filename="research-{job_id}.json"'})
    except KeyError as error:raise HTTPException(404,'Job not found') from error
    except ValueError as error:raise HTTPException(409,str(error)) from error


@router.delete('/jobs/{job_id}')
def remove(job_id:str,user=Depends(require_user)):
    try:manager().remove(user.id,job_id);return {'removed':True}
    except KeyError as error:raise HTTPException(404,'Job not found') from error
    except ValueError as error:raise HTTPException(409,str(error)) from error
