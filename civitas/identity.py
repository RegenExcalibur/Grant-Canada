# SPDX-License-Identifier: Apache-2.0
"""Synthetic fixture-only attribute release, no upload or identity verification."""
from .rules import typed, keys
ATTRS={"identity","citizenship","residence","mailing_address","jurisdiction"}
DOCS={"synthetic_passport":{"identity","citizenship"},
      "synthetic_drivers_licence":{"identity"},
      "synthetic_alternative_id":{"identity"},
      "synthetic_address_evidence":{"residence","mailing_address","jurisdiction"}}
def release(attestation,request,as_of,grant):
    """Pure policy simulation. Trusted grant is external to fixture, not authentication."""
    keys(attestation,{"mode","issuer","assurance","document","attributes","verified","expires","revoked","consent"})
    keys(request,{"programme","purpose","attributes"})
    keys(grant,{"programme","purpose","attributes"})
    if attestation["mode"]!="synthetic_only" or attestation["issuer"]!="synthetic_fixture_issuer" or attestation["assurance"]!="synthetic_test":
        raise ValueError("not a synthetic fixture")
    doc=attestation["document"]
    if type(doc) is not str or doc not in DOCS: raise ValueError("unsupported document")
    attrs=attestation["attributes"]
    if type(attrs) is not dict or not set(attrs)<=DOCS[doc] or any(v!="synthetic:"+k for k,v in attrs.items()):
        raise ValueError("real or invalid attributes prohibited")
    for obj in (request,grant):
        if obj["programme"]!="synthetic_programme" or obj["purpose"]!="synthetic_eligibility" or type(obj["attributes"]) is not list or len(obj["attributes"])>len(ATTRS) or any(type(k) is not str or k not in ATTRS for k in obj["attributes"]) or len(set(obj["attributes"]))!=len(obj["attributes"]):
            raise ValueError("invalid scope")
    now=typed("date",as_of); start=typed("date",attestation["verified"]); end=typed("date",attestation["expires"])
    if type(attestation["revoked"]) is not bool or type(attestation["consent"]) is not bool or end<start: raise ValueError("invalid state")
    allowed=set(request["attributes"])<=set(grant["attributes"]) and set(request["attributes"])<=set(attrs)
    if attestation["revoked"] or not attestation["consent"] or not start<=now<=end or not allowed:
        return {"status":"DENIED","attributes":{},"official_verification":False}
    return {"status":"SYNTHETIC_RELEASE","attributes":{k:attrs[k] for k in request["attributes"]},"official_verification":False}
