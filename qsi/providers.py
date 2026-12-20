"""Optional live football providers. API keys are read only from environment variables."""
from __future__ import annotations
import os, requests
from datetime import datetime, timezone, timedelta

def football_data_fixtures(day=None):
    token=os.getenv("FOOTBALL_DATA_TOKEN")
    if not token: return []
    day=day or datetime.now(timezone.utc).date().isoformat()
    r=requests.get("https://api.football-data.org/v4/matches",params={"dateFrom":day,"dateTo":day},headers={"X-Auth-Token":token},timeout=25)
    r.raise_for_status()
    out=[]
    for x in r.json().get("matches",[]):
        out.append({"provider":"football-data.org","provider_fixture_id":str(x["id"]),"competition_id":str((x.get("competition") or {}).get("id","")),"competition_name":(x.get("competition") or {}).get("name"),"country":(x.get("area") or {}).get("name"),"season":str((x.get("season") or {}).get("id","")),"kickoff":x["utcDate"],"home_team":x["homeTeam"]["name"],"away_team":x["awayTeam"]["name"],"status":x.get("status","SCHEDULED"),"home_score":(x.get("score") or {}).get("fullTime",{}).get("home"),"away_score":(x.get("score") or {}).get("fullTime",{}).get("away"),"raw":x})
    return out

def api_football_fixtures(day=None):
    token=os.getenv("API_FOOTBALL_KEY")
    if not token: return []
    day=day or datetime.now(timezone.utc).date().isoformat()
    r=requests.get("https://v3.football.api-sports.io/fixtures",params={"date":day},headers={"x-apisports-key":token},timeout=30)
    r.raise_for_status()
    out=[]
    for item in r.json().get("response",[]):
        f=item["fixture"]; l=item["league"]; t=item["teams"]; g=item.get("goals") or {}
        out.append({"provider":"api-football","provider_fixture_id":str(f["id"]),"competition_id":str(l["id"]),"competition_name":l["name"],"country":l.get("country"),"season":str(l.get("season","")),"kickoff":f["date"],"home_team":t["home"]["name"],"away_team":t["away"]["name"],"status":(f.get("status") or {}).get("short","NS"),"home_score":g.get("home"),"away_score":g.get("away"),"raw":item})
    return out

def fetch_fixtures(day=None):
    rows=[]
    for fn in (football_data_fixtures,api_football_fixtures):
        try: rows.extend(fn(day))
        except Exception as e: print(f"provider error {fn.__name__}: {e}")
    # Keep both providers for traceability; DB uniqueness is provider + provider ID.
    return rows

def fetch_gemini_research(home,away,fixture_date):
    key=os.getenv("GEMINI_API_KEY")
    if not key: return None
    try:
        from google import genai
        from google.genai import types
        client=genai.Client(api_key=key)
        prompt=(f"Research {home} vs {away}, scheduled {fixture_date}. Use Google Search grounding. "
                "Summarize only verifiable recent team news, injuries, suspensions, likely rotation, "
                "schedule congestion and source URLs. Distinguish confirmed facts from uncertainty. "
                "Do not invent lineups or statistics.")
        response=client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.5-flash"),contents=prompt,config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]))
        citations=[]
        for c in getattr(getattr(response,"candidates",[None])[0],"grounding_metadata",None).grounding_chunks or []:
            web=getattr(c,"web",None)
            if web and getattr(web,"uri",None): citations.append({"title":getattr(web,"title","Source"),"url":web.uri})
        return {"summary":response.text or "", "citations":citations}
    except Exception as e:
        print(f"Gemini research unavailable: {e}")
        return None
