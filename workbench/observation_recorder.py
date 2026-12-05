"""Operator-only headed browser recorder. No replay, payloads, DOM values or model calls."""
import json
import os
import sys
import time
from collections import Counter
from urllib.parse import urlsplit
import core
import observation as ob
from auth_session import auth_mode,load_session,verify_session
from webqa import origin

# Only predefined semantic aliases leave the page. No text, values, arbitrary
# selectors, HTML, hrefs, keystrokes, screenshots, bodies, headers or cookies.
SCRIPT=r"""
(controls => {
  if (window.top !== window || window.__testheroObserverInstalled) return;
  window.__testheroObserverInstalled=true;
  for (const event of ['click','change','submit']) {
    document.addEventListener(event, ev => {
      if (!ev.isTrusted || !ev.target || !(ev.target instanceof Element)) return;
      const target=ev.target;
      if (target.closest('input[type=password],input[autocomplete*=password],input[autocomplete=one-time-code],input[autocomplete=username],input[type=hidden],[contenteditable=true]')) return;
      const matches=controls.filter(c => c.event===event && target.closest(c.selector));
      // No DOM-derived value or label is ever passed to Python.
      if (matches.length) window.__testheroObserve({event,ids:matches.map(c=>c.id)}).catch(()=>{});
      else window.__testheroObserve({event,ids:[]}).catch(()=>{});
    },true);
  }
})(CONTROL_JSON)
"""

def _origin(url):
    try:return origin(url)
    except (ValueError,TypeError):return None

