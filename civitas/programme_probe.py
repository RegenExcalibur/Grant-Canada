# SPDX-License-Identifier: Apache-2.0
"""Single public research request; receipt only, no raw HTML redistribution."""
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from .acquisition import RejectRedirect

URL="https://www.canada.ca/en/services/benefits/education/student-aid/grants-loans/full-time.html"
LIMIT=2*1024*1024
def probe():
    r={"source_url":URL,"utc":datetime.now(timezone.utc).isoformat(),"purpose":"bounded_noncommercial_research","publication":"HOLD","status":"FAILED"}
    try:
        req=urllib.request.Request(URL,headers={"User-Agent":"RegenExcalibur-CIVITAS-research/0.1","Accept-Encoding":"identity"})
        with urllib.request.build_opener(RejectRedirect()).open(req,timeout=15) as response:
            r["http_status"]=response.status
            if response.status!=200 or response.geturl()!=URL or response.headers.get_content_type()!="text/html": raise ValueError("unexpected response")
            raw=response.read(LIMIT+1)
            if not raw or len(raw)>LIMIT: raise ValueError("byte budget")
            r.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),status="ACQUIRED_BYTES_ONLY")
    except Exception as e:
        r["error_type"]=type(e).__name__
    return r
if __name__=="__main__":
    r=probe();print(json.dumps(r,sort_keys=True));raise SystemExit(0 if r["status"]=="ACQUIRED_BYTES_ONLY" else 1)
