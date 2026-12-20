import os
from fastapi import APIRouter,Header,HTTPException
from worker import run_cycle
router=APIRouter()
@router.post("/api/cron/run")
def cron_run(authorization:str|None=Header(default=None)):
    secret=os.getenv("QSI_CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}": raise HTTPException(401,"Unauthorized")
    try: return {"status":"ok","run":run_cycle()}
    except Exception as e: raise HTTPException(500,str(e))
