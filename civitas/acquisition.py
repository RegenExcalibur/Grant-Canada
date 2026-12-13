# SPDX-License-Identifier: Apache-2.0
"""Bounded historical source probe; no normalization, persistence or live data."""
import hashlib
import io
import json
import urllib.request
from urllib.parse import urlsplit
import zipfile
from datetime import datetime, timezone

URL = "https://open.canada.ca/data/dataset/4e75337e-70d0-4ed7-92d1-3b85192ec6b1/resource/d07f854d-1cac-4f18-b4f4-5b3c4c7ffa21/download/ic_programs_and_services__ic_programmes_et_services_2025_07.xlsx"
LIMIT = 16 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
class RedirectReviewRequired(ValueError):
    def __init__(self, code, target):
        super().__init__("redirect requires explicit review")
        parsed = urlsplit(target)
        self.status = code
        self.target = {"scheme": parsed.scheme, "host": parsed.hostname,
                       "path": parsed.path[:1024], "query_present": bool(parsed.query)}

class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RedirectReviewRequired(code, newurl)

BLOB_HOST = "opencanada.blob.core.windows.net"
BLOB_PATH = "/opengovprod/resources/d07f854d-1cac-4f18-b4f4-5b3c4c7ffa21/ic_programs_and_services__ic_programmes_et_services_2025_07.xlsx"

def approved_blob(target):
    try:
        parsed = urlsplit(target)
        return (parsed.scheme == "https" and parsed.netloc == BLOB_HOST
                and parsed.path == BLOB_PATH and not parsed.fragment
                and not any(ord(ch) < 33 or ord(ch) == 127 for ch in target)
                and len(target) <= 8192)
    except (TypeError, ValueError):
        return False

class ResourceRedirect(RejectRedirect):
    """Allow exactly one observed resource redirect; never forward headers."""
    def __init__(self):
        self.followed = False

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if (self.followed or req.full_url != URL or req.get_method() != "GET"
                or code != 302 or not approved_blob(newurl)):
            raise RedirectReviewRequired(code, newurl)
        self.followed = True
        return urllib.request.Request(newurl, headers={
            "User-Agent": "RegenExcalibur-CIVITAS-research/0.1",
            "Accept-Encoding": "identity"}, method="GET")

def inspect_workbook(raw):
    if not raw or len(raw) > LIMIT:
        raise ValueError("invalid byte length")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        if len(entries) > 2000 or sum(i.file_size for i in entries) > MAX_EXPANDED:
            raise ValueError("archive budget exceeded")
        names = [i.filename for i in entries]
        if len(names) != len(set(names)) or any(n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/") for n in names):
            raise ValueError("unsafe archive member")
        if not {"[Content_Types].xml", "xl/workbook.xml"}.issubset(names):
            raise ValueError("not an XLSX container")
    return hashlib.sha256(raw).hexdigest()

def probe(inspector=None):
    receipt = {"source": "ISED-BBF-2025-07", "url": URL,
               "utc": datetime.now(timezone.utc).isoformat(),
               "classification": "historical_public_dataset",
               "licence": "Open Government Licence - Canada",
               "status": "FAILED", "publication": "HOLD"}
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "RegenExcalibur-CIVITAS-research/0.1", "Accept-Encoding": "identity"})
        handler = ResourceRedirect()
        with urllib.request.build_opener(handler).open(req, timeout=15) as response:
            final = response.geturl()
            locator = urlsplit(final)
            receipt.update(http_status=response.status, final_url=f"{locator.scheme}://{locator.netloc}{locator.path}", redirect_followed=handler.followed,
                           content_type=response.headers.get("Content-Type"),
                           etag=response.headers.get("ETag"), last_modified=response.headers.get("Last-Modified"))
            if response.status != 200 or not (final == URL or (handler.followed and approved_blob(final))):
                raise ValueError("unexpected response")
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("response exceeds byte budget")
            receipt.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            inspect_workbook(raw)
            if inspector is not None:
                receipt["inspection"] = inspector(raw)
            receipt["status"] = "ACQUIRED_CONTAINER_CHECKED"
    except RedirectReviewRequired as exc:
        receipt.update(error_type=type(exc).__name__, http_status=exc.status, redirect_target=exc.target)
    except Exception as exc:
        receipt["error_type"] = type(exc).__name__
    return receipt

if __name__ == "__main__":
    result = probe()
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["status"] == "ACQUIRED_CONTAINER_CHECKED" else 1)
