# SPDX-License-Identifier: Apache-2.0
"""Real headless browser smoke test using preinstalled Chromium/Chrome only."""
import shutil,subprocess,threading,tempfile
from civitas.demo_web import Demo,Quiet
from wsgiref.simple_server import make_server
def main():
    browser=next((p for n in ("google-chrome","chromium","chromium-browser") if (p:=shutil.which(n))),None)
    if not browser: raise SystemExit("HOLD: preinstalled browser unavailable")
    print(subprocess.check_output([browser,"--version"],text=True).strip())
    app=Demo()
    server=make_server("127.0.0.1",0,app,handler_class=Quiet)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        for query,size,checks in (("", "1280,800", ["No verified current programmes","Alberta scholarships and awards",'id="local-search"']),("?lang=fr&jurisdiction=alberta","390,844",['lang="fr"',"Bourses et prix de l’Alberta"]),("?programme=study&scenario=unknown","390,844",["Additional information required","Enrolment evidence".lower()])):
            with tempfile.TemporaryDirectory() as profile:
                cmd=[browser,"--headless","--disable-gpu","--disable-background-networking","--no-first-run","--no-default-browser-check","--user-data-dir="+profile,"--window-size="+size,"--dump-dom","http://127.0.0.1:"+str(server.server_port)+"/"+query]
                output=subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30).stdout
                for token in checks:
                    if token.lower() not in output.lower(): raise AssertionError("Browser DOM missing "+token)
                print("BROWSER_RENDER_PASS",size,query or "home")
    finally:
        server.shutdown();server.server_close();app.close()
if __name__=="__main__":main()
