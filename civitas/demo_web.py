# SPDX-License-Identifier: Apache-2.0
"""Loopback-only synthetic discovery demonstration. No accounts or uploads."""
import html
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server, WSGIRequestHandler
from .custody import Custody, ZERO
from .catalogue import index, search
from .signed_package import key_id, fingerprint, message
from .rules import compile_rule

TEXT={
"en":{"title":"Explore funding","brand":"CIVITAS Canada","notice":"Independent laboratory — no government affiliation. Fictional examples only; do not enter personal information.","search":"Search fictional catalogue","category":"Category","all":"All","education":"Education","business":"Business","filter":"Filter","historical":"Historical source research — not currently verified","synthetic":"Fictional programme — not available funding","research":"Official source for independent research; current eligibility not compiled.","verified":"Current verification: not established","scenario":"Fictional assessment scenario","unknown":"Missing information","yes":"Conditions satisfied","no":"Condition unmet","assess":"Assess fictional scenario","result":"Advisory simulation — not an official decision","potential":"Potentially eligible (fictional)","unmet":"Criterion appears unmet (fictional)","missing":"Additional information required","review":"Human review required","field":"Full-time study (fictional)","business_type":"Business type (fictional)","doc":"Example supporting evidence","enrol":"Fictional enrolment evidence","income":"Fictional income evidence","step":"Review the fictional checklist. No submission is available.","skip":"Skip to main content","none":"No matching records","source":"Source research","date":"Source snapshot: July 2025; not current","bad":"Invalid request","no_current":"No verified current programmes","fixture":"Local synthetic rule fixture; no government source","truth":"Satisfied","false":"Unmet","uncertain":"Unknown","docs":"Supporting documents","lang":"Français"},
"fr":{"title":"Explorer le financement","brand":"CIVITAS Canada","notice":"Laboratoire indépendant — sans affiliation gouvernementale. Exemples fictifs seulement; ne saisissez aucun renseignement personnel.","search":"Rechercher dans le catalogue fictif","category":"Catégorie","all":"Toutes","education":"Études","business":"Entreprises","filter":"Filtrer","historical":"Recherche historique — actualité non vérifiée","synthetic":"Programme fictif — financement non disponible","research":"Source officielle pour recherche indépendante; admissibilité non compilée.","verified":"Vérification actuelle : non établie","scenario":"Scénario d’évaluation fictif","unknown":"Information manquante","yes":"Conditions remplies","no":"Condition non remplie","assess":"Évaluer le scénario fictif","result":"Simulation indicative — aucune décision officielle","potential":"Admissibilité possible (fictive)","unmet":"Critère apparemment non rempli (fictif)","missing":"Information supplémentaire requise","review":"Examen humain requis","field":"Études à temps plein (fictif)","business_type":"Type d’entreprise (fictif)","doc":"Exemple de preuve","enrol":"Preuve fictive d’inscription","income":"Preuve fictive de revenu","step":"Consultez la liste fictive. Aucun dépôt de demande.","skip":"Aller au contenu principal","none":"Aucun résultat","source":"Source de recherche","date":"Instantané de juillet 2025; non actuel","bad":"Requête invalide","no_current":"Aucun programme actuel vérifié","fixture":"Règle fictive locale; aucune source gouvernementale","truth":"Rempli","false":"Non rempli","uncertain":"Inconnu","docs":"Pièces justificatives","lang":"English"}}
CARDS=(
{"id":"study","category":"education","kind":"synthetic","en":"Example study award","fr":"Bourse d’études fictive"},
{"id":"business","category":"business","kind":"synthetic","en":"Example business award","fr":"Aide fictive aux entreprises"},
{"id":"history","category":"business","kind":"historical","en":"Business Benefits Finder — July 2025 snapshot","fr":"Outil de recherche d’aide aux entreprises — juillet 2025"},
{"id":"federal","category":"education","kind":"research","en":"Canada Student Grant — research reference","fr":"Bourse canadienne — référence de recherche"})
LINKS={"history":"https://open.canada.ca/data/dataset/4e75337e-70d0-4ed7-92d1-3b85192ec6b1","federal":"https://www.canada.ca/en/services/benefits/education/student-aid/grants-loans/full-time.html"}
TEXT["en"].update({"jurisdiction":"Jurisdiction","federal":"Federal","alberta":"Alberta","unknown_scope":"Unspecified","local_search":"Search visible cards (stays in browser; no personal details)","count":"Matching cards","details":"Source details","reviewed":"Link researched on","not_bytes":"Current programme bytes and rules not verified","source_language":"Source may be in English","research_tag":"Official research reference — not a verified opportunity"})
TEXT["fr"].update({"jurisdiction":"Administration","federal":"Fédérale","alberta":"Alberta","unknown_scope":"Non précisée","local_search":"Rechercher dans les fiches (dans le navigateur; aucun renseignement personnel)","count":"Fiches correspondantes","details":"Détails de la source","reviewed":"Lien recherché le","not_bytes":"Données actuelles et règles non vérifiées","source_language":"Source possiblement en anglais","research_tag":"Référence officielle — possibilité non vérifiée"})
INDEX=index(CARDS,LINKS)
SCENARIOS={"unknown":{},"yes":{"full_time":True,"business_type":"synthetic_small"},"no":{"full_time":False,"business_type":"synthetic_other"}}
CSS="body{margin:0;background:#f4f7f8;color:#142d37;font:1rem/1.6 system-ui,sans-serif}header,main,footer{max-width:65rem;margin:auto;padding:1rem}header{display:flex;justify-content:space-between;align-items:center;gap:1rem}a{color:#07516b}a:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid #b45309;outline-offset:3px}h1{font-size:clamp(2rem,5vw,3.5rem);line-height:1.12}h2{line-height:1.3}.notice{border-left:5px solid #93620b;background:#fff7e4;padding:1rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr));gap:1rem}[hidden]{display:none!important}input:focus-visible{outline:3px solid #b45309;outline-offset:3px}article,section.result,form{background:white;border:1px solid #b7c9cf;border-radius:12px;padding:1.2rem;margin:1rem 0}label{display:block;font-weight:600}select,button{font:inherit;padding:.6rem;margin:.25rem 0;max-width:100%}button{background:#07516b;color:white;border:0;border-radius:6px}.tag{font-weight:600;color:#694500}.skip{display:inline-block;padding:.5rem}small{display:block}footer{font-size:.9rem}"
def esc(s): return html.escape(str(s),quote=True)
def link(**params): return "/?"+urlencode(params)
def options(pairs,selected):
    return "".join('<option value="'+esc(k)+'"'+(' selected' if k==selected else '')+'>'+esc(v)+'</option>' for k,v in pairs)
