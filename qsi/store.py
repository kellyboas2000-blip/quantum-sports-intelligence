"""Supabase REST persistence. Writes require server-side service role credentials."""
import os, requests
BASE=os.getenv("SUPABASE_URL","").rstrip("/")
KEY=os.getenv("SUPABASE_SERVICE_ROLE_KEY","")
def _headers():
    if not BASE or not KEY: raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for persistence")
    return {"apikey":KEY,"Authorization":f"Bearer {KEY}","Content-Type":"application/json","Prefer":"resolution=merge-duplicates,return=representation"}
def upsert(table,rows,on_conflict=None):
    if not rows: return []
    params={"on_conflict":on_conflict} if on_conflict else {}
    r=requests.post(f"{BASE}/rest/v1/{table}",params=params,json=rows,headers=_headers(),timeout=40); r.raise_for_status(); return r.json()
def select(table,params):
    if not BASE: return []
    key=os.getenv("SUPABASE_PUBLISHABLE_KEY","")
    if not key: return []
    h={"apikey":key,"Authorization":f"Bearer {key}"}
    r=requests.get(f"{BASE}/rest/v1/{table}",params=params,headers=h,timeout=30); r.raise_for_status(); return r.json()
