# SPDX-License-Identifier: Apache-2.0
"""Structured synthetic extraction boundary; never executes source text."""
from .rules import compile_rule, keys, bounded_text, DOCS
def extract_candidate(payload):
    keys(payload,{"rule","requirements","application_steps","official_url"})
    compiled=compile_rule(payload["rule"])
    if payload["official_url"] is not None: raise ValueError("no verified official handoff")
    req=payload["requirements"]
    if type(req) is not list or not 1<=len(req)<=64: raise ValueError("requirements budget")
    seen=set()
    for r in req:
        keys(r,{"id","path","kind","source_locator","documents","alternatives"})
        if not bounded_text(r["id"],64) or r["id"] in seen or not bounded_text(r["path"],128) or r["kind"] not in ("mandatory","alternative","disqualifier","guidance") or r["source_locator"]!=payload["rule"]["source"]["locator"]:
            raise ValueError("invalid requirement")
        seen.add(r["id"])
        for k in ("documents","alternatives"):
            if type(r[k]) is not list or len(r[k])>16 or any(type(d) is not str or d not in DOCS for d in r[k]): raise ValueError("invalid evidence")
    steps=payload["application_steps"]
    if type(steps) is not list or len(steps)>16 or any(not bounded_text(s,256) for s in steps): raise ValueError("invalid steps")
    return {"state":"CANDIDATE","rule_fingerprint":compiled["fingerprint"],"publication":"HOLD","model_executed":False}
def checklist(payload,answers,as_of,ledger,checkpoint):
    extract_candidate(payload)
    result=ledger.assess(payload["rule"],answers,as_of,checkpoint)
    paths={x["path"]:x for x in result["trace"]}
    items=[]
    for r in payload["requirements"]:
        t=paths.get(r["path"],{})
        # Only trace-derived outcomes; no claim that a document proves a predicate.
        items.append({"requirement":r["id"],"kind":r["kind"],"source_locator":r["source_locator"],"status":t.get("outcome","UNKNOWN"),"missing_attribute":t.get("field") if t.get("outcome")=="UNKNOWN" else None,"documents":r["documents"],"alternatives":r["alternatives"]})
    return {"status":result["status"],"items":items,"steps":payload["application_steps"],"official_url":None,"official_decision":False,"publication":"HOLD","mode":"synthetic_only"}
