"""Transparent football scoreline models: Poisson, Elo adjustment and draw correction."""
from __future__ import annotations
from math import exp, factorial
from collections import defaultdict
from typing import Iterable

MODEL_VERSION = "qsi-ensemble-0.2"

def pois(k: int, lam: float) -> float:
    return exp(-lam) * lam**k / factorial(k)

def fit_team_rates(matches: Iterable[dict], home_team: str, away_team: str, min_matches: int = 5):
    rows=list(matches)
    teams=defaultdict(lambda: {"gf":0,"ga":0,"n":0,"home_gf":0,"home_n":0,"away_gf":0,"away_n":0})
    league_h=[]; league_a=[]
    for m in rows:
        hg=int(m["home_goals"]); ag=int(m["away_goals"])
        league_h.append(hg); league_a.append(ag)
        h=teams[m["home_team"]]; a=teams[m["away_team"]]
        h["gf"]+=hg; h["ga"]+=ag; h["n"]+=1; h["home_gf"]+=hg; h["home_n"]+=1
        a["gf"]+=ag; a["ga"]+=hg; a["n"]+=1; a["away_gf"]+=ag; a["away_n"]+=1
    if not rows: return None
    avg_h=max(.2,sum(league_h)/len(league_h)); avg_a=max(.2,sum(league_a)/len(league_a))
    def strength(name):
        t=teams[name]
        if t["n"] < min_matches: return None
        attack=(t["gf"]+avg_h*3)/(t["n"]+3)/((avg_h+avg_a)/2)
        defence=(t["ga"]+avg_a*3)/(t["n"]+3)/((avg_h+avg_a)/2)
        return attack,defence,t["n"]
    hs=strength(home_team); aws=strength(away_team)
    if not hs or not aws: return None
    home_rate=max(.15,avg_h*hs[0]*aws[1])
    away_rate=max(.15,avg_a*aws[0]*hs[1])
    return home_rate,away_rate,{"home_samples":hs[2],"away_samples":aws[2],"league_home_avg":avg_h,"league_away_avg":avg_a}

def elo_ratings(matches: Iterable[dict], k: float=20.0):
    ratings=defaultdict(lambda:1500.0)
    for m in sorted(matches,key=lambda x:x["match_date"]):
        h,a=m["home_team"],m["away_team"]
        rh,ra=ratings[h],ratings[a]
        expected=1/(1+10**((ra-(rh+55))/400))
        hg,ag=int(m["home_goals"]),int(m["away_goals"])
        actual=1 if hg>ag else .5 if hg==ag else 0
        margin=max(1,abs(hg-ag))
        delta=k*min(2.2,margin**.6)*(actual-expected)
        ratings[h]=rh+delta; ratings[a]=ra-delta
    return dict(ratings)

def forecast(home,away,home_rate,away_rate,max_goals=8,elo_delta=0.0,draw_adjustment=0.0):
    # Elo makes a small bounded adjustment to the goal rates; it is not a separate source of evidence.
    shift=max(-.18,min(.18,elo_delta/1000))
    lh=max(.15,home_rate*(1+shift)); la=max(.15,away_rate*(1-shift))
    grid=[]; hw=dr=aw=0.0
    for h in range(max_goals+1):
        row=[]
        for a in range(max_goals+1):
            p=pois(h,lh)*pois(a,la)
            if h==a and h<=2: p*=max(.7,min(1.3,1+draw_adjustment))
            row.append(p)
            if h>a: hw+=p
            elif h==a: dr+=p
            else: aw+=p
        grid.append(row)
    z=hw+dr+aw
    scores=sorted(((grid[h][a]/z,h,a) for h in range(max_goals+1) for a in range(max_goals+1)),reverse=True)[:10]
    return {"home_team":home,"away_team":away,
      "expected_goals":{"home":round(lh,3),"away":round(la,3)},
      "probabilities":{"home_win":round(hw/z,5),"draw":round(dr/z,5),"away_win":round(aw/z,5)},
      "top_correct_scores":[{"score":f"{h}-{a}","probability":round(p,5)} for p,h,a in scores],
      "model_version":MODEL_VERSION,"method":"team-strength Poisson + bounded Elo adjustment",
      "warning":"Probabilities are estimates, not certainties. No bet is guaranteed."}
