"""Native QA graph. Mapping is not execution evidence."""
from discovery import graph, stable_id

def build_graph(state,report):
    base=graph(report); nodes={x['id']:x for x in base['nodes']}; edges={}
    version=state['version']; snapshot=report.get('id','unknown')
    def node(key,kind,**attrs): nodes[key]={'id':key,'kind':kind,**attrs}
    def link(source,target,relation,confidence,**attrs):
        if source in nodes and target in nodes: edges[(source,target,relation)]={'source':source,'target':target,'relation':relation,'confidence':confidence,'discovery_id':snapshot,'project_version':version,**attrs}
    for x in base['edges']:link(x['source'],x['target'],x['relation'],x['confidence'])
    for a in state['project']['applications']:node('app:'+a['id'],'application',url=a['url'])
    for a in state['project']['accounts']:
        key='account:'+a['id']; role='role:'+stable_id(a['application'],a['role']);node(key,'account',role=a['role']);node(role,'role',title=a['role'],application=a['application']);link('app:'+a['application'],key,'configured_account','configured');link(role,key,'assigned_account','configured')
    for s in report['screens']:
        for c in s.get('controls',[]):
            if not c.get('selector'):continue
            key='control:'+stable_id(s['id'],c.get('frame_path',[]),c['selector']);node(key,'control',selector=c['selector'],frame_path=c.get('frame_path',[]),screen_id=s['id']);link('screen:'+s['id'],key,'observed_control','observed',fingerprint=s['fingerprint'])
    for h in report.get('hypotheses',[])+report.get('semantic_hypotheses',[]):
        key='hypothesis:'+h['id'];node(key,'hypothesis',title=h['title'],status='unconfirmed');link('screen:'+h['screen_id'],key,'suggests','inferred')
    for r in state['project']['requirements']:
        key='requirement:'+r['id'];node(key,'requirement',title=r['title'],revision=r['revision'],source=r.get('source'))
        for sid in r.get('screen_ids',[]):link('screen:'+sid,key,'supports_review','human_confirmed')
    for c in state['catalog']['cases']:
        key='test:'+c['id'];node(key,'test',title=c['title'],revision=c['revision'],status=c['status'])
        for rid,rev in c.get('requirements',{}).items():
            req=nodes.get('requirement:'+rid);link('requirement:'+rid,key,'covered_by','mapped_not_executed',mapped_revision=rev,stale=bool(req and req['revision']!=rev))
        for sid in c.get('screen_ids',[]):link('screen:'+sid,key,'test_mapping','mapped_not_executed')
    return {'schema_version':1,'project_version':version,'discovery_id':snapshot,'nodes':sorted(nodes.values(),key=lambda n:n['id']),'edges':sorted(edges.values(),key=lambda e:(e['source'],e['target'],e['relation'])),'gaps':{'pending':len(report.get('pending',[])),'issues':len(report.get('issues',[])),'unmapped_cases':sorted(c['id'] for c in state['catalog']['cases'] if c['status']=='active' and not c.get('screen_ids'))}}

def affected(graph,seeds):
    known={x['id']:x for x in graph['nodes']}; unknown=sorted(set(seeds)-known.keys()); visited=set(seeds)&known.keys(); queue=list(sorted(visited)); why={}
    allowed={'observed_control','supports_review','covered_by','test_mapping','configured_account','observed_access','contains','assigned_account'}
    while queue:
        current=queue.pop(0)
        for edge in graph['edges']:
            if edge['relation'] not in allowed:continue
            target=edge['target'] if edge['source']==current else None
            if edge['relation']=='observed_control':
                # A changed control maps back to the observed screen, not other unrelated pages.
                target=edge['source'] if edge['target']==current else None
            if target and target not in visited:visited.add(target);queue.append(target);why[target]=edge
    return {'selected_cases':sorted(k[5:] for k in visited if known[k]['kind']=='test' and known[k]['status']=='active'),'unknown_seeds':unknown,'paths':why,'unmapped_cases':graph['gaps']['unmapped_cases'],'warning':'Advisory selection; undiscovered dependencies require broader regression.'}
