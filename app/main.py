from math import exp, factorial
from pathlib import Path
from typing import Any
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from qsi.store import select

app = FastAPI(title="Quantum Sports Intelligence", version="0.2.0")
ROOT = Path(__file__).resolve().parent.parent

class ForecastRequest(BaseModel):
    home_team: str = Field(min_length=1, max_length=80)
    away_team: str = Field(min_length=1, max_length=80)
    home_expected_goals: float = Field(default=1.45, ge=0.05, le=6)
    away_expected_goals: float = Field(default=1.10, ge=0.05, le=6)
    max_goals: int = Field(default=7, ge=3, le=12)

def poisson(k: int, rate: float) -> float:
    return exp(-rate) * rate ** k / factorial(k)

@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status":"ok","service":"QSI","version":app.version}

@app.get("/api/status")
def status():
    return {"service":"QSI","version":app.version,
      "database_configured":bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_PUBLISHABLE_KEY")),
      "historical_provider_configured":bool(os.getenv("FOOTBALL_DATA_TOKEN") or os.getenv("API_FOOTBALL_KEY")),
      "api_football_configured":bool(os.getenv("API_FOOTBALL_KEY")),
      "football_data_configured":bool(os.getenv("FOOTBALL_DATA_TOKEN")),
      "gemini_research_configured":bool(os.getenv("GEMINI_API_KEY")),
      "timesfm_endpoint_configured":bool(os.getenv("QSI_TIMESFM_URL")),\n      "cron_configured":bool(os.getenv("CRON_SECRET")),
      "scheduler":"Vercel Cron daily at 06:00 UTC (plan permitting)"}

@app.get("/api/fixtures")
def fixtures(limit:int=50):
    try:
        return select("fixtures",{"select":"id,provider,competition_name,country,kickoff,home_team,away_team,status,home_score,away_score","kickoff":"gte."+__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),"order":"kickoff.asc","limit":str(max(1,min(limit,100)) )})
    except Exception as e:
        raise HTTPException(503,"Fixture database is not configured: "+str(e))

@app.get("/api/forecasts")
def forecasts(limit:int=50):
    try:
        return select("forecasts",{"select":"id,fixture_key,kickoff,home_team,away_team,model_version,probabilities,top_scores,confidence,data_quality,created_at","order":"kickoff.asc","limit":str(max(1,min(limit,100)))})
    except Exception as e:
        raise HTTPException(503,"Forecast database is not configured: "+str(e))

@app.post("/api/forecast")
def forecast(req: ForecastRequest) -> dict[str, Any]:
    grid=[]; home_win=draw=away_win=0.0
    for h in range(req.max_goals+1):
        row=[]; ph=poisson(h,req.home_expected_goals)
        for a in range(req.max_goals+1):
            p=ph*poisson(a,req.away_expected_goals); row.append(p)
            if h>a: home_win+=p
            elif h==a: draw+=p
            else: away_win+=p
        grid.append(row)
    scores=sorted(((grid[h][a],h,a) for h in range(len(grid)) for a in range(len(grid))),reverse=True)[:10]
    total=home_win+draw+away_win
    if total<=0: raise HTTPException(422,"Could not calculate probabilities")
    return {"home_team":req.home_team,"away_team":req.away_team,
      "expected_goals":{"home":req.home_expected_goals,"away":req.away_expected_goals},
      "probabilities":{"home_win":round(home_win/total,4),"draw":round(draw/total,4),"away_win":round(away_win/total,4)},
      "top_correct_scores":[{"score":f"{h}-{a}","probability":round(p/total,4)} for p,h,a in scores],
      "method":"Independent Poisson baseline","warning":"Experimental estimates, not guarantees."}

@app.get("/",response_class=HTMLResponse)
def dashboard() -> str:
    return (ROOT/"static"/"index.html").read_text(encoding="utf-8")

@app.get("/api/performance")
def performance():
    try:
        rows=select("forecasts",{"select":"probabilities,top_scores,actual_home_goals,actual_away_goals,settled","settled":"eq.true","limit":"2000"})
        if not rows: return {"settled_matches":0,"accuracy_1x2":None,"brier_1x2":None,"exact_score_hit_rate":None}
        correct=0; brier=0.0; exact=0
        for row in rows:
            hg=row.get("actual_home_goals"); ag=row.get("actual_away_goals")
            if hg is None or ag is None: continue
            actual="home_win" if hg>ag else "draw" if hg==ag else "away_win"
            probs=row.get("probabilities") or {}
            correct+=max(probs,key=probs.get)==actual if probs else False
            brier+=sum((float(probs.get(k,0))-(1.0 if k==actual else 0.0))**2 for k in ("home_win","draw","away_win"))/3
            scores=row.get("top_scores") or []
            if scores and max(scores,key=lambda x:x.get("probability",0)).get("score")==f"{hg}-{ag}": exact+=1
        n=len(rows)
        return {"settled_matches":n,"accuracy_1x2":round(correct/n,4),"brier_1x2":round(brier/n,4),"exact_score_hit_rate":round(exact/n,4)}
    except Exception as e:
        raise HTTPException(503,"Performance data unavailable: "+str(e))

@app.get("/api/training/latest")
def latest_training():
    try:
        rows=select("training_runs",{"select":"model_version,training_samples,validation_samples,metrics,created_at","order":"created_at.desc","limit":"1"})
        return rows[0] if rows else {"status":"not_trained","reason":"Import at least 100 historical matches and wait for the Monday training cycle."}
    except Exception as e:
        raise HTTPException(503,"Training metrics unavailable: "+str(e))
