"""Bounded native Chromium exploration. Exact plan only, no external model."""
import os
import sys
import time
from urllib.parse import urlsplit,urljoin
import core
import auto_explore as ex
from auth_session import load_session,verify_session,auth_mode
from webqa import origin
from discovery import observe_guided

class Blocked(Exception):pass

def _origin(url):
    try:return origin(url)
    except (ValueError,TypeError):return None

def run(pid,plan,token,confirm=False,confirm_writes=False,*,_synthetic_fixture=False):
    # Only human terminal entry point. Internal test fixture can invoke native service;
    # it is not a CLI flag, HTTP route or model tool.
    if not _synthetic_fixture and not sys.stdin.isatty():raise core.CoreError(422,"Human terminal required")
    r=ex.begin(pid,plan,token,confirm,confirm_writes);rid=r["id"]
    start=time.monotonic();deadline=start+plan["minutes"]*60
    status="blocked";reason="browser-error";history=[];pages={};guards={}
    actors={a["id"]:a for a in plan["actors"]};states={s["id"]:s for s in plan["states"]}
    s=core.get(pid);accounts={a["id"]:a for a in s["project"]["accounts"]};apps={a["id"]:a for a in s["project"]["applications"]}
    def check_time():
        if time.monotonic()>=deadline:raise Blocked("deadline")
    def navigate(page,target,path):
        check_time();res=page.goto(target+path,wait_until="domcontentloaded",timeout=8000)
        if _origin(page.url)!=target or urlsplit(page.url).path!=path or urlsplit(page.url).query or urlsplit(page.url).fragment or (res and res.status>=400):raise Blocked("browser-blocked")
    def match(page,state):
        if urlsplit(page.url).path!=state["path"] or urlsplit(page.url).query or urlsplit(page.url).fragment:return False
        for p in state["probes"]:
            loc=page.locator(p["selector"])
            if p["kind"]=="hidden":
                if loc.count()>1 or (loc.count()==1 and loc.is_visible()):return False
            elif loc.count()!=1 or not loc.is_visible():return False
            elif p["kind"] in ("text","reference"):
                expected=p["expected"] if p["kind"]=="text" else r["data"][p["expected"]]
                if loc.inner_text(timeout=3000).strip()!=expected:return False
        return True
    def observed(actor):
        page,target=pages[actor]
        if _origin(page.url)!=target:return []
        return [x["id"] for x in states.values() if x["actor"]==actor and match(page,x)]
    def settle(actor,expected):
        page,_=pages[actor];end=min(deadline,time.monotonic()+3.0);last=None;matches=[]
        while time.monotonic()<end:
            matches=observed(actor)
            if matches==[expected] and last==matches:return matches
            last=matches;page.wait_for_timeout(150)
        return matches
    def log(kind,action,expected,actor,writes=0,error=None):
        matches=[] if error else settle(actor,expected)
        if not error and any(v["blocked"] for v in guards.values()):error="unexpected-write";matches=[]
        outcome="blocked" if error else "ambiguous" if len(matches)>1 else "matched" if matches==[expected] else "mismatch"
        why=error or {"ambiguous":"ambiguous-state","matched":"predicate-match","mismatch":"predicate-mismatch"}[outcome]
        ev={"kind":kind,"action":action,"expected_state":expected,"observed_state":matches[0] if len(matches)==1 else None,"outcome":outcome,"reason":why,"writes":writes}
        history.append(ex.record(pid,rid,ev))
        if not history[-1]["context_current"]:raise core.CoreError(409,"Exploration context changed during observation")
        return outcome
    try:
        from playwright.sync_api import sync_playwright,expect
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
            try:
                for aid,a in actors.items():
                    check_time();ac=accounts[a["account"]];app=apps[ac["application"]];target=origin(app["url"])
                    guard={"path":None,"destination":None,"writes":0,"blocked":False};guards[aid]=guard
                    ctx=browser.new_context(accept_downloads=False,service_workers="block",**load_session(ac,app,origin))
                    def policy_for(g,t):
                        # Playwright supplies Request to handlers with multiple positional
                        # parameters. Capture the actor scope in a one-argument closure.
                        def policy(route):
                            request=route.request;u=urlsplit(request.url)
                            if _origin(request.url)==t and request.method in ("GET","HEAD","OPTIONS"):
                                route.continue_()
                            elif _origin(request.url)==t and request.method=="POST" and g["path"]==u.path and not u.query and not u.fragment and g["writes"]==0 and request.is_navigation_request() and request.frame==g["page"].main_frame:
                                # Intercept the authorized POST without automatic redirect/retry.
                                # A 303 to the reviewed destination may continue as a GET;
                                # never forward a 307/308 (or other unreviewed redirect).
                                g["writes"]=1
                                reply=None
                                try:
                                    reply=route.fetch(max_redirects=0,max_retries=0,timeout=8000)
                                    if 300<=reply.status<400:
                                        location=reply.headers.get("location","")
                                        redirect=urljoin(request.url,location)
                                        v=urlsplit(redirect)
                                        if reply.status!=303 or not location or _origin(redirect)!=t or v.path!=g["destination"] or v.query or v.fragment:
                                            g["blocked"]=True;route.fulfill(status=409,content_type="text/plain",body="Unreviewed synthetic redirect blocked")
                                            return
                                    route.fulfill(response=reply)
                                except Exception:
                                    g["blocked"]=True
                                    try:route.abort()
                                    except Exception:pass
                                finally:
                                    if reply is not None:reply.dispose()
                            else:g["blocked"]=True;route.abort()
                        return policy
                    ctx.route("**/*",policy_for(guard,target));ctx.route_web_socket("**/*",lambda ws:ws.close())
                    page=ctx.new_page();guard['page']=page;page.set_default_timeout(3000);pages[aid]=(page,target)
                    if auth_mode(ac)=="session":verify_session(page,ac,app,origin,expect)
                    navigate(page,target,a["identity_path"])
                    loc=page.locator(a["identity_selector"])
                    if loc.count()!=1 or not loc.is_visible() or loc.inner_text(timeout=3000).strip()!=a["identity_text"] or guard["blocked"]:raise Blocked("identity-failed")
                initial=states[plan["initial"]];actor=initial["actor"];page,target=pages[actor]
                navigate(page,target,initial["path"])
                if log("initial",None,initial["id"],actor,error="unexpected-write" if guards[actor]["blocked"] else None)!="matched":
                    reason="unexpected-state"
                else:
                    state=initial["id"];status="completed";reason="frontier-exhausted"
                    for _ in range(plan["max_steps"]):
                        if time.monotonic()>=deadline:reason="time-limit";break
                        action=ex.pick(r,history,state)
                        if not action:break
                        ex.start_transition(pid,rid,action["id"])
                        src,dst=states[state],states[action["to"]];aid=src["actor"];page,target=pages[aid];g=guards[aid]
                        dest=dst["actor"];error=None;g["writes"]=0
                        try:
                            check_time()
                            if observed(aid)!=[state] or g["blocked"]:raise Blocked("browser-blocked")
                            if action["kind"] in ("navigate","handoff"):
                                destpage,desttarget=pages[dest];navigate(destpage,desttarget,dst["path"])
                            elif action["kind"]=="inspect":
                                observe_guided(page,apps[accounts[actors[aid]["account"]]["application"]],accounts[actors[aid]["account"]],[action["selector"]],False)
                            else:
                                click=page.locator(action["selector"])
                                # Only one explicitly reviewed HTML form POST; no arbitrary JS,
                                # API requests, multi-write chains, destructive fixture cleanup or retries.
                                if click.count()!=1 or not click.is_visible() or not click.is_enabled():raise Blocked("browser-blocked")
                                info=click.evaluate("""e=>{const f=e.form;return f?{action:f.action,method:f.method,tag:e.tagName,type:e.type,override:e.hasAttribute('formaction')||e.hasAttribute('formmethod')}:null}""")
                                if not info or info["override"] or info["tag"] not in ("BUTTON","INPUT") or info["type"]!="submit" or info["method"].lower()!="post" or _origin(info["action"])!=target or urlsplit(info["action"]).path!=action["write_path"] or urlsplit(info["action"]).query:raise Blocked("browser-blocked")
                                for f in action["fills"]:
                                    loc=page.locator(f["selector"])
                                    if loc.count()!=1 or not loc.is_visible() or not loc.is_editable():raise Blocked("browser-blocked")
                                    safe=loc.evaluate("""(e,sel)=>e.form&&e.form===document.querySelector(sel).form&&e.tagName==='INPUT'&&['text','number'].includes(e.type)&&!e.autocomplete.match(/password|one-time-code|username/i)""",action["selector"])
                                    if not safe:raise Blocked("browser-blocked")
                                    loc.fill(r["data"][f["field"]])
                                if g["blocked"]:raise Blocked("unexpected-write")
                                g["path"]=action["write_path"];g["destination"]=dst["path"]
                                try:click.click(timeout=5000);page.wait_for_load_state("domcontentloaded",timeout=8000)
                                finally:g["path"]=None;g["destination"]=None
                                if g["writes"]!=1:raise Blocked("unexpected-write")
                            if any(v["blocked"] for v in guards.values()):raise Blocked("unexpected-write")
                        except Blocked as exc:error=str(exc)
                        except Exception:error="browser-blocked"
                        if log("transition",action["id"],dst["id"],dest,g["writes"],error)!="matched":
                            status="blocked";reason="unexpected-state";break
                        state=dst["id"]
                    else:reason="step-limit"
            finally:browser.close()
    except KeyboardInterrupt:status="interrupted";reason="operator-stop"
    except core.CoreError:status="interrupted";reason="scope-changed"
    except Exception:status="blocked";reason="browser-error"
    return ex.finish(pid,rid,status,reason)
