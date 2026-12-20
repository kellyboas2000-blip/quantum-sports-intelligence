"""Global fixture/result ingestion and Gemini research connectors."""
from __future__ import annotations
import os, requests
from datetime import datetime, timezone, timedelta

BASE_FD="https://api.football-data.org/v4"
BASE_AF="https://v3.football.api-sports.io"

def _fd_rows(payload):
    out=[]
    for x in payload.get("matches",[]):
        score=(x.get("score") or {}).get("fullTime") or {}
        out.append({"provider":"football-data.org","provider_fixture_id":str(x["id"]),"competition_id":str((x.get("competition") or {}).get("id","")),"competition_name":(x.get("competition") or {}).get("name"),"country":(x.get("area") or {}).get("name"),"season":str((x.get("season") or {}).get("id","")),"kickoff":x["utcDate"],"home_team":x["homeTeam"]["name"],"away_team":x["awayTeam"]["name"],"status":x.get("status","SCHEDULED"),"home_score":score.get("home"),"away_score":score.get("away"),"raw":x})
    return out

def _af_rows(payload):
    out=[]
    for item in payload.get("response",[]):
        f=item["fixture"]; l=item["league"]; t=item["teams"]; g=item.get("goals") or {}
        out.append({"provider":"api-football","provider_fixture_id":str(f["id"]),"competition_id":str(l["id"]),"competition_name":l["name"],"country":l.get("country"),"season":str(l.get("season","")),"kickoff":f["date"],"home_team":t["home"]["name"],"away_team":t["away"]["name"],"status":(f.get("status") or {}).get("short","NS"),"home_score":g.get("home"),"away_score":g.get("away"),"raw":item})
    return out


def _af_fetch_pages(params,max_pages=5,timeout=60):
    key=os.getenv("API_FOOTBALL_KEY")
    if not key: return []
    headers={"x-apisports-key":key}
    out=[]
    for page in range(1,max(1,min(max_pages,20))+1):
        response=requests.get(f"{BASE_AF}/fixtures",params={**params,"page":page},headers=headers,timeout=timeout)
        response.raise_for_status()
        payload=response.json()
        out.extend(payload.get("response",[]))
        paging=payload.get("paging") or {}
        total=int(paging.get("total",1))
        if page>=total or not payload.get("response"): break
    return out

def fetch_fixtures():
    now=datetime.now(timezone.utc).date()
    start=now.isoformat(); end=(now+timedelta(days=int(os.getenv("QSI_FIXTURE_LOOKAHEAD_DAYS","7")))).isoformat()
    out=[]
    fd=os.getenv("FOOTBALL_DATA_TOKEN")
    if fd:
        try:
            r=requests.get(f"{BASE_FD}/matches",params={"dateFrom":start,"dateTo":end},headers={"X-Auth-Token":fd},timeout=45); r.raise_for_status(); out+=_fd_rows(r.json())
        except Exception as e: print("football-data fixtures:",e)
    af=os.getenv("API_FOOTBALL_KEY")
    if af:
        try:
            items=_af_fetch_pages({"from":start,"to":end},max_pages=int(os.getenv("QSI_API_FOOTBALL_MAX_PAGES","5")),timeout=60); out+=_af_rows({"response":items})
        except Exception as e: print("API-Football fixtures:",e)
    return out

def fetch_history():
    now=datetime.now(timezone.utc).date()
    days=max(7,min(60,int(os.getenv("QSI_HISTORY_DAYS","30"))))
    start=(now-timedelta(days=days)).isoformat(); end=(now-timedelta(days=1)).isoformat()
    out=[]; fd=os.getenv("FOOTBALL_DATA_TOKEN"); af=os.getenv("API_FOOTBALL_KEY")
    if fd:
        # football-data supports a limited date span; keep each request to seven days.
        cursor=now-timedelta(days=days)
        while cursor<now:
            stop=min(cursor+timedelta(days=6),now-timedelta(days=1))
            try:
                r=requests.get(f"{BASE_FD}/matches",params={"dateFrom":cursor.isoformat(),"dateTo":stop.isoformat()},headers={"X-Auth-Token":fd},timeout=45); r.raise_for_status()
                out.extend(x for x in _fd_rows(r.json()) if x["status"] in ("FINISHED","AWARDED") and x["home_score"] is not None and x["away_score"] is not None)
            except Exception as e: print("football-data history:",e)
            cursor=stop+timedelta(days=1)
    if af:
        try:
            r=requests.get(f"{BASE_AF}/fixtures",params={"from":start,"to":end},headers={"x-apisports-key":af},timeout=90); r.raise_for_status()
            out.extend(x for x in _af_rows(r.json()) if x["status"] in ("FT","AET","PEN") and x["home_score"] is not None and x["away_score"] is not None)
        except Exception as e: print("API-Football history:",e)
    return [{"provider":x["provider"],"source_id":x["provider_fixture_id"],"competition_name":x["competition_name"],"country":x["country"],"season":x["season"],"match_date":x["kickoff"],"home_team":x["home_team"],"away_team":x["away_team"],"home_goals":x["home_score"],"away_goals":x["away_score"],"raw":x["raw"]} for x in out]

def fetch_gemini_research(home,away,fixture_date):
    key=os.getenv("GEMINI_API_KEY")
    if not key: return None
    model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
    prompt=(f"Research {home} vs {away}, scheduled {fixture_date}. Use Google Search grounding. "
      "Summarize recent verifiable injuries, suspensions, rotation, schedule congestion and team news. "
      "Distinguish confirmed facts from uncertainty. Do not invent lineups or statistics.")
    try:
        url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload={"contents":[{"role":"user","parts":[{"text":prompt}]}],"tools":[{"google_search":{}}],"generationConfig":{"temperature":0.2}}
        r=requests.post(url,params={"key":key},json=payload,timeout=60); r.raise_for_status()
        data=r.json(); candidates=data.get("candidates",[])
        if not candidates: return None
        parts=(candidates[0].get("content") or {}).get("parts",[])
        summary="\n".join(p.get("text","") for p in parts if p.get("text"))
        grounding=candidates[0].get("groundingMetadata") or {}
        citations=[]
        for chunk in grounding.get("groundingChunks",[]):
            web=chunk.get("web") or {}
            if web.get("uri"): citations.append({"title":web.get("title","Source"),"url":web["uri"]})
        return {"summary":summary,"citations":citations}
    except Exception as e:
        print("Gemini research unavailable:",e); return None
