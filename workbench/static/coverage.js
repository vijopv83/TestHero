/* Business coverage view: canonical service is the only calculator.
   Local token, escaped data, explicit human confirmations, no external scripts. */
let coverageBuild='',coverageView='map',coverageProject=null;
async function renderCoverage(c,pid){
 const path='/projects/'+pid+'/coverage';
 if(coverageProject!==pid){coverageProject=pid;coverageBuild='';coverageView='map'}
 const qs=()=>coverageBuild?'?build='+encodeURIComponent(coverageBuild):'';
 const d=await api(path+qs());
 if(tab!=='coverage'||s?.id!==pid)return;
 const assessed=d.status!=='NOT ASSESSED';
 const current=()=>tab==='coverage'&&s?.id===pid;
 const action=(name,data)=>api(path+'/action','POST',{action:name,data});
 const done=async msg=>{if(current()){await renderCoverage(c,pid);notice(msg)}};
 const fmt=m=>m?.covered==null?'Not assessed':m.total===0?'0 applicable':m.covered+'/'+m.total+' ('+m.percent+'%)';
 const bool=v=>v==null?'Not assessed':v?'Covered':'Unresolved';
 const dec=(decision,reason='')=>({decision,reason});
 const views=['map','traceability','gaps','review','history'];
 c.innerHTML=title('Business coverage','Learn, map, design, review and measure known business scope. Coverage is not release approval.')+
 '<div class="panel"><div class="row"><label for="bcBuild">Evidence build</label><input id="bcBuild" value="'+e(coverageBuild)+'" placeholder="Optional exact build"><button id="bcLoad">Refresh</button><button id="bcImport" class="primary">Preview map import</button></div><p>'+e(assessed?d.assessment:d.status)+' · '+e(assessed?'Map revision '+d.revision:'Create a business map before assessing coverage')+'</p>'+
 (assessed?'<div class="tiles">'+['design','automation','execution','verified'].map(k=>tile(k+' obligations',fmt(d.metrics.obligations[k]))).join('')+'</div><p>Unknown scenarios: '+e(d.unknown_scenarios)+' · Excluded: '+e(d.excluded_scenarios)+' · Review current: '+e(d.scope_current)+'</p>':'')+
 '<div class="actions"><button id="bcPublic">Aggregate report</button><button id="bcPrivate">Private report</button>'+(assessed?'<button id="bcSnapshot">Save snapshot</button>':'')+'</div></div>'+
 '<div class="actions" role="group" aria-label="Coverage views">'+views.map(v=>'<button data-bc-view="'+v+'" '+(coverageView===v?'class="primary" aria-pressed="true"':'aria-pressed="false"')+'>'+e({map:'Business map',traceability:'Traceability',gaps:'Coverage gaps',review:'Review',history:'History'}[v])+'</button>').join('')+'</div><div id="bcDetail" class="panel"></div>';
 $('bcLoad').onclick=()=>{coverageBuild=val('bcBuild');renderCoverage(c,pid).catch(fail)};
 c.querySelectorAll('[data-bc-view]').forEach(b=>b.onclick=()=>{coverageView=b.dataset.bcView;renderCoverage(c,pid).catch(fail)});
 const confirmModal=(heading,ex,send)=>modal('<h2>'+e(heading)+'</h2><p>Review exact scope, evidence and decisions. No automatic approval. Do not enter secrets.</p>'+textField('Private JSON','bcJson',j(ex))+'<label><input id="bcConfirm" type="checkbox"> I reviewed and confirm this action</label>',async()=>{if(!current()||!$('bcConfirm').checked)throw Error('Current project and explicit human confirmation required');await send(parse('bcJson'));await done('Coverage record saved')},'Confirm');
 $('bcImport').onclick=()=>modal('<h2>Preview private business map</h2><p>Paste a complete schema v1 map. Preview validates; import only saves a draft.</p>'+textField('Map JSON','bcDoc','{}'),async()=>{if(!current())throw Error('Project changed');const doc=parse('bcDoc'),p=await action('preview',{document:doc});if(!current())return;const el=$('bcDetail');el.innerHTML='<h2>Draft preview</h2><pre class="bc-json">'+e(j(p))+'</pre><label><input id="bcImportConfirm" type="checkbox"> Confirm private draft import</label><button id="bcCommit">Import exact preview</button>';$('bcCommit').onclick=async()=>{try{if(!current()||!$('bcImportConfirm').checked)throw Error('Explicit confirmation required');await action('import',{document:doc,token:p.token,confirm:true});await done('Draft imported; human review required')}catch(err){fail(err)}}},'Preview');
 const report=pub=>{const args=new URLSearchParams();if(coverageBuild)args.set('build',coverageBuild);if(pub)args.set('public','true');else args.set('confirm_private','true');const a=document.createElement('a');a.href='/api'+path+'/report?'+args.toString();a.click()};
 $('bcPublic').onclick=()=>report(true);$('bcPrivate').onclick=()=>{if(window.confirm('Download private project coverage and evidence references?'))report(false)};
 if(assessed)$('bcSnapshot').onclick=()=>confirmModal('Save immutable coverage snapshot',{build:coverageBuild||null},b=>action('snapshot',{build:b.build,confirm:true}));
 const el=$('bcDetail');
 if(coverageView==='history'){
   const h=await api(path+'/history');if(!current()||coverageView!=='history')return;
   el.innerHTML='<h2>Map revisions</h2>'+table(['Revision','Created'],h.maps.map(x=>[e(x.revision),e(x.created)]))+'<h2>Reviews</h2>'+table(['ID','Revision','Created'],h.reviews.map(x=>[e(x.id),e(x.revision),e(x.created)]))+'<h2>Snapshots</h2>'+table(['ID','Created','Details'],h.snapshots.map(x=>[e(x.id),e(x.created),'<button data-bc-snapshot="'+e(x.id)+'">Open</button>']))+'<h2>Gap dispositions</h2>'+table(['ID','Revision','Created'],h.gap_reviews.map(x=>[e(x.id),e(x.revision),e(x.created)]));
   el.querySelectorAll('[data-bc-snapshot]').forEach(b=>b.onclick=async()=>{try{const v=await api(path+'/snapshot/'+encodeURIComponent(b.dataset.bcSnapshot));if(!current())return;modal('<h2>Historical snapshot</h2><pre class="bc-json">'+e(j(v))+'</pre>',async()=>{},'Close')}catch(err){fail(err)}});return;
 }
 if(!assessed){el.innerHTML='<h2>No map yet</h2><p>Use the TestHero skill to learn the domain, derive scenarios independently, and prepare a map. Import the reviewed draft with Preview map import.</p>';return}
 if(coverageView==='map'){
   const by=new Map(d.hierarchy.map(x=>[x.id,x]));
   const tree=(parent)=>d.nodes.filter(x=>x.parent_id===parent).map(n=>'<li><details open><summary>'+e(n.title)+' · '+e(by.get(n.id)?.applicability||'unknown')+' · '+e(bool(by.get(n.id)?.design))+'</summary>'+(n.type==='use_case'?'<ul>'+d.scenarios.filter(x=>x.use_case_ids.includes(n.id)).map(x=>'<li><details><summary>'+e(x.title)+' · '+e(x.risk)+' · '+e(bool(x.design))+'</summary>'+table(['Obligation','Outcome','Status'],d.obligations.filter(o=>o.scenario_id===x.id).map(o=>[e(o.id),e(o.expected),e(o.status)]))+'</details></li>').join('')+'</ul>':'<ul>'+tree(n.id)+'</ul>')+'</details></li>').join('');
   el.innerHTML='<h2>Business hierarchy</h2><ul class="bc-tree">'+tree(null)+'</ul><h2>Coverage dimensions</h2>'+table(['Dimension','Value','Design','Automation','Executed','Verified'],Object.entries(d.dimensions).flatMap(([k,v])=>Object.entries(v).map(([label,m])=>[e(k),e(label),e(fmt(m.design)),e(fmt(m.automation)),e(fmt(m.execution)),e(fmt(m.verified))])));
 }else if(coverageView==='traceability'){
   el.innerHTML='<h2>Assertion traceability</h2><label for="bcFilter">Filter by case, scenario, obligation or status</label><input id="bcFilter"><div id="bcRows"></div><h2>Missing or unresolved obligations</h2>'+table(['ID','Scenario','Status','Missing components'],d.obligations.filter(x=>!x.design&&x.applicability!=='excluded').map(x=>[e(x.id),e(x.scenario_id),e(x.status),e(x.missing_components.join(', '))]));
   const renderRows=()=>{const q=val('bcFilter').toLowerCase();$('bcRows').innerHTML=table(['Obligation','Component','Case / revision','Assertion','Datasets','Review','Evidence'],d.mappings.filter(x=>(j(x)+' '+(d.obligations.find(o=>o.id===x.obligation_id)?.scenario_id||'')).toLowerCase().includes(q)).map(x=>[e(x.obligation_id),e(x.component),e(x.case_id+' / '+x.case_revision),e(x.assertion),e(j(x.datasets)),e(x.stale?'STALE':x.decision),e(x.attempts.map(a=>(a.run||'No run')+': '+a.status).join('; ')||'Not assessed')]))};$('bcFilter').oninput=renderRows;renderRows();
 }else if(coverageView==='gaps'){
   el.innerHTML='<h2>Risk-ranked coverage gaps</h2><p>Disposition does not waive a gap or change coverage credit.</p>'+table(['Risk','Type','ID','Detail','Owner / disposition','Action'],d.gaps.map(x=>[e(x.risk),e(x.type),e(x.id),e(x.detail),e((x.disposition?.owner||'Unassigned')+' / '+(x.disposition?.decision||'open')),'<button data-bc-gap="'+e(x.key)+'">Review</button>']));
   el.querySelectorAll('[data-bc-gap]').forEach(b=>b.onclick=()=>{const g=d.gaps.find(x=>x.key===b.dataset.bcGap);confirmModal('Review gap',{revision:d.revision,fingerprint:d.fingerprint,coverage_review_id:d.review_id,gap_key:g.key,previous_disposition_id:g.disposition?.id||null,reviewer:'',owner:'',decision:'planned',reason:''},x=>action('dispose-gap',{disposition:x,confirm:true}))});
 }else{
   const v=await api(path+'/map');if(!current()||coverageView!=='review')return;if(v.map.revision!==d.revision||(v.review?.id||null)!==d.review_id){await renderCoverage(c,pid);return}
   const doc=v.map.document, prior=v.review||{};
   const obj=(rows,field,def)=>Object.fromEntries(rows.map(x=>[x.id,prior[field]?.[x.id]||dec(def)]));
   const draft={revision:d.revision,fingerprint:d.fingerprint,previous_review_id:d.review_id,reviewer:'',scope_confirmed:false,scope_reason:'',scenarios:obj(doc.scenarios,'scenarios','unknown'),rules:obj(doc.rules,'rules','unverified'),oracles:obj(doc.obligations,'oracles','unconfirmed'),mappings:obj(doc.mappings,'mappings','partial'),exclusions:Object.fromEntries(Object.keys(doc.requirement_exclusions).map(k=>[k,prior.exclusions?.[k]||dec('rejected')]))};
   el.innerHTML='<h2>Human coverage review</h2><p>Review scope, applicability, rules, independent oracle and exact assertions. Existing decisions are not automatic approval.</p><button id="bcReview">Record reviewed decisions</button><button id="bcMapExport">Download private map</button><h3>Current review</h3><pre class="bc-json">'+e(j(v.review||{status:'No review'}))+'</pre>';
   $('bcReview').onclick=()=>confirmModal('Review exact map revision',draft,x=>action('review',{review:x,confirm:true}));
   $('bcMapExport').onclick=()=>{if(window.confirm('Download private map?'))download('testhero-business-map.json',doc)};
 }
}
