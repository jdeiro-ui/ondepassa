"""Testa o app inteiro com Simkl e TMDB simulados. Telas em tests/telas/."""
import json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]; OUT=Path(__file__).parent/"telas"; OUT.mkdir(exist_ok=True)
log=[]; st={"poll":0,"act":1,"rm":"a","rated":"a","ep":4,"last":"2026-12-01T00:00:00Z","gone":False,"expire":False,"rate":None,"added":False,"film_on":["Netflix"],"nf":False}
T=lambda n:f"2026-12-01T00:00:{n:02d}Z"
def show():
    return {"added_to_watchlist_at":"2026-01-01T00:00:00Z","last_watched_at":st["last"],"status":"watching","user_rating":st["rate"],"last_watched":f"S02E0{st['ep']-1}","next_to_watch":f"S02E0{st['ep']}","watched_episodes_count":8+st["ep"],"total_episodes_count":20,"show":{"title":"Show <b>A","year":2022,"ids":{"simkl":10,"slug":"a","tmdb":"100"}}}
D=lambda n:(datetime.now()+timedelta(days=n)).strftime("%Y-%m-%d")
OK=lambda i,t:{"added_to_watchlist_at":"2026-01-01T00:00:00Z","last_watched_at":"2026-11-01T00:00:00Z","status":"watching","next_to_watch":None,"watched_episodes_count":8,"total_episodes_count":8,"show":{"title":t,"year":2020,"ids":{"simkl":i,"tmdb":str(i*10)}}}
NEW={"status":"plantowatch","added_to_watchlist_at":"2026-12-05T00:00:00Z","movie":{"title":"New","year":2026,"ids":{"simkl":40,"tmdb":"400"}}}
docs={}  # Firestore simulado: uid -> campos
FAKE="""let cb;const U=()=>{const u=localStorage.fakeuser;return u?{uid:u,email:u+'@exemplo.com',getIdToken:async()=>'id-'+u}:null};
export class browserPopupRedirectResolver{}
export const indexedDBLocalPersistence=1,browserLocalPersistence=2,initializeAuth=()=>({}),onAuthStateChanged=(a,f)=>{cb=f;setTimeout(()=>f(U()),50)},signOut=async()=>{delete localStorage.fakeuser;cb(null)};
export class GoogleAuthProvider{}
export const signInWithPopup=async()=>{if(window.popupError)throw Object.assign(Error('x'),{code:window.popupError});localStorage.fakeuser=window.who||'ana';cb(U());return{user:U()}};"""
def handle(route):
    q=route.request; u=urlparse(q.url); p=u.path;
    if u.netloc=="www.gstatic.com": return route.fulfill(body=FAKE if "auth" in p else "export const initializeApp=()=>({})",content_type="text/javascript",headers={"access-control-allow-origin":"*"})
    if u.netloc=="firestore.googleapis.com":
        h={"access-control-allow-origin":"*","access-control-allow-headers":"*","access-control-allow-methods":"*"}; uid=p.split("/")[-1]
        if q.method=="OPTIONS": return route.fulfill(status=200,headers=h)
        if q.headers.get("authorization")!="Bearer id-"+uid: return route.fulfill(status=403,json={},headers=h)
        if q.method=="GET": return route.fulfill(status=200 if uid in docs else 404,json={"fields":docs.get(uid,{})},headers=h)
        f=json.loads(q.post_data)["fields"]; assert sorted(f)==sorted(parse_qs(u.query)["updateMask.fieldPaths"]); docs.setdefault(uid,{}).update(f); return route.fulfill(json={"fields":docs[uid]},headers=h)
    qs=parse_qs(u.query); body=q.post_data or ""
    log.append((q.method,u.netloc+p,u.query,body))
    def j(o,s=200): route.fulfill(status=s,json=o,headers={"access-control-allow-origin":"*","access-control-allow-headers":"*"})
    if q.method=="OPTIONS": return j({})
    nf={"not_found":{"movies":[{}] if st["nf"] else [],"shows":[]}}
    if u.netloc=="api.simkl.com":
        if p=="/oauth2/device": return j({"device_code":"dc","user_code":"ABCD-EFGH","verification_uri_complete":"https://simkl.com/pin?user_code=ABCDEFGH","expires_in":900,"interval":1})
        if p=="/oauth2/token":
            tk={"refresh_token":"rt","expires_in":604800,"scope":"media:read media:write"}
            if "refresh_token" in body: return j({"access_token":"at2",**tk})
            st["poll"]+=1
            return j({"error":"authorization_pending"},400) if st["poll"]<2 else j({"access_token":"at",**tk})
        if p=="/oauth2/revoke": return j({})
        if st.get("only") and st["only"]!=q.headers.get("authorization","")[7:]: return j({"error":"x"},401)
        if st["expire"] and "at2" not in q.headers.get("authorization",""): return j({"error":"x"},401)
        if p=="/sync/activities": return j({"all":T(st["act"]),"tv_shows":{"removed_from_list":st["rm"],"rated_at":st["rated"],"playback":st.get("pb","")}})
        mv={"status":"plantowatch","added_to_watchlist_at":"2026-01-01T00:00:00Z","movie":{"title":"Film","year":2020,"ids":{"simkl":20,"imdb":"tt1"}}}
        done={"status":"completed","last_watched_at":"2026-11-20T12:00:00Z","user_rating":None,"movie":{"title":"Done","year":2001,"ids":{"simkl":21,"tmdb":"5"}}}
        if "episode_watched_at" in u.query: # T2 com datas; 2 episódios a menos que o total, marcados de uma vez
            assert qs["extended"]==["full"] and qs["include_all_episodes"]==["original"]
            n=st["ep"]-1; return j({"shows":[{**show(),"seasons":[{"number":1,"episodes":[{"number":k,"watched_at":"2026-01-02T12:00:00Z"} for k in range(1,7)]},{"number":2,"episodes":[{"number":k,"watched_at":"2026-11-0%dT12:00:00Z"%k} for k in range(1,n+1)]}]}]})
        if p=="/sync/all-items/shows": return j({"shows":[show(),OK(50,"Fim"),OK(51,"Volta"),OK(52,"Talvez")]})
        if p=="/sync/all-items/movies": return j({"movies":([] if st.get("undone") else [done,{"status":"completed","last_watched_at":"2026-10-02T12:00:00Z","user_rating":9,"movie":{"title":"Older","year":1999,"ids":{"simkl":22,"tmdb":"700"}}}])+([] if st["gone"] else [mv])+([NEW] if st["added"] else [])})
        if p=="/sync/all-items/anime": return j({"anime":[{"status":"plantowatch","anime_type":"tv","next_to_watch":"E01","show":{"title":"Ani","year":1998,"ids":{"simkl":30}}}]})
        if p=="/sync/all-items": w=st.get("whole",[]); return j({"shows":[show()]+[x for x in w if "show" in x],"movies":([NEW] if st["added"] else [])+[x for x in w if "movie" in x]})
        if p=="/sync/playback":
            assert q.method=="GET"; PB=lambda t,pc,at,**k:{"id":1,"progress":pc,"paused_at":at,"type":t,**k}; now=datetime.now(timezone.utc).isoformat(timespec="seconds"); M=lambda t,i,**k:{"title":t,"year":2020,"ids":{"simkl":i,**k}}
            return j([PB("movie",45.2,now,movie=M("Film",20)),PB("movie",50,"2026-01-01T00:00:00Z",movie=M("Done",21,tmdb="5")),PB("movie",1,now,movie=M("Abriu sem querer",98)),PB("episode",30,now,episode={"season":2,"number":st["ep"]},show=M("Série",10))] if st.get("pb") else [])
        if p=="/sync/ratings" and q.method=="GET": return j({"shows":[show()]})
        if p=="/sync/ratings":
            if "shows" in json.loads(body): st["rate"]=json.loads(body)["shows"][0]["rating"]; st["act"]+=1; st["rated"]+="x"
            return j({"added":{"shows":1},**nf},201)
        if p=="/tv/episodes/10": # T3 E2 saiu há 2 min e o TMDB ainda não sabe; T3 E3 sai daqui a 1 hora
            at=lambda h:(datetime.now(timezone.utc)+timedelta(hours=h)).isoformat(timespec="seconds"); E4=lambda s_,n,h,a:{"type":"episode","season":s_,"episode":n,"title":"x","aired":a,"date":at(h)}
            return j([E4(2,n,-900+n,True) for n in range(1,11)]+[E4(3,1,-170,True),E4(3,2,-.03,False),E4(3,3,1,False),{"type":"special","season":0,"episode":1,"aired":True,"date":at(-1)}])
        if p=="/tv/episodes/50": # em dia: dois episódios no mesmo dia, estreia de temporada
            z=(datetime.now()+timedelta(days=3)).replace(hour=12).astimezone().isoformat(timespec="seconds"); return j([{"type":"episode","season":1,"episode":8,"aired":True,"date":"2020-01-01T00:00:00Z"}]+[{"type":"episode","season":2,"episode":n,"title":"x","aired":False,"date":z} for n in(1,2)])
        if re.match("/tv/episodes/",p): return j([])
        if p=="/anime/episodes/30": return j([{"type":"special","season":0,"episode":1,"title":"Extra","aired":True},{"type":"episode","episode":1,"title":"Anime um","aired":True,"date":"2013-04-07T00:00:00+09:00"},{"type":"episode","episode":2,"title":"Anime dois","aired":False,"date":None}])
        if p=="/sync/history" and '"completed"' in body: # título inteiro
            b=json.loads(body); k="movies" if "movies" in b else "shows"; x=b[k][0]
            if x["ids"]=={"tmdb":"888"}: return j({"added":{"statuses":[{"response":{"status":"plantowatch"}}]},**nf},201)
            if not st["nf"]: st["act"]+=1; st.setdefault("whole",[]).append({"status":"completed","last_watched_at":x.get("watched_at","2026-12-03T12:00:00Z"),k[:-1]:{"title":x["title"],"year":x.get("year"),"ids":{"simkl":900+len(st["whole"]),**x["ids"]}}})
            return j({"added":{k:0 if st["nf"] else 1,"statuses":[] if st["nf"] else [{"response":{"status":"completed"}}]},**nf},201)
        if p=="/sync/history": n=sum(len(z["episodes"]) for x in json.loads(body)["shows"] for z in x["seasons"]); st["ep"]+=n; st["act"]+=1; st["last"]="2026-12-02T00:00:00Z"; return j({"added":{"movies":0,"episodes":n},**nf},201)
        if p=="/sync/add-to-list":
            if not st["nf"]: st["added"]=True; st["act"]+=1
            return j({"added":{"movies":[]},**nf},201)
        if p=="/sync/history/remove":
            if "episodes" in body: st["ep"]-=1; st["act"]+=1; return j({"deleted":{"episodes":1},**nf},201)
            if '"simkl":21' in body.replace(" ",""): st["undone"]=True
            st["added"]=False; st["act"]+=1; st["rm"]+="x"; return j({"deleted":{"movies":1},**nf},201)
    if u.netloc=="www.omdbapi.com":
        if qs["apikey"][0]!="om": return j({"Response":"False","Error":"Invalid API key!"},401)
        return j({"Awards":"Won 2 Primetime Emmys. 24 wins & 1 nomination total","Ratings":[{"Source":"Rotten Tomatoes","Value":"91%"}]} if qs["i"][0] in ("tt10","tt0111161") else {"Ratings":[]})
    if p=="/search/id" and "simkl" in u.netloc: return j([{"type":"tv","ids":{"simkl":77}}])
    if re.match("/(tv|movies|anime)/\\d+$",p) and "simkl" in u.netloc:
        return j({"ids":{"mal":"9"},"ratings":{"simkl":{"rating":7,"votes":1},"mal":{"rating":8.6,"votes":1620000}}} if "/anime/" in p else {"ids":{"imdb":"tt10"},"ratings":{"simkl":{"rating":9.1,"votes":1270},"imdb":{"rating":9.2,"votes":2287000}},"trailers":[] if st.get("notr") else [{"name":"Trailer 1","youtube":"simkltrail","type":"trailer"}]})
    if u.netloc=="api.themoviedb.org":
        pr=lambda *n:{"link":"https://www.themoviedb.org/x","flatrate":[{"provider_name":x,"logo_path":"/l.png"} for x in n]}
        R=lambda i,t,y,k="movie":{"id":i,"media_type":k,("title" if k=="movie" else "name"):t,("release_date" if k=="movie" else "first_air_date"):f"{y}-01-01"}
        if p=="/3/configuration": return j({})
        if p=="/3/find/tt1": return j({"movie_results":[{"id":200}]})
        if p=="/3/trending/movie/week": return j({"results":[R(601,"Sucesso <b>",2026),R(5,"Feito",2001)] if qs["page"]==["1"] else [R(602,"Cinema",2026),R(601,"Sucesso <b>",2026)]})
        if p=="/3/trending/tv/week": return j({"results":[{"id":100,"name":"Série <i>A","first_air_date":"2022-01-01","poster_path":None,"genre_ids":[10764],"original_language":"en"},{"id":777,"genre_ids":[18],"original_language":"en","name":"Nova","original_name":"New Show","first_air_date":"2020-01-01","poster_path":None},{"id":888,"genre_ids":[10764,35],"original_language":"en","name":"Futura","first_air_date":"2030-01-01","poster_path":None}] if qs["page"]==["1"] else []})
        if p=="/3/movie/601": return j({"title":"Sucesso <b>","genres":[{"name":"Ação"}],"watch/providers":{"results":{"BR":pr("Netflix")}}})
        if p=="/3/movie/5" and "watch/providers" in u.query.replace("%2F","/"): return j({"x":1},500) # uma falha não pode virar repetição sem fim
        if p=="/3/tv/3009": return j({"name":"Parecida <b>","genres":[],"watch/providers":{"results":{"BR":pr("Netflix")}}})
        if re.fullmatch("/3/tv/300[1-4]",p): return j({"genres":[{"id":35,"name":"Comédia"},{"id":10764,"name":"Reality"}],"original_language":"en"})
        if p=="/3/tv/100" and "append_to_response" not in qs and st.get("like"): return j({"genres":[{"id":18,"name":"Drama"}],"original_language":"en"})
        if p in("/3/tv/777","/3/tv/888"): return j({"name":"x","genres":[],"watch/providers":{"results":{}}})
        if p in("/3/movie/602","/3/movie/5"): return j({"title":"x","genres":[],"watch/providers":{"results":{}}})
        if p=="/3/trending/all/week": return j({"results":[R(600,"Em Alta",2026),{"id":1,"media_type":"person","name":"Pessoa"}]})
        if p=="/3/search/multi": return j({"results":[R(400,"Novo <b>Filme",2026),R(5,"Feito",2001),R(200,"Filme",2020),{"id":1,"media_type":"person","name":"Pessoa"}]})
        if p.startswith("/3/search/tv"): return j({"results":[{"id":300}]})
        if p=="/3/tv/100/season/2/watch/providers": return j({"results":{"BR":pr("HBO Max","HBO Max Amazon Channel")}})
        E=lambda n,d,t="Nome <i>":{"episode_number":n,"name":t,"air_date":d}
        if p=="/3/tv/100" and "aggregate_credits" in qs.get("append_to_response",[""])[0]: return j({"name":"A","original_name":"원제","number_of_seasons":3,"number_of_episodes":28,"status":"Returning Series","created_by":[{"name":"Cria"}],"networks":[{"name":"HBO"}],"recommendations":{"results":[{"id":777,"name":"Nova","original_name":"New Show","first_air_date":"2020-01-01"},{"id":3009,"name":"Parecida <b>","first_air_date":"2021-01-01"},{"id":100,"name":"A mesma","first_air_date":"2022-01-01"}]},"aggregate_credits":{"cast":[{"name":"Pouco","roles":[{"character":"P"}],"total_episode_count":2,"order":0},{"name":"Muito","roles":[{"character":"M"}],"total_episode_count":20,"order":5}],"crew":[{"name":"Dirige","jobs":[{"job":"Director","episode_count":9}]}]},"content_ratings":{"results":[{"iso_3166_1":"BR","rating":"L"}]}})
        if p=="/3/tv/100" and "season/2" in qs.get("append_to_response",[""])[0]: return j({"season/2":{"episodes":[E(n,D(-30+n)) for n in range(1,11)]},"season/3":{"episodes":[E(1,D(2),"Episódio 1"),E(2,None)]}})
        if p=="/3/tv/510" and "season/3" in qs.get("append_to_response",[""])[0]: return j({"season/3":{"episodes":[E(1,D(1)),E(2,D(8))]}})
        if p=="/3/tv/100": return j({"last_episode_to_air":{"air_date":D(-7),"season_number":3,"episode_number":1},"name":"Série <i>A","genres":[],"watch/providers":{"results":{"BR":pr("Netflix","HBO Max")}}})
        if p=="/3/tv/500": return j({"name":"Encerrada","status":"Ended","watch/providers":{"results":{"BR":pr("Netflix")}}})
        if p=="/3/tv/510": return j({"name":"Com Data","status":"Returning Series","next_episode_to_air":{"air_date":D(1),"season_number":3,"episode_number":1},"watch/providers":{"results":{"BR":pr("Netflix")}}})
        if p=="/3/tv/520": return j({"name":"Sem Data","status":"Returning Series","next_episode_to_air":None,"watch/providers":{"results":{}}})
        ap=qs.get("append_to_response",[""])[0]
        if p=="/3/movie/400" and "credits" in ap: return j({"title":"Novo","original_title":"New <x>","release_date":"2026-05-03","runtime":125,"status":"Released","original_language":"en","origin_country":["US"],"revenue":5e8,"budget":0,"credits":{"cast":[{"name":"Dois","character":"B","order":1},{"name":"Um <i>","character":"A","order":0,"profile_path":"/x.jpg"}],"crew":[{"name":"Dira","job":"Director"},{"name":"Rota","job":"Writer"}]},"release_dates":{"results":[{"iso_3166_1":"BR","release_dates":[{"certification":""},{"certification":"14"}]}]}})
        V=lambda k,l,o=True,ty="Trailer":{"site":"YouTube","key":k,"iso_639_1":l,"iso_3166_1":"BR" if l=="pt" else "US","official":o,"type":ty,"published_at":"2020-01-01"}
        if p.endswith("/videos"): return j({"results":st.get("vid",[V("naooficial","pt",False),V("teaserpt01","pt",True,"Teaser"),V("trailerEN1","en"),V("trailerPT1","pt")])})
        if p=="/3/movie/200": return j({"title":"Filme","genres":[],"watch/providers":{"results":{"BR":pr(*st["film_on"],"Netflix Standard with Ads","Telecine Amazon Channel")}}})
        if p=="/3/movie/400": return j({"title":"Novo <b>Filme","overview":"Texto","genres":[],"watch/providers":{"results":{"BR":pr("MUBI")}}})
        if p=="/3/tv/300": return j({"name":"Anime","genres":[],"watch/providers":{"results":{}}})
    route.abort()