def catalogue(lang,category,query):
    # Search is a fixed vocabulary, never arbitrary applicant input.
    return [c for c in CARDS if (category=="all" or c["category"]==category) and (query=="all" or query==c["category"])]

class Demo:
    def __init__(self):
        self.tmp=tempfile.TemporaryDirectory()
        try:
            p=Path(self.tmp.name)
            subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(p/"key")],check=True,capture_output=True,timeout=5)
            pub=subprocess.run(["openssl","pkey","-in",str(p/"key"),"-pubout","-outform","DER"],check=True,capture_output=True,timeout=5).stdout
            self.ledger=Custody(p/"db",b"synthetic-demo-only-key".ljust(32,b"!"))
            self.anchor=self.ledger.enroll((0,ZERO),"synthetic_demo",pub,"synthetic_package_reviewer")
            self.packages={}
            for name,field,value,doc in (("study","full_time",True,"synthetic_enrolment"),("business","business_type","synthetic_small","synthetic_income")):
                rule={"id":"synthetic-"+name,"version":1,"source":{"url":"https://example.invalid/synthetic","locator":"fixture-1","sha256":"a"*64},"valid_from":"2026-01-01","valid_until":"2026-12-31","predicate":{"op":"EQ","field":field,"value":value},"documents":[doc],"ambiguities":[],"jurisdiction":"SYNTHETIC","evidence":"Fictional laboratory example, not official criteria"}
                packet={"rule":rule,"requirements":[{"id":"req1","path":"root","kind":"mandatory","source_locator":"fixture-1","documents":[doc],"alternatives":[]}],"application_steps":["Synthetic step only"],"official_url":None}
                rec={"mode":"synthetic_only","decision":"LAB_APPROVE_PACKAGE","reviewer":"synthetic_demo","key_id":key_id(pub),"package_sha256":fingerprint(packet),"rule_sha256":compile_rule(rule)["fingerprint"],"source_sha256":"a"*64,"issued":"2026-01-01","expires":"2026-12-31","checkpoint":self.anchor[0]}
                (p/"msg").write_bytes(message(rec))
                sig=subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(p/"key"),"-rawin","-in",str(p/"msg")],check=True,capture_output=True,timeout=5).stdout
                self.anchor=self.ledger.register(self.anchor,packet,rec,sig,"2026-06-01")
                self.packages[name]=packet
            (p/"key").unlink();(p/"msg").unlink()
        except BaseException:
            self.close();raise
    def close(self): self.tmp.cleanup()
    def assessment(self,name,scenario):
        if name not in self.packages or scenario not in SCENARIOS: raise ValueError("invalid scenario")
        return self.ledger.assess(self.anchor,self.packages[name],SCENARIOS[scenario],"2026-06-01")
    def __call__(self,environ,start_response):
        status="200 OK"; lang="en"
        if environ.get("REQUEST_METHOD")=="GET" and environ.get("PATH_INFO")=="/search.js" and not environ.get("QUERY_STRING"):
            data=Path(__file__).with_name("local_search.js").read_bytes()
            start_response("200 OK",[("Content-Type","application/javascript; charset=utf-8"),("Content-Length",str(len(data))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")]);return [data]
        try:
            if environ.get("REQUEST_METHOD")!="GET" or environ.get("PATH_INFO")!="/" or len(environ.get("QUERY_STRING",""))>256:
                raise ValueError("invalid request")
            params=parse_qs(environ.get("QUERY_STRING",""),keep_blank_values=True,max_num_fields=7,strict_parsing=True) if environ.get("QUERY_STRING") else {}
            # Ignore only the known, exact nonessential link metadata; no wildcard bypass.
            if params.get("utm_source")==["chatgpt.com"]:
                del params["utm_source"]
            allowed={"lang":("en","fr"),"category":("all","education","business"),"q":("all","education","business"),"jurisdiction":("all","federal","alberta","unknown"),"programme":("study","business"),"scenario":tuple(SCENARIOS)}
            if any(k not in allowed or len(v)!=1 or v[0] not in allowed[k] for k,v in params.items()): raise ValueError("invalid request")
            lang=params.get("lang",["en"])[0];category=params.get("category",["all"])[0];query=params.get("q",["all"])[0]
            programme=params.get("programme",[None])[0];scenario=params.get("scenario",[None])[0]
            if (programme is None)!=(scenario is None): raise ValueError("incomplete scenario")
            body=self.page(lang,category,query,programme,scenario,params.get("jurisdiction",["all"])[0])
        except ValueError:
            status="400 Bad Request";body=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Invalid request | CIVITAS</title><style>{CSS}</style></head><body><main id="main"><h1>Invalid request</h1><p>No personal information accepted.</p><p><a href="/">Return to funding discovery</a></p><section lang="fr"><h2>Requête invalide</h2><p>Aucun renseignement personnel accepté.</p><p><a href="/?lang=fr">Retour à la recherche de financement</a></p></section></main></body></html>'
        data=body.encode()
        start_response(status,[("Content-Type","text/html; charset=utf-8"),("Content-Length",str(len(data))),("Cache-Control","no-store"),("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"),("Referrer-Policy","no-referrer"),("X-Content-Type-Options","nosniff")])
        return [data]
    def page(self,lang,category,query,programme,scenario,jurisdiction='all'):
        t=TEXT[lang];other="fr" if lang=="en" else "en"
        cats=[(x,t[x]) for x in ("all","education","business")]
        navigation={"lang":other,"category":category,"q":query,"jurisdiction":jurisdiction}
        if programme is not None:
            navigation.update(programme=programme,scenario=scenario)
        filter_fields="".join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k,v in (("category",category),("q",query),("jurisdiction",jurisdiction)))
        cards=[]
        for r in search(INDEX,lang,category,query,jurisdiction):
            c={"id":r.id,"category":r.category,"kind":r.kind,"en":r.en,"fr":r.fr}
            tag=t[c["kind"]] if c["kind"]!="research" else t["research_tag"]
            extra='<p>'+esc(t["fixture"])+'</p>' if c["kind"]=="synthetic" else '<p>'+esc(t["verified"])+'</p><p>'+esc(t["date"] if c["kind"]=="historical" else t["research"])+'</p><a rel="noreferrer" href="'+esc(r.url)+'">'+esc(t["source"]+": "+c[lang])+'</a>'
            if r.kind!="synthetic":
                extra+='<details><summary>'+esc(t["details"])+'</summary><p>'+esc(t["not_bytes"])+'</p><p>'+esc(t["source_language"])+'</p>'
                if r.source_reviewed_on: extra+='<p>'+esc(t["reviewed"])+': '+esc(r.source_reviewed_on)+'</p>'
                extra+='</details>'
            if c["kind"]=="synthetic":
                extra+=f'<form method="get" action="/"><input type="hidden" name="lang" value="{lang}"><input type="hidden" name="programme" value="{c["id"]}">{filter_fields}<label for="scenario-{c["id"]}">{esc(t["scenario"])}</label><select id="scenario-{c["id"]}" name="scenario">{options([(k,t[k]) for k in SCENARIOS],scenario if programme==c["id"] else "unknown")}</select><button type="submit">{esc(t["assess"])}</button></form>'
            cards.append('<article data-discovery><p class="tag">'+esc(tag)+'</p><h2>'+esc(c[lang])+'</h2><small>'+esc(t[c["category"]])+'</small>'+extra+'</article>')
        result=""
        if programme:
            v=self.assessment(programme,scenario)
            status={"POTENTIALLY_ELIGIBLE":"potential","CRITERION_APPEARS_UNMET":"unmet","ADDITIONAL_INFORMATION_REQUIRED":"missing","HUMAN_REVIEW_REQUIRED":"review"}[v["status"]]
            items=[]
            for item in v["items"]:
                state={"TRUE":"truth","FALSE":"false","UNKNOWN":"uncertain"}[item["status"]]
                documents=", ".join(t[{"synthetic_enrolment":"enrol","synthetic_income":"income"}[d]] for d in item["documents"])
                items.append('<li>'+esc(t["field"] if programme=="study" else t["business_type"])+': '+esc(t[state])+' — '+esc(t["docs"])+': '+esc(documents)+'</li>')
            result='<section class="result" aria-labelledby="result-title"><h2 id="result-title">'+esc(t["result"])+'</h2><p><strong>'+esc(t[status])+'</strong></p><ul>'+"".join(items)+'</ul><p>'+esc(t["step"])+'</p></section>'
        return f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(t["title"])} | CIVITAS</title><style>{CSS}</style><script src="/search.js" defer></script></head><body><a class="skip" href="#main">{esc(t["skip"])}</a><header><strong>CIVITAS Canada</strong><a lang="{other}" href="{esc(link(**navigation))}">{esc(t["lang"])}</a></header><main id="main"><h1>{esc(t["title"])}</h1><p class="notice">{esc(t["notice"])}</p><p>{esc(t["no_current"])}</p><form method="get" action="/"><input type="hidden" name="lang" value="{lang}"><label for="category">{esc(t["category"])}</label><select id="category" name="category">{options(cats,category)}</select><label for="q">{esc(t["search"])}</label><select id="q" name="q">{options(cats,query)}</select><label for="jurisdiction">{esc(t["jurisdiction"])}</label><select id="jurisdiction" name="jurisdiction">{options([("all",t["all"]),("federal",t["federal"]),("alberta",t["alberta"]),("unknown",t["unknown_scope"])],jurisdiction)}</select><button type="submit">{esc(t["filter"])}</button></form><label for="local-search">{esc(t["local_search"])}</label><input id="local-search" type="search" maxlength="100" autocomplete="off"><p aria-live="polite">{esc(t["count"])}: <span id="local-count">{len(cards)}</span></p>{result}<div class="grid">{"".join(cards) or esc(t["none"])}</div></main><footer>RegenExcalibur · Apache-2.0 · CIVITAS laboratory</footer></body></html>'
class Quiet(WSGIRequestHandler):
    def log_message(self,*args): pass
if __name__=="__main__":
    app=Demo()
    try:
        with make_server("127.0.0.1",8765,app,handler_class=Quiet) as server:
            print("Synthetic laboratory: http://127.0.0.1:8765",flush=True)
            server.serve_forever()
    finally: app.close()
