"""TimesFM 2.5 CPU/GPU inference microservice for QSI."""
import os
from contextlib import asynccontextmanager
import numpy as np
import timesfm
from fastapi import FastAPI,Header,HTTPException
from pydantic import BaseModel,Field

MODEL=None
TOKEN=os.getenv("QSI_TIMESFM_TOKEN","")

@asynccontextmanager
async def lifespan(app):
    global MODEL
    model_id=os.getenv("TIMESFM_MODEL_ID","google/timesfm-2.5-200m-pytorch")
    MODEL=timesfm.TimesFM_2p5_200M_torch.from_pretrained(model_id)
    MODEL.compile(timesfm.ForecastConfig(
        max_context=512,max_horizon=8,normalize_inputs=True,
        per_core_batch_size=1,use_continuous_quantile_head=False,
        force_flip_invariance=True,infer_is_positive=True,fix_quantile_crossing=True
    ))
    yield
    MODEL=None

app=FastAPI(title="QSI TimesFM 2.5 inference",version="1.0.0",lifespan=lifespan)

class ForecastInput(BaseModel):
    history:list[float]=Field(min_length=8,max_length=512)
    horizon:int=Field(default=1,ge=1,le=8)

@app.get("/health")
def health():
    return {"status":"ok" if MODEL is not None else "loading","model":"TimesFM 2.5 200M"}

@app.post("/forecast")
def forecast(req:ForecastInput,authorization:str|None=Header(default=None)):
    if not TOKEN: raise HTTPException(503,"QSI_TIMESFM_TOKEN is not configured")
    if authorization!=f"Bearer {TOKEN}": raise HTTPException(401,"Unauthorized")
    if MODEL is None: raise HTTPException(503,"TimesFM model is loading")
    values=np.asarray(req.history,dtype=np.float32)
    if not np.isfinite(values).all() or (values<0).any():
        raise HTTPException(422,"history must contain finite non-negative values")
    point,quantiles=MODEL.forecast(horizon=req.horizon,inputs=[values])
    return {"model":"google/timesfm-2.5-200m-pytorch","forecast":[max(0.0,float(x)) for x in point[0].tolist()],"quantiles":quantiles[0].tolist()}