posts=lambda e:[json.loads(l[3]) for l in log if l[0]=="POST" and l[1].endswith(e)]
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    c=b.new_context(viewport={"width":390,"height":800},device_scale_factor=2,has_touch=True); c.set_default_timeout(8000); pg=c.new_page(); errs=[]; n=[0]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    def shot(): n[0]+=1; pg.wait_for_timeout(450); pg.screenshot(path=str(OUT/f"{n[0]:02d}.png"))
    def synced(): pg.wait_for_function("document.getElementById('stat').textContent.startsWith('Sincronizado') && !document.querySelector('.busy')",timeout=15000)
    def toast(t): pg.wait_for_function("t=>document.getElementById('toast').textContent.includes(t)",arg=t,timeout=8000)
    def stored(k): return pg.evaluate("k=>JSON.parse(localStorage.getItem('op.'+k))",k)
    c.route(re.compile("^https://"),handle)
    c.route("http://app.test/**",lambda r:r.fulfill(path=str(ROOT/(urlparse(r.request.url).path.strip("/") or "index.html"))))
    # demonstração: baralho, arrastar, grade, nota, novidades, voltar
    pg.goto("http://app.test/")
    # lista por episódio é a tela inicial; serviço por extenso em cada linha; visto com confirmação
    t=pg.locator(".er").all_inner_texts(); assert len(t)==5 and "A Última Maré" in t[0] and "1 para ver" in t[0] and "Netflix" in t[0] and "Lançado: hoje" in t[0], t
    shot(); pg.click(".er .ck"); assert pg.inner_text(".er .ck")=="Já vi?"; pg.click("[data-sort]"); assert "faltam menos" in pg.inner_text(".eh"); pg.click("[data-sort]"); pg.click("[data-lay=svc]"); assert pg.locator(".er").count()==0
    # áreas: filmes separados de séries, histórico, e o botão voltar leva a Séries
    pg.click("[data-area=film]"); t=pg.inner_text("#list"); assert "Netflix" in t and not pg.locator("[data-v=ok]").count(); pg.click("[data-lay=ep]"); shot(); t=pg.inner_text("#list"); assert "Noite sem Lua" in t and "Protocolo" not in t and "Ferrugem" not in t
    pg.click("[data-v=wait]"); assert "Ferrugem" in pg.inner_text("#list") and pg.locator(".er").count()==1; pg.click("[data-v=done]"); shot(); t=pg.inner_text("#hlist"); assert "O Farol de Vidro" in t and "Meia-Volta" in t and "Cidade" not in t and pg.is_visible("#find") and not pg.locator("[data-h=ktv]").count()
    pg.click("[data-h=fnorate]"); assert pg.locator("#hlist .er").count()==1; pg.click("[data-v=can]"); assert pg.is_hidden("#seen"); pg.click("[data-lay=svc]")
    pg.click("[data-area=seen]"); shot(); t=pg.inner_text("#hlist"); assert t.index("O Farol de Vidro")<t.index("Meia-Volta") and "Assistindo" in t and pg.is_hidden("#find")
    pg.click("[data-h=ffilm]") if pg.locator("[data-h=ffilm]").count() else pg.click("[data-h=kfilm]"); assert pg.locator("#hlist .er").count()==2; pg.click("[data-h=fnorate]"); assert "Meia-Volta" in pg.inner_text("#hlist") and pg.locator("#hlist .er").count()==1
    pg.click("[data-h=k]"); pg.click("[data-h=s]"); assert pg.inner_text("#hlist .mo >> nth=0")=="Nota 10"; pg.click("[data-h=s]"); pg.fill("#hq","submersa"); assert pg.locator("#hlist .er").count()==1; pg.fill("#hq","")
    pg.go_back(); assert pg.is_visible("#tabs") and pg.get_attribute("[data-area=tv]","aria-pressed")=="true"
    assert pg.locator("#theme svg").count()==1; assert "[native code]" in pg.evaluate("String(window.open)"), "o login precisa do window.open do navegador"; shot()
    pg.click("[data-svc=Netflix]"); shot(); assert pg.inner_text("#dpos")=="1 de 2"; assert pg.evaluate("getComputedStyle(document.querySelector('#foot .alt')).backgroundColor")!="rgb(255, 255, 255)"
    bx=pg.locator("#stage").bounding_box(); y=bx["y"]+bx["height"]/2
    pg.mouse.move(300,y); pg.mouse.down(); pg.mouse.move(200,y,steps=4); pg.mouse.move(100,y,steps=4); pg.mouse.up(); assert pg.inner_text("#dpos")=="2 de 2"
    assert not pg.locator("dialog[open]").count(), "arrastar não pode abrir detalhes"
    pg.keyboard.press("ArrowLeft"); assert pg.inner_text("#dpos")=="1 de 2"
    pg.click("#foot [data-mark]"); pg.click("#foot [data-mark]"); shot(); pg.click("[data-g='9']"); pg.click("#keep"); pg.wait_for_selector("dialog",state="hidden"); assert "nota 9" in pg.inner_text("#foot")
    pg.go_back(); assert pg.is_hidden("#deck")
    pg.click("[data-go=news]"); shot(); assert pg.locator("#nlist .g").count()==3; pg.click("#news [data-back]"); pg.wait_for_selector("#news",state="hidden")
    # conectar
    pg.wait_for_timeout(200); pg.click("#go"); shot(); pg.fill("#k1","cid"); pg.fill("#k2","tk"); pg.click("#conn"); pg.wait_for_selector(".code"); shot(); synced()
    assert "HBO Max" in pg.inner_text("#list") and "canal" not in pg.inner_text("#list").lower()
    pg.click("[data-v=plantowatch]"); assert "Sem streaming" in pg.inner_text("#list"); pg.click("[data-area=film]"); pg.click("[data-v=done]"); pg.wait_for_selector("#hlist .er"); assert pg.locator("#hlist .er").count()==2; pg.click("[data-v=can]"); t=pg.inner_text("#list"); assert "Canal Prime Video" in t; shot(); pg.click("[data-area=tv]")
    assert not pg.locator("#newsrow .nw").count(), "primeira leitura não gera novidade"
    pg.wait_for_function("!document.querySelector('img')") # imagem que falha não pode ficar na tela
    # por episódio, dados reais: datas do Simkl (T2 E4..E10 + T3 E1..E2 = 9)
    pg.click("[data-v=watching]"); pg.click("[data-lay=ep]"); t=pg.inner_text(".er"); assert "T2 E4" in t and "9 para ver" in t and "HBO Max" in t and ("Último lançado: hoje" in t or "Último lançado: ontem" in t), t
    shot(); pg.reload(); assert pg.locator(".er").count()==1; pg.click("[data-lay=svc]")
    # em dia: séries sem episódio pendente, as com data primeiro
    pg.click("[data-v=watching]"); assert "Com Data" not in pg.inner_text("#list") and "1 título" in pg.inner_text("#list")
    pg.click("[data-v=ok]"); shot(); g=pg.locator("#list .g").all_inner_texts(); assert [x.split("\n")[-2] for x in g]==["Com Data","Sem Data","Encerrada"], g
    assert "T3 E1: amanhã" in g[0] and "Sem data anunciada" in g[1] and "Série encerrada" in g[2]
    pg.click("#list .g button"); assert "Você está em dia" in pg.inner_text("#body") and not pg.locator("#body [data-mark]").count()
    pg.wait_for_selector("#eps .ep"); t=pg.inner_text("#eps"); assert pg.locator("#eps .ep").count()==2 and "T3 E1" in t and "Estreia: amanhã" in t; pg.click("#close")
    # próximos episódios: série pelo TMDB, a partir do próximo não visto; anime pelo Simkl, sem especiais
    pg.click("[data-v=watching]"); pg.click("[data-svc='HBO Max']"); pg.click("#stage .k"); pg.wait_for_selector("#rt"); t=pg.inner_text("#sc"); assert "9,1" in t and "9,2" in t and "votos" in t, t
    pg.click("#rt"); pg.fill("#k3","ruim"); pg.click("#conn"); pg.wait_for_function("document.getElementById('err').textContent.includes('OMDb')"); assert not stored("keys").get("omdb")
    pg.fill("#k3","om"); pg.click("#conn"); pg.wait_for_selector("#dlg",state="hidden"); synced(); assert stored("keys")["omdb"]=="om"
    pg.click("#stage .k"); pg.wait_for_function("document.getElementById('sc').textContent.includes('91%')"); assert pg.get_attribute("#sc a","href")=="https://www.imdb.com/title/tt10/"
    # elenco, criação, ficha técnica e prêmios, com uma só consulta ao Simkl por título
    pg.wait_for_selector("#tech dl"); t=pg.inner_text("#cast"); assert "Criação: Cria" in t and t.index("Muito")<t.index("Pouco"), t
    t=pg.inner_text("#tech"); assert "Livre" in t and "3 temporadas, 28 episódios" in t and "Em andamento" in t and "Dirige" in t and "HBO" in t and pg.inner_text("#orig")=="Título original: 원제 (Show <b>A)", t
    pg.wait_for_selector("#aw .win"); t=pg.inner_text("#aw"); assert "Venceu 2 Emmys" in t and "24 prêmios e 1 indicação no total" in t and pg.get_attribute("#aw a","href").endswith("/tt10/awards/"), t
    pg.wait_for_selector("#eps .ep"); t=pg.inner_text("#eps"); assert t.startswith("7 já lançados, 2 por vir") and "T2 E3" not in t and "T2 E4" in t and "Nome <i>" in t and pg.locator("#eps .ep").count()==5, t
    shot(); pg.click("#more"); t=pg.inner_text("#eps"); assert pg.locator("#eps .ep").count()==9 and "T3 E2" in t and "Sem data" in t and "Episódio 1" not in t; pg.click("#close"); pg.click("#deck [data-back]"); pg.wait_for_selector("#deck",state="hidden")
    pg.click("[data-v=plantowatch]"); pg.click("[data-svc='-']"); pg.click("#stage .k"); pg.wait_for_selector("#eps .ep"); pg.wait_for_function("document.getElementById('sc').textContent.includes('MyAnimeList')"); assert "8,6" in pg.inner_text("#sc") and "Sem nota" in pg.inner_text("#sc"); t=pg.inner_text("#eps"); assert "Anime um" in t and "Extra" not in t and "Sem data" in t; pg.click("#close"); pg.click("#deck [data-back]"); pg.wait_for_selector("#deck",state="hidden"); pg.click("[data-v=ok]")
    # dados salvos pela versão anterior, sem a data: completa sozinho ao abrir
    pg.evaluate("()=>{const i=JSON.parse(localStorage['op.info']);for(const k in i){delete i[k].nx;delete i[k].up}localStorage['op.info']=JSON.stringify(i)}"); pg.reload(); pg.click("[data-v=ok]"); pg.wait_for_function("document.getElementById('list').textContent.includes('amanhã')"); synced()
    # visto + nota gravados no Simkl
    pg.click("[data-v=watching]"); pg.click("[data-svc='HBO Max']"); assert "Série <i>A" in pg.inner_text("#foot")
    pg.click("#foot [data-mark]"); assert not posts("/sync/history"); pg.click("#foot [data-mark]"); pg.wait_for_selector(".ns"); assert "T2 E4 visto" in pg.inner_text("#body"); assert pg.is_disabled("#keep")
    pg.click("[data-g='8']"); pg.click("#keep"); toast("Nota 8 salva")
    assert posts("/sync/history")==[{"shows":[{"ids":{"simkl":10},"seasons":[{"number":2,"episodes":[{"number":4}]}]}]}]
    assert posts("/sync/ratings")==[{"shows":[{"rating":8,"ids":{"simkl":10}}]}]
    pg.wait_for_function("document.getElementById('foot').textContent.includes('T2 E5')"); assert "nota 8" in pg.inner_text("#foot"); assert not pg.locator("dialog[open]").count()
    pg.click("#stage .k"); shot(); pg.click("#close"); pg.click("#deck [data-back]")
    # busca: em alta, já visto, já na lista, adicionar, falha e desfazer
    pg.click("#find"); pg.wait_for_selector("text=Em Alta"); assert "Pessoa" not in pg.inner_text("#sres")
    pg.fill("#q","fil"); pg.wait_for_selector("text=Adicionar à lista"); shot(); t=pg.inner_text("#sres"); assert "Já visto" in t and "Na minha lista" in t and pg.locator("[data-add]").count()==2
    pg.click("[data-add='1']"); toast("já viu"); assert not posts("add-to-list")
    st["nf"]=True; pg.click("[data-add='0']"); toast("não reconheceu"); st["nf"]=False
    pg.click("[data-res='0']"); pg.wait_for_selector("#want"); assert "MUBI" in pg.inner_text("#body")
    pg.wait_for_selector("#tech dl"); t=pg.inner_text("#cast"); assert "Direção: Dira" in t and t.index("Um <i>")<t.index("Dois"), t
    t=pg.inner_text("#tech").replace("\u00a0"," "); assert "14 anos" in t and "2h 5min" in t and "3 de maio de 2026" in t and "Estados Unidos" in t and pg.inner_text("#orig")=="Título original: New <x>" and "US$ 500 mi" in t and "Orçamento" not in t and "Rota" in t, t
    # trailer: oficial em português; sem oficial, o do Simkl; sem nenhum, busca no YouTube
    tr=lambda t:pg.wait_for_function("t=>document.getElementById('tr')?.textContent.trim()===t",arg=t); href=lambda:pg.get_attribute("#tr","href")
    tr("Ver trailer oficial em português"); assert href().endswith("v=trailerPT1"); pg.wait_for_function("(()=>{const r=document.getElementById('dlg').getBoundingClientRect();return r.top===0&&r.height===innerHeight&&r.width===innerWidth})()"); shot() # ficha em tela cheia
    for vid,t,end in(([{"site":"YouTube","key":"trailerEN1","iso_639_1":"en","official":True,"type":"Trailer"}],"Ver trailer oficial","v=trailerEN1"),([],"Ver trailer","v=simkltrail")):
        st["vid"]=vid; pg.click("#close"); pg.click("[data-res='0']"); tr(t); assert href().endswith(end), href()
    st["notr"]=True; pg.reload(); pg.click("#find") if pg.is_visible("#find") else None; pg.fill("#q","fil"); pg.wait_for_selector("text=Adicionar à lista"); pg.click("[data-res='0']"); tr("Buscar trailer no YouTube"); assert "/results?search_query=" in href()
    pg.click("#want"); toast("Adicionado"); pg.wait_for_function("JSON.parse(localStorage.getItem('op.items')).some(i=>i.id===40)")
    assert posts("add-to-list")[-1]=={"movies":[{"to":"plantowatch","title":"Novo <b>Filme","year":2026,"ids":{"tmdb":"400"}}]}
    pg.click("#close") if pg.locator("dialog[open]").count() else None
    pg.click("#search [data-back]"); pg.wait_for_selector("#search",state="hidden"); pg.click("[data-area=film]"); pg.wait_for_selector("[data-svc=MUBI]"); pg.click("[data-svc=MUBI]"); pg.click("#foot [data-id]"); pg.click("#drop"); assert not posts("history/remove"); pg.click("#drop"); toast("Retirado")
    assert posts("history/remove")==[{"movies":[{"ids":{"simkl":40}}]}]; pg.wait_for_selector("#deck",state="hidden"); pg.wait_for_timeout(1500)
    pg.click("[data-area=tv]")
    # em alta: ranking sem repetidos, onde assistir, filtro dos meus serviços, status e adicionar
    pg.click("[data-area=film]"); pg.click("[data-v=trend]"); pg.wait_for_function("document.querySelectorAll('#list .er').length===3&&document.querySelectorAll('#list .pl.no').length===2&&document.getElementById('list').textContent.includes('Sem streaming')"); t=pg.locator("#list .er").all_inner_texts()
    assert "1. Sucesso <b>" in t[0] and "Ação" in t[0] and "Netflix" in t[0] and "Já visto" in t[1] and "3. Cinema" in t[2] and "Sem streaming no Brasil" in t[2], t
    pg.click("[data-tm=new]"); t=pg.inner_text("#list"); assert pg.locator("#list .er").count()==2 and "Já visto" not in t and "1. Sucesso" in t and "3. Cinema" in t, t
    shot(); pg.click("[data-tm=mine]"); assert pg.locator("#list .er").count()==1; k=len(posts("add-to-list")); pg.click("[data-tadd='601']"); toast("Adicionado aos seus filmes"); assert posts("add-to-list")[k:][0]["movies"][0]["ids"]=={"tmdb":"601"}
    pg.wait_for_timeout(1500); k=len([l for l in log if "/trending/movie" in l[1]]); pg.click("[data-v=can]"); pg.click("[data-v=trend]"); pg.wait_for_timeout(300); assert len([l for l in log if "/trending/movie" in l[1]])==k==5, "ranking guardado por 12 horas"
    assert "1. Sucesso" in pg.inner_text("#list"), "recém-adicionado continua à vista"
    pg.reload(); pg.click("[data-v=trend]"); assert "Já visto" not in pg.inner_text("#list") and pg.get_attribute("[data-tm=new]","aria-pressed")=="true"; pg.click("[data-tm=mine]"); pg.click("[data-tres='602']"); pg.wait_for_selector("#want"); pg.click("#close"); pg.click("[data-area=tv]"); pg.click("[data-v=trend]"); pg.wait_for_selector("[data-tm=new]"); pg.click("[data-tm=new]"); pg.wait_for_selector("#list .er"); assert "Assistindo" in pg.inner_text("#list"); pg.click("[data-v=watching]")
    # ano de lançamento: filtra, combina com os outros e fica salvo
    pg.click("[data-area=film]"); pg.click("[data-v=trend]"); pg.select_option("#tage","3"); t=pg.inner_text("#tl"); assert "Feito" not in t and "Cinema" in t and "2 títulos entre os 3 filmes" in pg.inner_text("#tn"), t; shot()
    pg.click("[data-area=tv]"); pg.click("[data-v=trend]"); pg.wait_for_selector("#tl .er"); t=pg.inner_text("#tl"); assert "Futura" in t and "Nova" not in t and pg.input_value("#tage")=="3", t
    pg.reload(); pg.click("[data-v=trend]"); assert pg.input_value("#tage")=="3" and "Nova" not in pg.inner_text("#tl"); pg.select_option("#tage",""); assert "Nova" in pg.inner_text("#tl")
    # agenda: por dia, junta episódios do mesmo dia, usa o TMDB quando o Simkl não tem data, ignora o que já passou
    pg.click("[data-area=tv]"); pg.click("[data-v=cal]"); pg.wait_for_selector("#list .mo"); t=pg.inner_text("#list"); assert "T2 E1 a E2" in t and "2 episódios" in t and "Estreia da temporada" in t and "T1 E8" not in t and re.search("T3 E2 a E3|T3 E3",t) and "Amanhã" in t and t.index("Amanhã")<t.index("T2 E1 a E2"), t; shot()
    pg.click("#list [data-id='50']"); pg.wait_for_selector("#body h2"); pg.click("#close"); pg.click("[data-v=trend]")
    # em progresso: pausas do Simkl (sem as já vistas), marcar à mão, mudar, retirar, desfazer e terminar
    R=lambda:len([l for l in log if l[1].endswith("/sync/playback")]); r0=R(); st["pb"]="x"; st["act"]+=1; pg.click("#sync"); pg.wait_for_function("!document.getElementById('sync').classList.contains('busy')"); assert R()==r0+1
    pg.click("#sync"); pg.wait_for_function("!document.getElementById('sync').classList.contains('busy')"); assert R()==r0+1, "só relê quando muda"
    pg.click("[data-v=half]"); pg.wait_for_selector("#list .er"); t=pg.inner_text("#list"); assert pg.locator("#list .er").count()==1 and "T2 E%d"%st["ep"] in t and "Parou em" in t, t; shot()
    pg.click("[data-area=film]"); pg.click("[data-v=half]"); pg.wait_for_selector("#list .er"); t=pg.inner_text("#list"); assert pg.locator("#list .er").count()==1 and "Done" not in t and "Abriu" not in t, t; shot()
    pg.click("#list [data-hoff]"); toast("Retirado de Em progresso"); assert not pg.locator("#list .er").count(); pg.click("#toast button"); assert pg.locator("#list .er").count()==1
    pg.click("#list [data-half]"); pg.click("#stop"); pg.wait_for_selector("#rg"); pg.fill("#rg","70"); shot(); pg.click("#where4 [data-w=ok]"); toast("Guardado"); assert "Parou em" in pg.inner_text("#list")
    pg.click("#list [data-half]"); pg.click("#stop"); pg.click("#where4 [data-w=idk]"); assert "Começado, hoje" in pg.inner_text("#list")
    pg.reload(); pg.click("[data-area=film]"); pg.click("[data-v=half]"); assert "Começado, hoje" in pg.inner_text("#list"), "fica salvo e vale mais que a pausa antiga"
    pg.click("[data-v=trend]"); pg.wait_for_selector("[data-tres='602']"); pg.click("[data-tres='602']"); pg.wait_for_selector("#stop"); pg.click("#stop"); pg.click("#where4 [data-w=ok]"); pg.click("[data-v=half]"); assert pg.locator("#list .er").count()==2; assert not [l for l in log if "scrobble" in l[1] or (l[0]=="DELETE")]
    pg.click("#list .er >> nth=0 >> [data-half]"); pg.wait_for_selector("#stop"); pg.click("#stop"); pg.click("#where4 [data-w=off]"); toast("Retirado"); assert pg.locator("#list .er").count()==1
    k=len(posts("add-to-list")); pg.click("[data-area=tv]"); pg.click("[data-v=trend]"); pg.click("[data-tres='777']"); pg.click("#begin"); toast("Para ver"); assert posts("add-to-list")[k:]==[{"shows":[{"to":"watching","ids":{"tmdb":"777"}}]}]
    pg.evaluate("for(const k of ['prog','plays'])localStorage.removeItem('op.'+k)"); pg.reload(); pg.click("[data-v=trend]")
    # se você gosta disso: onde passa, abre a sugestão, volta; o recusado some
    pg.click("[data-tres='100']"); pg.wait_for_selector("#like button"); pg.locator("#like").scroll_into_view_if_needed(); pg.wait_for_function("document.getElementById('like').textContent.includes('Netflix')"); t=pg.inner_text("#like"); assert "Parecida <b>" in t and "Fora dos seus serviços" in t and "Assistindo" in t, t; shot()
    pg.click("#like [data-n='1']"); pg.wait_for_selector("#prev"); assert "Parecida" in pg.inner_text("#body h2"); shot(); pg.click("#prev"); pg.wait_for_selector("#like button"); assert not pg.locator("#prev").count() and "Série" in pg.inner_text("#body h2")
    pg.click("#like [data-n='0']"); pg.wait_for_selector("#nope"); pg.click("#nope"); toast("não vai mais"); pg.click("[data-tres='100']"); pg.wait_for_selector("#like button"); assert "Nova" not in pg.inner_text("#like") and not pg.locator("#prev").count(); pg.click("#close"); pg.evaluate("localStorage.removeItem('op.nope')"); pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("[data-tno='777']")
    # não tenho interesse: esconde, desfaz, continua na busca por nome e volta por Ajustes; nada vai ao Simkl
    k=len([l for l in log if l[0]=="POST"]); pg.click("[data-tno='777']"); toast("Nova não vai mais aparecer"); assert "Nova" not in pg.inner_text("#tl"); shot(); pg.click("#toast button"); assert "Nova" in pg.inner_text("#tl")
    assert not pg.locator("[data-tno='100']").count(), "título da lista não tem o botão"; pg.click("[data-tres='777']"); pg.click("#nope"); toast("não vai mais"); pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("#tl .er"); assert "Nova" not in pg.inner_text("#tl")
    pg.click("#cfg"); pg.click("#body details summary"); shot(); pg.click("[data-yes='tv:777']"); pg.click("#close"); assert "Nova" in pg.inner_text("#tl") and stored("nope")["tv:777"]["on"]==0 and len([l for l in log if l[0]=="POST"])==k
    # parecidos: 2 recusados não bastam; 3 escondem, com motivo; o da lista e o de outro gênero ficam; "Mostrar" vale para sempre
    st["like"]=True; no=lambda n:pg.evaluate("n=>{const o=JSON.parse(localStorage.getItem('op.nope')||'{}');for(let k=1;k<=n;k++)o['tv:300'+k]={t:'Ruim '+k,y:2020,at:k,on:1};localStorage.setItem('op.nope',JSON.stringify(o))}",n)
    no(2); pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("#tl .er"); pg.wait_for_timeout(700); assert "Futura" in pg.inner_text("#tl") and pg.is_hidden("#tsim")
    no(3); pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("#tsim:not([hidden])"); t=pg.inner_text("#tl"); assert "Futura" not in t and "Nova" in t and "Série <i>A" in t and "1 oculto" in pg.inner_text("#tsim"), t; shot()
    pg.click("[data-tsim]"); t=pg.inner_text("#tl"); assert pg.locator("#tl .er").count()==1 and "Parecido com Ruim 3, Ruim 2 e Ruim 1" in t, t; shot()
    pg.click("#cfg"); pg.click("#autono"); pg.click("#close"); assert "Futura" in pg.inner_text("#tl") and pg.is_hidden("#tsim"); pg.click("#cfg"); pg.click("#autono"); pg.click("#close"); assert "Futura" not in pg.inner_text("#tl")
    pg.click("[data-tsim]"); pg.click("[data-tyes='888']"); toast("voltou"); assert "Futura" in pg.inner_text("#tl") and pg.is_hidden("#tsim")
    # quem vê muito do mesmo tipo não perde nada: os parecidos da lista contam contra
    pg.evaluate("()=>{const g=k=>JSON.parse(localStorage.getItem('op.'+k)),o=g('nope'),t=g('taste');delete o['tv:888'];for(const k in t)if(!k.startsWith('tv:300'))t[k]={g:[10764,35],l:'en'};const p=g('past');for(let n=1;n<4;n++)p['x'+n]={id:'x'+n,title:'P'+n,type:'shows',film:false,status:'completed',st:'completed',year:2000,tmdb:'300'+(n+4),last:'2020-01-01T00:00:00Z',rated:'',added:'',seen:1,total:1,rate:0,lw:'',next:null,n:'',k:''},t['tv:300'+(n+4)]={g:[10764,35],l:'en'};localStorage.setItem('op.past',JSON.stringify(p));localStorage.setItem('op.nope',JSON.stringify(o));localStorage.setItem('op.taste',JSON.stringify(t))}")
    pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("#tl .er"); pg.wait_for_timeout(700); assert "Futura" in pg.inner_text("#tl") and pg.is_hidden("#tsim")
    pg.evaluate("()=>{const p=JSON.parse(localStorage.getItem('op.past'));for(const k in p)if(k[0]=='x')delete p[k];localStorage.setItem('op.past',JSON.stringify(p));localStorage.setItem('op.nope','{}')}"); pg.reload(); pg.click("[data-v=trend]"); pg.wait_for_selector("#tl .er")
    # marcar como visto o que não está na lista: filme e série inteira, com confirmação, erro e pedido de nota
    hist=lambda:[x for x in posts("/sync/history") if '"completed"' in json.dumps(x)]
    pg.click("[data-area=film]"); pg.click("[data-v=trend]"); pg.click("[data-tres='602']"); pg.wait_for_selector("#all"); pg.click("#all"); pg.click("[data-w=x]"); pg.click("#all"); assert not hist() and "episódios" not in pg.inner_text("#when")
    st["nf"]=True; pg.click("[data-w='']"); toast("não reconheceu"); assert pg.is_enabled("#all"); st["nf"]=False
    pg.click("#all"); pg.click("[data-w^='1970']"); pg.wait_for_selector(".ns"); assert "Cinema" in pg.inner_text("#body") and hist()[-1]=={"movies":[{"title":"Cinema","year":2026,"ids":{"tmdb":"602"},"status":"completed","watched_at":"1970-01-01T00:00:01Z"}]}, hist()
    k=len(posts("/sync/ratings")); pg.click("[data-g='8']"); pg.click("#keep"); toast("Nota 8"); assert posts("/sync/ratings")[k:]==[{"movies":[{"rating":8,"ids":{"simkl":900}}]}]
    pg.wait_for_timeout(500); assert not pg.evaluate("document.getElementById('dlg').open"), "nota pedida uma vez só"; pg.click("[data-v=done]"); t=pg.inner_text("#hlist"); assert "Há muito tempo" in t and "Visto: há muito tempo" in t and "1970" not in t, t; assert any(x["title"]=="Cinema" for x in stored("past").values())
    k=len(hist()); pg.click("[data-area=tv]"); pg.click("[data-v=trend]"); pg.click("[data-tres='777']"); pg.wait_for_selector("#all"); pg.click("#all"); assert "todos os episódios" in pg.inner_text("#when") and len(hist())==k; shot(); pg.click("[data-w='']"); pg.wait_for_selector(".ns")
    assert hist()[-1]=={"shows":[{"title":"New Show","year":2020,"ids":{"tmdb":"777"},"status":"completed"}]}; pg.click("#later")
    pg.click("[data-tres='888']"); pg.wait_for_selector("#all"); pg.click("#all"); pg.click("[data-w='']"); toast("ainda não estreou"); pg.click("#close")
    # série da lista: o botão do episódio e o da série inteira; concluído não tem botão; filme abandonado tem
    pg.click("[data-tres='100']"); pg.wait_for_selector("#all"); assert pg.locator("#body [data-mark]").count()==1 and "série toda" in pg.inner_text("#all"); pg.click("#close")
    st["whole"].append({"status":"dropped","movie":{"title":"Largado","year":2010,"ids":{"simkl":960,"tmdb":"5"}}}); st["act"]+=1; pg.click("[data-area=seen]"); pg.click("#sync"); pg.wait_for_timeout(1500); pg.click("[data-h=fdrop]"); pg.click("#hlist [data-id='960']"); pg.wait_for_selector("#all")
    pg.click("#close"); pg.click("[data-h=k]"); pg.click("#hlist [data-id='21']"); assert not pg.locator("#all").count(); pg.click("#close"); pg.click("[data-area=tv]"); pg.click("[data-v=watching]")
    # novidade: o filme entra em outro serviço
    st["film_on"]=["Netflix","Globoplay"]; pg.click("#cfg"); pg.click("#again"); synced(); pg.wait_for_selector("#newsrow .nw"); assert "Globoplay" in pg.inner_text("#newsrow"); shot()
    assert [x["s"] for x in stored("news")]==["Globoplay"]; pg.click("[data-go=news]"); assert "Globoplay, hoje" in pg.inner_text("#nlist"); pg.click("#news [data-back]")
    # já vi: dados reais, título em português, nota, desmarcar episódio (nunca a série inteira) e filme
    pg.click("[data-area=seen]"); pg.wait_for_selector("#hlist .er"); t=pg.inner_text("#hlist"); assert "Older" in t and "Novembro de 2026" in t and "Outubro de 2026" in t, t
    pg.click("[data-h=fnorate]"); assert "Older" not in pg.inner_text("#hlist"); pg.click("[data-h=k]"); shot()
    k=len(posts("/sync/ratings")); pg.click("[data-rate='21']"); pg.click("[data-g='7']"); pg.click("#keep"); toast("Nota 7"); assert posts("/sync/ratings")[k:]==[{"movies":[{"rating":7,"ids":{"simkl":21}}]}] and stored("past")["21"]["rate"]==7
    # episódios vistos: baixa a lista uma vez, guarda, e depois só pede o que mudou
    full=lambda:[l for l in log if "episode_watched_at" in l[2]]; pg.click("#hlist [data-id='10']"); assert not full(); pg.click("#showseen"); pg.wait_for_selector("#seps .ep"); t=pg.inner_text("#seps")
    assert "Temporada 2" in t and "T2 E4" in t and "Visto: 4 de nov." in t and "T1 E6" not in t and "sem data própria" in t, t
    pg.click("#seps summary >> nth=1"); assert "T1 E6" in pg.inner_text("#seps"); pg.wait_for_function("document.getElementById('seps').textContent.includes('Nome <i>')"); shot(); pg.click("#close")
    assert len(full())==1 and full()[0][1].endswith("/sync/all-items/shows/watching") and not [l for l in log if "/sync/watched" in l[1]]
    pg.reload(); pg.click("#hlist [data-id='10']"); pg.click("#showseen"); pg.wait_for_selector("#seps .ep"); assert len(full())==1; pg.click("#close")
    k=len(posts("history/remove")); pg.click("#hlist [data-id='10']"); pg.click("#undo"); assert len(posts("history/remove"))==k; pg.click("#undo"); toast("desmarcado")
    assert posts("history/remove")[k:]==[{"shows":[{"ids":{"simkl":10},"seasons":[{"number":2,"episodes":[{"number":4}]}]}]}]; pg.wait_for_timeout(1500); synced()
    pg.click("#hlist [data-id='10']"); pg.click("#showseen"); pg.wait_for_selector("#seps .ep"); assert "T2 E4" not in pg.inner_text("#seps") and "date_from" in full()[-1][2] and len(full())==2; pg.click("#close")
    pg.click("#hlist [data-id='21']"); pg.wait_for_timeout(500); pg.click("#undo"); pg.click("#undo"); toast("Retirado do seu hist"); assert posts("history/remove")[-1]=={"movies":[{"ids":{"simkl":21}}]}; pg.wait_for_timeout(1500); synced(); assert "21" not in stored("past")
    pg.click("[data-area=tv]")
    # visto direto no Simkl: o app pede a nota ao sincronizar
    st.update(last=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),ep=6); st["act"]+=1
    pg.click("#sync"); pg.wait_for_selector(".ns"); assert "Episódio visto" in pg.inner_text("#body"); pg.click("#later"); synced()
    # remoção, renovação do acesso, recarga sem chamadas, sair
    st.update(gone=True,rm="b",expire=True); st["act"]+=1; pg.click("#sync"); pg.wait_for_timeout(1200); synced(); assert all(i["id"]!=20 for i in stored("items"))
    assert sum("grant_type=refresh_token" in l[3] for l in log)==1
    k=len(log); pg.reload(); pg.wait_for_timeout(600); assert len([l for l in log[k:] if "simkl.com" in l[1]])==0
    # conta Google: sobe o que já existe, entra em outro aparelho sem chaves, renova só uma vez, troca de conta
    val=lambda u,f:json.loads(docs[u][f]["stringValue"])
    assert not docs; pg.evaluate("window.popupError='auth/popup-blocked'"); pg.click("#tip [data-login]"); toast("não abriu"); pg.evaluate("window.popupError=''"); pg.click("#tip [data-login]"); toast("Você entrou"); pg.wait_for_selector("#tip",state="hidden"); pg.wait_for_timeout(300)
    assert val("ana","keys")=={"simkl":"cid","tmdb":"tk","omdb":"om"} and val("ana","token")["access"]=="at2"
    c2=b.new_context(viewport={"width":390,"height":800}); p2=c2.new_page(); p2.on("pageerror",lambda e:errs.append(str(e)))
    c2.route(re.compile("^https://"),handle); c2.route("http://app.test/**",lambda r:r.fulfill(path=str(ROOT/(urlparse(r.request.url).path.strip("/") or "index.html"))))
    p2.goto("http://app.test/"); p2.screenshot(path=str(OUT/"login.png")); p2.click("#enter"); p2.wait_for_function("document.getElementById('stat').textContent.startsWith('Sincronizado')",timeout=15000)
    assert "HBO Max" in p2.inner_text("#list") and p2.is_hidden("#demo") and p2.evaluate("JSON.parse(localStorage.getItem('op.keys')).simkl")=="cid"
    docs["ana"]["token"]["stringValue"]=json.dumps({**val("ana","token"),"access":"at2-novo"}); st["only"]="at2-novo"; k=len(log); pg.click("#sync"); pg.wait_for_timeout(1500); synced()
    assert stored("token")["access"]=="at2-novo" and not [l for l in log[k:] if "/oauth2/token" in l[1]], "outro aparelho já renovou: usar o acesso da conta"
    docs["ana"]["nope"]={"stringValue":json.dumps({**val("ana","nope"),"movie:1":{"t":"Outro","y":2000,"at":9e12,"on":1}})}; pg.click("[data-area=tv]"); pg.click("[data-v=trend]"); pg.click("[data-tno='888']"); pg.wait_for_timeout(600)
    assert val("ana","nope")["tv:888"]["on"]==1 and val("ana","nope")["movie:1"]["on"]==1 and stored("nope")["movie:1"]["t"]=="Outro", "dois aparelhos não se apagam"; pg.click("[data-v=watching]")
    st["only"]=None; p2.click("#cfg"); p2.screenshot(path=str(OUT/"conta.png")); p2.click("#leave"); p2.wait_for_selector("#enter"); assert p2.evaluate("Object.keys(localStorage).filter(k=>/keys|token|items|uid/.test(k)).length")==0 and val("ana","token"), "sair limpa o aparelho e mantém a conta"
    p2.evaluate("window.who='bia'"); p2.click("#enter"); p2.wait_for_selector("#k1"); assert p2.input_value("#k1")=="" and "Falta só" in p2.inner_text("#body"); p2.screenshot(path=str(OUT/"chaves.png")); c2.close()
    # viu algo ontem?: some ao responder, vale para a conta toda, grava com a data de ontem e só pede nota no fim da temporada
    pg.click("[data-area=tv]"); pg.click("[data-v=watching]"); pg.wait_for_selector("#ask .ak"); t=pg.inner_text("#ask"); assert "Show" in t or "Série" in t, t; assert pg.is_disabled("[data-ya=save]")
    pg.click("[data-ya=none]"); toast("amanhã"); assert pg.is_hidden("#ask"); pg.click("#toast button"); pg.click("[data-v=ok]"); assert pg.is_hidden("#ask"); pg.click("[data-v=watching]")
    e0=st["ep"]; k=len(posts("/sync/history")); pg.click("[data-yk='10']"); assert "Marcar 1 episódio" in pg.inner_text("#ask"); pg.click("[data-yn='10'][data-by='1']"); assert f"T2 E{e0} a E{e0+1}" in pg.inner_text("#ask"), pg.inner_text("#ask"); shot()
    pg.click("[data-ya=save]"); toast("2 episódios marcados"); h=posts("/sync/history")[k:]; z=h[0]["shows"][0]; assert len(h)==1 and z["ids"]=={"simkl":10} and z["seasons"][0]["number"]==2 and [x["number"] for x in z["seasons"][0]["episodes"]]==[e0,e0+1], h
    ontem=(datetime.now()-timedelta(hours=5)).date()-timedelta(days=1); assert all(datetime.fromisoformat(x["watched_at"].replace("Z","+00:00")).astimezone().date()==ontem for x in z["seasons"][0]["episodes"]), z
    pg.wait_for_timeout(800); assert pg.is_hidden("#ask") and not pg.evaluate("document.getElementById('dlg').open") and val("ana","asked")==str(ontem+timedelta(days=1)); pg.reload(); pg.wait_for_selector("#list .er, #list .w"); pg.wait_for_timeout(800); assert pg.is_hidden("#ask")
    docs["ana"]["asked"]["stringValue"]='""'; pg.evaluate("localStorage.removeItem('op.asked')"); pg.reload(); pg.wait_for_selector("#ask .ak"); pg.click("[data-yk='10']")
    while " a E10" not in pg.inner_text("#ask") and "T2 E10" not in pg.inner_text("#ask"): pg.click("[data-yn='10'][data-by='1']")
    pg.click("[data-ya=save]"); pg.wait_for_selector(".ns"); assert "Temporada 2 terminada" in pg.inner_text("#body"); pg.click("#later")
    pg.click("#cfg"); shot(); pg.click("#out"); pg.wait_for_timeout(300); assert val("ana","token") is None and val("ana","keys")["simkl"]=="cid"; assert pg.inner_text("#stat")=="Demonstração"
    assert pg.evaluate("document.documentElement.scrollWidth")==390
    # tema: acompanha o celular até a pessoa escolher, e a escolha continua ao reabrir
    bg=lambda:pg.evaluate("getComputedStyle(document.body).backgroundColor"); W,K="rgb(255, 255, 255)","rgb(16, 16, 20)"
    pg.emulate_media(color_scheme="dark"); assert bg()==K; pg.click("#theme"); assert bg()==W; pg.reload(); assert bg()==W
    pg.click("#cfg"); assert pg.get_attribute("[data-theme-set=light]","aria-pressed")=="true"; pg.click("[data-theme-set=dark]"); pg.emulate_media(color_scheme="light"); assert bg()==K; pg.click("[data-theme-set='']"); assert bg()==W; pg.click("#close")
    assert all("client_id=cid&app-name=onde-passa" in l[2] for l in log if "simkl.com/sync" in l[1])
    for w,h,cs in((360,640,"dark"),(1100,800,"light")):
        pg.set_viewport_size({"width":w,"height":h}); pg.emulate_media(color_scheme=cs); shot(); pg.click("[data-v=watching]"); pg.click("[data-svc=Netflix]"); shot()
        assert pg.evaluate("document.documentElement.scrollWidth")==w; pg.go_back()
assert not errs, errs
print("OK")
