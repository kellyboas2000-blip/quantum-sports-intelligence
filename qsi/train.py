"""Chronological training and out-of-sample evaluation."""
from qsi.store import select,upsert
from qsi.ml import train_model

def run_backtest():
    rows=select("historical_matches",{"select":"match_date,home_team,away_team,home_goals,away_goals","order":"match_date.asc","limit":"10000"})
    rows=sorted(rows,key=lambda x:x["match_date"])
    if len(rows)<100: return {"status":"insufficient_data","samples":len(rows),"required":100}
    result=train_model(rows)
    if not result: return {"status":"insufficient_data","samples":len(rows),"required":100}
    record={"model_version":"qsi-multinomial-logit-0.1","training_samples":result["training_samples"],"validation_samples":result["validation_samples"],"metrics":result["metrics"],"parameters":result["parameters"]}
    upsert("training_runs",[record])
    return {"status":"complete","samples":len(rows),"validation_samples":result["validation_samples"],"metrics":result["metrics"],"model_version":record["model_version"]}

def load_latest_model():
    rows=select("training_runs",{"select":"model_version,parameters,metrics,created_at","order":"created_at.desc","limit":"1"})
    if not rows: return None
    return rows[0].get("parameters")
