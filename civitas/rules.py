# SPDX-License-Identifier: Apache-2.0
"""Bounded synthetic rule compiler. No production approval authority."""
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
import re

MAX_NODES=128
MAX_DEPTH=12
FIELDS={"full_time":"bool","financial_need":"bool","income":"decimal",
        "province":"category","business_type":"category","study_date":"date",
        "programme_name":"string","exception_applies":"bool"}
OPS={"EQ","IN","GT","GTE","LT","LTE","BETWEEN","DATE_RANGE"}
SOURCE="https://example.invalid/synthetic"
DOCS={"synthetic_enrolment","synthetic_income","synthetic_residency"}
def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def keys(obj, expected):
    if type(obj) is not dict or set(obj)!=set(expected):
        raise ValueError("unexpected structure")
def typed(kind,v):
    if kind=="bool" and type(v) is bool: return v
    if kind in {"string","category"} and type(v) is str and 0<len(v)<=128 and v==v.strip() and not any(ord(c)<32 for c in v):
        return v
    if kind=="decimal" and type(v) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,4})?",v):
        return Decimal(v)
    if kind=="date" and type(v) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v):
        return date.fromisoformat(v)
    raise ValueError("invalid typed value")
def bounded_text(v,limit):
    return type(v) is str and 0<len(v)<=limit and not any(ord(c)<32 for c in v)
def compile_rule(rule):
    """Validate and fingerprint a synthetic candidate; never grant approval."""
    keys(rule,{"id","version","source","valid_from","valid_until","predicate","documents","ambiguities","jurisdiction","evidence"})
    if not bounded_text(rule["id"],64) or type(rule["version"]) is not int or not 1<=rule["version"]<=10000:
        raise ValueError("invalid identity")
    keys(rule["source"],{"url","locator","sha256"})
    s=rule["source"]
    if s["url"]!=SOURCE or not bounded_text(s["locator"],128) or type(s["sha256"]) is not str or not re.fullmatch("[0-9a-f]{64}",s["sha256"]):
        raise ValueError("invalid synthetic source provenance")
    if rule["jurisdiction"]!="SYNTHETIC" or not bounded_text(rule["evidence"],512):
        raise ValueError("synthetic evidence required")
    start,end=typed("date",rule["valid_from"]),typed("date",rule["valid_until"])
    if end<start: raise ValueError("invalid effective interval")
    docs=rule["documents"]
    if type(docs) is not list or len(docs)>16 or any(type(d) is not str or d not in DOCS for d in docs) or len(set(docs))!=len(docs):
        raise ValueError("invalid documents")
    a=rule["ambiguities"]
    if type(a) is not list or len(a)>16 or any(not bounded_text(x,256) for x in a):
        raise ValueError("invalid ambiguities")
    count=0
    def walk(n,depth):
        nonlocal count
        count+=1
        if depth>MAX_DEPTH or count>MAX_NODES or type(n) is not dict: raise ValueError("rule budget or shape")
        op=n.get("op")
        if type(op) is not str: raise ValueError("invalid operator")
        if op in {"ALL","ANY"}:
            keys(n,{"op","args"})
            if type(n["args"]) is not list or not 1<=len(n["args"])<=16: raise ValueError("invalid arity")
            for c in n["args"]: walk(c,depth+1)
        elif op=="NOT":
            keys(n,{"op","arg"}); walk(n["arg"],depth+1)
        elif op=="EXCEPTION":
            keys(n,{"op","condition","base","override"})
            for k in ("condition","base","override"): walk(n[k],depth+1)
        elif op in OPS:
            keys(n,{"op","field","value"})
            field=n["field"]
            if type(field) is not str or field not in FIELDS: raise ValueError("unknown field")
            kind=FIELDS[field]; val=n["value"]
            if op=="IN":
                if type(val) is not list or not 1<=len(val)<=32: raise ValueError("invalid membership")
                for v in val: typed(kind,v)
            elif op in {"BETWEEN","DATE_RANGE"}:
                if (op=="BETWEEN" and kind!="decimal") or (op=="DATE_RANGE" and kind!="date") or type(val) is not list or len(val)!=2: raise ValueError("invalid range")
                if typed(kind,val[0])>typed(kind,val[1]): raise ValueError("inverted range")
            else:
                if op!="EQ" and kind not in {"decimal","date"}: raise ValueError("invalid ordering")
                typed(kind,val)
        else: raise ValueError("unsupported operator")
    walk(rule["predicate"],1)
    return {"fingerprint":digest(rule),"state":"CANDIDATE","mode":"synthetic_only","nodes":count}

