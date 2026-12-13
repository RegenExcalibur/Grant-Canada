# SPDX-License-Identifier: Apache-2.0
"""Bounded synthetic event custody. Caller-held anchor and MAC key are trust boundaries."""
import hashlib
import hmac
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path
from contextlib import closing
from .trust import canon,token,hash_ok
from .rules import keys
from .signed_package import key_id, fingerprint, assessed_checklist
from .identity import release

ZERO="0"*64
DOMAIN=b"CIVITAS-LAB-CHECKPOINT-V1\0"
IDENTITY_DOMAIN=b"CIVITAS-LAB-IDENTITY-V1\0"
MAX_EVENTS=2048

def identity_message(record):
    return IDENTITY_DOMAIN+canon(record)

def verify_identity(pub,record,sig):
    key_id(pub)
    if type(sig) is not bytes or len(sig)!=64: return False
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)
        (p/"pub").write_bytes(pub); (p/"msg").write_bytes(identity_message(record)); (p/"sig").write_bytes(sig)
        try:
            r=subprocess.run(["openssl","pkeyutl","-verify","-pubin","-keyform","DER","-inkey",str(p/"pub"),"-rawin","-in",str(p/"msg"),"-sigfile",str(p/"sig")],capture_output=True,timeout=5)
            return r.returncode==0
        except (OSError,subprocess.TimeoutExpired): return False

