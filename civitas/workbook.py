# SPDX-License-Identifier: Apache-2.0
"""Bounded, read-only OOXML metadata/profile inspection; no formula execution."""
import collections
import hashlib
import io
import json
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from .acquisition import inspect_workbook, probe

EXPECTED = "b6153a66244a04dfa3c9120ac85b14c1b7d1b8251af662cef21e3d20cce5335e"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_XML = 16 * 1024 * 1024
MAX_ROWS = 20000
MAX_COLUMNS = 256
MAX_CELLS = 500000
MAX_TEXT = 32768

def xml(z, name):
    info = z.getinfo(name)
    if info.file_size > MAX_XML:
        raise ValueError("XML byte budget exceeded")
    with z.open(info) as f:
        raw = f.read(MAX_XML + 1)
    if len(raw) > MAX_XML:
        raise ValueError("XML byte budget exceeded")
    text = raw.decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("DTD/entity forbidden")
    return ET.fromstring(text)

def strings(z):
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = xml(z, "xl/sharedStrings.xml")
    items = root.findall(NS+"si")
    if len(items) > MAX_CELLS:
        raise ValueError("shared string budget exceeded")
    values = ["".join(t.text or "" for t in item.iter(NS+"t")) for item in items]
    if any(len(v)>MAX_TEXT for v in values):
        raise ValueError("text budget exceeded")
    return values

def col(ref):
    match = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", ref or "")
    if not match:
        raise ValueError("invalid cell reference")
    n=0
    for c in match[1]:
        n=n*26+ord(c)-64
    if n>MAX_COLUMNS:
        raise ValueError("column budget exceeded")
    return n-1, int(match[2])

def cell(c, shared):
    kind=c.get("t","n")
    if c.find(NS+"f") is not None:
        return "formula", None
    v=c.findtext(NS+"v")
    if kind=="inlineStr":
        v="".join(t.text or "" for t in c.iter(NS+"t"))
    elif kind=="s":
        if v is None or not v.isascii() or not v.isdigit() or len(v)>8 or int(v)>=len(shared):
            raise ValueError("invalid shared string index")
        v=shared[int(v)]
    elif kind not in {"n","b","e","str","d"}:
        raise ValueError("unsupported cell type")
    if v is not None and len(v)>MAX_TEXT:
        raise ValueError("text budget exceeded")
    return kind, v

def read_rows(z, path, shared):
    root=xml(z,path)
    rows=[]; count=0; seen=set()
    for row in root.iter(NS+"row"):
        if len(rows)>=MAX_ROWS:
            raise ValueError("row budget exceeded")
        index=int(row.get("r","0"))
        if index<1 or index>1048576 or index in seen:
            raise ValueError("invalid or duplicate row index")
        seen.add(index)
        values={}
        for c in row.findall(NS+"c"):
            i,r=col(c.get("r"))
            count+=1
            if count>MAX_CELLS or i in values or r!=index:
                raise ValueError("cell budget or coordinate mismatch")
            values[i]=cell(c,shared)
        if any(v is not None and v.strip() or k=="formula" for k,v in values.values()):
            rows.append((index,values))
    return rows

def profile(rows):
    if not rows:
        return {"nonempty_rows":0,"headers":[],"record_rows":0}
    width=max(max(v,default=-1) for _,v in rows)+1
    index,head=rows[0]
    headers=[head.get(i,("blank",None))[1] for i in range(width)]
    missing=[0]*width; kinds=collections.Counter(); duplicates=0; seen=set()
    for _,r in rows[1:]:
        canonical=[r.get(i,("blank",None)) for i in range(width)]
        for i,(k,v) in enumerate(canonical):
            kinds[k]+=1
            if v is None or not v.strip(): missing[i]+=1
        key=hashlib.sha256(json.dumps(canonical,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        if key in seen: duplicates+=1
        seen.add(key)
    present=[h for h in headers if h is not None and h.strip()]
    return {"nonempty_rows":len(rows),"header_row_candidate":index,"headers":headers,
            "record_rows":len(rows)-1,"missing_by_column":missing,
            "duplicate_typed_rows":duplicates,"cell_types":dict(sorted(kinds.items())),
            "blank_headers":width-len(present),"duplicate_headers":len(present)-len(set(present))}

def inspect(raw):
    digest=inspect_workbook(raw)
    if digest!=EXPECTED:
        # New content identity is logged by acquisition, but cannot enter this pinned analysis.
        raise ValueError("source version changed; review required")
    return inspect_structure(raw, normalize_candidates=True)

def inspect_structure(raw, normalize_candidates=False):
    inspect_workbook(raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        if any("vbaproject" in n.lower() or n.lower().startswith(("xl/externallinks/","xl/embeddings/","xl/activex/")) for n in names):
            raise ValueError("active or external workbook part")
        # Hyperlinks are inert data in this inspector. Reject non-hyperlink external relationships.
        for name in names:
            if name.endswith(".rels"):
                for rel in xml(z,name):
                    if rel.get("TargetMode")=="External" and not rel.get("Type","").endswith("/hyperlink"):
                        raise ValueError("external relationship forbidden")
        shared=strings(z)
        rels={}
        for r in xml(z,"xl/_rels/workbook.xml.rels"):
            if r.get("Type","").endswith("/worksheet"):
                target=r.get("Target","")
                if not target or "\\" in target or ".." in target.split("/"):
                    raise ValueError("unsafe worksheet target")
                path=target.lstrip("/") if target.startswith("/") else posixpath.join("xl",target)
                if not path.startswith("xl/worksheets/") or not path.endswith(".xml"):
                    raise ValueError("unsupported worksheet target")
                if r.get("Id") in rels: raise ValueError("duplicate relationship")
                rels[r.get("Id")]=path
        sheets=xml(z,"xl/workbook.xml").findall(".//"+NS+"sheet")
        if not sheets or len(sheets)>16:
            raise ValueError("sheet budget exceeded")
        reports=[]; paths=set()
        for sheet in sheets:
            path=rels.get(sheet.get(REL+"id"))
            if not path or path in paths: raise ValueError("missing or duplicate sheet relationship")
            paths.add(path)
            rows=read_rows(z,path,shared)
            report={"sheet":sheet.get("name"),**profile(rows)}
            if normalize_candidates:
                from .normalization import normalize
                _, summary=normalize(sheet.get("name"),rows,EXPECTED)
                report["normalization"]=summary
            reports.append(report)
        return {"classification":"historical_schema_candidate","shared_string_count":len(shared),
                "sheets":reports,"publication":"HOLD","formula_execution":False,
                "note":"First nonempty row is a header candidate; counts are structural, not validated programme totals."}

if __name__=="__main__":
    result=probe(inspect)
    print(json.dumps(result,sort_keys=True,ensure_ascii=True))
    raise SystemExit(0 if result["status"]=="ACQUIRED_CONTAINER_CHECKED" and "inspection" in result else 1)
