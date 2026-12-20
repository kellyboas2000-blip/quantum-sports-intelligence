import os
from fastapi import APIRouter,Header,HTTPException
from qsi.train import run_backtest
router=APIRouter()
@router.post("/api/admin/backtest")
def backtest(authorization:str|None=Header(default=None)):
    secret=os.getenv("QSI_ADMIN_SECRET")
    if not secret or authorization != f"Bearer {secret}": raise HTTPException(401,"Unauthorized")
    try: return run_backtest()
    except Exception as e: raise HTTPException(500,str(e))
