"""Chronological walk-forward training/evaluation using scikit-learn when installed."""
import json, math, os
from collections import defaultdict
from qsi.engine import forecast, fit_team_rates
from qsi.store import select, upsert

def run_backtest():
    rows=select("historical_matches",{"select":"match_date,home_team,away_team,home_goals,away_goals","order":"match_date.asc","limit":"10000"})
    rows=sorted(rows,key=lambda x:x["match_date"])
    if len(rows)<100: return {"status":"insufficient_data","samples":len(rows),"required":100}
    split=int(len(rows)*.8); train=rows[:split]; test=rows[split:]
    brier=0.0; correct=0; evaluated=0
    for i,m in enumerate(test):
        cutoff=[x for x in rows if x["match_date"]<m["match_date"]]
        rates=fit_team_rates(cutoff,m["home_team"],m["away_team"])
        if not rates: continue
        pred=forecast(m["home_team"],m["away_team"],rates[0],rates[1])
        p=pred["probabilities"]
        actual="home_win" if m["home_goals"]>m["away_goals"] else "draw" if m["home_goals"]==m["away_goals"] else "away_win"
        brier+=sum((p[k]-(1 if k==actual else 0))**2 for k in ("home_win","draw","away_win"))/3
        correct+=max(p,key=p.get)==actual; evaluated+=1
    metrics={"accuracy_1x2":round(correct/max(1,evaluated),4),"brier_1x2":round(brier/max(1,evaluated),4)}
    upsert("training_runs",[{"model_version":"poisson-elo-wf-0.2","training_samples":split,"validation_samples":evaluated,"metrics":metrics,"parameters":{"split":"chronological 80/20","evaluation":"expanding-window"}}])
    return {"status":"complete","samples":len(rows),"validation_samples":evaluated,"metrics":metrics}
