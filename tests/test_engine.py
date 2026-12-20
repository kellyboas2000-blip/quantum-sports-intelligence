from qsi.engine import forecast,fit_team_rates,elo_ratings

def test_forecast_probabilities_sum_to_one():
    p=forecast("Home","Away",1.4,1.1)
    assert abs(sum(p["probabilities"].values())-1)<0.002
    assert len(p["top_correct_scores"])==10

def test_fit_team_rates_requires_sample_coverage():
    rows=[]
    for i in range(6):
        rows.append({"match_date":f"2026-01-{i+1:02d}","home_team":"A","away_team":"B","home_goals":2,"away_goals":1})
        rows.append({"match_date":f"2026-02-{i+1:02d}","home_team":"B","away_team":"A","home_goals":0,"away_goals":1})
    rates=fit_team_rates(rows,"A","B")
    assert rates and rates[0]>0 and rates[1]>0

def test_elo_returns_team_ratings():
    rows=[{"match_date":"2026-01-01","home_team":"A","away_team":"B","home_goals":2,"away_goals":0}]
    ratings=elo_ratings(rows)
    assert ratings["A"]>ratings["B"]
