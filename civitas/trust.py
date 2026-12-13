# SPDX-License-Identifier: Apache-2.0
"""Synthetic-only transactional review ledger. HMAC is not a public-key signature."""
import hashlib
import hmac
import json
import re
import sqlite3
from contextlib import closing
from .rules import compile_rule, evaluate, typed, keys

DOMAIN=b"CIVITAS-SYNTHETIC-REVIEW-V1\0"
def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def tag(key,record):
    return hmac.new(key,DOMAIN+canon(record),hashlib.sha256).hexdigest()
def token(v):
    return type(v) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",v) is not None
def integer(v):
    return type(v) is int and 1<=v<=2**63-1
def hash_ok(v):
    return type(v) is str and re.fullmatch(r"[0-9a-f]{64}",v) is not None

class Ledger:
    """Trusted local synthetic operator owns database and key enrollment.
    No untrusted callers may access database, keys or enrollment directly.
    SQLite transactions prevent concurrent duplicate registration on one database.
    Checkpoint does not protect against restoration of an older database.
    """
    def __init__(self,path):
        self.path=str(path)
        with closing(self.connect()) as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY CHECK(id=1), n INTEGER NOT NULL);
            INSERT OR IGNORE INTO checkpoint VALUES(1,0);
            CREATE TABLE IF NOT EXISTS reviewers (id TEXT PRIMARY KEY, key BLOB NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS reviews (nonce TEXT PRIMARY KEY, rule_id TEXT NOT NULL, version INTEGER NOT NULL, fingerprint TEXT NOT NULL, reviewer TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(rule_id,version));
            """)
    def connect(self):
        return sqlite3.connect(self.path,timeout=5,isolation_level=None)
    def transaction(self,action):
        with closing(self.connect()) as c:
            c.execute("BEGIN IMMEDIATE")
            try:
                v=action(c); c.commit(); return v
            except BaseException:
                c.rollback(); raise
    def enroll(self,reviewer,key,role):
        if not token(reviewer) or not reviewer.startswith("synthetic_") or role!="synthetic_reviewer" or type(key) is not bytes or len(key)!=32:
            raise ValueError("synthetic enrollment only")
        def act(c):
            c.execute("INSERT INTO reviewers(id,key) VALUES(?,?)",(reviewer,key))
            c.execute("UPDATE checkpoint SET n=n+1 WHERE id=1")
        self.transaction(act)
    def checkpoint(self):
        with closing(self.connect()) as c: return c.execute("SELECT n FROM checkpoint WHERE id=1").fetchone()[0]
    def revoke(self,reviewer):
        def act(c):
            if c.execute("UPDATE reviewers SET revoked=1 WHERE id=? AND revoked=0",(reviewer,)).rowcount!=1:
                raise ValueError("unknown or revoked reviewer")
            c.execute("UPDATE checkpoint SET n=n+1 WHERE id=1")
        self.transaction(act)
    def register(self,rule,record,mac,as_of):
        compiled=compile_rule(rule)
        keys(record,{"mode","reviewer","rule_id","version","fingerprint","source_sha256","issued","expires","checkpoint","nonce","decision","evidence_id"})
        if record["mode"]!="synthetic_only" or record["decision"]!="LAB_APPROVE" or not token(record["reviewer"]) or not token(record["nonce"]) or not hash_ok(mac) or not integer(record["checkpoint"]) or not integer(record["version"]):
            raise ValueError("invalid review metadata")
        if record["rule_id"]!=rule["id"] or record["version"]!=rule["version"] or record["fingerprint"]!=compiled["fingerprint"] or record["source_sha256"]!=rule["source"]["sha256"] or record["evidence_id"]!="sha256:"+record["source_sha256"]:
            raise ValueError("review binding mismatch")
        now=typed("date",as_of); issued=typed("date",record["issued"]); expires=typed("date",record["expires"])
        if not typed("date",rule["valid_from"])<=issued<=now<=expires<=typed("date",rule["valid_until"]) or rule["ambiguities"]:
            raise ValueError("invalid review interval or ambiguity")
        def act(c):
            root=c.execute("SELECT key,revoked FROM reviewers WHERE id=?",(record["reviewer"],)).fetchone()
            if not root or root[1] or not hmac.compare_digest(tag(root[0],record),mac): raise ValueError("review authentication failed")
            current=c.execute("SELECT n FROM checkpoint WHERE id=1").fetchone()[0]
            if record["checkpoint"]!=current: raise ValueError("stale checkpoint")
            try:
                c.execute("INSERT INTO reviews VALUES(?,?,?,?,?,?)",(record["nonce"],rule["id"],rule["version"],compiled["fingerprint"],record["reviewer"],canon(record).decode()))
            except sqlite3.IntegrityError as e: raise ValueError("replayed or conflicting review") from e
            c.execute("UPDATE checkpoint SET n=n+1 WHERE id=1")
            return {"state":"LAB_REGISTERED","checkpoint":current+1,"record_hash":hashlib.sha256(canon(record)).hexdigest(),"publication":"HOLD"}
        return self.transaction(act)
    def assess(self,rule,answers,as_of,expected_checkpoint):
        compiled=compile_rule(rule); now=typed("date",as_of)
        def act(c):
            if type(expected_checkpoint) is not int or expected_checkpoint!=c.execute("SELECT n FROM checkpoint WHERE id=1").fetchone()[0]:
                raise ValueError("stale evaluation checkpoint")
            row=c.execute("SELECT r.fingerprint,r.reviewer,r.payload,v.revoked FROM reviews r JOIN reviewers v ON r.reviewer=v.id WHERE r.rule_id=? AND r.version=?",(rule["id"],rule["version"])).fetchone()
            registry=()
            if row and not row[3] and row[0]==compiled["fingerprint"]:
                record=json.loads(row[2])
                if typed("date",record["issued"])<=now<=typed("date",record["expires"]):
                    registry=({"id":rule["id"],"version":rule["version"],"fingerprint":row[0],"reviewer":row[1],"mode":"synthetic_fixture"},)
            result=evaluate(rule,answers,as_of,registry)
            result["publication"]="HOLD"
            return result
        return self.transaction(act)
