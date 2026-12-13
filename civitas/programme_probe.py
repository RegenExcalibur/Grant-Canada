# SPDX-License-Identifier: Apache-2.0
"""Single public research request; receipt only, no raw HTML redistribution."""
import argparse
import hashlib
import json
import urllib.request
import urllib.error
import subprocess
import sys
import time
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
    except urllib.error.HTTPError as e:
        r.update(error_type="HTTPError",http_status=e.code)
    except urllib.error.URLError as e:
        r["error_type"]=type(e.reason).__name__
    except Exception as e:
        r["error_type"]=type(e).__name__
    return r

def bounded(run=subprocess.run,clock=time.monotonic):
    """Two attempts maximum; outer child-process deadline includes DNS/read.
    Retry timeout only, not HTTP errors, redirects or certificate failures."""
    start=clock(); attempts=[]
    for _ in range(2):
        remaining=50-(clock()-start)
        if remaining<=0: break
        try:
            p=run([sys.executable,"-m","civitas.programme_probe","--once"],capture_output=True,text=True,timeout=min(23,remaining),check=False)
            result=json.loads(p.stdout)
        except subprocess.TimeoutExpired:
            result={"source_url":URL,"status":"FAILED","error_type":"ProcessDeadline","publication":"HOLD","utc":datetime.now(timezone.utc).isoformat()}
        except (ValueError,OSError):
            result={"source_url":URL,"status":"FAILED","error_type":"ChildFailure","publication":"HOLD"}
        attempts.append(result)
        if result.get("status")=="ACQUIRED_BYTES_ONLY" or result.get("error_type") not in {"TimeoutError","ProcessDeadline"}: break
    return {"attempts":attempts,"status":attempts[-1]["status"] if attempts else "FAILED","publication":"HOLD"}

def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--allow-unavailable",action="store_true",
                        help="exit successfully when the source cannot be acquired; keep the receipt status unchanged")
    args=parser.parse_args(argv)
    r=probe() if args.once else bounded()
    print(json.dumps(r,sort_keys=True))
    return 0 if r["status"]=="ACQUIRED_BYTES_ONLY" or args.allow_unavailable else 1

if __name__=="__main__":
    raise SystemExit(main())
