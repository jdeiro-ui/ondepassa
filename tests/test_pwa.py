"""Instalação e uso sem internet, em um servidor local de verdade. Rodar: python tests/test_pwa.py"""
import functools, http.server, json, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,".webmanifest":"application/manifest+json"}
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(H,directory=str(ROOT))); threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_port}/"
m=json.loads((ROOT/"manifest.webmanifest").read_text()); assert {i["sizes"] for i in m["icons"]}>={"192x192","512x512"} and all((ROOT/i["src"]).exists() for i in m["icons"])
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); c=b.new_context(viewport={"width":390,"height":800}); g=c.new_page(); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
    g.goto(url); g.evaluate("navigator.serviceWorker.ready.then(()=>1)"); g.wait_for_function("navigator.serviceWorker.controller")
    d=c.new_cdp_session(g); e=d.send("Page.getInstallabilityErrors")["installabilityErrors"]; assert not [x for x in e if x["errorId"]!="in-incognito"], e
    assert not d.send("Page.getAppManifest")["errors"]
    hosts=g.evaluate("caches.open('ondepassa-1').then(c=>c.keys()).then(l=>l.map(r=>new URL(r.url).host))"); assert set(hosts)=={f"127.0.0.1:{srv.server_port}"}, hosts
    g.evaluate("dispatchEvent(Object.assign(new Event('beforeinstallprompt'),{prompt(){window.asked=1},userChoice:Promise.resolve({})}))"); assert g.is_hidden("#inst"), "não oferece na demonstração"
    srv.shutdown(); srv.server_close(); c.set_offline(True); g.goto(url+"?x=1"); g.wait_for_selector("#list .er"); assert "Onde Passa" in g.inner_text("h1") and not errs, errs
print("OK")