def capture(pid,plan,token,confirm=False):
    if not sys.stdin.isatty():raise core.CoreError(422,"Operator terminal required for interactive observation")
    session=ob.begin(pid,plan,token,confirm)
    sid=session["id"];counts=Counter();buffer=[];total=0;identity=None;status="blocked";reason="setup_failed"
    tabs={};last={};armed=False;closing=False
    state=core.get(pid);_,account,app=ob.validate_plan(plan,state)
    target=origin(app["url"]);route_by_path={r["path"]:r["id"] for r in plan["routes"]}
    controls={r["id"]:r for r in plan["controls"]};endpoint={(r["method"],r["path"]):r["id"] for r in plan["endpoints"]}
    # Only the exact app origin is allowed, including resource requests.
    def count(key):
        counts[key]=min(counts[key]+1,1000000)
    def tab_id(page):
        if page not in tabs:
            if len(tabs)>=4:count("untracked_tab");return None
            tabs[page]=len(tabs)+1
        return tabs[page]
    def emit(event):
        nonlocal total
        if not armed or closing:return
        if total>=plan["max_events"]:count("dropped_event");return
        # Revalidate even untrusted exposed-binding calls against plan aliases.
        ob.validate_event(event,session)
        buffer.append(event);total+=1
    def route_for(page):
        if _origin(page.url)!=target:return None
        return route_by_path.get(urlsplit(page.url).path or "/")
    def observe_route(page):
        if not armed or closing:return None
        tid=tab_id(page);rid=route_for(page)
        if not tid:return None
        if not rid:
            if last.get(tid)!="unknown":count("unknown_route");last[tid]="unknown"
            return None
        if last.get(tid)!=rid:
            emit({"kind":"navigation","tab":tid,"route":rid});last[tid]=rid
        return tid,rid
    def receive(source,data):
        if not armed or closing:return
        try:
            page=source["page"];frame=source["frame"]
            if frame!=page.main_frame:count("unsupported_frame");return
            if _origin(frame.url)!=target:return
            route=observe_route(page)
            if not route:return
            if not isinstance(data,dict) or set(data)!={"event","ids"} or data["event"] not in ("click","change","submit") or not isinstance(data["ids"],list) or len(data["ids"])>300:
                count("dropped_event");return
            ids=[x for x in data["ids"] if isinstance(x,str) and x in controls and controls[x]["route"]==route[1] and controls[x]["event"]==data["event"]]
            if len(ids)!=1:count("unknown_control");return
            ctl=controls[ids[0]]
            emit({"kind":"action","tab":route[0],"route":route[1],"control":ctl["id"],"event":ctl["event"]})
            if plan["mode"]=="dual":
                print("Candidate checks for "+ctl["semantic"]+": "+", ".join(ob.SEMANTICS[ctl["semantic"]])+". Confirm independent expectations; no action taken.",flush=True)
        except Exception:count("dropped_event")
    def response(res):
        if not armed or closing:return
        try:
            if _origin(res.url)!=target:return
            request=res.request;eid=endpoint.get((request.method,urlsplit(res.url).path or "/"))
            if not eid:return
            frame=request.frame
            if frame!=frame.page.main_frame:count("unsupported_frame");return
            tid=tab_id(frame.page)
            if tid:
                bucket=str(res.status//100)+"xx"
                emit({"kind":"response","tab":tid,"endpoint":eid,"bucket":bucket if bucket in ob.BUCKETS else "other"})
        except Exception:count("dropped_event")
    def flush():
        while buffer:
            batch=buffer[:100]
            ob.append(pid,sid,batch)
            del buffer[:len(batch)]
    try:
        from playwright.sync_api import sync_playwright,expect
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=False,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
            try:
                ctx=browser.new_context(accept_downloads=False,service_workers="block",**load_session(account,app,origin))
                def guard(route):
                    if _origin(route.request.url)!=target:count("blocked_origin");route.abort()
                    else:route.continue_()
                ctx.route("**/*",guard)
                # WebSockets are unsupported by this observer; do not silently observe
                # messages or allow hidden out-of-scope socket traffic.
                ctx.route_web_socket("**/*",lambda ws:ws.close())
                page=ctx.new_page()
                if auth_mode(account)=="session":
                    verify_session(page,account,app,origin,expect);identity="verified_session"
                else:
                    page.goto(app["url"],wait_until="domcontentloaded",timeout=15000)
                    identity="anonymous" if auth_mode(account)=="anonymous" else "operator_attested"
                print("Observation OFF. Complete authorized synthetic sign-in if needed. No login events are recorded.",flush=True)
                if input("Confirm correct role, synthetic fixtures and start observation by typing ARM: ").strip()!="ARM":
                    reason="operator_stop";status="interrupted"
                    return ob.finish(pid,sid,status,reason,dict(counts),identity)
                if _origin(page.url)!=target:raise ValueError("Page outside approved app")
                # Validate project again before arming; no cross-profile equivalence.
                if core.scope_digest(core.get(pid)["project"])!=session["configuration_digest"]:raise ValueError("Configuration changed")
                ctx.expose_binding("__testheroObserve",receive)
                script=SCRIPT.replace("CONTROL_JSON",json.dumps(list(controls.values()),separators=(",",":")))
                ctx.add_init_script(script=script)
                ctx.on("response",response)
                armed=True
                for p in ctx.pages:
                    if _origin(p.url)==target:p.evaluate(script)
                print("Observation ON. Interact manually. Close browser or Ctrl+C to stop; time/event limits apply.",flush=True)
                end=time.monotonic()+plan["minutes"]*60
                status="completed";reason="time_limit"
                while time.monotonic()<end and total<plan["max_events"]:
                    pages=[p for p in ctx.pages if not p.is_closed()]
                    if not pages:reason="browser_closed";break
                    for p in pages:observe_route(p)
                    flush()
                    pages[0].wait_for_timeout(250)
                if total>=plan["max_events"]:reason="event_limit"
            except KeyboardInterrupt:
                status="completed" if armed else "interrupted";reason="operator_stop"
            except Exception:
                status="interrupted" if armed else "blocked";reason="capture_failed" if armed else "setup_failed"
            finally:
                closing=True;armed=False
                try:flush()
                except Exception:status="interrupted";reason="capture_failed"
                browser.close()
    except KeyboardInterrupt:
        status="interrupted";reason="operator_stop"
    except Exception:
        status="interrupted" if armed or total else "blocked";reason="capture_failed" if total else "setup_failed"
    # No unredacted exception messages are printed; interrupted sessions never become completed.
    return ob.finish(pid,sid,status,reason,dict(counts),identity)
