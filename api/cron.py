import os
from fastapi import APIRouter,Header,HTTPException
from worker import run_cycle
router=APIRouter()
@router.get("/api/cron/run")
def cron_run(authorization:str|None=Header(default=None)):
    secret=os.getenv("CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}": raise HTTPException(401,"Unauthorized")
    try: return {"status":"ok","run":run_cycle()}
    except Exception as e: raise HTTPException(500,"QSI cycle failed: "+str(e))
