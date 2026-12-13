# SPDX-License-Identifier: Apache-2.0
import json, pathlib, re
from urllib.parse import urlsplit
root=pathlib.Path(__file__).resolve().parents[1]
def require(condition, message):
    if not condition: raise SystemExit(message)
for path in ("LICENSE","NOTICE","README.md","AGENTS.md","ROADMAP.md","SECURITY.md","docs/ARCHITECTURE.md","docs/COMPLIANCE.md","docs/GOVERNMENT_PROPOSAL.md"):
    require((root/path).is_file(), "missing: "+path)
license_text=(root/"LICENSE").read_text(encoding="utf-8")
require("Version 2.0, January 2004" in license_text and "END OF TERMS AND CONDITIONS" in license_text,"unexpected license")
rows=re.findall(r"^\| (\d{2}) \|", (root/"ROADMAP.md").read_text(encoding="utf-8"),re.M)
require(rows==[f"{i:02d}" for i in range(24)],"roadmap drift")
data=json.loads((root/"data/sources.json").read_text(encoding="utf-8"))
ids=set()
hosts={"www.canada.ca","open.canada.ca","studentaid.alberta.ca","www.edmonton.ca"}
for item in data["sources"]:
    u=urlsplit(item["url"])
    require(u.scheme=="https" and u.netloc in hosts and not u.username and not u.password,"unapproved source locator")
    require(item["id"] not in ids,"duplicate ID")
    require(item["level"]=="L0" and item["acquisition"]=="NOT_RUN","unexpected acquisition assertion")
    ids.add(item["id"])
require(len(ids)>0,"empty source registry")
print("Genesis structural checks passed; no live source or compliance validation performed.")