def evaluate(rule,answers,as_of,review_registry=()):
    """Only an explicitly supplied synthetic fixture registry enables simulation.
    Registry is a caller trust boundary, NOT a signature or production approval.
    No source content or rule field can populate it.
    """
    compiled=compile_rule(rule)
    now=typed("date",as_of)
    def result(status,trace=(),missing=()):
        return {"status":status,"rule_id":rule["id"],"fingerprint":compiled["fingerprint"],
                "source":rule["source"],"trace":list(trace),"missing":sorted(set(missing)),
                "documents":list(rule["documents"]),"official_decision":False,"mode":"synthetic_only"}
    if type(review_registry) is not tuple or len(review_registry)>128: raise ValueError("invalid fixture registry")
    matches=[]
    for entry in review_registry:
        keys(entry,{"id","version","fingerprint","reviewer","mode"})
        if entry["mode"]!="synthetic_fixture" or not bounded_text(entry["reviewer"],64): raise ValueError("invalid synthetic review")
        if entry["id"]==rule["id"]: matches.append(entry)
    if len(matches)!=1 or matches[0]["version"]!=rule["version"] or matches[0]["fingerprint"]!=compiled["fingerprint"] or rule["ambiguities"]:
        return result("HUMAN_REVIEW_REQUIRED")
    if not typed("date",rule["valid_from"])<=now<=typed("date",rule["valid_until"]):
        return result("HUMAN_REVIEW_REQUIRED")
    if type(answers) is not dict or len(answers)>len(FIELDS) or set(answers)-set(FIELDS): raise ValueError("invalid answers")
    clean={k:None if v is None else typed(FIELDS[k],v) for k,v in answers.items()}
    trace=[]; missing=[]
    def run(n,path):
        op=n["op"]
        if op in {"ALL","ANY"}:
            v=[run(x,path+"."+str(i)) for i,x in enumerate(n["args"])]
            out=(False if False in v else None if None in v else True) if op=="ALL" else (True if True in v else None if None in v else False)
        elif op=="NOT":
            x=run(n["arg"],path+".not"); out=None if x is None else not x
        elif op=="EXCEPTION":
            condition=run(n["condition"],path+".condition")
            if condition is True: out=run(n["override"],path+".override")
            elif condition is False: out=run(n["base"],path+".base")
            else: out=None
        else:
            field=n["field"]; x=clean.get(field); kind=FIELDS[field]; val=n["value"]
            if x is None: missing.append(field); out=None
            elif op=="IN": out=x in [typed(kind,v) for v in val]
            elif op in {"BETWEEN","DATE_RANGE"}: out=typed(kind,val[0])<=x<=typed(kind,val[1])
            else:
                y=typed(kind,val)
                if op=="EQ": out=x==y
                elif op=="GT": out=x>y
                elif op=="GTE": out=x>=y
                elif op=="LT": out=x<y
                else: out=x<=y
        trace.append({"path":path,"op":op,"field":n.get("field"),"outcome":"UNKNOWN" if out is None else "TRUE" if out else "FALSE"})
        return out
    v=run(rule["predicate"],"root")
    return result("ADDITIONAL_INFORMATION_REQUIRED" if v is None else "POTENTIALLY_ELIGIBLE" if v else "CRITERION_APPEARS_UNMET",trace,missing)
