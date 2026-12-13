# SPDX-License-Identifier: Apache-2.0
"""Synthetic Ed25519 package verification. Operator trust configuration is external.
No production authority, durable registration or public-key enrollment service.
"""
import hashlib
import subprocess
import tempfile
from pathlib import Path
from .trust import canon, hash_ok, token
from .rules import compile_rule, evaluate, typed, keys
from .specialist import extract_candidate

DOMAIN=b"CIVITAS-SYNTHETIC-ED25519-PACKAGE-V1\0"
SPKI_PREFIX=bytes.fromhex("302a300506032b6570032100")

def key_id(public_der):
    if type(public_der) is not bytes or len(public_der)!=44 or not public_der.startswith(SPKI_PREFIX):
        raise ValueError("expected Ed25519 SPKI DER")
    return hashlib.sha256(public_der).hexdigest()

def fingerprint(payload):
    extract_candidate(payload)
    # Validate path syntax against actual AST, including branches not executed.
    paths=set()
    def walk(n,p):
        paths.add(p)
        if n["op"] in {"ALL","ANY"}:
            for i,c in enumerate(n["args"]): walk(c,p+"."+str(i))
        elif n["op"]=="NOT": walk(n["arg"],p+".not")
        elif n["op"]=="EXCEPTION":
            for k in ("condition","base","override"): walk(n[k],p+"."+k)
    walk(payload["rule"]["predicate"],"root")
    for r in payload["requirements"]:
        if r["path"] not in paths: raise ValueError("unknown trace path")
    return hashlib.sha256(canon(payload)).hexdigest()

def message(record):
    return DOMAIN+canon(record)

def verify(public_der,record,signature):
    key_id(public_der)
    if type(signature) is not bytes or len(signature)!=64: return False
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        (p/"pub.der").write_bytes(public_der)
        (p/"msg").write_bytes(message(record))
        (p/"sig").write_bytes(signature)
        r=subprocess.run(["openssl","pkeyutl","-verify","-pubin","-keyform","DER","-inkey",str(p/"pub.der"),"-rawin","-in",str(p/"msg"),"-sigfile",str(p/"sig")],capture_output=True,timeout=5,check=False)
        return r.returncode==0

def assessed_checklist(payload,record,signature,roots,answers,as_of,checkpoint):
    """External synthetic roots/checkpoint are trusted by caller; no rollback anchor.
    Repeated assessments are read-only, not one-time transactional registration.
    """
    package=fingerprint(payload)
    rule=payload["rule"]
    compiled=compile_rule(rule)
    keys(record,{"mode","decision","reviewer","key_id","package_sha256","rule_sha256","source_sha256","issued","expires","checkpoint"})
    def denied():
        return {"status":"HUMAN_REVIEW_REQUIRED","items":[],"steps":[],"official_url":None,"official_decision":False,"publication":"HOLD","mode":"synthetic_only"}
    if (record["mode"]!="synthetic_only" or record["decision"]!="LAB_APPROVE_PACKAGE"
        or not token(record["reviewer"]) or not record["reviewer"].startswith("synthetic_")
        or not hash_ok(record["key_id"]) or type(checkpoint) is not int or checkpoint<1
        or type(record["checkpoint"]) is not int or record["checkpoint"]!=checkpoint
        or record["package_sha256"]!=package or record["rule_sha256"]!=compiled["fingerprint"]
        or record["source_sha256"]!=rule["source"]["sha256"] or rule["ambiguities"]):
        return denied()
    now=typed("date",as_of)
    if not typed("date",rule["valid_from"])<=typed("date",record["issued"])<=now<=typed("date",record["expires"])<=typed("date",rule["valid_until"]):
        return denied()
    root=roots.get(record["key_id"])
    if root is None: return denied()
    keys(root,{"public_der","reviewer","role","revoked"})
    if (root["role"]!="synthetic_package_reviewer" or root["revoked"] is not False
        or root["reviewer"]!=record["reviewer"] or key_id(root["public_der"])!=record["key_id"]):
        return denied()
    try:
        if not verify(root["public_der"],record,signature): return denied()
    except (OSError,subprocess.TimeoutExpired): return denied()
    registry=({"id":rule["id"],"version":rule["version"],"fingerprint":compiled["fingerprint"],"reviewer":record["reviewer"],"mode":"synthetic_fixture"},)
    result=evaluate(rule,answers,as_of,registry)
    trace={x["path"]:x for x in result["trace"]}
    items=[]
    for r in payload["requirements"]:
        t=trace.get(r["path"],{})
        items.append({"requirement":r["id"],"kind":r["kind"],"source_locator":r["source_locator"],
                      "status":t.get("outcome","UNKNOWN"),"missing_attribute":t.get("field") if t.get("outcome")=="UNKNOWN" else None,
                      "documents":r["documents"],"alternatives":r["alternatives"]})
    return {"status":result["status"],"items":items,"steps":payload["application_steps"],
            "package_sha256":package,"official_url":None,"official_decision":False,
            "publication":"HOLD","mode":"synthetic_only"}
