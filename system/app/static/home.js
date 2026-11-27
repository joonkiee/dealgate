(function(){
var TOKEN=window.DEALGATE_LOCAL.token, S=null, TAB='runs', OPENLOG=null, POLL=null, TH=null, LENSES=false, LOGSTATE={};
var TABS=['runs','discover','evaluate','thesis','settings','about'];
var THMODE=(function(){try{return localStorage.getItem('dealgate:thmode')||'simple';}catch(e){return 'simple';}})(), THNEW=false;
function setThMode(m){THMODE=m;try{localStorage.setItem('dealgate:thmode',m);}catch(e){}draw();}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function api(method,path,body){
  return fetch(path,{method:method,headers:{'Content-Type':'application/json','X-Dealgate-Token':TOKEN},body:body?JSON.stringify(body):undefined})
    .then(function(r){return r.json().then(function(j){if(!r.ok){var e=new Error(j.error||'request failed');e.data=j;throw e;}return j;});});}
function toast(msg){var el=document.getElementById('toast');el.textContent=msg;el.hidden=false;clearTimeout(toast._t);toast._t=setTimeout(function(){el.hidden=true;},3500);}
function load(){return api('GET','/api/state').then(function(s){S=s;draw();drawChrome();});}
var ICONS={
  runs:'<path d="M4 6h16M4 12h16M4 18h10"/>',
  discover:'<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
  evaluate:'<rect x="3.5" y="4" width="17" height="16" rx="2.5"/><path d="M3.5 10h17M10 4v16"/>',
  thesis:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r=".6" fill="currentColor"/>',
  settings:'<path d="M5 6h9M18 6h1M5 12h3M12 12h7M5 18h11M20 18h-1"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
  about:'<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><circle cx="12" cy="7.8" r=".7" fill="currentColor"/>',
  check:'<path d="M5 12.5l4.5 4.5L19 7.5"/>', clock:'<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>', plus:'<path d="M12 5v14M5 12h14"/>'};
function icon(n,s){return '<svg viewBox="0 0 24 24" width="'+(s||18)+'" height="'+(s||18)+'" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ICONS[n]+'</svg>';}
function sideOpen(o){document.body.classList.toggle('side-open',o);var sc=document.getElementById('sidescrim');if(sc)sc.hidden=!o;var mb=document.getElementById('menubtn');if(mb)mb.setAttribute('aria-expanded',o);}
function drawTabs(){
  document.getElementById('tabs').innerHTML=TABS.map(function(x){return '<button data-tab="'+x+'"'+(x===TAB?' aria-current="page"':'')+'>'+icon(x)+'<span>'+t('tab_'+x)+'</span></button>';}).join('');
  document.getElementById('langslot').innerHTML=langButton();
  Array.prototype.forEach.call(document.querySelectorAll('#tabs button'),function(b){b.onclick=function(){sideOpen(false);setTab(b.dataset.tab);};});
  var mb=document.getElementById('menubtn');if(mb)mb.onclick=function(){sideOpen(!document.body.classList.contains('side-open'));};
  var sc=document.getElementById('sidescrim');if(sc)sc.onclick=function(){sideOpen(false);};
  drawChrome();}
// The top bar and footer: where things stand, and the one next action for this screen.
function drawChrome(){
  var ctx=document.getElementById('ctx'), act=document.getElementById('topact'), foot=document.getElementById('foot'), sf=document.getElementById('sidefoot');
  if(!S){if(ctx)ctx.innerHTML='';return;}
  var running=[].concat(S.runs.discover,S.runs.evaluate).filter(function(r){return r.job&&r.job.status==='running';}).length;
  ctx.innerHTML='<span class="ctx-item">'+icon('thesis',15)+'<span>'+t('ctx_thesis')+' <b>'+esc(S.default_thesis||'—')+'</b></span></span>'+
    (running?'<span class="ctx-item live">'+icon('clock',15)+'<span>'+t('ctx_running',running)+'</span></span>':'');
  act.innerHTML='';
  foot.innerHTML='<span>dealgate · '+t('foot_local')+'</span><span class="foot-checks"><span'+(S.claude?'':' class="off"')+'>'+icon('check',14)+t(S.claude?'foot_claude':'foot_noclaude')+'</span></span>';
  Array.prototype.forEach.call(document.querySelectorAll('#topact [data-go]'),function(a){a.onclick=function(){setTab(a.dataset.go);};});}
function setTab(x){var changed=TAB!==x;TAB=x;try{history.replaceState(null,'','#'+x);}catch(e){}draw();if(changed)window.scrollTo(0,0);}
// Every screen opens the same way: its name (as in the sidebar), one line under it, an action on the right.
function pageHead(tab,sub,action){return '<div class="pagehead"><div><h1>'+t('tab_'+tab)+'</h1>'+(sub?'<p class="muted">'+sub+'</p>':'')+'</div>'+(action||'')+'</div>';}
function thesisOptions(sel){return S.theses.map(function(x){return '<option'+(x.name===(sel||S.default_thesis)?' selected':'')+'>'+esc(x.name)+'</option>';}).join('');}
function vals(name){return Array.prototype.map.call(document.querySelectorAll('input[name="'+name+'"]:checked'),function(i){return i.value;});}
function menuLabel(x){var c=(S.coordinates||[]).filter(function(y){return y.id===x;})[0];
  if(c)return LANG==='ko'&&c.ko?c.ko:c.name;
  var k=((S.menu||{}).labels_ko)||{};return LANG==='ko'&&k[x]?k[x]:x;}
// coordinate chips grouped under their question (why it wins / why it keeps winning), by name, not code
function coordChips(name,list,checked){var by={},order=[];list.forEach(function(c){if(!by[c.axis]){by[c.axis]=[];order.push(c.axis);}by[c.axis].push(c);});
  return order.map(function(a){var c0=by[a][0];return '<div class="cgroup"><div class="small muted">'+esc(LANG==='ko'&&c0.axis_ko?c0.axis_ko:c0.axis_name)+'</div>'+chips(name,by[a].map(function(c){return c.id;}),checked)+'</div>';}).join('');}
function chips(name,list,checked){return '<div class="choices">'+list.map(function(x){return '<label><input type="checkbox" name="'+name+'" value="'+esc(x)+'"'+((checked||[]).indexOf(x)>=0?' checked':'')+'><span>'+esc(menuLabel(x))+'</span></label>';}).join('')+'</div>';}

function banner(noThesis){
  var out=[];
  S.theses.filter(function(x){return !noThesis&&x.name===S.default_thesis;}).forEach(function(x){
    if(x.pending.length)out.push(t('b_thesis',esc(x.name),x.pending.map(function(c){return t('c_'+c);}).join(', ')));
    if(!x.criteria)out.push(t('b_nocrit',esc(x.name)));});
  if(!S.claude)out.push(t('b_noclaude'));
  return out.length?'<div class="banner">'+out.map(function(x){return '<p>'+x+'</p>';}).join('')+'</div>':'';}

var FINISH_ERR={};
function mins(sec){var m=Math.round(sec/60);return m<1?t('pg_lt1'):t('pg_min',m);}
function progressHtml(j){var pct=Math.round(100*(j.progress||0));
  var step=j.step?t('pg_'+j.step,(j.detail||{}).done,(j.detail||{}).of,(j.detail||{}).found):'';
  var left=j.overdue?t('pg_overdue'):t('pg_left',mins(j.remaining));
  return '<div class="prog" data-prog="'+esc(j.id)+'"><div class="pbar"><i style="width:'+pct+'%"></i></div>'+
    '<div class="small"><b>'+esc(left)+'</b> <span class="muted">'+esc(step)+'. '+esc(t('pg_elapsed',mins(j.elapsed)))+'. '+esc(t(j.eta_basis==='history'?'pg_basis_hist':'pg_basis_def'))+'</span></div></div>';}
// The run's name (date + what it was about), editable in place; the id stays underneath.
// An automatic name reads in the reader's language; one the person typed stays as typed.
function roundName(r){return LANG==='ko'&&typeof ROUND_KO!=='undefined'&&ROUND_KO[r]||r;}
function runTitle(r){return ((r.titles||{})[LANG])||r.title||r.id;}
var RENRUN=null;
function runName(r){
  if(RENRUN===r.id)return '<span class="rname-edit"><input type="text" id="rn-in" value="'+esc(r.title||'')+'" maxlength="120" aria-label="'+esc(t('rn_label'))+'"><button class="primary" id="rn-ok">'+t('ts_save')+'</button><button id="rn-no">'+t('ts_cancel')+'</button>'+(r.title_by==='person'?'<button class="linkish small" id="rn-auto">'+t('rn_auto')+'</button>':'')+'</span>';
  return '<span class="rname"><b>'+esc(runTitle(r))+'</b><button class="rn-btn" data-rn="'+esc(r.id)+'" title="'+esc(t('rn_label'))+'" aria-label="'+esc(t('rn_label'))+'"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16v4z"/><path d="M13.5 6.5l4 4"/></svg></button><span class="rid">'+esc(r.id)+'</span></span>';}
function runRow(r){
  if(r.identify)return '<div class="run"><div>'+runName(r)+'<span class="status rs-unfinished">'+t('rs_identify')+'</span><div class="small muted">'+esc(r.identify.query)+'</div></div><div class="actions"><button class="primary" data-go-eval="1">'+t('b_identify')+'</button></div></div>';
  var j=r.job, busy=j&&j.status==='running', has=r.mode==='discover'?(r.companies||[]).length>0:r.cells>0;
  var st=busy?'working':r.page?'ready':has?'unfinished':'empty';
  var h='<div class="run"><div>'+runName(r)+'<span class="status rs-'+st+'">'+esc(t('rs_'+st))+'</span>'+(j?'<span class="status '+esc(j.status)+'">'+esc(lbl('k_',j.kind))+': '+esc(lbl('j_',j.status))+'</span>':'');
  if(r.mode==='discover')h+='<div class="small muted">'+esc(t('d_line',(r.scope.industry||[]).map(menuLabel).join(', '),(r.scope.geography||[]).map(menuLabel).join(', '),r.companies.length,r.thesis))+'</div>';
  else h+='<div class="small muted">'+esc(t('e_line',r.companies.join(', '),r.cells,r.calls,r.lenses?t('with_lenses'):'',r.thesis))+'</div>';
  if(j&&j.status==='running'&&j.elapsed!=null)h+=progressHtml(j);
  if(st==='unfinished')h+='<p class="small rs-note">'+t('rs_unfinished_note')+'</p>';
  h+='</div><div class="actions">';
  var base='/runs/'+r.mode+'/'+encodeURIComponent(r.id)+'/', stuck=j&&['failed','interrupted','cancelled'].indexOf(j.status)>=0;
  if(r.mode==='discover'&&r.page)h+='<a class="btn main" href="'+base+'landscape.html">'+t('p_landscape_open')+'</a>';
  if(r.mode==='evaluate'&&r.page)h+='<a class="btn main" href="'+base+'matrix.html">'+t('p_matrix')+'</a><a class="btn" href="'+base+'report.html">'+t('p_report')+'</a>';
  if(st==='unfinished')h+='<button class="primary" data-finish="'+esc(r.id)+'">'+t('b_finish')+'</button>';
  if(r.mode==='evaluate'&&!r.cells&&!busy)h+='<button data-eval="'+esc(r.id)+'" class="primary">'+t('b_run_eval')+'</button>';
  if(r.tr_lang&&r.tr_missing&&!busy)h+='<button data-translate="'+esc(r.id)+'" title="'+esc(t('b_translate_sub',r.tr_missing))+'">'+t('b_translate')+'</button>';
  if(r.mode==='evaluate'&&r.page&&!r.lenses&&!busy)h+='<button data-lenses="'+esc(r.id)+'">'+t('b_add_lenses')+'</button>';
  if(r.mode==='evaluate'&&r.page&&r.n_companies===1&&!busy)h+='<button data-addmat="'+esc(r.id)+'"'+(ADDMAT===r.id?' class="on"':'')+'>'+t('b_add_mat')+'</button>';
  if(busy)h+='<button data-cancel="'+esc(j.id)+'">'+t('b_stop')+'</button>';
  if(stuck&&r.mode==='discover')h+='<button data-retry-d="'+esc(r.id)+'">'+t('b_retry')+'</button>';
  if(stuck&&r.mode==='evaluate'&&r.cells)h+='<button data-eval="'+esc(r.id)+'">'+t('b_retry')+'</button>';
  if(j)h+='<button data-log="'+esc(j.id)+'">'+t(OPENLOG===j.id?'b_hide_log':'b_log')+'</button>';
  h+='</div>';
  if(ADDMAT===r.id&&!busy)h+=addMatForm(r);
  if(FINISH_ERR[r.id])h+='<div style="grid-column:1/-1"><div class="log">'+esc(FINISH_ERR[r.id])+'</div></div>';
  if(j&&OPENLOG===j.id)h+='<div style="grid-column:1/-1"><div class="log" id="log">'+t('loading')+'</div></div>';
  return h+'</div>';}
// New material after the run (a second meeting, an updated deck): it joins the run, and only the
// cells it bears on are looked at again. Calls stay; the page marks the ones made before it.
var ADDMAT=null, AMFILES=[], AMNOTES='', AMBUSY=false;
function addMatForm(r){
  var h='<div class="addmat" style="grid-column:1/-1"><p class="small">'+t('am_sub')+'</p><label class="drop"><input type="file" id="am-files" multiple accept=".pdf,.ppt,.pptx,.key,.doc,.docx,.xls,.xlsx,.csv,.md,.txt,.png,.jpg,.jpeg"><span>'+t('em_drop')+'</span></label>';
  if(AMFILES.length)h+='<ul class="files">'+AMFILES.map(function(f,i){return '<li><span>'+esc(f.name)+'</span><span class="small muted">'+Math.max(1,Math.round(f.size/1024))+' KB</span><button class="linkish small" data-amrm="'+i+'">'+t('em_remove')+'</button></li>';}).join('')+'</ul>';
  h+='<textarea id="am-notes" placeholder="'+esc(t('em_notes_ph'))+'">'+esc(AMNOTES)+'</textarea>';
  return h+'<div class="row"><button class="primary" id="am-go"'+(AMBUSY?' disabled':'')+'>'+t('am_go')+'</button><button id="am-no">'+t('ts_cancel')+'</button></div></div>';}
function wireAddMat(){
  Array.prototype.forEach.call(document.querySelectorAll('[data-addmat]'),function(b){b.onclick=function(){ADDMAT=ADDMAT===b.dataset.addmat?null:b.dataset.addmat;AMFILES=[];AMNOTES='';draw();};});
  var fi=document.getElementById('am-files'), no=document.getElementById('am-notes');
  if(no)no.oninput=function(){AMNOTES=no.value;};
  if(fi)fi.onchange=function(){Array.prototype.forEach.call(fi.files,function(f){AMFILES.push(f);});draw();};
  Array.prototype.forEach.call(document.querySelectorAll('[data-amrm]'),function(b){b.onclick=function(){AMFILES.splice(+b.dataset.amrm,1);draw();};});
  var x=document.getElementById('am-no');if(x)x.onclick=function(){ADDMAT=null;draw();};
  var g=document.getElementById('am-go');if(!g)return;
  g.onclick=function(){var rid=ADDMAT;
    if(AMBUSY)return;
    if(!AMFILES.length&&!AMNOTES.trim()){toast(t('em_need_mat'));return;}
    if(AMFILES.reduce(function(a,f){return a+f.size;},0)>60*1024*1024){toast(t('em_too_big'));return;}
    AMBUSY=true;g.disabled=true;toast(t('em_uploading'));
    Promise.all(AMFILES.map(function(f){return readB64(f).then(function(d){return {name:f.name,data:d};});}))
      .then(function(files){return api('POST','/api/runs/'+encodeURIComponent(rid)+'/material',{files:files,notes:AMNOTES});})
      .then(function(r){AMBUSY=false;ADDMAT=null;AMFILES=[];AMNOTES='';toast(r.status==='manual'?t('toast_manual'):t('am_started'));return load();})
      .catch(function(e){AMBUSY=false;var b=document.getElementById('am-go');if(b)b.disabled=false;toast(e.message);});};}
function drawRuns(){
  var D_=S.runs.discover, E_=S.runs.evaluate.filter(function(r){return !(r.identify&&r.identify.status==='dismissed');}), found=0, cells=0, calls=0;
  D_.forEach(function(r){found+=(r.companies||[]).length;});E_.forEach(function(r){cells+=r.cells||0;calls+=r.calls||0;});
  var h=pageHead('runs')+banner();
  // amounts of work, never a verdict: how much was searched and how much the person has judged
  h+='<div class="statband"><div class="stat-cell"><span class="stat-k">'+t('st_d_runs')+'</span><b>'+D_.length+'</b></div>'+
    '<div class="stat-cell"><span class="stat-k">'+t('st_found')+'</span><b>'+found+'</b></div>'+
    '<div class="stat-cell"><span class="stat-k">'+t('st_e_runs')+'</span><b>'+E_.length+'</b></div>'+
    '<div class="stat-cell"><span class="stat-k">'+t('st_calls')+'</span><b>'+calls+'<small> / '+cells+'</small></b></div></div>';
  h+='<h2>'+t('discover_runs')+'</h2>'+(S.runs.discover.length?'<div class="card">'+S.runs.discover.map(runRow).join('')+'</div>':'<p class="empty">'+t('none_d')+'</p>');
  h+='<h2>'+t('evaluate_runs')+'</h2>'+(E_.length?'<div class="card">'+E_.map(runRow).join('')+'</div>':'<p class="empty">'+t('none_e')+'</p>');
  h+='<p class="hint" style="margin-top:14px"><label><input type="checkbox" id="lensesDefault"'+(LENSES?' checked':'')+'> '+t('lenses_default')+'</label></p>';
  return h;}
function wireRuns(){
  Array.prototype.forEach.call(document.querySelectorAll('[data-rn]'),function(b){b.onclick=function(){RENRUN=b.dataset.rn;draw();var i=document.getElementById('rn-in');if(i){i.focus();i.select();}};});
  var rk=document.getElementById('rn-ok');if(rk){var put=function(v){api('POST','/api/runs/'+encodeURIComponent(RENRUN)+'/title',{title:v}).then(function(){RENRUN=null;return load();}).catch(function(e){toast(e.message);});};
    rk.onclick=function(){put(document.getElementById('rn-in').value);};
    document.getElementById('rn-in').onkeydown=function(e){if(e.key==='Enter')put(e.target.value);if(e.key==='Escape'){RENRUN=null;draw();}};
    document.getElementById('rn-no').onclick=function(){RENRUN=null;draw();};
    var ra=document.getElementById('rn-auto');if(ra)ra.onclick=function(){put('');};}
  Array.prototype.forEach.call(document.querySelectorAll('[data-go-eval]'),function(b){b.onclick=function(){setTab('evaluate');};});
  var ld=document.getElementById('lensesDefault');if(ld)ld.onchange=function(){LENSES=ld.checked;};
  Array.prototype.forEach.call(document.querySelectorAll('[data-eval]'),function(b){b.onclick=function(){startJob({kind:'evaluate',run:b.dataset.eval,lenses:LENSES});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-retry-d]'),function(b){b.onclick=function(){startJob({kind:'discover',run:b.dataset.retryD});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-finish]'),function(b){b.onclick=function(){
    b.disabled=true;b.textContent=t('b_finishing');
    api('POST','/api/runs/'+encodeURIComponent(b.dataset.finish)+'/finish',{}).then(function(){delete FINISH_ERR[b.dataset.finish];toast(t('toast_finished'));return load();})
    .catch(function(e){toast(t('toast_finish_fail'));FINISH_ERR[b.dataset.finish]=(e.data&&e.data.output)||e.message;draw();});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-translate]'),function(b){b.onclick=function(){startJob({kind:'translate',run:b.dataset.translate});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-lenses]'),function(b){b.onclick=function(){startJob({kind:'lenses',run:b.dataset.lenses});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-cancel]'),function(b){b.onclick=function(){
    api('POST','/api/jobs/'+encodeURIComponent(b.dataset.cancel)+'/cancel',{}).then(function(){toast(t('toast_stopped'));return load();}).catch(function(e){toast(e.message);});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-log]'),function(b){b.onclick=function(){OPENLOG=OPENLOG===b.dataset.log?null:b.dataset.log;draw();};});
  wireAddMat();
  if(OPENLOG)pollLog();}
function pollLog(){
  clearTimeout(POLL);
  api('GET','/api/jobs/'+OPENLOG).then(function(j){var el=document.getElementById('log');if(!el)return;
    if(j.status==='manual'){el.textContent=t('log_manual')+j.command;return;}
    el.textContent=(j.lines||[]).join('\n')||t(j.status==='running'?'log_starting':'log_empty');el.scrollTop=el.scrollHeight;
    var pg=document.querySelector('[data-prog="'+j.id+'"]');if(pg&&j.status==='running'&&j.elapsed!=null)pg.outerHTML=progressHtml(j);
    var was=LOGSTATE[j.id];LOGSTATE[j.id]=j.status;
    if(j.status==='running')POLL=setTimeout(pollLog,2000);
    else if(was==='running')load();  // refresh once when the job ends, not on every redraw
  }).catch(function(){});}
function findRun(id){return S.runs.discover.concat(S.runs.evaluate).filter(function(r){return r.id===id;})[0];}
function startJob(body){
  return api('POST','/api/jobs',body).then(function(r){
    toast(r.status==='manual'?t('toast_manual'):t('toast_started',lbl('k_',body.kind),r.run));
    return load().then(function(){var run=findRun(r.run);if(run&&run.job)OPENLOG=run.job.id;setTab('runs');});
  }).catch(function(e){toast(e.message);});}

var SRC=null, DMAP='SG';
function laneName(id){var d=SRC&&SRC.lanes.defs[id];return d?(d[LANG]||d.en):id;}
function drawDiscover(){
  var bc=S.coordinates.filter(function(c){return c.axis==='B'||c.axis==='C';});
  var h=pageHead('discover',t('d_sub'))+banner();
  h+='<div class="card"><div class="field"><label for="d-thesis">'+t('f_thesis')+'</label><select id="d-thesis">'+thesisOptions()+'</select></div>';
  var dth=(S.theses||[]).filter(function(x){return x.name===S.default_thesis;})[0]||{};
  h+='<div class="field"><label>'+t('f_regions')+'</label>'+chips('geo',S.menu.geographies,dth.regions_in||[])+'<input type="text" id="d-geo-other" placeholder="'+esc(t('f_other_geo'))+'"></div>';
  h+='<div class="field"><label>'+t('f_industries')+'</label>'+chips('ind',S.menu.industries)+'<input type="text" id="d-ind-other" placeholder="'+esc(t('f_other_ind'))+'"></div>';
  h+='<div class="field"><label for="d-problem">'+t('f_problem')+'</label><textarea id="d-problem" placeholder="'+esc(t('f_problem_ph'))+'"></textarea><span class="hint">'+t('f_problem_sub')+'</span></div>';
  h+='<details class="ez-edit"><summary>'+t('f_hunt_opt')+'</summary><p class="hint">'+t('f_hunt_opt_sub')+'</p>'+coordChips('hunt',bc)+'</details>';
  h+='<div class="field"><label for="d-note">'+t('f_note')+'</label><input type="text" id="d-note" placeholder="'+esc(t('f_note_ph'))+'"></div>';
  h+='<button class="primary" id="d-go">'+t('d_go')+'</button></div>';
  return h+'<h2 id="dmap-h">'+t('dm_h')+'</h2><p class="sub muted">'+t('dm_sub')+'</p><div id="dmap">'+(SRC?drawMap():'<p class="muted">'+t('loading')+'</p>')+'</div>';}
function accessDot(a){return '<i class="adot a-'+esc(a||'unknown')+'" title="'+esc(t('acc_'+(a||'unknown')))+'"></i>';}
function tx(o){return !o?'':typeof o==='string'?o:(o[LANG]||o.en||'');}
// One source: name (linked), what you check there, and for the ones an agent cannot fully open,
// why not and what the agent uses instead.
function srcItem(s){
  var h='<li class="src a-'+esc(s.access||'unknown')+'">'+accessDot(s.access)+'<div><div class="sname">'+(s.url?'<a href="'+esc(s.url)+'" target="_blank" rel="noopener">'+esc(s.name)+'</a>':esc(s.name))+(s.layer==='always-on'?' <span class="slayer">'+t('dm_always')+'</span>':'')+'</div>';
  if(tx(s.desc))h+='<div class="sdesc">'+esc(tx(s.desc))+(s.key&&s.access==='agent'?' <span class="skey">'+t('dm_key',esc(s.key))+'</span>':'')+'</div>';
  if(s.access!=='agent'&&(tx(s.why)||tx(s.agent_route))){
    h+='<div class="swhy">'+(tx(s.why)?'<span><b>'+t('dm_why')+'</b> '+esc(tx(s.why))+'</span>':'')+
      (tx(s.agent_route)&&!/^none found/i.test((s.agent_route||{}).en||'')?'<span><b>'+t('dm_route')+'</b> '+esc(tx(s.agent_route))+(s.key?' <span class="skey">'+t('dm_key',esc(s.key))+'</span>':'')+'</span>':'')+'</div>';}
  return h+'</div></li>';}
function drawMap(){
  var L=SRC.lanes, r=SRC.regions.filter(function(x){return x.id===DMAP;})[0]||SRC.regions[0];
  var all=r.sources.concat(SRC.always), n={agent:0,partial:0,human:0};all.forEach(function(s){if(n[s.access]!=null)n[s.access]++;});
  var h='<div class="dm-pick"><label for="dm-sel" class="small muted">'+t('dm_region')+'</label><select id="dm-sel">'+SRC.regions.map(function(x){return '<option value="'+esc(x.id)+'"'+(x.id===r.id?' selected':'')+'>'+esc(regionLabel(x))+' ('+x.sources.length+')</option>';}).join('')+'</select></div>';
  // the region in one card: what it is like, how many sources, how many an agent can open
  h+='<div class="dm-card"><h3>'+esc(regionLabel(r))+'</h3>'+(tx(r.summary)?'<p>'+esc(tx(r.summary))+'</p>':'');
  h+='<div class="dm-counts"><span><b>'+all.length+'</b> '+t('dm_n_src')+'</span>'+['agent','partial','human'].map(function(a){return '<span>'+accessDot(a)+'<b>'+n[a]+'</b> '+esc(t('acc_'+a))+'</span>';}).join('')+'</div></div>';
  h+='<p class="hint">'+t('dm_how')+'</p>';
  // one row per lane, folded; the first one open
  L.order.forEach(function(id,i){var d=L.defs[id], srcs=SRC.always.filter(function(s){return s.lane===id;}).concat(r.sources.filter(function(s){return s.lane===id;}));
    var na=srcs.filter(function(s){return s.access==='agent';}).length;
    h+='<details class="dm-lane"'+(i===0?' open':'')+'><summary><span class="dm-ln"><b>'+esc(laneName(id))+'</b><span class="small muted">'+esc(d.finds[LANG]||d.finds.en)+'</span></span><span class="dm-lc">'+t('dm_lane_n',srcs.length,na)+'</span></summary>';
    if(id==='offframe')h+='<p class="small dm-off">'+t('dm_off_src')+'</p>';
    h+=srcs.length?'<ul class="srcs">'+srcs.map(srcItem).join('')+'</ul>':'<p class="small muted">'+t('dm_none')+'</p>';
    h+='</details>';});
  var known=r.sources.filter(function(s){return s.lane==='known';});
  if(known.length)h+='<details class="dm-lane dm-known"><summary><span class="dm-ln"><b>'+esc(laneName('known'))+'</b><span class="small muted">'+esc(L.defs.known.finds[LANG]||L.defs.known.finds.en)+'</span></span><span class="dm-lc">'+known.length+'</span></summary><ul class="srcs">'+known.map(srcItem).join('')+'</ul></details>';
  h+='<p class="small muted dm-legend">'+['agent','partial','human'].map(function(a){return accessDot(a)+esc(t('acc_'+a))+': '+esc(t('acc_'+a+'_d'));}).join(' &nbsp; ')+'</p>';
  return h;}
function regionLabel(x){var c=((S.catalog||{}).regions||[]).filter(function(y){return y.menu&&y.menu.split(' (')[0]===x.name;})[0];return c?loc(c.name):(x.id==='SEA'?t('dm_sea'):x.name);}
function wireDiscover(){
  if(!SRC)api('GET','/api/sources').then(function(d){SRC=d;var inc=((S.theses||[]).filter(function(x){return x.name===S.default_thesis;})[0]||{}).regions_in||[];
    var first=SRC.regions.filter(function(x){return inc.some(function(m){return m.split(' (')[0]===x.name;});})[0];if(first)DMAP=first.id;
    var el=document.getElementById('dmap');if(el){el.innerHTML=drawMap();wireMap();}}).catch(function(){});
  else wireMap();
  document.getElementById('d-thesis').onchange=function(e){var x=(S.theses||[]).filter(function(y){return y.name===e.target.value;})[0]||{}, inc=x.regions_in||[];
    Array.prototype.forEach.call(document.querySelectorAll('input[name=geo]'),function(cb){cb.checked=inc.indexOf(cb.value)>=0;});};
  document.getElementById('d-go').onclick=function(){
  var ind=vals('ind'), geo=vals('geo'), o1=document.getElementById('d-ind-other').value.trim(), o2=document.getElementById('d-geo-other').value.trim(), pr=document.getElementById('d-problem').value.trim();
  if(o1)ind.push(o1);if(o2)geo.push(o2);
  if(!geo.length){toast(t('d_need_geo'));return;}
  if(!ind.length&&!pr){toast(t('d_need_scope'));return;}
  startJob({kind:'discover',thesis:document.getElementById('d-thesis').value,industry:ind,geography:geo,hunt:vals('hunt'),note:document.getElementById('d-note').value,depth:'wide',problem:pr});};}
function wireMap(){var sel=document.getElementById('dm-sel');if(sel)sel.onchange=function(){DMAP=sel.value;var el=document.getElementById('dmap');el.innerHTML=drawMap();wireMap();};}

var EVB='public', EVFILES=[], EVF={co:'',round:'',val:'',hint:'',notes:'',lenses:false}, EVPOLL=null;
// The market definition the person is about to confirm, per run (null: not edited, follows the pick).
var IDMKT={};
var ROUNDS=['Pre-seed','Seed','Pre-Series A','Series A','Series B','Series C','Series D','Growth'];
function hostOf(u){return String(u||'').replace(/^https?:\/\/(www\.)?/,'').split('/')[0];}
function linkOut(u,txt){return /^https?:\/\//.test(u||'')?'<a href="'+esc(u)+'" target="_blank" rel="noopener">'+esc(txt||hostOf(u))+'</a>':esc(txt||'');}
// Which company is this? The run waits here until the person picks one.
// Waiting for the candidates: a bar that fills over the expected time, the time left, and what
// the search is doing. The estimate comes from earlier lookups on this computer when there are any.
function idWait(j){var pct=Math.round(100*(j.progress||0)), el=j.elapsed||0, left=j.remaining;
  var sec=function(x){x=Math.max(0,Math.round(x||0));return x<60?t('id_sec',x):t('id_min',Math.floor(x/60),x%60);};
  return '<div class="idw"><div class="idw-row"><span class="spin" aria-hidden="true"></span><b>'+t('id_searching')+'</b><span class="idw-t">'+
    (j.overdue?t('id_over'):left!=null?t('id_left',sec(left)):'')+'</span></div>'+
    '<div class="pbar idw-bar"><i style="width:'+Math.max(4,pct)+'%"></i></div>'+
    '<div class="idw-meta small muted"><span>'+t('id_elapsed',sec(el))+'</span><span>'+t(j.eta_basis==='history'?'id_basis_hist':'id_basis_def')+'</span></div>'+'</div>';}
function evSteps(n){var L=['ev_s1','ev_s2','ev_s3'];
  return '<ol class="steps ev3">'+L.map(function(k,i){return '<li class="'+(n===i+1?'on':n>i+1?'done':'')+'"><button data-goto="'+(i+1)+'" disabled>'+t(k)+'</button></li>';}).join('')+'</ol>';}
var EVNEW=false;
var SEEN={};
function fresh(k){var n=!SEEN[k];SEEN[k]=1;return n?' new':'';}
function idCand(r,c,i,pickable){var meta=[c.country,c.founded?t('id_founded',c.founded):''].filter(Boolean).join(' · ');
  return '<label class="pcard idc-c'+(pickable?'':' wait')+fresh('c'+r.id+(c.name||i))+'"><input type="radio" name="id-'+esc(r.id)+'" value="'+i+'"'+(pickable&&i===0?' checked':'')+(pickable?'':' disabled')+'><span><b>'+esc(c.name||'?')+'</b>'+
    (c.website?'<span class="small">'+linkOut(c.website)+'</span>':'')+(meta?'<span class="small muted">'+esc(meta)+'</span>':'')+
    (c.one_line?'<span class="small">'+esc(c.one_line)+'</span>':'')+
    ((c.sources||[]).length?'<div class="small muted idc-src">'+t('id_sources')+' '+(c.sources||[]).slice(0,3).map(function(u){return linkOut(u);}).join(' · ')+'</div>':'')+'</span></label>';}
// What the lookup is doing right now: each search and each page it opens, newest at the bottom.
function idFeed(A){if(!A||!A.length)return '<ul class="idf"><li class="cur"><span class="idf-k">'+t('id_a_start')+'</span></li></ul>';
  return '<ul class="idf">'+A.map(function(a,i){var last=i===A.length-1;
    return '<li class="'+(last?'cur':'')+fresh('f'+i+a.k+a.v)+'"><span class="idf-k">'+t('id_a_'+a.k)+'</span>'+(a.v?'<span class="idf-v">'+esc(a.v)+'</span>':'')+'</li>';}).join('')+'</ul>';}
function identCard(r){var I=r.identify, j=r.job||{}, busy=j.status==='running', C=I.candidates||[], ready=!busy&&I.candidates;
  var h='<div class="card idc"><div class="idc-h"><div><h3>'+esc(t('id_h',I.query))+'</h3>'+(I.hint?'<p class="small muted">'+esc(t('id_hint_was',I.hint))+'</p>':'')+'</div><button class="linkish small" data-id-no="'+esc(r.id)+'">'+t('ts_cancel')+'</button></div>';
  if(!I.candidates&&j.status==='manual')return h+'<p class="small">'+t('id_manual')+'</p>'+(j.id?'<button data-log="'+esc(j.id)+'" data-go-runs="1">'+t('b_log')+'</button>':'')+'</div>';
  if(!busy&&!I.candidates){
    if(j.status&&j.status!=='running')return h+'<p class="small">'+t('id_failed')+'</p><div class="row"><button data-id-again="'+esc(r.id)+'">'+t('id_again')+'</button></div></div>';
    return h+idWait(j)+'</div>';}
  if(busy)h+=idWait(j)+'<div class="idc-live"><div class="idc-col"><div class="idc-lab">'+t('id_doing')+'</div>'+idFeed(I.activity)+'</div>'+
    '<div class="idc-col"><div class="idc-lab">'+t('id_found_n',C.length)+'</div>'+(C.length?'<div class="pick idc-list one">'+C.map(function(c,i){return idCand(r,c,i,false);}).join('')+'</div>':'<p class="small muted">'+t('id_none_yet')+'</p>')+'</div></div></div>';
  if(busy)return h;
  h+='<p class="idc-q">'+(C.length>1?t('id_pick_q',C.length):C.length?t('id_one_q'):t('id_none'))+'</p>';
  if(C.length)h+='<div class="pick idc-list">'+C.map(function(c,i){return idCand(r,c,i,true);}).join('')+'</div>';
  if(C.length){var mk=IDMKT[r.id]!=null?IDMKT[r.id]:((C[0]||{}).market||'');
    h+='<div class="field idc-mkt"><label for="id-mkt-'+esc(r.id)+'">'+t('id_mkt')+'</label><input type="text" id="id-mkt-'+esc(r.id)+'" data-mkt="'+esc(r.id)+'" value="'+esc(mk)+'" placeholder="'+esc(t('id_mkt_ph'))+'"><span class="hint">'+t('id_mkt_sub')+'</span></div>';}
  h+='<div class="row idc-act">'+(C.length?'<button class="primary" data-id-go="'+esc(r.id)+'">'+t('id_go')+'</button>':'')+
    '<input type="text" id="id-hint-'+esc(r.id)+'" placeholder="'+esc(t('id_hint_ph'))+'"><button data-id-again="'+esc(r.id)+'">'+t('id_again')+'</button></div>';
  return h+'</div>';}
function drawEvaluate(){
  var h=pageHead('evaluate',t('e_sub2'))+banner();
  var pend=S.runs.evaluate.filter(function(r){return r.identify&&r.identify.status!=='dismissed';});
  if(!pend.length)EVNEW=false;
  if(pend.length&&!EVNEW)return h+evSteps(2)+pend.map(identCard).join('')+'<button class="linkish small" id="e-new">'+t('id_new')+'</button>';
  h+=evSteps(1);
  h+='<div class="pick two-up">'+['public','materials'].map(function(b){return '<label class="pcard"><input type="radio" name="e-basis" value="'+b+'"'+(EVB===b?' checked':'')+'><span><b>'+t('eb_'+b)+'</b><span class="small muted">'+t('eb_'+b+'_sub')+'</span></span></label>';}).join('')+'</div>';
  h+='<div class="card" style="margin-top:12px"><div class="field"><label for="e-thesis">'+t('f_thesis')+'</label><select id="e-thesis">'+thesisOptions()+'</select></div>';
  h+='<div class="row" style="align-items:flex-end"><div class="field" style="flex:2;min-width:220px"><label for="e-co">'+t('em_company')+'</label><input type="text" id="e-co" placeholder="Acme Robotics" value="'+esc(EVF.co)+'"></div>';
  h+='<div class="field" style="flex:1;min-width:160px"><label for="e-round">'+t('em_round')+'</label><select id="e-round"><option value="">'+t('em_round_unknown')+'</option>'+ROUNDS.map(function(r){return '<option value="'+r+'"'+(EVF.round===r?' selected':'')+'>'+esc(roundName(r))+'</option>';}).join('')+'</select></div>';
  h+='<div class="field" style="flex:1;min-width:160px"><label for="e-val">'+t('em_val')+'</label><input type="text" id="e-val" placeholder="'+esc(t('em_val_ph'))+'" value="'+esc(EVF.val)+'"></div></div>';
  h+='<div class="field"><label for="e-hint">'+t('e_hint')+'</label><input type="text" id="e-hint" placeholder="'+esc(t('e_hint_ph'))+'" value="'+esc(EVF.hint)+'"></div>';
  if(EVB==='materials'){
    h+='<div class="field"><label>'+t('em_files')+'</label><label class="drop"><input type="file" id="e-files" multiple accept=".pdf,.ppt,.pptx,.key,.doc,.docx,.xls,.xlsx,.csv,.md,.txt,.png,.jpg,.jpeg"><span>'+t('em_drop')+'</span></label>';
    if(EVFILES.length)h+='<ul class="files">'+EVFILES.map(function(f,i){return '<li><span>'+esc(f.name)+'</span><span class="small muted">'+Math.max(1,Math.round(f.size/1024))+' KB</span><button class="linkish small" data-rmfile="'+i+'">'+t('em_remove')+'</button></li>';}).join('')+'</ul>';
    h+='<span class="hint">'+t('em_files_sub')+'</span></div>';
    h+='<div class="field"><label for="e-notes">'+t('em_notes')+'</label><textarea id="e-notes" placeholder="'+esc(t('em_notes_ph'))+'">'+esc(EVF.notes)+'</textarea></div>';}
  h+='<div class="field"><label class="toggle" style="margin:0"><input type="checkbox" id="e-lenses"'+(EVF.lenses?' checked':'')+'><span>'+t('e_lenses')+'</span></label></div>';
  return h+'<button class="primary" id="e-go">'+t('e_find')+'</button><span class="hint" style="margin-left:10px">'+t('e_find_sub')+'</span></div>';}
function readB64(file){return new Promise(function(ok,no){var r=new FileReader();r.onload=function(){ok(String(r.result).split(',')[1]||'');};r.onerror=function(){no(new Error(file.name));};r.readAsDataURL(file);});}
function keepEv(){var g=function(id){var el=document.getElementById(id);return el?el.value:'';};
  EVF={co:g('e-co'),round:g('e-round'),val:g('e-val'),hint:g('e-hint'),notes:g('e-notes')||EVF.notes,lenses:!!(document.getElementById('e-lenses')||{}).checked};}
function idPost(rid,body){return api('POST','/api/runs/'+encodeURIComponent(rid)+'/identity',body);}
function wireEvaluate(){
  var en=document.getElementById('e-new');if(en)en.onclick=function(){EVNEW=true;draw();};
  ['e-co','e-round','e-val','e-hint','e-notes','e-lenses'].forEach(function(id){var el=document.getElementById(id);if(el)el.onchange=el.oninput=keepEv;});
  Array.prototype.forEach.call(document.querySelectorAll('input[name=e-basis]'),function(r){r.onchange=function(){keepEv();EVB=r.value;draw();};});
  var fi=document.getElementById('e-files');
  if(fi)fi.onchange=function(){keepEv();Array.prototype.forEach.call(fi.files,function(f){EVFILES.push(f);});draw();};
  Array.prototype.forEach.call(document.querySelectorAll('[data-rmfile]'),function(b){b.onclick=function(e){e.preventDefault();keepEv();EVFILES.splice(+b.dataset.rmfile,1);draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-id-go]'),function(b){b.onclick=function(){var rid=b.dataset.idGo, c=document.querySelector('input[name="id-'+rid+'"]:checked');
    if(!c){toast(t('id_pick'));return;}b.disabled=true;
    var mk=document.getElementById('id-mkt-'+rid);
    idPost(rid,{pick:+c.value,market:mk?mk.value:''}).then(function(r){toast(r.status==='manual'?t('toast_manual'):t('toast_started',lbl('k_','evaluate'),rid));return load().then(function(){var run=findRun(rid);if(run&&run.job)OPENLOG=run.job.id;setTab('runs');});})
      .catch(function(e){b.disabled=false;toast(e.message);});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-mkt]'),function(el){el.oninput=function(){IDMKT[el.dataset.mkt]=el.value;};});
  // picking another company proposes its market, unless the person already rewrote the line
  Array.prototype.forEach.call(document.querySelectorAll('.idc-list input[type=radio]'),function(rb){rb.addEventListener('change',function(){
    var rid=rb.name.slice(3), run=findRun(rid), mk=document.getElementById('id-mkt-'+rid);if(!run||!mk||IDMKT[rid]!=null)return;
    mk.value=(((run.identify||{}).candidates||[])[+rb.value]||{}).market||'';});});
  Array.prototype.forEach.call(document.querySelectorAll('[data-id-again]'),function(b){b.onclick=function(){var rid=b.dataset.idAgain, hi=document.getElementById('id-hint-'+rid);
    idPost(rid,{pick:null,hint:hi?hi.value:''}).then(load).catch(function(e){toast(e.message);});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-go-runs]'),function(b){b.onclick=function(){OPENLOG=b.dataset.log;setTab('runs');};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-id-no]'),function(b){b.onclick=function(){idPost(b.dataset.idNo,{dismiss:true}).then(load).catch(function(e){toast(e.message);});};});
  clearTimeout(EVPOLL);
  if(S.runs.evaluate.some(function(r){return r.identify&&r.identify.status==='searching'&&r.job&&r.job.status==='running';}))
    EVPOLL=setTimeout(function(){if(TAB==='evaluate'){keepEv();load();}},2000);
  var eg=document.getElementById('e-go');if(!eg)return;
  eg.onclick=function(){keepEv();
    var th=document.getElementById('e-thesis').value, co=EVF.co.trim(), rd=EVF.round;
    if(!co){toast(t('em_need_co'));return;}
    var body={kind:'evaluate',identify:true,basis:EVB,thesis:th,companies:[co+(rd?' | '+rd:'')],valuation:EVF.val,hint:EVF.hint,lenses:EVF.lenses};
    var go=function(){return api('POST','/api/jobs',body).then(function(){EVF={co:'',round:'',val:'',hint:'',notes:'',lenses:false};EVNEW=false;window.scrollTo(0,0);return load();}).catch(function(e){toast(e.message);});};
    if(EVB==='public'){go();return;}
    if(!EVFILES.length&&!EVF.notes.trim()){toast(t('em_need_mat'));return;}
    var total=EVFILES.reduce(function(a,f){return a+f.size;},0);
    if(total>60*1024*1024){toast(t('em_too_big'));return;}
    toast(t('em_uploading'));
    Promise.all(EVFILES.map(function(f){return readB64(f).then(function(d){return {name:f.name,data:d};});}))
      .then(function(files){EVFILES=[];body.files=files;body.notes=EVF.notes;return go();})
      .catch(function(e){toast(t('em_read_fail',e.message));});};}

function filterRow(f,i){
  var h='<div class="filter"><div><b>'+esc(f.label||f.id)+'</b> <span class="small muted">'+esc(f.id)+(f.region?' · '+esc(f.region):'')+'</span>';
  h+='<div class="field"><textarea aria-label="'+esc(t('t_rule'))+'" data-f="'+i+'" data-k="rule">'+esc(f.rule||'')+'</textarea></div>';
  if(f.kind==='stage')h+='<div class="row"><div class="field" style="flex:1"><label>'+t('t_pass')+'</label><input type="text" data-f="'+i+'" data-k="allowed" value="'+esc((f.allowed||[]).join(', '))+'"></div><div class="field" style="flex:1"><label>'+t('t_flag')+'</label><input type="text" data-f="'+i+'" data-k="flag" value="'+esc((f.flag||[]).join(', '))+'"></div></div>';
  if(f.open_question)h+='<p class="hint">'+esc(t('t_open_q',f.open_question))+'</p>';
  h+='</div><div class="field"><label>'+t('t_state')+'</label><select data-f="'+i+'" data-k="enabled"><option value="true"'+(f.enabled===true?' selected':'')+'>'+t('t_on')+'</option><option value="false"'+(f.enabled===false?' selected':'')+'>'+t('t_off')+'</option><option value="null"'+(f.enabled==null?' selected':'')+'>'+t('t_undecided')+'</option></select></div></div>';
  return h;}
function critRow(c,i){
  var opts=S.coordinates.map(function(x){return '<option value="'+x.id+'"'+((c.coordinate||'').toUpperCase()===x.id?' selected':'')+'>'+esc(menuLabel(x.id))+'</option>';}).join('')+'<option value="other"'+(c.coordinate==='other'?' selected':'')+'>'+t('t_coord_other')+'</option>';
  var killer=(S.coordinates.filter(function(x){return x.id===(c.coordinate||'').toUpperCase();})[0]||{}).killer;
  var h='<div class="crit"><div class="crit-head"><div class="field"><label>'+t('t_id')+'</label><input type="text" data-c="'+i+'" data-k="id" value="'+esc(c.id)+'"></div>';
  h+='<div class="field"><label>'+t('t_coord')+'</label><select data-c="'+i+'" data-k="coordinate">'+opts+'</select></div>';
  h+='<div class="field"><label>'+t('t_label')+'</label><input type="text" data-c="'+i+'" data-k="label" value="'+esc(c.label||'')+'"></div>';
  h+='<button data-del="'+i+'">'+t('t_remove')+'</button></div>';
  h+='<div class="row" style="margin-top:6px;align-items:center"><div class="field" style="margin:0"><label>'+t('t_where')+'</label><select data-c="'+i+'" data-k="where">'+['public','founder','both'].map(function(w){return '<option value="'+w+'"'+((c.where||'both')===w?' selected':'')+'>'+t('w_'+w)+'</option>';}).join('')+'</select></div>';
  var ST=(TH.thesis.stages||[]);
  if(ST.length)h+='<div class="field" style="margin:0"><label>'+t('t_applies')+'</label><div class="choices">'+ST.map(function(b){var p=presetById(b.id);return '<label><input type="checkbox" name="t-st-'+i+'" value="'+esc(b.id)+'"'+((c.stages||[]).indexOf(b.id)>=0?' checked':'')+'><span>'+esc(p?loc(p.title):b.title||b.id)+'</span></label>';}).join('')+'</div></div>';
  h+='</div>';
  h+='<div class="two"><div class="field"><label>'+t('t_for')+'</label><textarea data-c="'+i+'" data-k="evidence_for">'+esc(c.evidence_for||'')+'</textarea></div>';
  h+='<div class="field"><label>'+t('t_against')+'</label><textarea data-c="'+i+'" data-k="evidence_against">'+esc(c.evidence_against||'')+'</textarea></div></div>';
  lookFor(c).forEach(function(x){h+='<p class="hint">'+(x[0]?'<b>'+esc(x[0])+'</b> · ':'')+esc(t('t_lookfor',x[1]))+'</p>';});
  var sug=(TH.suggestions||[]).filter(function(x){return x.criterion===c.id;});
  if(sug.length){h+='<details class="sug"><summary class="small"><b>'+t('t_sug',sug.length)+'</b> <span class="muted">'+t('t_sug_sub')+'</span></summary>';
    sug.forEach(function(x,j){h+='<div class="sug-item"><div>“'+esc(x.text)+'”</div><div class="small muted">'+esc(t('t_sug_from',x.company,lbl('k_',x.call),x.run))+'</div><div class="row"><button class="small" data-sug="'+i+'" data-side="evidence_for" data-text="'+esc(x.text)+'">'+t('t_sug_for')+'</button><button class="small" data-sug="'+i+'" data-side="evidence_against" data-text="'+esc(x.text)+'">'+t('t_sug_against')+'</button></div></div>';});
    h+='</details>';}
  if(c.killer_candidate||killer)h+='<p class="hint">'+esc(t('t_killer',c.killer_candidate||killer))+'</p>';
  return h+'</div>';}
function loc(o){return o?(o[LANG]||o.en||''):'';}
function presetById(id){return (S.presets||[]).filter(function(x){return x.id===id;})[0];}
function presetSummary(ids){if(!ids.length)return esc(t('t_preset_none_hint'));
  return ids.map(function(id){var p=presetById(id);var cr=p.criteria.map(function(c){return loc(c.label)+' ('+t('w_'+c.where).split(': ')[0]+')';}).join(', ');
    return '<p><b>'+esc(loc(p.title))+': '+esc(loc(p.bet))+'.</b> '+esc(t('t_preset_sum',loc(p.summary),cr,(p.stage.allowed||[]).map(roundName).join(' / '),loc(p.typical_round)))+'</p>';}).join('')+(ids.length>1?'<p>'+esc(t('t_multi'))+'</p>':'');}
function lookFor(c){var lf=c.look_for;if(!lf)return [];if(typeof lf==='string')return [['',lf]];
  return Object.keys(lf).map(function(k){var p=presetById(k);return [k==='*'?'':(p?loc(p.title):k),lf[k]];});}
function drawThesis(){
  var h=pageHead('thesis',t('t_h_sub'),'<button id="t-mode">'+t('ts_simple')+'</button>')+banner()+'<div class="row"><div class="field"><label for="t-pick">'+t('t_edit')+'</label><select id="t-pick">'+thesisOptions(TH&&TH.thesis.name)+'</select></div>';
  h+='<div class="field"><label for="t-new">'+t('t_new')+'</label><div class="row"><input type="text" id="t-new" placeholder="'+esc(t('t_name_ph'))+'"><button id="t-create">'+t('t_create')+'</button></div>';
  h+='<div class="small muted" style="margin:6px 0 4px">'+t('t_preset')+'</div><div class="choices">'+(S.presets||[]).map(function(p){return '<label title="'+esc(loc(p.bet))+'"><input type="checkbox" name="t-preset" value="'+esc(p.id)+'"><span>'+esc(loc(p.title))+'</span></label>';}).join('')+'</div><div class="hint" id="t-preset-sum">'+t('t_preset_none_hint')+'</div></div></div>';
  if(!TH)return h+'<p class="muted">'+t('loading')+'</p>';
  var th=TH.thesis, rv=(th._provenance||{}).reviewed||[];
  h+='<div class="card"><div class="field"><label for="t-desc">'+t('t_desc')+'</label><textarea id="t-desc">'+esc(th.description||'')+'</textarea></div></div>';
  if((th.stages||[]).length)h+='<div class="card"><b>'+t('t_stages')+'</b> <span class="hint">'+t('t_stages_sub')+'</span><ul class="small" style="margin:6px 0 0">'+th.stages.map(function(b){var p=presetById(b.id);return '<li><b>'+esc(p?loc(p.title):b.title)+'</b>: '+esc((b.rounds||[]).map(roundName).join(' / '))+' · '+t('t_n_crit',th.criteria.filter(function(c){return !c.stages||!c.stages.length||c.stages.indexOf(b.id)>=0;}).length)+'</li>';}).join('')+'</ul></div>';
  h+='<h3 style="margin-top:22px">'+t('t_filters')+'</h3><p class="hint">'+t('t_filters_sub')+'</p><div class="card">'+((th.hard_filters||[]).map(filterRow).join('')||'<p class="empty">'+t('t_none')+'</p>')+'</div>';
  h+='<h3 style="margin-top:22px">'+t('t_hunt')+'</h3><p class="hint">'+t('t_hunt_sub')+'</p>'+coordChips('t-hunt',S.coordinates,th.hunt||[]);
  h+='<h3 style="margin-top:22px">'+t('t_criteria')+'</h3><p class="hint">'+t('t_criteria_sub')+'</p>';
  h+=(th.criteria||[]).map(critRow).join('')||'<p class="empty">'+t('t_nocrit')+'</p>';
  h+='<div class="row"><select id="t-addc" aria-label="'+esc(t('t_coord'))+'">'+S.coordinates.map(function(x){return '<option value="'+x.id+'">'+esc(menuLabel(x.id))+'</option>';}).join('')+'</select><button id="t-add">'+t('t_add')+'</button></div>';
  var sf=(th.hard_filters||[]).filter(function(f){return f.kind==='stage';})[0], have=(th.stages||[]).map(function(b){return b.id;});
  var addable=(S.presets||[]).filter(function(p){return have.indexOf(p.id)<0;});
  if((!sf||sf.from_presets)&&addable.length)h+='<div class="row" style="margin-top:10px"><select id="t-addst" aria-label="'+esc(t('t_addst'))+'">'+addable.map(function(p){return '<option value="'+esc(p.id)+'">'+esc(loc(p.title))+': '+esc(loc(p.bet))+'</option>';}).join('')+'</select><button id="t-addst-go">'+t('t_addst')+'</button><span class="hint">'+t('t_addst_sub')+'</span></div>';
  if(TH.check.length)h+='<h3 style="margin-top:22px">'+t('t_check')+'</h3><ul class="problems">'+TH.check.map(function(c){return '<li>'+esc(c.mark)+' '+esc(c.msg)+'</li>';}).join('')+'</ul>';
  if((TH.problems||[]).length)h+='<h3>'+t('t_validation')+'</h3><ul class="problems">'+TH.problems.map(function(p){return '<li class="'+p[0]+'">['+p[0]+'] '+esc(p[1])+'</li>';}).join('')+'</ul>';
  h+='<div class="row" style="margin-top:16px"><button class="primary" id="t-save">'+t('t_save')+'</button><span class="hint">'+esc(t('t_version',TH.version))+'</span></div>';
  h+='<div class="card" style="margin-top:16px"><b>'+t('t_ruled')+'</b> <span class="hint">'+t('t_ruled_sub')+'</span><div class="choices" style="margin-top:8px">';
  ['hard_filters','hunt','criteria'].forEach(function(c){h+='<label><input type="checkbox" name="t-rev" value="'+c+'"'+(rv.indexOf(c)>=0?' checked disabled':'')+'><span>'+t('c_'+c)+'</span></label>';});
  return h+'</div><button id="t-review" style="margin-top:8px">'+t('t_record')+'</button></div>';}
// ── Thesis, simple screen: rounds → checkpoints → filters → save. The full editor is "advanced". ──
function firstThesis(){var mine=(S.theses||[]).filter(function(x){return x.criteria>0;});
  var d=(S.theses||[]).filter(function(x){return x.name===S.default_thesis;})[0];
  return (d&&d.criteria>0)?d.name:(mine[0]||d||{}).name||S.default_thesis;}
function autoName(ids){var base=(ids.length?ids.join('-'):'my-thesis').replace(/[^A-Za-z0-9_-]/g,''),n=base,i=2;
  var have=(S.theses||[]).map(function(x){return x.name;});while(have.indexOf(n)>=0){n=base+'-'+i;i++;}return n;}
// The easy thesis screen: a list of theses, and a four-step flow — rounds, checkpoints,
// regions, review. One question per step; wording edits are folded away until wanted.
var EZ=null; // {step, name, isNew, rounds, cut, cps:{id:{evidence_for,evidence_against}}, order:[], regions:{}, pre:{}}
function cat(){return S.catalog||{checkpoints:[],regions:[]};}
function cpById(id){return cat().checkpoints.filter(function(x){return x.id===id;})[0];}
function cpCriterion(cp){return {id:cp.id,coordinate:cp.coordinate||'other',label:loc(cp.label),where:cp.where||'both',look_for:loc(cp.hint),
  evidence_for:loc(cp.good),evidence_against:loc(cp.worry),killer_candidate:'',from_checkpoint:cp.id};}
function stageFilterFor(rounds,prev){var allowed=[],flag=[];
  rounds.forEach(function(r){var p=presetById(r);if(!p)return;(p.stage.allowed||[]).forEach(function(x){if(allowed.indexOf(x)<0)allowed.push(x);});(p.stage.flag||[]).forEach(function(x){if(flag.indexOf(x)<0)flag.push(x);});});
  var f=JSON.parse(JSON.stringify(prev||{id:'stage',kind:'stage',enabled:null,from_presets:true,
    rule:'Judged on the round the company is raising now, or would raise next if it is not raising. Where that is unclear, the last completed round and when it closed decide, and a cut names both. Flagged stages are kept and marked for the person.'}));
  f.allowed=allowed;f.flag=flag.filter(function(x){return allowed.indexOf(x)<0;});f.from_presets=true;
  f.label='Stage — '+rounds.map(function(r){var p=presetById(r);return p?p.title.en:r;}).join(', ');return f;}
function ezFrom(th,isNew){
  var sf=(th.hard_filters||[]).filter(function(f){return f.kind==='stage';})[0], cps={}, order=[], pre={};
  (th.criteria||[]).forEach(function(c){cps[c.id]=JSON.parse(JSON.stringify(c));order.push(c.id);});
  (th.hard_filters||[]).forEach(function(f){if(f.kind==='precondition')pre[f.id]=f.enabled===true;});
  return {step:isNew?1:4,name:th.name||'',isNew:!!isNew,rounds:(th.rounds||[]).slice(),cut:sf?sf.enabled!==false:true,
    cps:cps,order:order,regions:JSON.parse(JSON.stringify(th.regions||{})),pre:pre,base:th};}
function ezStart(){EZ={step:1,name:'',isNew:true,rounds:[],cut:true,cps:{},order:[],regions:{},pre:{},base:null};
  var d=(S.theses||[]).filter(function(x){return x.name===S.default_thesis;})[0];
  draw();}
function ezPickRecommended(){var cs=cat().checkpoints;
  cs.forEach(function(cp){if((cp.recommended_for||[]).some(function(r){return EZ.rounds.indexOf(r)>=0;})&&!EZ.cps[cp.id]){EZ.cps[cp.id]=cpCriterion(cp);}});
  EZ.order=cs.map(function(c){return c.id;}).filter(function(id){return EZ.cps[id];}).concat(EZ.order.filter(function(id){return EZ.cps[id]&&!cpById(id);}));}
function ezSteps(){var names=[t('ez_s1'),t('ez_s2'),t('ez_s3'),t('ez_s4')];
  return '<ol class="steps">'+names.map(function(n,i){return '<li class="'+(EZ.step===i+1?'on':EZ.step>i+1?'done':'')+'"><button data-goto="'+(i+1)+'"'+(EZ.isNew&&EZ.step<i+1?' disabled':'')+'>'+esc(n)+'</button></li>';}).join('')+'<li><button id="ez-close" class="linkish">'+t('ez_close')+'</button></li></ol>';}
function ezNav(next,label){return '<div class="row ez-nav">'+(EZ.step>1?'<button id="ez-back">'+t('ez_back')+'</button>':'<button id="ez-cancel">'+t('ts_cancel')+'</button>')+
  '<button class="primary" id="ez-next">'+(label||t('ez_next'))+'</button></div>';}
function ezStep1(){var h='<h3>'+t('ez_q1')+'</h3><p class="hint">'+t('ez_q1_sub')+'</p><div class="pick">';
  (S.presets||[]).forEach(function(p){h+='<label class="pcard"><input type="checkbox" name="ez-round" value="'+esc(p.id)+'"'+(EZ.rounds.indexOf(p.id)>=0?' checked':'')+'><span><b>'+esc(loc(p.title))+'</b><span class="small muted">'+esc(t('ts_bet',loc(p.bet)))+'</span></span></label>';});
  h+='</div><label class="toggle"><input type="checkbox" id="ez-cut"'+(EZ.cut?' checked':'')+'><span>'+t('ez_cut')+'</span></label>';
  return h+ezNav();}
function ezStep2(){var h='<h3>'+t('ez_q2')+'</h3><p class="hint">'+t('ez_q2_sub')+'</p><div class="pick">';
  cat().checkpoints.forEach(function(cp){var rec=(cp.recommended_for||[]).some(function(r){return EZ.rounds.indexOf(r)>=0;});
    h+='<label class="pcard" title="'+esc(loc(cp.hint))+'"><input type="checkbox" name="ez-cp" value="'+esc(cp.id)+'"'+(EZ.cps[cp.id]?' checked':'')+'><span><b>'+esc(loc(cp.label))+'</b><span class="small muted">'+esc(loc(cp.short)||'')+'</span>'+(rec?'<span class="tag">'+t('ts_rec')+'</span>':'')+'</span></label>';});
  h+='</div>';
  var chosen=EZ.order.filter(function(id){return EZ.cps[id];});
  if(chosen.length){h+='<details class="ez-edit"><summary>'+t('ez_edit',chosen.length)+'</summary><p class="hint">'+t('ez_edit_sub')+'</p>';
    chosen.forEach(function(id){var c=EZ.cps[id], cp=cpById(id);
      h+='<div class="scrit"><div class="scrit-h"><b>'+esc(c.label)+'</b>'+(cp?' <button class="linkish small" data-reset="'+esc(id)+'">'+t('ts_reset')+'</button>':'')+'</div>';
      h+='<div class="two"><div class="field"><label>'+t('ts_for')+'</label><textarea data-ez="'+esc(id)+'" data-k="evidence_for">'+esc(c.evidence_for||'')+'</textarea></div>';
      h+='<div class="field"><label>'+t('ts_against')+'</label><textarea data-ez="'+esc(id)+'" data-k="evidence_against">'+esc(c.evidence_against||'')+'</textarea></div></div>';
      (TH&&TH.thesis.name===EZ.name?(TH.suggestions||[]):[]).filter(function(x){return x.criterion===id;}).forEach(function(x){
        h+='<div class="sug-item small">“'+esc(x.text)+'” <span class="muted">'+esc(t('t_sug_from',x.company,lbl('k_',x.call),x.run))+'</span> <button class="small" data-sug="'+esc(id)+'" data-side="'+x.side+'" data-text="'+esc(x.text)+'">'+t(x.side==='evidence_for'?'t_sug_for':'t_sug_against')+'</button></div>';});
      h+='</div>';});
    h+='</details>';}
  return h+ezNav();}
function ezStep3(){var h='<h3>'+t('ez_q3')+'</h3><p class="hint">'+t('ez_q3_sub')+'</p><div class="chips-row">';
  cat().regions.forEach(function(r){h+='<label class="rchip"><input type="checkbox" name="ez-region" value="'+esc(r.id)+'"'+(EZ.regions[r.id]===true?' checked':'')+'><span>'+esc(loc(r.name))+'</span></label>';});
  h+='</div>';
  var qs=cat().regions.filter(function(r){return EZ.regions[r.id]===true&&r.precondition&&r.question;});
  if(qs.length){h+='<div class="card" style="margin-top:14px"><b>'+t('ez_pre')+'</b><p class="hint">'+t('ez_pre_sub')+'</p>';
    qs.forEach(function(r){h+='<label class="toggle"><input type="checkbox" data-pre="'+esc(r.precondition)+'"'+(EZ.pre[r.precondition]?' checked':'')+'><span><b>'+esc(loc(r.name))+'</b>: '+esc(loc(r.question))+'</span></label>';});
    h+='</div>';}
  return h+ezNav();}
function ezStep4(){var R=EZ.rounds.map(function(r){var p=presetById(r);return p?loc(p.title):r;}),
  C=EZ.order.filter(function(id){return EZ.cps[id];}).map(function(id){return EZ.cps[id].label;}),
  G=cat().regions.filter(function(r){return EZ.regions[r.id]===true;}).map(function(r){return loc(r.name);}),
  P=cat().regions.filter(function(r){return EZ.regions[r.id]===true&&r.precondition&&EZ.pre[r.precondition];}).map(function(r){return loc(r.name)+': '+loc(r.question);});
  var row=function(step,label,val){return '<div class="sumrow"><div class="small muted">'+label+'</div><div>'+(val||'<span class="muted">'+t('ez_none')+'</span>')+'</div><button class="linkish small" data-goto="'+step+'">'+t('ez_change')+'</button></div>';};
  var h='<h3>'+t('ez_q4')+'</h3><div class="card">';
  h+=row(1,t('ez_s1'),esc(R.join(', '))+(R.length?'<div class="small muted">'+esc(EZ.cut?t('ez_cut_on'):t('ez_cut_off'))+'</div>':''));
  h+=row(2,t('ez_s2'),C.length?esc(C.join(', ')):'');
  h+=row(3,t('ez_s3'),esc(G.join(', '))+(P.length?'<div class="small muted">'+P.map(esc).join('<br>')+'</div>':''));
  h+='</div>';
  if(EZ.isNew)h+='<div class="field" style="margin-top:12px"><label for="ez-name">'+t('ez_name')+'</label><input type="text" id="ez-name" value="'+esc(EZ.name||autoName(EZ.rounds))+'"></div>';
  h+='<p class="hint">'+t('ez_final_sub')+'</p>';
  return h+ezNav(null,t('ez_finish'));}
function ezApply(th){
  th.rounds=EZ.rounds.slice();
  var i=-1;(th.hard_filters||[]).forEach(function(f,j){if(f.kind==='stage')i=j;});
  if(EZ.rounds.length){var nf=stageFilterFor(EZ.rounds,i>=0&&th.hard_filters[i].from_presets?th.hard_filters[i]:null);nf.enabled=EZ.cut;
    if(i>=0)th.hard_filters[i]=nf;else th.hard_filters.unshift(nf);}
  th.criteria=EZ.order.filter(function(id){return EZ.cps[id];}).map(function(id){return EZ.cps[id];});
  th.regions={};cat().regions.forEach(function(r){th.regions[r.id]=EZ.regions[r.id]===true;});
  (th.hard_filters||[]).forEach(function(f){if(f.kind==='precondition'){var r=cat().regions.filter(function(x){return x.precondition===f.id;})[0];
    if(r&&EZ.regions[r.id]===true)f.enabled=!!EZ.pre[f.id];}});
  delete th.stages;th.criteria.forEach(function(c){delete c.stages;});
  return th;}
function ezCollect(){
  if(EZ.step===1){EZ.rounds=vals('ez-round');EZ.cut=document.getElementById('ez-cut').checked;}
  if(EZ.step===2){Array.prototype.forEach.call(document.querySelectorAll('textarea[data-ez]'),function(el){if(EZ.cps[el.dataset.ez])EZ.cps[el.dataset.ez][el.dataset.k]=el.value;});}
  if(EZ.step===3){EZ.regions={};vals('ez-region').forEach(function(id){EZ.regions[id]=true;});
    Array.prototype.forEach.call(document.querySelectorAll('[data-pre]'),function(el){EZ.pre[el.dataset.pre]=el.checked;});}
  if(EZ.step===4){var n=document.getElementById('ez-name');if(n)EZ.name=n.value.trim();}}
function ezFinish(){
  var done=function(name){return api('POST','/api/thesis/'+encodeURIComponent(name)+'/review',{concerns:['hard_filters','hunt','criteria']})
    .then(function(d){TH=d;var n=EZ.name;EZ=null;toast(t('ez_saved',n));return load();});};
  var put=function(th){return api('PUT','/api/thesis/'+encodeURIComponent(th.name),{thesis:th}).then(function(){return done(th.name);});};
  if(EZ.isNew){var name=(EZ.name||autoName(EZ.rounds)).trim().replace(/[^\p{L}\p{N}_-]+/gu,'-').replace(/^[-_]+/,'');EZ.name=name;
    return api('POST','/api/thesis-new',{name:name,base:S.default_thesis,rounds:EZ.rounds,lang:LANG,make_default:true})
      .then(function(d){return put(ezApply(d.thesis));});}
  return put(ezApply(JSON.parse(JSON.stringify(EZ.base))));}
var RENAME=null;
function thesisCard(x){var th=x.detail;
  if(RENAME===x.name)return '<div class="card tcard"><div style="flex:1"><div class="row tren"><input type="text" id="t-rename" value="'+esc(x.name)+'" aria-label="'+esc(t('ez_rename'))+'" maxlength="80"><button class="primary" id="t-rename-ok">'+t('ts_save')+'</button><button id="t-rename-no">'+t('ts_cancel')+'</button></div><div class="hint" style="margin-top:6px">'+t('ez_rename_hint')+'</div></div>';
  return '<div class="card tcard"><div><b>'+esc(x.name)+'</b>'+(x.name===S.default_thesis?' <span class="tag">'+t('ez_default')+'</span>':'')+
    (x.pending.length?' <span class="tag warn">'+t('ez_pending')+'</span>':'')+'<div class="small muted">'+esc(t('ez_card',x.criteria,(x.regions_in||[]).length))+'</div></div>'+
    '<div class="row"><button data-rename="'+esc(x.name)+'">'+t('ez_rename')+'</button><button data-edit="'+esc(x.name)+'">'+t('ez_edit_btn')+'</button>'+(x.name!==S.default_thesis&&x.criteria?'<button data-default="'+esc(x.name)+'">'+t('ez_make_default')+'</button>':'')+'</div></div>';}
function drawThesisSimple(){
  var h=pageHead('thesis',t('t_h_sub'),'<button id="t-mode">'+t('ts_adv')+'</button>')+banner(!!EZ||!(S.theses||[]).some(function(x){return x.criteria>0;}));
  if(!EZ&&!(S.theses||[]).some(function(x){return x.criteria>0;}))EZ={step:1,name:'',isNew:true,rounds:[],cut:true,cps:{},order:[],regions:{},pre:{},base:null};
  if(EZ)return h+(EZ.isNew&&EZ.step===1?'<p class="sub muted">'+t('ez_intro')+'</p>':'<p class="sub muted">'+esc(EZ.isNew?t('ez_new'):t('ez_editing',EZ.name))+'</p>')+
    ezSteps()+'<div class="card ez">'+[ezStep1,ezStep2,ezStep3,ezStep4][EZ.step-1]()+'</div>';
  h+='<p class="sub muted">'+t('ez_list_sub')+'</p>';
  h+=(S.theses||[]).filter(function(x){return x.criteria>0||x.name===S.default_thesis;}).map(thesisCard).join('');
  return h+'<button class="primary" id="ez-new" style="margin-top:6px">'+t('ez_new_btn')+'</button>';}
function wireThesisSimple(){
  document.getElementById('t-mode').onclick=function(){EZ=null;setThMode('advanced');};
  var nb=document.getElementById('ez-new');if(nb)nb.onclick=ezStart;
  Array.prototype.forEach.call(document.querySelectorAll('[data-edit]'),function(b){b.onclick=function(){
    api('GET','/api/thesis/'+encodeURIComponent(b.dataset.edit)).then(function(d){TH=d;EZ=ezFrom(d.thesis,false);draw();});};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-rename]'),function(b){b.onclick=function(){RENAME=b.dataset.rename;draw();var i=document.getElementById('t-rename');if(i){i.focus();i.select();}};});
  var rk=document.getElementById('t-rename-ok');if(rk){var go=function(){var to=document.getElementById('t-rename').value.trim().replace(/\s+/g,'-');
      if(!to||to===RENAME){RENAME=null;draw();return;}
      api('POST','/api/thesis/'+encodeURIComponent(RENAME)+'/rename',{to:to}).then(function(){RENAME=null;toast(t('ez_renamed',to));return load();}).catch(function(e){toast(e.message);});};
    rk.onclick=go;document.getElementById('t-rename').onkeydown=function(e){if(e.key==='Enter')go();if(e.key==='Escape'){RENAME=null;draw();}};
    document.getElementById('t-rename-no').onclick=function(){RENAME=null;draw();};}
  Array.prototype.forEach.call(document.querySelectorAll('[data-default]'),function(b){b.onclick=function(){
    api('POST','/api/settings',{default_thesis:b.dataset.default}).then(function(){return load();}).then(function(){toast(t('ez_default_set'));}).catch(function(e){toast(e.message);});};});
  if(!EZ)return;
  Array.prototype.forEach.call(document.querySelectorAll('[data-goto]'),function(b){b.onclick=function(){ezCollect();EZ.step=+b.dataset.goto;draw();};});
  var bk=document.getElementById('ez-back');if(bk)bk.onclick=function(){ezCollect();EZ.step--;draw();};
  var cc=document.getElementById('ez-cancel');if(cc)cc.onclick=function(){EZ=null;draw();};
  var cl=document.getElementById('ez-close');if(cl)cl.onclick=function(){EZ=null;draw();};
  document.getElementById('ez-next').onclick=function(){ezCollect();
    if(EZ.step===1){if(!EZ.rounds.length){toast(t('ts_pick'));return;}if(EZ.isNew||!EZ.order.length)ezPickRecommended();}
    if(EZ.step===2&&!EZ.order.some(function(id){return EZ.cps[id];})){toast(t('ez_pick_cp'));return;}
    if(EZ.step===4){ezFinish().catch(function(e){toast((e.data&&e.data.problems?e.data.problems.map(function(p){return p[1];}).slice(0,2).join(' / '):e.message));});return;}
    EZ.step++;draw();window.scrollTo(0,0);};
  Array.prototype.forEach.call(document.querySelectorAll('input[name=ez-cp]'),function(cb){cb.onchange=function(){ezCollect();
    if(cb.checked){var cp=cpById(cb.value);if(cp&&!EZ.cps[cp.id])EZ.cps[cp.id]=cpCriterion(cp);if(EZ.order.indexOf(cb.value)<0)EZ.order.push(cb.value);
      var o=cat().checkpoints.map(function(c){return c.id;});EZ.order.sort(function(a,b){var i=o.indexOf(a),j=o.indexOf(b);return (i<0?99:i)-(j<0?99:j);});}
    else delete EZ.cps[cb.value];
    var open=document.querySelector('details.ez-edit');var wasOpen=open&&open.open;draw();var d=document.querySelector('details.ez-edit');if(d&&wasOpen)d.open=true;};});
  Array.prototype.forEach.call(document.querySelectorAll('input[name=ez-region]'),function(cb){cb.onchange=function(){ezCollect();
    var r=cat().regions.filter(function(x){return x.id===cb.value;})[0];
    if(cb.checked&&r&&r.precondition&&EZ.pre[r.precondition]===undefined)EZ.pre[r.precondition]=true;draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-reset]'),function(b){b.onclick=function(){ezCollect();var cp=cpById(b.dataset.reset);
    if(cp){EZ.cps[cp.id].evidence_for=loc(cp.good);EZ.cps[cp.id].evidence_against=loc(cp.worry);}draw();document.querySelector('details.ez-edit').open=true;};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-sug]'),function(b){b.onclick=function(){ezCollect();var c=EZ.cps[b.dataset.sug];if(!c)return;
    var cur=(c[b.dataset.side]||'').trim();c[b.dataset.side]=cur?cur+'\n'+b.dataset.text:b.dataset.text;draw();document.querySelector('details.ez-edit').open=true;toast(t('t_sug_added'));};});}
function collectThesis(){
  var th=JSON.parse(JSON.stringify(TH.thesis));
  var de=document.getElementById('t-desc');if(de)th.description=de.value;
  Array.prototype.forEach.call(document.querySelectorAll('[data-f]'),function(el){var f=th.hard_filters[+el.dataset.f],k=el.dataset.k,v=el.value;
    if(k==='enabled')f.enabled=v==='true'?true:v==='false'?false:null;
    else if(k==='allowed'||k==='flag')f[k]=v.split(',').map(function(s){return s.trim();}).filter(Boolean);
    else f[k]=v;});
  if(document.querySelector('input[name="t-hunt"]'))th.hunt=vals('t-hunt');
  Array.prototype.forEach.call(document.querySelectorAll('[data-c]'),function(el){th.criteria[+el.dataset.c][el.dataset.k]=el.value;});
  if((th.stages||[]).length)th.criteria.forEach(function(c,i){if(document.querySelector('input[name="t-st-'+i+'"]'))c.stages=vals('t-st-'+i);});
  return th;}
function loadThesis(name){return api('GET','/api/thesis/'+encodeURIComponent(name)).then(function(d){TH=d;draw();});}
function wireThesis(){
  document.getElementById('t-pick').onchange=function(e){loadThesis(e.target.value);};
  document.getElementById('t-mode').onclick=function(){setThMode('simple');};
  document.getElementById('t-create').onclick=function(){var n=document.getElementById('t-new').value.trim();
    var pr=vals('t-preset');
    api('POST','/api/thesis-new',{name:n,base:TH?TH.thesis.name:S.default_thesis,presets:pr,lang:LANG}).then(function(d){TH=d;return load();}).then(function(){toast(t(pr.length?'t_created_preset':'t_created',n));}).catch(function(e){toast(e.message);});};
  Array.prototype.forEach.call(document.querySelectorAll('input[name=t-preset]'),function(cb){cb.onchange=function(){document.getElementById('t-preset-sum').innerHTML=presetSummary(vals('t-preset'));};});
  if(!TH)return;
  document.getElementById('t-add').onclick=function(){var th=collectThesis(), id=document.getElementById('t-addc').value, c=S.coordinates.filter(function(x){return x.id===id;})[0];
    var cid=id, n=2;while(th.criteria.some(function(x){return x.id===cid;}))cid=id+'x'+(n++);
    th.criteria.push({id:cid,coordinate:id,label:c.name,evidence_for:'',evidence_against:''});TH.thesis=th;draw();};
  Array.prototype.forEach.call(document.querySelectorAll('[data-del]'),function(b){b.onclick=function(){var th=collectThesis();th.criteria.splice(+b.dataset.del,1);TH.thesis=th;draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('select[data-k=coordinate]'),function(s){s.onchange=function(){TH.thesis=collectThesis();draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-sug]'),function(b){b.onclick=function(){
    var th=collectThesis(), c=th.criteria[+b.dataset.sug], cur=(c[b.dataset.side]||'').trim();
    c[b.dataset.side]=cur?cur+'\n'+b.dataset.text:b.dataset.text;TH.thesis=th;draw();toast(t('t_sug_added'));};});
  var as=document.getElementById('t-addst-go');
  if(as)as.onclick=function(){api('POST','/api/thesis/'+encodeURIComponent(TH.thesis.name)+'/add-preset',{preset:document.getElementById('t-addst').value,lang:LANG})
    .then(function(d){TH=d;toast(t('t_addst_done'));return load();}).catch(function(e){toast(e.message);});};
  document.getElementById('t-save').onclick=function(){var th=collectThesis();
    api('PUT','/api/thesis/'+encodeURIComponent(th.name),{thesis:th}).then(function(d){TH=d;toast(t('t_saved'));return load();})
      .catch(function(e){if(e.data&&e.data.problems){TH.thesis=th;TH.problems=e.data.problems;draw();}toast(t('t_notsaved'));});};
  document.getElementById('t-review').onclick=function(){
    api('POST','/api/thesis/'+encodeURIComponent(TH.thesis.name)+'/review',{concerns:vals('t-rev')}).then(function(d){TH=d;toast(t('t_recorded'));return load();}).catch(function(e){toast(e.message);});};}

function langSelect(id,cur){return '<select id="'+id+'">'+['en','ko'].map(function(l){return '<option value="'+l+'"'+(cur===l?' selected':'')+'>'+t('l_'+l)+'</option>';}).join('')+'</select>';}
function drawSettings(){
  var L=S.language||{};
  var h=pageHead('settings')+'<div class="card">';
  h+='<div class="field"><label for="s-ui">'+t('s_ui')+'</label>'+langSelect('s-ui',LANG)+'<span class="hint">'+t('s_ui_sub')+'</span></div>';
  h+='<div class="field"><label for="s-out">'+t('s_out')+'</label>'+langSelect('s-out',L.artifacts==='ko'?'ko':'en')+'<span class="hint">'+t('s_out_sub')+'</span></div>';
  h+='<div class="field"><label for="s-name">'+t('s_name')+'</label><input type="text" id="s-name" value="'+esc(S.decider_name||'')+'"><span class="hint">'+t('s_name_sub')+'</span></div>';
  h+='<button class="primary" id="s-save">'+t('s_save')+'</button></div>';
  var K=S.api_keys||[];
  if(K.length){h+='<h3 style="margin-top:26px">'+t('k_h')+'</h3><p class="hint">'+t('k_sub')+'</p><div class="card keys">';
    K.forEach(function(k){h+='<div class="krow"><label for="k-'+esc(k.name)+'"><b>'+esc(k.name)+'</b>'+(k.set?' <span class="status rs-ready">'+t('k_set')+'</span>':'')+'<span class="hint" title="'+esc(k.sources.join(', '))+'">'+esc(k.sources.join(', '))+'</span></label><input type="password" autocomplete="off" id="k-'+esc(k.name)+'" data-key="'+esc(k.name)+'" placeholder="'+esc(k.set?t('k_keep'):t('k_paste'))+'"></div>';});
    h+='<button class="primary" id="k-save">'+t('k_save')+'</button> <span class="hint">'+t('k_clear')+'</span></div>';}
  // the phone: the same app over Tailscale or the same Wi-Fi, with a private link
  h+='<h3 style="margin-top:26px">'+t('ph_h')+'</h3><div class="card" id="phone-card"><p class="hint">'+t('ph_wait')+'</p></div>';
  return h;}
function drawPhone(){var el=document.getElementById('phone-card');if(!el)return;
  fetch('/api/phone').then(function(r){return r.json();}).then(function(j){var h='';
    if(!j.on){h='<p>'+t('ph_off')+'</p><pre class="cmd">cd ~/Documents/dealgate\nbash trial.command --phone</pre><p class="hint">'+t('ph_ts')+'</p>';}
    else if(!(j.links||[]).length){h='<p>'+t('ph_nolink')+'</p>';}
    else{h='<p>'+t('ph_on')+'</p>'+j.links.map(function(l){return '<div class="ph-link"><span class="status">'+t(l.via==='tailscale'?'ph_ts_l':'ph_wifi_l')+'</span><code>'+esc(l.url)+'</code><button type="button" data-copy="'+esc(l.url)+'">'+t('ph_copy')+'</button></div>';}).join('')+
      '<p class="hint">'+t('ph_private')+'</p>'+(j.links.some(function(l){return l.via==='tailscale';})?'':'<p class="hint">'+t('ph_ts')+'</p>');}
    el.innerHTML=h;
    Array.prototype.forEach.call(el.querySelectorAll('[data-copy]'),function(b){b.onclick=function(){try{navigator.clipboard.writeText(b.dataset.copy);b.textContent=t('ph_copied');}catch(e){}};});})
  .catch(function(){el.innerHTML='';});}
function wireSettings(){drawPhone();
  var ks=document.getElementById('k-save');if(ks)ks.onclick=function(){var keys={};
    Array.prototype.forEach.call(document.querySelectorAll('[data-key]'),function(i){if(i.value!=='')keys[i.dataset.key]=i.value==='-'?'':i.value;});
    api('POST','/api/settings',{keys:keys}).then(function(){toast(t('s_saved'));load();}).catch(function(e){toast(e.message);});};
  document.getElementById('s-save').onclick=function(){
  var ui=document.getElementById('s-ui').value;
  api('POST','/api/settings',{ui:ui,artifacts:document.getElementById('s-out').value,name:document.getElementById('s-name').value})
    .then(function(){try{localStorage.setItem('dealgate:ui',ui);}catch(e){}if(ui!==LANG)location.reload();else{toast(t('s_saved'));load();}})
    .catch(function(e){toast(e.message);});};}

// ── About: what this app is for, and how its agents hand work to each other ──
// node kinds: person (you decide), agent (AI, gathers), code (checks, never judges), page (what you read)
function fnode(kind,title,sub,extra){return '<div class="fn fn-'+kind+'"><span class="fn-k">'+t('ab_k_'+kind)+'</span><b>'+title+'</b>'+(sub?'<span class="fn-s">'+sub+'</span>':'')+(extra||'')+'</div>';}
function farrow(lbl){return '<div class="fa" aria-hidden="true"><svg viewBox="0 0 40 12" preserveAspectRatio="none"><path d="M0 6h36M31 1l5 5-5 5"/></svg>'+(lbl?'<span>'+lbl+'</span>':'')+'</div>';}
function flow(nodes){return '<div class="flow">'+nodes.join('')+'</div>';}
function drawAbout(){
  var h=pageHead('about',t('ab_sub'));
  h+='<div class="ab-princ">'+['p1','p2','p3','p4'].map(function(k){return '<div class="card ab-p"><b>'+t('ab_'+k)+'</b><span>'+t('ab_'+k+'_d')+'</span></div>';}).join('')+'</div>';
  h+='<h2>'+t('ab_how')+'</h2><div class="ab-legend">'+['person','agent','code','page'].map(function(k){return '<span><i class="lg lg-'+k+'"></i>'+t('ab_k_'+k)+' · '+t('ab_k_'+k+'_d')+'</span>';}).join('')+'</div>';
  var lanes='<span class="fn-lanes">'+['money','tech','demand','entity','people','offframe'].map(function(l){return '<i>'+t('ab_lane_'+l)+'</i>';}).join('')+'</span>';
  h+='<div class="card ab-flow"><h3>'+t('tab_discover')+'</h3><p class="muted small">'+t('ab_d_sub')+'</p>'+flow([
    fnode('person',t('ab_d1'),t('ab_d1_s')),farrow(),
    fnode('agent',t('ab_d2'),t('ab_d2_s'),lanes),farrow(t('ab_blind')),
    fnode('code',t('ab_d3'),t('ab_d3_s')),farrow(),
    fnode('page',t('ab_d4'),t('ab_d4_s')),farrow(),
    fnode('person',t('ab_d5'),t('ab_d5_s'))])+'</div>';
  h+='<div class="ab-join" aria-hidden="true"><svg viewBox="0 0 12 28"><path d="M6 0v24M1 19l5 5 5-5"/></svg><span>'+t('ab_join')+'</span></div>';
  h+='<div class="card ab-flow"><h3>'+t('tab_evaluate')+'</h3><p class="muted small">'+t('ab_e_sub')+'</p>'+flow([
    fnode('agent',t('ab_e1'),t('ab_e1_s')),farrow(),
    fnode('person',t('ab_e2'),t('ab_e2_s')),farrow(),
    fnode('agent',t('ab_e3'),t('ab_e3_s')),farrow(),
    fnode('agent',t('ab_e4'),t('ab_e4_s')),farrow(),
    fnode('agent',t('ab_e5'),t('ab_e5_s')),farrow(),
    fnode('agent',t('ab_e5b'),t('ab_e5b_s')),farrow(),
    fnode('code',t('ab_e6'),t('ab_e6_s'))])+
    '<div class="ab-join ab-join-in" aria-hidden="true"><svg viewBox="0 0 12 28"><path d="M6 0v24M1 19l5 5 5-5"/></svg><span>'+t('ab_e_join')+'</span></div><div class="flow flow-2">'+fnode('agent',t('ab_e7'),t('ab_e7_s'),'<span class="fn-opt">'+t('ab_opt')+'</span>')+farrow()+
    fnode('page',t('ab_e8'),t('ab_e8_s'))+farrow()+fnode('person',t('ab_e9'),t('ab_e9_s'))+farrow()+fnode('page',t('ab_e10'),t('ab_e10_s'))+'</div><p class="small muted ab-upd">'+t('ab_e_upd')+'</p></div>';
  // how the report is made: the person's calls and marks, put into words, checked, reviewed
  h+='<div class="card ab-flow"><h3>'+t('ab_r_h')+'</h3><p class="muted small">'+t('ab_r_sub')+'</p>'+flow([
    fnode('person',t('ab_r1'),t('ab_r1_s')),farrow(),
    fnode('agent',t('ab_r2'),t('ab_r2_s')),farrow(),
    fnode('code',t('ab_r3'),t('ab_r3_s')),farrow(),
    fnode('agent',t('ab_r4'),t('ab_r4_s')),farrow(),
    fnode('page',t('ab_r5'),t('ab_r5_s')),farrow(),
    fnode('person',t('ab_r6'),t('ab_r6_s'))])+
    '<div class="ab-cols"><div><h4>'+t('ab_r_checks')+'</h4><ul class="ab-guard">'+['c1','c2','c3','c4','c5','c6'].map(function(k){return '<li>'+t('ab_r_'+k)+'</li>';}).join('')+'</ul></div>'+
    '<div><h4>'+t('ab_r_shape')+'</h4><ol class="ab-guard">'+['s1','s2','s3','s4','s5'].map(function(k){return '<li>'+t('ab_r_'+k)+'</li>';}).join('')+'</ol></div></div>'+
    '<p class="small muted ab-upd">'+t('ab_r_after')+'</p></div>';
  h+='<div class="card ab-flow ab-thesis">'+fnode('person',t('ab_t'),t('ab_t_s'))+'<p class="small muted">'+t('ab_t_d')+'</p></div>';
  h+='<h2>'+t('ab_agents')+'</h2><div class="card ab-tbl"><table class="plain"><tr><th>'+t('ab_c_agent')+'</th><th>'+t('ab_c_does')+'</th><th>'+t('ab_c_not')+'</th></tr>'+
    ['sourcer','identify','screener','verifier','integrator','lenses','narrator','reviewer','code'].map(function(k){return '<tr><td><b>'+t('ab_a_'+k)+'</b><div class="small muted">'+t('ab_a_'+k+'_w')+'</div></td><td>'+t('ab_a_'+k+'_do')+'</td><td>'+t('ab_a_'+k+'_no')+'</td></tr>';}).join('')+'</table></div>';
  h+='<h2>'+t('ab_guard')+'</h2><ul class="ab-guard">'+['g1','g2','g3','g4'].map(function(k){return '<li>'+t('ab_'+k)+'</li>';}).join('')+'</ul>';
  return h;}
function draw(){
  drawTabs();
  var el=document.getElementById('app');
  if(!S)return;
  if(TAB==='runs'){el.innerHTML=drawRuns();wireRuns();}
  else if(TAB==='discover'){el.innerHTML=drawDiscover();wireDiscover();}
  else if(TAB==='evaluate'){el.innerHTML=drawEvaluate();wireEvaluate();}
  else if(TAB==='thesis'){
    if(THMODE==='simple'){el.innerHTML=drawThesisSimple();wireThesisSimple();}
    else{el.innerHTML=drawThesis();wireThesis();if(!TH)loadThesis(firstThesis());}}
  else if(TAB==='settings'){el.innerHTML=drawSettings();wireSettings();}
  else if(TAB==='about'){el.innerHTML=drawAbout();}
  Array.prototype.forEach.call(document.querySelectorAll('[data-go]'),function(a){a.onclick=function(e){e.preventDefault();setTab(a.dataset.go);};});
}
var hh=(location.hash||'').slice(1);if(TABS.indexOf(hh)>=0)TAB=hh;
drawTabs();document.getElementById('app').innerHTML='<p class="muted">'+t('loading')+'</p>';
load().then(function(){setTab(TAB);}).catch(function(e){document.getElementById('app').innerHTML='<p class="banner">'+esc(t('unreachable',e.message))+'</p>';});
setInterval(function(){
  // Refresh the run list in the background, but never while a log is open (it polls itself) or
  // while the person is typing in a form on it (a redraw would drop focus and the cursor).
  if(TAB==='runs'&&!OPENLOG&&!ADDMAT&&!RENRUN&&!document.hidden)load();},8000);
})();
