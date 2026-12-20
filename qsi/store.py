"""Supabase REST client with public read access and worker-token protected RPC writes."""
import os, requests
BASE=os.getenv("SUPABASE_URL","").rstrip("/")
KEY=os.getenv("SUPABASE_PUBLISHABLE_KEY","")
TOKEN=os.getenv("CRON_SECRET","")
def _headers():
    if not BASE or not KEY: raise RuntimeError("Supabase public connection is not configured")
    return {"apikey":KEY,"Authorization":f"Bearer {KEY}","Content-Type":"application/json"}
def select(table,params):
    if not BASE or not KEY: raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY are required")
    r=requests.get(f"{BASE}/rest/v1/{table}",params=params,headers=_headers(),timeout=35); r.raise_for_status(); return r.json()
def _rpc(name,payload):
    if not TOKEN: raise RuntimeError("CRON_SECRET is missing")
    body={"p_token":TOKEN,**payload}
    r=requests.post(f"{BASE}/rest/v1/rpc/{name}",json=body,headers=_headers(),timeout=60); r.raise_for_status(); return r.json()
def upsert(table,rows,on_conflict=None):
    if not rows: return []
    if table=="fixtures": return _rpc("qsi_ingest_fixtures",{"p_rows":rows})
    if table=="historical_matches": return _rpc("qsi_ingest_history",{"p_rows":rows})
    if table=="forecasts":
        return [_rpc("qsi_save_forecast",{"p_row":row}) for row in rows]
    if table=="research_notes":
        return [_rpc("qsi_log_research",{"p_row":row}) for row in rows]
    if table=="training_runs":
        return [_rpc("qsi_save_training",{"p_row":row}) for row in rows]
    if table=="settlements":
        return _rpc("qsi_settle_forecasts",{"p_rows":rows})
    raise ValueError("Unsupported protected QSI write table: "+table)
