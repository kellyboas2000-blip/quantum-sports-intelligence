import os
from fastapi import APIRouter,Header,HTTPException
from qsi.train import run_backtest
router=APIRouter()
@router.get("/api/cron/train")
def cron_train(authorization:str|None=Header(default=None)):
    secret=os.getenv("CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}": raise HTTPException(401,"Unauthorized")
    try: return run_backtest()
    except Exception as e: raise HTTPException(500,"QSI backtest failed: "+str(e))
@router.post("/api/admin/backtest")
def backtest(authorization:str|None=Header(default=None)):
    return cron_train(authorization)