class Custody:
    """Trusted local operator only. No independent remote anchor or real authority.
    An externally retained expected anchor detects rollback to an earlier valid log.
    """
    def __init__(self,path,lab_key):
        if type(lab_key) is not bytes or len(lab_key)!=32: raise ValueError("synthetic lab MAC key required")
        self.path=str(path); self.key=lab_key
        with closing(self.connect()) as c:
            c.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, mac TEXT NOT NULL)")
    def connect(self):
        return sqlite3.connect(self.path,timeout=5,isolation_level=None)
    def mac(self,event):
        return hmac.new(self.key,DOMAIN+canon(event),hashlib.sha256).hexdigest()
    def load(self,c):
        rows=c.execute("SELECT seq,body,mac FROM events ORDER BY seq LIMIT ?",(MAX_EVENTS+1,)).fetchall()
        if len(rows)>MAX_EVENTS: raise ValueError("lab event budget exceeded")
        state={"roots":{},"reviews":{},"consumed":set(),"revoked_attestations":set()}
        previous=ZERO
        for i,(seq,body,mac) in enumerate(rows,1):
            event=json.loads(body)
            if seq!=i or event["seq"]!=i or event["previous"]!=previous or not hmac.compare_digest(self.mac(event),mac):
                raise ValueError("checkpoint continuity failure")
            self.apply(state,event["kind"],event["data"])
            previous=mac
        return state,(len(rows),previous)
    @staticmethod
    def apply(s,kind,d):
        if kind=="enroll":
            if d["key_id"] in s["roots"]: raise ValueError("duplicate key")
            s["roots"][d["key_id"]]={"public_der":bytes.fromhex(d["public_hex"]),"reviewer":d["reviewer"],"role":d["role"],"revoked":False}
        elif kind=="revoke":
            if d["key_id"] not in s["roots"] or s["roots"][d["key_id"]]["revoked"]: raise ValueError("invalid revocation")
            s["roots"][d["key_id"]]["revoked"]=True
        elif kind=="review":
            k=(d["rule_id"],d["version"])
            if k in s["reviews"]: raise ValueError("conflicting review")
            s["reviews"][k]=d
        elif kind=="consume":
            k=(d["key_id"],d["attestation_id"])
            if k in s["consumed"] or k in s["revoked_attestations"]: raise ValueError("attestation unavailable")
            s["consumed"].add(k)
        elif kind=="revoke_attestation":
            k=(d["key_id"],d["attestation_id"])
            if k in s["revoked_attestations"]: raise ValueError("duplicate revocation")
            s["revoked_attestations"].add(k)
        else: raise ValueError("unknown event")
    def transaction(self,expected,operation):
        with closing(self.connect()) as c:
            c.execute("BEGIN IMMEDIATE")
            try:
                state,anchor=self.load(c)
                if type(expected) is not tuple or expected!=anchor: raise ValueError("stale or conflicting external anchor")
                out=operation(c,state,anchor); c.commit(); return out
            except BaseException:
                c.rollback();raise
    def append(self,c,state,anchor,kind,data):
        if anchor[0]>=MAX_EVENTS: raise ValueError("lab event budget exceeded")
        self.apply(state,kind,data)
        event={"seq":anchor[0]+1,"previous":anchor[1],"kind":kind,"data":data}
        mac=self.mac(event)
        c.execute("INSERT INTO events VALUES(?,?,?)",(event["seq"],canon(event).decode(),mac))
        return (event["seq"],mac)
    def enroll(self,expected,reviewer,pub,role):
        k=key_id(pub)
        if not token(reviewer) or not reviewer.startswith("synthetic_") or role not in {"synthetic_package_reviewer","synthetic_identity_issuer"}:
            raise ValueError("synthetic operator enrollment only")
        return self.transaction(expected,lambda c,s,a:self.append(c,s,a,"enroll",{"key_id":k,"public_hex":pub.hex(),"reviewer":reviewer,"role":role}))
    def revoke(self,expected,k):
        return self.transaction(expected,lambda c,s,a:self.append(c,s,a,"revoke",{"key_id":k}))
    def register(self,expected,payload,record,signature,as_of):
        def op(c,s,a):
            result=assessed_checklist(payload,record,signature,s["roots"],{},as_of,a[0])
            if "package_sha256" not in result: raise ValueError("unverified package")
            rule=payload["rule"]
            data={"rule_id":rule["id"],"version":rule["version"],"package_sha256":fingerprint(payload),"record":record,"signature":signature.hex()}
            return self.append(c,s,a,"review",data)
        return self.transaction(expected,op)
    def assess(self,expected,payload,answers,as_of):
        def op(c,s,a):
            rule=payload["rule"]; d=s["reviews"].get((rule["id"],rule["version"]))
            if not d or d["package_sha256"]!=fingerprint(payload):
                return {"status":"HUMAN_REVIEW_REQUIRED","items":[],"steps":[],"publication":"HOLD","official_decision":False}
            r=d["record"]
            return assessed_checklist(payload,r,bytes.fromhex(d["signature"]),s["roots"],answers,as_of,r["checkpoint"])
        return self.transaction(expected,op)
    def revoke_attestation(self,expected,k,attestation_id):
        if not hash_ok(k) or not token(attestation_id): raise ValueError("invalid revocation")
        return self.transaction(expected,lambda c,s,a:self.append(c,s,a,"revoke_attestation",{"key_id":k,"attestation_id":attestation_id}))
    def consume(self,expected,record,sig,request,grant,subject,audience,as_of):
        keys(record,{"mode","key_id","issuer","attestation_id","subject","audience","programme","attestation"})
        def op(c,s,a):
            k=record["key_id"]; ident=record["attestation_id"]
            if not hash_ok(k) or not token(ident): raise ValueError("invalid attestation identity")
            root=s["roots"].get(k)
            if (record["mode"]!="synthetic_only" or not token(subject) or not subject.startswith("synthetic_")
                or not token(audience) or not audience.startswith("synthetic_") or record["subject"]!=subject or record["audience"]!=audience
                or record["programme"]!="synthetic_programme" or request.get("programme")!=record["programme"]
                or not root or root["revoked"] or root["role"]!="synthetic_identity_issuer" or root["reviewer"]!=record["issuer"]
                or not verify_identity(root["public_der"],record,sig)):
                raise ValueError("attestation authentication failed")
            if (k,ident) in s["consumed"] or (k,ident) in s["revoked_attestations"]: raise ValueError("attestation unavailable")
            result=release(record["attestation"],request,as_of,grant)
            if result["status"]!="SYNTHETIC_RELEASE": raise ValueError("policy denied")
            anchor=self.append(c,s,a,"consume",{"key_id":k,"attestation_id":ident,"record_sha256":hashlib.sha256(canon(record)).hexdigest()})
            return {"anchor":anchor,"result":result,"publication":"HOLD"}
        return self.transaction(expected,op)
