# SPDX-License-Identifier: Apache-2.0
"""Export public link metadata only. Never export applicant or rule fixtures."""
import argparse
import json
from pathlib import Path

from civitas.demo_web import INDEX

ROOT = Path(__file__).resolve().parents[1]
REVIEWED = "2026-12-13"

# Optional locale-specific pointers verified separately; preserve transparent fallback.
FR = {"federal": "https://www.canada.ca/fr/services/prestations/education/aide-etudiants/bourses-prets/temps-plein.html"}
PILOTS = (
    ("edmonton-support", "municipal", "business", "City of Edmonton",
     "Edmonton business funding directory", "Répertoire du financement des entreprises à Edmonton",
     "https://www.edmonton.ca/business_economy/business_resources/small-business-funding-initiatives-programs"),
    ("nwt-aid", "territorial", "education", "Northwest Territories",
     "Northwest Territories student aid", "Aide aux études dans les Territoires du Nord-Ouest",
     "https://www.ece.gov.nt.ca/en/services/student-financial-assistance"),
)

def catalogue():
    entries = [{
        "id": r.id, "scope": {"federal": "federal", "alberta": "provincial"}[r.jurisdiction],
        "category": r.category, "label": {"en": r.en, "fr": r.fr},
        "source": {"default": r.url, **({"fr": FR[r.id]} if r.id in FR else {})},
        "sourceLocale": "en", "reviewedOn": r.source_reviewed_on,
        "publisher": "Canada / Canada.ca" if r.jurisdiction == "federal" else "Alberta Student Aid",
        "status": "research",
    } for r in INDEX if r.kind == "research"]
    for id_, scope, category, publisher, en, fr, url in PILOTS:
        entries.append({
            "id": id_, "scope": scope, "category": category, "label": {"en": en, "fr": fr},
            "source": {"default": url}, "sourceLocale": "en", "reviewedOn": REVIEWED,
            "publisher": publisher, "status": "research",
        })
    if len({r["id"] for r in entries}) != len(entries):
        raise ValueError("duplicate source IDs")
    return {"schemaVersion": 1, "records": sorted(entries, key=lambda r: r["id"])}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "mobile" / "catalogue.json"
    data = json.dumps(catalogue(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if path.read_bytes() != data.encode("utf-8"):
            raise SystemExit("mobile catalogue drift")
    else:
        path.write_bytes(data.encode("utf-8"))

if __name__ == "__main__":
    main()
