"""Scheduled QSI ingestion, model inference, research and settlement."""
import os
from datetime import datetime,timezone
from qsi.providers import fetch_fixtures,fetch_history,fetch_gemini_research
from qsi.store import upsert,select
from qsi.engine import fit_team_rates,forecast,elo_ratings,MODEL_VERSION
from qsi.timesfm import predict_goal_trend
from qsi.train import run_backtest,load_latest_model
from qsi.ml import predict_outcome

def run_cycle():
    fixtures=fetch_fixtures()
    history_rows=fetch_history()
    if fixtures: upsert("fixtures",fixtures,"provider,provider_fixture_id")
    if history_rows: upsert("historical_matches",history_rows,"provider,source_id")
    completed=[{"fixture_key":str(x["provider"])+":"+str(x["provider_fixture_id"]),"home_goals":x["home_score"],"away_goals":x["away_score"]} for x in fixtures if x["status"] in ("FINISHED","AWARDED","FT","AET","PEN") and x["home_score"] is not None and x["away_score"] is not None]
    settled=upsert("settlements",completed) if completed else 0
    history=select("historical_matches",{"select":"match_date,home_team,away_team,home_goals,away_goals","order":"match_date.desc","limit":"10000"})
    ratings=elo_ratings(history) if history else {}
    try: trained_model=load_latest_model()
    except Exception as e: print("trained model unavailable:",e); trained_model=None
    saved=0; researched=0; skipped=0
    research_limit=max(0,int(os.getenv("QSI_GEMINI_MAX_MATCHES","8")))
    for f in fixtures:
        if f["status"] not in ("SCHEDULED","NS","TBD"): continue
        rates=fit_team_rates(history,f["home_team"],f["away_team"])
        if not rates: skipped+=1; continue
        delta=ratings.get(f["home_team"],1500)-ratings.get(f["away_team"],1500)
        prediction=forecast(f["home_team"],f["away_team"],rates[0],rates[1],elo_delta=delta)
        ml_probabilities=predict_outcome(history,f["home_team"],f["away_team"],trained_model) if trained_model else None
        if ml_probabilities:
            w=float(trained_model.get("blend_weight",0.20))
            prediction["probabilities"]={k:round((1-w)*prediction["probabilities"][k]+w*ml_probabilities[k],5) for k in ("home_win","draw","away_win")}
        home_series=[int(x["home_goals"]) for x in history if x["home_team"]==f["home_team"]][-20:]
        away_series=[int(x["away_goals"]) for x in history if x["away_team"]==f["away_team"]][-20:]
        timesfm_home=predict_goal_trend(home_series) if home_series else None
        timesfm_away=predict_goal_trend(away_series) if away_series else None
        key=f'{f["provider"]}:{f["provider_fixture_id"]}'
        prediction.update({"fixture_key":key,"kickoff":f["kickoff"],"data_quality":{"historical_matches":len(history),"team_rate_coverage":rates[2],"elo_coverage":bool(f["home_team"] in ratings and f["away_team"] in ratings)}})
        upsert("forecasts",[{"fixture_key":key,"kickoff":f["kickoff"],"home_team":f["home_team"],"away_team":f["away_team"],"model_version":MODEL_VERSION,"probabilities":prediction["probabilities"],"top_scores":prediction["top_correct_scores"],"confidence":None,"data_quality":prediction["data_quality"],"model_contributions":{"method":prediction["method"],"elo_delta":round(delta,1),"timesfm_home_trend":timesfm_home,"timesfm_away_trend":timesfm_away,"trained_ml_probabilities":ml_probabilities}}],"fixture_key,model_version")
        saved+=1
        if os.getenv("GEMINI_API_KEY") and researched<research_limit:
            note=fetch_gemini_research(f["home_team"],f["away_team"],f["kickoff"])
            if note and note["summary"]:
                upsert("research_notes",[{"fixture_key":key,"summary":note["summary"],"citations":note["citations"],"provider":"gemini"}]); researched+=1
    backtest=run_backtest() if datetime.now(timezone.utc).weekday()==0 else {"status":"skipped","reason":"weekly Monday run"}
    return {"fixtures_ingested":len(fixtures),"forecasts_settled":settled,"historical_results_ingested":len(history_rows),"forecasts_saved":saved,"forecasts_skipped_insufficient_history":skipped,"research_notes":researched,"historical_rows_available":len(history),"weekly_backtest":backtest}
