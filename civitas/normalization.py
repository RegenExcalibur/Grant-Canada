# SPDX-License-Identifier: Apache-2.0
"""Historical-only candidate normalization, not current programme adjudication."""
import hashlib
import json
from urllib.parse import urlsplit

HEADERS = ["Title  - English","Title - French","Short Description - English","Short Description - French","Long Description - English","Long Description - French","Organization - English","Organization - French","Organization URL - English","Organization URL - French"]
SHEET = "IC_Programs_and_Services"
SOURCE = "ISED-BBF-2025-07"

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()

def safe_locator(value):
    if not value: return None
    try:
        u=urlsplit(value)
        if (u.scheme not in {"http","https"} or not u.hostname or u.username or u.password
                or any(ord(c)<33 or ord(c)==127 for c in value)):
            return None
        return value
    except ValueError:
        return None

def normalize(sheet, rows, digest):
    """Map exact observed source schema; IDs identify historical candidates, not programmes."""
    if sheet!=SHEET or not rows or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("unreviewed source structure")
    head=rows[0][1]
    if [head.get(i,("",None))[1] for i in range(len(HEADERS))]!=HEADERS or set(head)!=set(range(len(HEADERS))):
        raise ValueError("header drift")
    result=[]; seen=set(); duplicates=0; quarantined=0
    for rownum, row in rows[1:]:
        if set(row)-set(range(len(HEADERS))):
            raise ValueError("unexpected column")
        fields=[]
        for i in range(len(HEADERS)):
            kind,v=row.get(i,("blank",None))
            if kind not in {"s","inlineStr","str","blank","n"} or (kind=="n" and v is not None and v.strip()):
                raise ValueError("unexpected cell type")
            fields.append(v.strip() or None if v is not None else None)
        fingerprint=canonical_hash(fields)
        if fingerprint in seen:
            duplicates+=1
            continue
        seen.add(fingerprint)
        missing_titles=not fields[0] or not fields[1]
        invalid_urls=sum(bool(fields[i]) and safe_locator(fields[i]) is None for i in (8,9))
        if missing_titles or invalid_urls: quarantined+=1
        result.append({
            "schema_version":1,
            "candidate_id":SOURCE+":"+fingerprint,
            "programme_id":None,
            "title":{"en":fields[0],"fr":fields[1]},
            "short_description":{"en":fields[2],"fr":fields[3]},
            "description":{"en":fields[4],"fr":fields[5]},
            "organization":{"en":fields[6],"fr":fields[7]},
            "organization_url_candidate":{"en":safe_locator(fields[8]),"fr":safe_locator(fields[9])},
            "jurisdiction":None,"category":None,"financial_instrument":None,"applicant_category":None,
            "amount":None,"currency":None,"opening_date":None,"closing_date":None,"geographic_scope":None,
            "eligibility_sources":[],"official_programme_url":None,"official_application_url":None,
            "effective_date":None,"last_verified_current":None,
            "source":{"id":SOURCE,"sha256":digest,"sheet":sheet,"row":rownum,"content_hash":fingerprint},
            "freshness":"historical_unverified","review":"QUARANTINED" if missing_titles or invalid_urls else "UNREVIEWED",
            "publication":"HOLD","invalid_organization_url_count":invalid_urls})
    return result, {"input_rows":len(rows)-1,"unique_candidates":len(result),"duplicate_normalized_rows":duplicates,
                    "quarantined_candidates":quarantined,"missing_organization_url_en":sum(r["organization_url_candidate"]["en"] is None for r in result),
                    "missing_organization_url_fr":sum(r["organization_url_candidate"]["fr"] is None for r in result),
                    "canonical_batch_sha256":canonical_hash(result),"publication":"HOLD",
                    "current_verified_programmes":0}

