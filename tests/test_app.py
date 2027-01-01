import re
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
OUT=Path(__file__).parent/"telas"; OUT.mkdir(exist_ok=True)
log=[]; st={"poll":0,"act":"2026-12-01T00:00:00Z","rm":"a","ep":4,"gone":False,"expire":False}
def show(**k):
    return {"added_to_watchlist_at":"2026-01-01T00:00:00Z","last_watched_at":"2026-12-01T00:00:00Z","status":"watching","next_to_watch":f"S02E0{st['ep']}","watched_episodes_count":12,"total_episodes_count":20,"show":{"title":"Show <b>A","poster":None,"year":2022,"ids":{"simkl":10,"slug":"a","tmdb":"100"}},**k}
def handle(route):
    q=route.request; u=urlparse(q.url); p=u.path; qs=parse_qs(u.query); body=q.post_data or ""
    log.append((q.method,u.netloc+p,u.query,body))
    def j(o,s=200): route.fulfill(status=s,json=o,headers={"access-control-allow-origin":"*","access-control-allow-headers":"*"})
    if q.method=="OPTIONS": return j({})
    if u.netloc=="api.simkl.com":
        if p=="/oauth2/device": return j({"device_code":"dc","user_code":"ABCD-EFGH","verification_uri":"https://simkl.com/pin","verification_uri_complete":"https://simkl.com/pin?user_code=ABCDEFGH","expires_in":900,"interval":1})
        if p=="/oauth2/token":
            if "refresh_token" in body: return j({"access_token":"at2","refresh_token":"rt","expires_in":604800,"scope":"media:read media:write"})
            st["poll"]+=1
            return j({"error":"authorization_pending"},400) if st["poll"]<2 else j({"access_token":"at","refresh_token":"rt","expires_in":604800,"scope":"media:read media:write"})
        if st["expire"] and "at2" not in q.headers.get("authorization",""): return j({"error":"x"},401)
        if p=="/sync/activities": return j({"all":st["act"],"tv_shows":{"removed_from_list":st["rm"]}})
        mv={"status":"plantowatch","added_to_watchlist_at":"2026-01-01T00:00:00Z","movie":{"title":"Film","year":2020,"ids":{"simkl":20,"imdb":"tt1"}}}
        done={"status":"completed","movie":{"title":"Done","ids":{"simkl":21,"tmdb":"5"}}}
        if p=="/sync/all-items/shows": return j({"shows":[show()]})
        if p=="/sync/all-items/movies": return j({"movies":[done] if st["gone"] else [mv,done]})
        if p=="/sync/all-items/anime": return j({"anime":[{"status":"plantowatch","anime_type":"tv","next_to_watch":"E01","show":{"title":"Ani","year":1998,"ids":{"simkl":30}}}]})
        if p=="/sync/all-items": return j({"shows":[show()]})
        if p=="/sync/history": st["ep"]+=1; st["act"]="2026-12-02T00:00:00Z"; return j({"added":{"movies":0,"episodes":1}},201)
    if u.netloc=="api.themoviedb.org":
        pr=lambda *n:{"link":"https://www.themoviedb.org/x","flatrate":[{"provider_name":x,"logo_path":"/l.png"} for x in n]}
        if p=="/3/configuration": return j({})
        if p=="/3/find/tt1": return j({"movie_results":[{"id":200}]})
        if p.startswith("/3/search/tv"): return j({"results":[{"id":300}]})
        if p=="/3/tv/100/season/2/watch/providers": return j({"results":{"BR":pr("HBO Max","HBO Max Amazon Channel")}})
        if p=="/3/tv/100": return j({"name":"Série <i>A","genres":[],"watch/providers":{"results":{"BR":pr("Netflix","HBO Max")}}})
        if p=="/3/movie/200": return j({"title":"Filme","genres":[],"watch/providers":{"results":{"BR":pr("Netflix","Netflix Standard with Ads","Telecine Amazon Channel")}}})
        if p=="/3/tv/300": return j({"name":"Anime","genres":[],"watch/providers":{"results":{}}})
    route.abort()
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    c=b.new_context(viewport={"width":390,"height":800},device_scale_factor=2); pg=c.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    c.route(re.compile("^https://"),handle); c.route("http://app.test/",lambda r:r.fulfill(path=str(Path(__file__).resolve().parents[1]/"index.html"),content_type="text/html"))
    pg.goto("http://app.test/"); pg.screenshot(path=str(OUT/"1.png"))
    pg.click("text=Quero ver"); pg.screenshot(path=str(OUT/"2.png"))
    pg.click("#go"); pg.screenshot(path=str(OUT/"3.png"))
    pg.fill("#k1","cid"); pg.fill("#k2","tk"); pg.click("#conn"); pg.wait_for_selector(".code"); pg.screenshot(path=str(OUT/"4.png"))
    pg.wait_for_function("document.getElementById('stat').textContent.startsWith('Sincronizado')",timeout=15000)
    print("QUERO:",pg.inner_text("#list")); pg.click("text=Assistindo"); print("ASSIST:",pg.inner_text("#list"))
    pg.click("#list .t"); pg.screenshot(path=str(OUT/"5.png")); print("DET:",pg.inner_text("#body"))
    pg.click("#mark"); pg.click("#mark"); pg.wait_for_selector("dialog",state="hidden"); print("APOS:",pg.inner_text("#list"))
    print([l for l in log if "history" in l[1] or "date_from" in l[2]])
    st.update(gone=True,rm="b",expire=True); pg.click("#sync"); pg.wait_for_timeout(1000)
    pg.click("text=Quero ver"); print("REMOVIDO:",pg.inner_text("#list")); print("refresh:",sum("refresh_token" in l[3] and "token" in l[1] for l in log))
    n=len(log); pg.reload(); pg.wait_for_timeout(500); print("reload calls",len(log)-n, pg.inner_text("#stat"))
    pg.click("#cfg"); pg.screenshot(path=str(OUT/"6.png")); pg.click("#out"); print(pg.inner_text("#stat"))
    print("overflow",pg.evaluate("document.documentElement.scrollWidth"),"ERR",errs)
assert not errs, errs
posts=[l for l in log if l[1].endswith("/sync/history")]
assert len(posts)==1 and '"number":4' in posts[0][3]
assert any("date_from" in l[2] for l in log)
assert st["ep"]==5
print("OK")
