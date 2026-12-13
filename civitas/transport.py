# SPDX-License-Identifier: Apache-2.0
"""One bounded HTTPS transport diagnostic; no content redistribution."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from .programme_probe import URL, LIMIT

def classify(code, metrics):
    if code==6: return "DNS_RESOLUTION_FAILED"
    if code==7: return "CONNECTION_FAILED"
    if code in (35,51,58,59,60,77,83,90,91): return "TLS_FAILED"
    if code==28:
        if not metrics.get("time_connect"): return "PRE_CONNECTION_TIMEOUT"
        if not metrics.get("time_appconnect"): return "PRE_TLS_COMPLETION_TIMEOUT"
        if not metrics.get("time_starttransfer"): return "RESPONSE_START_TIMEOUT"
        return "TRANSFER_TIMEOUT"
    if code==63: return "BYTE_LIMIT"
    if code==92: return "HTTP2_STREAM_FAILED"
    if code: return "TRANSPORT_FAILED"
    if metrics.get("http_code")!=200: return "HTTP_NOT_200"
    return "RESPONSE_RECEIVED"

def probe(run=subprocess.run):
    receipt={"source_url":URL,"utc":datetime.now(timezone.utc).isoformat(),"publication":"HOLD","status":"FAILED","purpose":"bounded_public_research","requested_protocol":"HTTP/1.1","proxy_note":"System proxy policy retained; timings may include proxy stages."}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"response"
        fmt='{"http_code":%{http_code},"time_namelookup":%{time_namelookup},"time_connect":%{time_connect},"time_appconnect":%{time_appconnect},"time_starttransfer":%{time_starttransfer},"time_total":%{time_total},"http_version":"%{http_version}","content_type":"%{content_type}"}'
        # No redirect following, no TLS bypass, no credential forwarding.
        cmd=["curl","--disable","--silent","--show-error","--http1.1","--proto","=https","--connect-timeout","15","--max-time","25","--max-filesize",str(LIMIT),"--user-agent","RegenExcalibur-CIVITAS-research/0.1","--header","Accept-Encoding: identity","--output",str(path),"--write-out",fmt,URL]
        try:
            p=run(cmd,capture_output=True,text=True,timeout=30,check=False)
            # curl renders HTTP 000 as a non-JSON integer; normalize exactly that field.
            metrics=json.loads(p.stdout.replace('"http_code":000','"http_code":0'))
            receipt.update(curl_exit=p.returncode,timings=metrics,classification=classify(p.returncode,metrics))
            if receipt["classification"]=="RESPONSE_RECEIVED":
                with path.open("rb") as f: raw=f.read(LIMIT+1)
                if not raw or len(raw)>LIMIT: raise ValueError("byte budget")
                receipt.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
                if not metrics.get("content_type","").lower().startswith("text/html") or b"canada student grant for full-time students" not in raw.lower():
                    raise ValueError("programme identity or content type not established")
                receipt["status"]="ACQUIRED_BYTES_ONLY"
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:
            receipt["error_type"]=type(e).__name__
    return receipt

if __name__=="__main__":
    r=probe();print(json.dumps(r,sort_keys=True));raise SystemExit(0 if r["status"]=="ACQUIRED_BYTES_ONLY" else 1)
