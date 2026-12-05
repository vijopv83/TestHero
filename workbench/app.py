"""Optional local UI adapter. All persistence and execution live in core.py."""
import sys,os,secrets
from fastapi import FastAPI,Request
from fastapi.responses import HTMLResponse,JSONResponse,FileResponse,Response
from fastapi.staticfiles import StaticFiles
import core as service
HERE=service.HERE
TOKEN=secrets.token_urlsafe(32)
app=FastAPI(title='TestHero Workbench',docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/static',StaticFiles(directory=HERE/'static'),name='static')
@app.exception_handler(service.CoreError)
async def core_error(request,exc):
    return JSONResponse({'detail':exc.detail},status_code=exc.status_code)
@app.middleware('http')
async def local_guard(request:Request,call_next):
    if request.headers.get('host','').split(':')[0] not in ('127.0.0.1','localhost','testserver'): return JSONResponse({'detail':'Local host only'},403)
    if request.method not in ('GET','HEAD') and request.headers.get('x-testhero-token')!=TOKEN: return JSONResponse({'detail':'Invalid local session token'},403)
    response=await call_next(request); response.headers['Cache-Control']='no-store'; response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='no-referrer'; response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response
@app.get('/',response_class=HTMLResponse)
def home(): return (HERE/'static'/'index.html').read_text().replace('__TOKEN__',TOKEN)

async def evidence_response(pid:str,rid:str,name:str):
    return FileResponse(service.evidence_file(pid,rid,name),filename=name,media_type='application/octet-stream')
app.add_api_route('/api/projects',service.projects,methods=['GET'])
app.add_api_route('/api/projects',service.create,methods=['POST'])
app.add_api_route('/api/projects/{pid}',service.get,methods=['GET'])
app.add_api_route('/api/projects/{pid}/configuration',service.config,methods=['PUT'])
app.add_api_route('/api/projects/{pid}/cases',service.cases,methods=['POST'])
app.add_api_route('/api/projects/{pid}/retire',service.retire,methods=['POST'])
app.add_api_route('/api/projects/{pid}/approve',service.approve,methods=['POST'])
app.add_api_route('/api/projects/{pid}/history',service.history,methods=['GET'])
app.add_api_route('/api/projects/{pid}/history/{hid}',service.historical,methods=['GET'])
app.add_api_route('/api/projects/{pid}/runs',service.run,methods=['POST'])
app.add_api_route('/api/projects/{pid}/runs',service.runs,methods=['GET'])
app.add_api_route('/api/projects/{pid}/runs/{rid}',service.run_detail,methods=['GET'])
app.add_api_route('/api/projects/{pid}/discovery',service.start_discovery,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery',service.discovery_list,methods=['GET'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}',service.discovery_detail,methods=['GET'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/candidate',service.candidate,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/analyse',service.analyse_discovery,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/workflow-draft',service.workflow_draft,methods=['POST'])
app.add_api_route('/api/projects/{pid}/approve-cases',service.approve_cases,methods=['POST'])
app.add_api_route('/api/projects/{pid}/ci-export',service.ci_export,methods=['GET'])
app.add_api_route('/api/projects/{pid}/manual-result',service.manual_result,methods=['POST'])
def report_response(pid:str,rid:str):
    return FileResponse(service.run_report_file(pid,rid),filename='testhero-run-'+rid+'.html',media_type='application/octet-stream')
app.add_api_route('/api/projects/{pid}/runs/{rid}/report',report_response,methods=['GET'])
@app.get('/api/projects/{pid}/quality-report')
def quality_report_response(pid:str,build:str,public:bool=False):
    from quality_report import collect,render
    try:content=render(collect(pid,build),public)
    except ValueError as exc:raise service.CoreError(422,str(exc))
    return Response(content,media_type='application/octet-stream',headers={'Content-Disposition':'attachment; filename="testhero-quality-report.html"'})
@app.get('/api/projects/{pid}/quality-config')
def quality_config(pid:str):
    s=service.get(pid)
    return {'budgets':s.get('quality_budgets',{}).get('rows',[]),'performance_observations':[{k:r.get(k) for k in ('build','screen_id','device','status','source')} for r in s.get('ui_lighthouse',[])]}
@app.post('/api/projects/{pid}/quality-budgets')
def quality_budgets(pid:str,b:dict):
    from quality_performance import configure
    if type(b.get('version')) is not int:raise service.CoreError(422,'Current project version required')
    try:return configure(pid,b.get('rows'),b.get('reviewer'),b.get('confirm'),expected_version=b['version'])
    except ValueError as exc:raise service.CoreError(422,str(exc))
@app.post('/api/projects/{pid}/quality-matrix')
def quality_matrix(pid:str,b:dict):
    from quality_cli import matrix
    try:return matrix(pid,b)
    except ValueError as exc:raise service.CoreError(422,str(exc))
@app.get('/api/quality-readiness')
def quality_readiness():
    from quality_readiness import inspect
    return inspect(False)

@app.get('/api/projects/{pid}/intelligence')
def intelligence_list(pid:str):
    import test_intelligence as ti
    return {"campaigns":ti.campaigns(pid),"batches":ti.batches(pid)}
@app.get('/api/projects/{pid}/intelligence/campaign/{cid}')
def intelligence_campaign(pid:str,cid:str):
    from test_intelligence import campaign_show
    return campaign_show(pid,cid)
@app.get('/api/projects/{pid}/intelligence/batch/{bid}')
def intelligence_batch(pid:str,bid:str):
    from test_intelligence import batch_show
    return batch_show(pid,bid)
@app.post('/api/projects/{pid}/intelligence/action')
def intelligence_action(pid:str,b:dict):
    import test_intelligence as ti
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Intelligence input required')
    try:
        if action=='inspect':return ti.inspect(pid,data.get('discovery'),b.get('confirm_private'))
        if action=='matrix':return ti.matrix(data['fields'],data['constraints'],data.get('limit',50))
        if action=='oracle':return {"expected":ti.expected(data['spec'],data['values']),"status":"PROPOSED"}
        if action=='campaign-preview':return ti.campaign_preview(pid,data)
        if action=='campaign-save':return ti.campaign_save(pid,data,b.get('token'),b.get('confirm'))
        if action=='reserve-branch':return ti.reserve_branch(pid,data['campaign'],data['reservation'],b.get('confirm'))
        if action=='resolve-branch':return ti.resolve_branch(pid,data['campaign'],data['fixture'],data['disposition'],b.get('confirm'))
        if action=='generate-preview':return ti.generate_preview(pid,data)
        if action=='generate-save':return ti.generate_save(pid,data,b.get('token'),b.get('confirm'))
        if action=='batch-review':return ti.batch_review(pid,data['batch'],data['review'],b.get('confirm'))
        if action=='export':return ti.export_batch(pid,data['batch'],b.get('confirm_private'))
        raise service.CoreError(422,'Unknown intelligence action; no execution, model or approval endpoint')
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as exc:raise service.CoreError(422,'Invalid intelligence input: '+type(exc).__name__)
@app.get('/api/projects/{pid}/exploration')
def exploration_list(pid:str):
    from auto_explore import listing
    return listing(pid)
@app.get('/api/projects/{pid}/exploration/{rid}')
def exploration_detail(pid:str,rid:str):
    from auto_explore import detail
    return detail(pid,rid)
@app.post('/api/projects/{pid}/exploration/action')
def exploration_action(pid:str,b:dict):
    import auto_explore as ex
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Exploration input required')
    try:
        if action=='preview':return ex.preview(pid,data.get('plan'))
        if action=='review':return ex.review(pid,data.get('run'),data.get('review'),b.get('confirm'))
        if action=='handoff':return ex.handoff(pid,data.get('run'),b.get('confirm_private'))
        raise service.CoreError(422,'Unknown exploration action; execution and recovery are operator-terminal only')
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise service.CoreError(422,'Invalid exploration input: '+type(exc).__name__)
@app.get('/api/projects/{pid}/dual')
def dual_threads(pid:str):
    from dual_agent import list_threads
    return list_threads(pid)
@app.get('/api/projects/{pid}/dual/{tid}')
def dual_show(pid:str,tid:str):
    from dual_agent import show
    return show(pid,tid)
@app.post('/api/projects/{pid}/dual/action')
def dual_start(pid:str,b:dict):
    from dual_agent import start
    try:return start(pid,b.get('data'),b.get('confirm'))
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise service.CoreError(422,'Invalid conversation input: '+type(exc).__name__)
@app.post('/api/projects/{pid}/dual/{tid}/action')
def dual_action(pid:str,tid:str,b:dict):
    import dual_agent as d
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Conversation action input required')
    try:
        if action=='message':return d.message(pid,tid,data,b.get('confirm'))
        if action=='checkpoint':return d.checkpoint(pid,tid,data.get('version'),b.get('confirm_private'))
        if action=='respond':return d.respond(pid,tid,data)
        if action=='review':return d.review_claim(pid,tid,data,b.get('confirm'))
        if action=='preview-design':return d.preview_design(pid,tid,data)
        if action=='save-design':return d.save_design(pid,tid,data,b.get('token'),b.get('confirm'))
        if action=='export-design':return d.export_design(pid,tid,data.get('design_id'),b.get('confirm_private'))
        raise service.CoreError(422,'Unknown conversation action; no browser or model invocation')
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise service.CoreError(422,'Invalid conversation input: '+type(exc).__name__)
@app.get('/api/projects/{pid}/observations')
def observation_sessions(pid:str):
    from observation import sessions
    return sessions(pid)
@app.get('/api/projects/{pid}/observations/journeys')
def observation_journeys(pid:str):
    from observation import journeys
    return journeys(pid)
@app.get('/api/projects/{pid}/observations/{sid}')
def observation_detail(pid:str,sid:str):
    from observation import detail
    return detail(pid,sid)
@app.post('/api/projects/{pid}/observations/action')
def observation_action(pid:str,b:dict):
    import observation as ob
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Observation action input required')
    try:
        if action=='preview':return ob.preview(pid,data.get('plan'))
        if action=='learn':return ob.learn(pid,data.get('session_ids'))
        if action=='compare':return ob.compare(pid,data.get('before'),data.get('after'))
        if action=='review':return ob.review(pid,data.get('review'),data.get('confirm'))
        if action=='journey':return ob.journey(pid,data.get('journey'),data.get('confirm'))
        if action=='handoff':
            if data.get('confirm_private') is not True:raise service.CoreError(422,'Confirm private handoff')
            return ob.handoff(pid,data.get('session_ids'))
        raise service.CoreError(422,'Unknown observation action; recording is operator-terminal only')
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise service.CoreError(422,'Invalid observation input: '+type(exc).__name__)
@app.get('/api/projects/{pid}/coverage')
def coverage_status(pid:str,build:str=None):
    from business_coverage import status
    return status(pid,build)
@app.get('/api/projects/{pid}/coverage/history')
def coverage_history(pid:str):
    from business_coverage import history
    return history(pid)
@app.get('/api/projects/{pid}/coverage/map')
def coverage_map(pid:str,revision:int=None):
    from business_coverage import show
    return show(pid,revision)
@app.get('/api/projects/{pid}/coverage/snapshot/{sid}')
def coverage_snapshot(pid:str,sid:str):
    from business_coverage import stored_snapshot
    return stored_snapshot(pid,sid)
@app.post('/api/projects/{pid}/coverage/action')
def coverage_action(pid:str,b:dict):
    import business_coverage as bc
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Coverage action input required')
    try:
        if action=='preview':return bc.preview(pid,data.get('document'))
        if action=='import':return bc.import_map(pid,data.get('document'),data.get('token'),data.get('confirm'))
        if action=='review':return bc.review(pid,data.get('review'),data.get('confirm'))
        if action=='dispose-gap':return bc.dispose_gap(pid,data.get('disposition'),data.get('confirm'))
        if action=='snapshot':return bc.snapshot(pid,data.get('build'),data.get('confirm'))
        raise service.CoreError(422,'Unknown coverage action')
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise service.CoreError(422,'Invalid coverage input: '+type(exc).__name__)
@app.get('/api/projects/{pid}/coverage/report')
def coverage_report(pid:str,build:str=None,snapshot:str=None,public:bool=False,confirm_private:bool=False):
    from business_coverage import status,stored_snapshot
    from coverage_report import render
    if not public and not confirm_private:raise service.CoreError(422,'Confirm private export')
    if build and snapshot:raise service.CoreError(422,'Choose snapshot or current build')
    return Response(render(stored_snapshot(pid,snapshot) if snapshot else status(pid,build),public),media_type='application/octet-stream',headers={'Content-Disposition':'attachment; filename="testhero-business-coverage.html"'})
@app.get('/api/projects/{pid}/releases')
def releases(pid:str):
    from qa_manager import list_releases
    return list_releases(pid)
@app.post('/api/projects/{pid}/releases')
def release_create(pid:str,b:dict):
    from qa_manager import create
    try:return create(pid,b)
    except (ValueError,TypeError,KeyError) as exc:raise service.CoreError(422,'Invalid release input: '+str(exc))
@app.get('/api/projects/{pid}/releases/{rid}/summary')
def release_summary(pid:str,rid:str):
    from qa_manager import report
    return report(pid,rid)
@app.get('/api/projects/{pid}/releases/{rid}/report')
def release_report(pid:str,rid:str,public:bool=False):
    from qa_manager import report
    from qa_release_report import render
    return Response(render(report(pid,rid),public),media_type='application/octet-stream',headers={'Content-Disposition':'attachment; filename="testhero-release-report.html"'})
@app.post('/api/projects/{pid}/releases/{rid}/action')
def release_action(pid:str,rid:str,b:dict):
    import qa_manager as m
    action=b.get('action');data=b.get('data')
    if not isinstance(data,dict):raise service.CoreError(422,'Reviewed action input required')
    try:
        if action=='cycle':return m.add_cycle(pid,rid,data)
        if action=='attach':return m.attach(pid,rid,data.get('cycle_id'),data)
        if action=='defect':return m.defect(pid,rid,data)
        if action=='transition':return m.transition(pid,rid,data.get('defect_id'),data)
        if action=='risk':return m.risk(pid,rid,data)
        if action=='gate':return m.gate(pid,rid,data)
        if action=='assess':return m.assess(pid,rid,data)
        if action=='supersede':return m.supersede(pid,rid,data.get('cycle_id'),data)
        if action=='review-instability':return m.review_instability(pid,rid,data)
        if action=='effort':return m.effort(pid,rid,data)
        if action=='bind-coverage':return m.bind_coverage(pid,rid,data)
        raise service.CoreError(422,'Unknown action')
    except (ValueError,TypeError,KeyError) as exc:raise service.CoreError(422,'Invalid action input: '+str(exc))
@app.get('/api/projects/{pid}/environment-groups')
def environment_groups(pid:str):
    from environments import groups,inspect
    service.get(pid);return [inspect(g['id']) for g in groups() if g['master_project']==pid]
@app.post('/api/projects/{pid}/environment-groups')
def environment_create(pid:str,b:dict):
    from environments import create_group
    return create_group(pid,b.get('reviewer'),b.get('confirm'))
@app.get('/api/projects/{pid}/environment-groups/{gid}/profile/{name}')
def environment_profile(pid:str,gid:str,name:str):
    from environments import inspect,profile_details
    if inspect(gid)['master_project']!=pid:raise service.CoreError(404,'Group not found')
    return profile_details(gid,name)
@app.post('/api/projects/{pid}/environment-groups/{gid}/action')
def environment_action(pid:str,gid:str,b:dict):
    import environments as e
    if e.inspect(gid)['master_project']!=pid:raise service.CoreError(404,'Group not found')
    token=b.get('review_token');name=b.get('name');reviewer=b.get('reviewer');confirm=b.get('confirm')
    if not isinstance(token,str) or not token:raise service.CoreError(422,'Review current environment group required')
    try:
        if b.get('action')=='set':return e.update_profile(gid,name,b.get('definition'),reviewer,confirm,b.get('clone_from'),expected_token=token)
        if b.get('action')=='sync':return e.sync(gid,name,reviewer,confirm,b.get('discard_local') is True,expected_token=token)
        if b.get('action')=='approve':return e.approve_profile(gid,name,reviewer,confirm,expected_token=token)
        raise service.CoreError(422,'Unknown environment action')
    except (ValueError,TypeError,KeyError) as exc:raise service.CoreError(422,'Invalid environment input: '+str(exc))
@app.post('/api/projects/{pid}/runs/{rid}/cancel')
def cancel_run(pid:str,rid:str,b:dict):
    return service.request_cancel(pid,rid,b.get('reviewer'),b.get('confirm'))

app.add_api_route('/api/projects/{pid}/runs/{rid}/evidence/{name}',evidence_response,methods=['GET'])
app.add_api_route('/api/oracle',service.calculate,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/codex-packet',service.codex_packet,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/codex-preview',service.codex_preview,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/codex-commit',service.codex_commit,methods=['POST'])
app.add_api_route('/api/projects/{pid}/discovery/{rid}/business-graph',service.business_graph,methods=['GET'])

# Compatibility for previous Python clients and tests that set app.DB or patch service functions.
service.app=app
service.TOKEN=TOKEN
service.home=home
if __name__=='__main__':
    import uvicorn
    # Never silently reset jobs that another terminal process may be executing.
    uvicorn.run(app,host='127.0.0.1',port=int(os.environ.get('TESTHERO_PORT','8000')))
else:
    sys.modules[__name__]=service
