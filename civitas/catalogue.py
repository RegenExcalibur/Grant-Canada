# SPDX-License-Identifier: Apache-2.0
"""Versioned discovery index; no current programme approval mechanism in this lab."""
from dataclasses import dataclass
from urllib.parse import urlsplit
import unicodedata

CLASSES=("current_verified","research","historical","quarantined","synthetic")
@dataclass(frozen=True)
class Record:
    id: str
    category: str
    kind: str
    jurisdiction: str
    en: str
    fr: str
    url: str|None
    source_reviewed_on: str|None
    source_sha256: str|None=None
    availability: str="unknown"
    schema_version: int=1
    def __post_init__(self):
        if self.kind not in CLASSES or self.category not in ("education","business") or self.jurisdiction not in ("federal","alberta","unknown"):
            raise ValueError("invalid classification")
        if self.kind=="current_verified" or self.availability!="unknown":
            raise ValueError("current publication disabled")
        if self.url:
            u=urlsplit(self.url)
            if u.scheme!="https" or u.netloc not in {"www.canada.ca","open.canada.ca","studentaid.alberta.ca","ised-isde.canada.ca"} or u.query or u.fragment:
                raise ValueError("unapproved research locator")
        if self.kind=="synthetic" and self.url: raise ValueError("synthetic external locator")
        if self.kind=="research" and (not self.url or not self.source_reviewed_on): raise ValueError("research reference incomplete")
EXTRA=(
    Record("alberta-aid","education","research","alberta","Alberta student aid — funding guide","Aide financière aux études en Alberta — guide","https://studentaid.alberta.ca/student-aid-funding-guide/loans-and-grants-funding-guide/", "2026-12-12"),
    Record("alberta-scholarships","education","research","alberta","Alberta scholarships and awards","Bourses et prix de l’Alberta","https://studentaid.alberta.ca/scholarships/", "2026-12-12"),
    Record("federal-scholarships","education","research","federal","Federal scholarship directory","Répertoire fédéral des bourses","https://www.canada.ca/en/services/benefits/education/student-aid/scholarships.html", "2026-12-12"),
    Record("business-supports","business","research","federal","Federal business support directory","Répertoire fédéral de soutien aux entreprises","https://ised-isde.canada.ca/site/ised/en/supports-for-business", "2026-12-12"),
)
def index(legacy,links):
    original=tuple(Record(c["id"],c["category"],c["kind"],"federal" if c["id"] in ("history","federal") else "unknown",c["en"],c["fr"],links.get(c["id"]),"2026-12-12" if c["id"]=="federal" else None,"b6153a66244a04dfa3c9120ac85b14c1b7d1b8251af662cef21e3d20cce5335e" if c["id"]=="history" else None) for c in legacy)
    result=original+EXTRA
    if len({r.id for r in result})!=len(result): raise ValueError("duplicate discovery record")
    return result
def search(records,lang,category="all",keyword="all",jurisdiction="all"):
    if lang not in ("en","fr") or category not in ("all","education","business") or keyword not in ("all","education","business") or jurisdiction not in ("all","federal","alberta","unknown"):
        raise ValueError("invalid filter")
    return tuple(r for r in records if r.kind!="quarantined" and (category=="all" or r.category==category) and (keyword=="all" or r.category==keyword) and (jurisdiction=="all" or r.jurisdiction==jurisdiction))
