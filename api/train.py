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

from fastapi import Request
import csv,io
@router.post("/api/admin/import-history")
async def import_history(request:Request,authorization:str|None=Header(default=None)):
    secret=os.getenv("CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}": raise HTTPException(401,"Unauthorized")
    raw=(await request.body()).decode("utf-8-sig")
    if len(raw)>5_000_000: raise HTTPException(413,"CSV must be under 5 MB")
    try:
        reader=csv.DictReader(io.StringIO(raw))
        required={"date","home_team","away_team","home_goals","away_goals"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)): raise ValueError("Required CSV columns: date,home_team,away_team,home_goals,away_goals")
        rows=[]
        for i,row in enumerate(reader):
            if not row.get("date") or not row.get("home_team") or not row.get("away_team"): continue
            rows.append({"provider":"csv-import","source_id":row.get("id") or f'{row["date"]}:{row["home_team"]}:{row["away_team"]}:{i}',"competition_name":row.get("competition","Imported history"),"country":row.get("country"),"season":row.get("season"),"match_date":row["date"],"home_team":row["home_team"],"away_team":row["away_team"],"home_goals":int(row["home_goals"]),"away_goals":int(row["away_goals"]),"raw":row})
        if not rows: raise ValueError("No valid match rows found")
        from qsi.store import upsert
        inserted=upsert("historical_matches",rows,"provider,source_id")
        return {"status":"imported","rows":len(rows),"result":inserted}
    except Exception as e: raise HTTPException(400,str(e))
