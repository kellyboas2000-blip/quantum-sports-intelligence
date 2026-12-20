"""Scheduled ingestion and forecast job. Run via protected Vercel Cron endpoint."""
import os
from datetime import datetime,timezone
from qsi.providers import fetch_fixtures,fetch_gemini_research
from qsi.store import upsert,select
from qsi.engine import fit_team_rates,forecast
from qsi.train import run_backtest

def run_cycle():
    fixtures=fetch_fixtures()
    if fixtures: upsert("fixtures",fixtures,"provider,provider_fixture_id")
    history=select("historical_matches",{"select":"match_date,home_team,away_team,home_goals,away_goals","order":"match_date.desc","limit":"5000"})
    saved=0; researched=0
    for f in fixtures:
        if f["status"] not in ("SCHEDULED","NS","TBD"): continue
        rates=fit_team_rates(history,f["home_team"],f["away_team"])
        if not rates: continue
        prediction=forecast(f["home_team"],f["away_team"],rates[0],rates[1])
        prediction.update({"fixture_key":f'{f["provider"]}:{f["provider_fixture_id"]}',"kickoff":f["kickoff"],"data_quality":{"historical_matches":len(history),"team_rate_coverage":rates[2]}})
        upsert("forecasts",[{"fixture_key":prediction["fixture_key"],"kickoff":prediction["kickoff"],"home_team":prediction["home_team"],"away_team":prediction["away_team"],"model_version":prediction["model_version"],"probabilities":prediction["probabilities"],"top_scores":prediction["top_correct_scores"],"data_quality":prediction["data_quality"],"model_contributions":{"method":prediction["method"]}}],"fixture_key,model_version")
        saved+=1
        if os.getenv("GEMINI_API_KEY"):
            note=fetch_gemini_research(f["home_team"],f["away_team"],f["kickoff"])
            if note:
                upsert("research_notes",[{"fixture_key":prediction["fixture_key"],"summary":note["summary"],"citations":note["citations"],"provider":"gemini"}]); researched+=1
    return {"fixtures_ingested":len(fixtures),"forecasts_saved":saved,"research_notes":researched,"history_rows":len(history)}
