// Shared by matrix.html and report.html: evidence lookup, the cell panel,
// the person's calls, and export. Calls live in `store` under one key per run,
// so both pages see the same calls in the same browser.
var TH=D.thesis, CR=TH.criteria, CO=D.companies, EV=D.evidence||{cells:[]};
var CELLS={};(EV.cells||[]).forEach(function(c){CELLS[c.company+'::'+c.criterion]=c;});
// A filter the person has not decided (enabled: null) or turned off is not applied: the banner says
// so once; it is not repeated per company as something to read first.
var FOFF={};((D.thesis||{}).hard_filters||[]).forEach(function(f){if(f.enabled!==true)FOFF[f.id]=1;});
function filterShown(f){return !FOFF[f.filter_id];}
var FILT={};(EV.filters||[]).filter(filterShown).forEach(function(f){(FILT[f.company]=FILT[f.company]||[]).push(f);});
var PERS=D.personas||{personas:[],cells:[]}, PBY={};
(PERS.cells||[]).forEach(function(p){(PBY[p.company+'::'+p.criterion]=PBY[p.company+'::'+p.criterion]||[]).push(p);});
var PNAME={};(PERS.personas||[]).forEach(function(p){PNAME[p.id]=p;});
var GRADES={'independent':1,'self-reported':1,'unverified':1};
// Which criteria apply to each company (its stage), computed by thesis.py — the page only reads it.
var APPL=D.applicable||{}, STAGES={};(TH.stages||[]).forEach(function(b){STAGES[b.id]=b;});
function na(slug,cid){var a=APPL[slug];return !!(a&&a.criteria&&a.criteria.indexOf(cid)<0);}
function applicableCR(slug){return CR.filter(function(c){return !na(slug,c.id);});}
function stageText(slug){var a=APPL[slug];if(!a||a.how==='n/a')return '';
  if(a.stage){var ti=(STAGES[a.stage]||{}).title||a.stage;
    return ti.toLowerCase()===String(a.round).toLowerCase()?t('stage_at1',ti,t('how_'+a.how)):t('stage_at',ti,a.round,t('how_'+a.how));}
  return a.how==='outside'?t('stage_outside',a.round):t('stage_unknown');}
function hintFor(cr,slug){var lf=cr.look_for;if(!lf)return '';if(typeof lf==='string')return lf;
  var a=APPL[slug]||{};return lf[a.stage]||lf['*']||Object.keys(lf).map(function(k){return lf[k];})[0]||'';}
// Worked out in render.py from the evidence (checks.py): claim states, thin cells, updates.
var CLAIMS={};(D.claims||[]).forEach(function(c){CLAIMS[c.company+'::'+c.ref]=c;});
var THIN={};(D.thin||[]).forEach(function(x){THIN[x.company+'::'+x.criterion]=x.reasons;});
var UPD=D.updates||{cells:{},after_call:[]}, AFTER={};(UPD.after_call||[]).forEach(function(k){AFTER[k]=1;});
var AREAS=D.areas||[];
var AREA_IDS=D.area_ids||[];
function isArea(id){return AREA_IDS.indexOf(id)>=0;}
function areaCells(slug){return AREAS.filter(function(a){return CELLS[slug+'::'+a];});}
function claimsOf(slug){var order={};CR.forEach(function(c,i){order[c.id]=i;});AREAS.forEach(function(a,i){order[a]=CR.length+i;});
  return (D.claims||[]).filter(function(c){return c.company===slug;}).sort(function(a,b){return (order[a.criterion]||0)-(order[b.criterion]||0);});}
function claimChip(c){return '<span class="cl cl-'+esc(c.state)+'">'+esc(t('cl_'+c.state))+(c.by&&c.by.length?' <span class="cl-by">'+esc(t('cl_by',c.by.join(', ')))+'</span>':'')+'</span>';}
function itemByRef(slug,ref){var out=null;(EV.cells||[]).forEach(function(c){if(c.company!==slug)return;['for','against'].forEach(function(s){(c[s]||[]).forEach(function(it){if(it.ref===ref)out={it:it,side:s,cell:c};});});});return out;}
// A gap the company answered in its material stays a question: the answer is a claim to check.
function gapQ(k,lab,g){return {k:k,crit:lab,text:(g.ask||t('q_gap',g.what))+(g.answered_by?' '+t('q_answered',g.answered_by):'')};}
function whereChip(cr){return cr.where?chip(t('w_'+cr.where),'where'):'';}
// Questions for the meeting: what the evidence could not settle, worded as questions. Neutral —
// a question never says which answer would be good.
function questions(slug){var out=[];
  applicableCR(slug).forEach(function(cr){var k=slug+'::'+cr.id, c=CELLS[k]||{}, lab=cr.label;
    var n=(c['for']||[]).length+(c.against||[]).length;
    (c.gaps||[]).forEach(function(g){out.push(gapQ(k,lab,g));});
    (c.conflicts||[]).forEach(function(x){out.push({k:k,crit:lab,text:t('q_conf',x.a,x.b,x.what_each_measures)});});
    ['for','against'].forEach(function(s){(c[s]||[]).forEach(function(it){if(it.verifier&&it.verifier.status==='blocker')out.push({k:k,crit:lab,text:t('q_blk',it.claim)});});});
    if(!n&&!(c.gaps||[]).length)out.push({k:k,crit:lab,text:t(cr.where==='public'?'q_empty_pub':'q_empty')});});
  // the diligence checks of an after-contact run add their open points too
  areaCells(slug).forEach(function(a){var k=slug+'::'+a, c=CELLS[k]||{}, lab=t('area_'+a);
    (c.gaps||[]).forEach(function(g){out.push(gapQ(k,lab,g));});
    (c.conflicts||[]).forEach(function(x){out.push({k:k,crit:lab,text:t('q_conf',x.a,x.b,x.what_each_measures)});});});
  return out;}
function questionsHtml(slug,open){var q=questions(slug);
  if(!q.length)return '<p class="small muted">'+t('q_none')+'</p>';
  var h='<div class="questions"><ol>';
  q.forEach(function(x){h+='<li><span class="q-crit">'+esc(x.crit)+'</span><span class="q-t">'+esc(x.text)+'</span></li>';});
  return h+'</ol><button class="copyq" data-copy="'+esc(slug)+'">'+t('q_copy')+'</button></div>';}
function wireCopy(){Array.prototype.forEach.call(document.querySelectorAll('[data-copy]'),function(b){b.onclick=function(){
  var txt=nm(b.dataset.copy)+'\n'+questions(b.dataset.copy).map(function(x,i){return (i+1)+'. ['+x.crit+'] '+x.text;}).join('\n');
  var done=function(){b.textContent=t('q_copied');};
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(txt).then(done,function(){prompt('',txt);});else{prompt('',txt);}};});}
var DKEY='dealgate:decide:'+D.run.id;
var SAVED=D.decider||{}, SAVED_CELLS=SAVED.cells||{}, SAVED_COS=SAVED.companies||{};
// In the local app the run on disk is the truth, so browser storage is not read back:
// a stale copy from an earlier session must never override what the run holds.
var LOCAL=(function(){var v=(window.DEALGATE_LOCAL?null:store.get(DKEY))||{};if(!v.cells&&!v.companies&&!v.history)v={cells:v};
  v.cells=v.cells||{};v.companies=v.companies||{};v.history=v.history||[];return v;})();
var calls={}, nexts={};
Object.keys(SAVED_CELLS).forEach(function(k){calls[k]=SAVED_CELLS[k];});Object.keys(LOCAL.cells).forEach(function(k){calls[k]=LOCAL.cells[k];});
Object.keys(SAVED_COS).forEach(function(k){nexts[k]=SAVED_COS[k];});Object.keys(LOCAL.companies).forEach(function(k){nexts[k]=LOCAL.companies[k];});
var HISTORY=(SAVED.history||[]).concat(LOCAL.history.filter(function(h){return !(SAVED.history||[]).some(function(s){return s.at===h.at&&s.key===h.key;});}));
var ON_CHANGE=function(){};
// Inside the local app (python3 app.py) every change is written to the run at once.
var APP=window.DEALGATE_LOCAL||null, APP_STATE='', APP_TIMER=null, AFTER_SAVE=[], APP_SEQ=0, APP_CHAIN=Promise.resolve();
function appSave(){
  clearTimeout(APP_TIMER);APP_STATE='saving';var my=++APP_SEQ;
  // saves go out one after another, so an older one can never land after a newer one
  APP_TIMER=setTimeout(function(){var body=JSON.stringify({cells:calls,companies:nexts,history:HISTORY});
    APP_CHAIN=APP_CHAIN.catch(function(){}).then(function(){return fetch('/api/decider/'+encodeURIComponent(D.run.id),{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':APP.token},body:body});})
    .then(function(r){if(!r.ok)throw new Error('save failed');if(my!==APP_SEQ)return;  // a newer save is on its way; it releases the queue
      APP_STATE='saved';var q=AFTER_SAVE;AFTER_SAVE=[];q.forEach(function(f){f();});
      SAVED_CELLS=JSON.parse(JSON.stringify(calls));SAVED_COS=JSON.parse(JSON.stringify(nexts));ON_CHANGE();})
    .catch(function(){APP_STATE='error';ON_CHANGE();});},250);}
function persist(){var ok=store.set(DKEY,LOCAL);if(APP){appSave();return true;}return ok;}
function syncNote(){
  if(APP)return APP_STATE==='error'?'<span class="small" style="color:var(--warn)">'+t('sync_err')+'</span>':'<span class="small muted">'+t(APP_STATE==='saving'?'saving':'saved_auto')+'</span>';
  return unsynced()?'<span class="small" style="color:var(--warn)">'+t('browser_only')+'</span>':'<span class="small muted">'+t('in_sync')+'</span>';}
function unsynced(){
  var a=Object.keys(LOCAL.cells).some(function(k){return JSON.stringify(LOCAL.cells[k])!==JSON.stringify(SAVED_CELLS[k]);});
  var b=Object.keys(LOCAL.companies).some(function(k){return JSON.stringify(LOCAL.companies[k])!==JSON.stringify(SAVED_COS[k]);});
  return a||b;}
function saveCall(k,call,note){
  var prev=(calls[k]||{}).call||'';
  var at=new Date().toISOString();
  calls[k]=keepMarks({call:call,note:note,at:at},calls[k]);LOCAL.cells[k]=calls[k];
  if(prev!==call){var h={key:k,from:prev,to:call,at:at};LOCAL.history.push(h);HISTORY.push(h);}
  return persist();}
function setNext(slug,next,note){
  var prev=(nexts[slug]||{}).next||'', at=new Date().toISOString();
  var cur=nexts[slug]||{};nexts[slug]=withMemo({next:next,note:note,thesis:cur.thesis||'',at:at},cur);LOCAL.companies[slug]=nexts[slug];
  if(prev!==next){var h={key:slug,from:prev,to:next,at:at};LOCAL.history.push(h);HISTORY.push(h);}
  return persist();}
function setThesisLine(slug,text){var cur=nexts[slug]||{};
  nexts[slug]=withMemo({next:cur.next||'',note:cur.note||'',thesis:text,at:new Date().toISOString()},cur);LOCAL.companies[slug]=nexts[slug];return persist();}
// The rest of the person's memo (their angle, risks, exit view, conditions, path to a deal): their own text.
var MEMO_FIELDS=['angle','risks','must','exit','conditions','entry'];
function withMemo(o,cur){['memo','stars','prose'].forEach(function(f){if(cur&&cur[f])o[f]=cur[f];});return o;}
// The person's marks on a cell, beside the call (see narrate.py): the evidence that drove it, the gap
// that would settle an unsure, whether a no-fit breaks the deal, which figure to go by.
var MARKS=['drivers','gap','breaker','views'];
function keepMarks(o,cur){MARKS.forEach(function(f){if(cur&&cur[f]!=null)o[f]=cur[f];});return o;}
function setMark(k,f,val){var cur=calls[k]||{call:'',note:''}, o=keepMarks({call:cur.call||'',note:cur.note||'',at:new Date().toISOString()},cur);
  if(val==null||val===false||(Array.isArray(val)&&!val.length)||(typeof val==='object'&&!Array.isArray(val)&&!Object.keys(val).length))delete o[f];else o[f]=val;
  calls[k]=o;LOCAL.cells[k]=o;return persist();}
function toggleDriver(k,ref){var d=((calls[k]||{}).drivers||[]).slice(), i=d.indexOf(ref);if(i>=0)d.splice(i,1);else d.push(ref);return setMark(k,'drivers',d);}
var MAX_STARS=3;
function starsOf(slug){return (nexts[slug]||{}).stars||[];}
function setCompanyField(slug,f,val){var cur=nexts[slug]||{}, o=withMemo({next:cur.next||'',note:cur.note||'',thesis:cur.thesis||'',at:new Date().toISOString()},cur);
  if(val==null||(Array.isArray(val)&&!val.length)||(typeof val==='object'&&!Array.isArray(val)&&!Object.keys(val).length))delete o[f];else o[f]=val;
  nexts[slug]=o;LOCAL.companies[slug]=o;return persist();}
function toggleStar(slug,cid){var st=starsOf(slug).slice(), i=st.indexOf(cid);
  if(i>=0)st.splice(i,1);else{if(st.length>=MAX_STARS)return false;st.push(cid);}setCompanyField(slug,'stars',st);return true;}
function setProse(slug,block,text){var p=JSON.parse(JSON.stringify((nexts[slug]||{}).prose||{}));
  if(text==null)delete p[block];else p[block]=text;return setCompanyField(slug,'prose',p);}
// The report's prose is written by the local app from these calls and marks once they are saved.
var NARR_JOBS={};
// The language the prose and drafts are written in: the person's pick for this run, else the page's.
var PROSE_KEY='dg-prose-lang-'+((D.run||{}).id||'');
var PROSE_LANG=(function(){try{var v=localStorage.getItem(PROSE_KEY);if(v==='en'||v==='ko')return v;}catch(e){}return LANG==='ko'?'ko':'en';})();
function setProseLang(l){PROSE_LANG=l;try{localStorage.setItem(PROSE_KEY,l);}catch(e){}}
function requestProse(slug,done){if(!APP)return;
  function go(){fetch('/api/narrate/'+encodeURIComponent(D.run.id),{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':APP.token},body:JSON.stringify({company:slug,lang:PROSE_LANG})})
    .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||r.status);return j;});})
    .then(function(){NARR_JOBS[slug]={status:'running',step:'write'};ON_CHANGE();poll();})
    .catch(function(e){NARR_JOBS[slug]={status:'failed',error:e.message};ON_CHANGE();});}
  function poll(){fetch('/api/narrate/'+encodeURIComponent(D.run.id)).then(function(r){return r.json();}).then(function(j){var x=j[slug]||{};
    NARR_JOBS[slug]=x;if(x.status==='running'){ON_CHANGE();setTimeout(poll,1500);return;}ON_CHANGE();if(done)done(x);})
    .catch(function(){setTimeout(poll,3000);});}
  if(APP_STATE==='saving')AFTER_SAVE.push(go);else go();}
function setMemo(slug,memo){var cur=nexts[slug]||{}, m={};
  MEMO_FIELDS.forEach(function(f){if((memo[f]||'').trim())m[f]=memo[f];});
  nexts[slug]=withMemo({next:cur.next||'',note:cur.note||'',thesis:cur.thesis||'',at:new Date().toISOString()},cur);
  if(Object.keys(m).length)nexts[slug].memo=m;else delete nexts[slug].memo;LOCAL.companies[slug]=nexts[slug];return persist();}
function memoOf(slug){return (nexts[slug]||{}).memo||{};}
function nm(slug){var c=CO.filter(function(x){return x.slug===slug;})[0];return c?c.name:slug;}
function crit(id){return CR.filter(function(x){return x.id===id;})[0]||(isArea(id)?{id:id,label:t('area_'+id),area:true}:{id:id,label:id});}
function items(cell,side){return ((cell&&cell[side])||[]).filter(function(it){return GRADES[it.grade];});}
// a gap's reason: the two common ones read in the reader's language
function gapWhy(w){w=String(w||'');if(/^not published$/i.test(w))return t('gw_np');var m=/^human-only:?\s*(.*)$/i.exec(w);return m?t('gw_human')+(m[1]?' · '+m[1]:''):w;}
function itemHtml(it,slug,mk){var bl=it.verifier&&it.verifier.status==='blocker', cl=slug?CLAIMS[slug+'::'+it.ref]:null, cf=(it.confirms||[]);
  var on=mk&&((calls[mk]||{}).drivers||[]).indexOf(it.ref)>=0;
  var h='<div class="item'+(bl?' blocker':'')+(on?' drv-on':'')+'">'+(mk?'<button type="button" class="drv'+(on?' on':'')+'" data-drv="'+esc(it.ref)+'" aria-pressed="'+!!on+'" title="'+esc(t('mk_drv_tip'))+'">'+t(on?'mk_drv_on':'mk_drv')+'</button>':'')+'<div>'+chip(lbl('g_',it.grade),it.grade)+(/^input:/.test(it.source||'')?chip(t('from_material'),'mat'):'')+srcMark(it.source,it.date)+(cl?' '+claimChip(cl):'')+(cf.length?' <span class="small muted">'+esc(t('confirms_l',cf.join(', ')))+'</span>':'')+'</div><div>'+esc(it.claim)+'</div>';
  if(it.verifier&&it.verifier.status!=='ok')h+='<div class="vb">'+t('verifier')+': '+esc(lbl('v_',it.verifier.status))+(bl?', '+t('not_established'):'')+(it.verifier.note?' · '+esc(it.verifier.note):'')+'</div>';
  return h+'</div>';}
function personasHtml(k){
  var list=PBY[k]||[];
  if(!list.length)return '';
  var h='<details class="lenses"><summary><b>'+t('lenses')+'</b> <span class="small muted">'+t('lenses_opt',list.length)+'</span></summary>';
  h+='<p class="note">'+t('lenses_note')+'</p><div class="lens-grid">';
  var ord=Object.keys(PNAME);list=list.slice().sort(function(a,b){return ord.indexOf(a.persona)-ord.indexOf(b.persona);});
  list.forEach(function(p){var meta=PNAME[p.persona]||{name:p.persona};
    if(I18N['lens_'+p.persona])meta={name:t('lens_'+p.persona),lens:t('lensd_'+p.persona)};
    h+='<div class="lens"><div class="lens-head"><b>'+esc(meta.name)+'</b><span class="lean">'+esc(t('would_lean',lbl('k_',p.lean)))+'</span></div>';
    if(meta.lens)h+='<div class="small muted">'+esc(meta.lens)+'</div>';
    h+='<p>'+esc(p.why)+'</p>';
    if((p.refs||[]).length)h+='<div class="small muted">'+esc(t('based_on',p.refs.join(', ')))+'</div>';
    h+='</div>';});
  return h+'</div></details>';}
// What a person reads before a call: their own definition, then merits and risks side by side,
// conflicts, gaps and (folded) lenses. Shared by the side panel and the judging mode.
function cellBody(k){
  var p=k.split('::'), cell=CELLS[k]||{}, cr=crit(p[1]), h='';
  if(AFTER[k])h+='<p class="note warnnote">'+esc(t('upd_after'))+': '+esc((UPD.cells[k]||[]).join(', '))+'</p>';
  if(cr.area)h+='<div class="def"><p><b>'+esc(t('areas_h'))+'</b></p><p>'+esc(t('aread_'+cr.id))+'</p><p class="small muted">'+esc(t('area_note'))+'</p></div>';
  else{
  if(na(p[0],p[1]))h+='<p class="note">'+esc(t('na_note',stageText(p[0])))+'</p>';
  h+='<div class="def"><p><b>'+t('your_def')+'</b> ('+t('thesis')+' '+esc(TH.name)+') '+whereChip(cr)+'</p><p>'+t('counts_for')+': '+esc(cr.evidence_for||t('unwritten'))+'</p><p>'+t('counts_against')+': '+esc(cr.evidence_against||t('unwritten'))+'</p>';
  var hint=hintFor(cr,p[0]);if(hint)h+='<p class="small muted">'+esc(t('stage_hint',hint))+'</p>';
  h+='</div>';}
  var mk=(!cr.area&&!na(p[0],p[1]))?k:null, v=calls[k]||{};
  if(mk){var st=starsOf(p[0]).indexOf(p[1])>=0;
    h+='<div class="marks"><button type="button" class="mk-star'+(st?' on':'')+'" data-star aria-pressed="'+st+'">'+(st?'★ ':'☆ ')+t('mk_star')+'</button><span class="small muted">'+t('mk_star_sub',MAX_STARS)+'</span>'+
      '<span class="mk-brk"'+(v.call==='no-fit'?'':' hidden')+'>'+t('mk_brk_q')+' <span class="seg mini"><button type="button" data-brk="1"'+(v.breaker?' class="on"':'')+'>'+t('mk_yes')+'</button><button type="button" data-brk="0"'+(v.breaker?'':' class="on"')+'>'+t('mk_no')+'</button></span></span></div>';}
  var ih=function(it){return itemHtml(it,p[0],mk);};
  var f=items(cell,'for'), a=items(cell,'against');
  h+='<div class="two"><div class="side for"><h3><span>'+t('side_for')+'</span><span class="small muted">'+f.length+'</span></h3>'+(f.length?f.map(ih).join(''):'<p class="empty">'+t('nothing')+'</p>')+'</div>';
  h+='<div class="side against"><h3><span>'+t('side_against')+'</span><span class="small muted">'+a.length+'</span></h3>'+(a.length?a.map(ih).join(''):'<p class="empty">'+t('nothing')+'</p>')+'</div></div>';
  if((cell.conflicts||[]).length)h+='<h3>'+t('disagree')+'</h3>'+cell.conflicts.map(function(c,ci){var vw=((v.views||{})[ci])||'both';
    return '<div class="item">'+esc(c.a)+' vs '+esc(c.b)+': '+esc(c.what_each_measures)+(mk?'<div class="mk-view"><span class="small muted">'+t('mk_view')+'</span><span class="seg mini">'+
      [['both',t('mk_view_both')],['a',c.a],['b',c.b]].map(function(o){return '<button type="button" data-view="'+ci+':'+o[0]+'"'+(vw===o[0]?' class="on"':'')+'>'+esc(o[1])+'</button>';}).join('')+'</span></div>':'')+'</div>';}).join('');
  if((cell.gaps||[]).length)h+='<h3 id="gaps-h">'+t('gaps')+'</h3>'+(mk&&v.call==='unsure'?'<p class="small mk-gap-hint">'+t('mk_gap_hint')+'</p>':'')+cell.gaps.map(function(g,gi){var gon=v.gap===gi&&v.call==='unsure';
    return '<div class="item'+(gon?' gap-on':'')+'">'+(mk&&v.call==='unsure'&&!g.answered_by?'<button type="button" class="drv'+(gon?' on':'')+'" data-gapi="'+gi+'">'+t(gon?'mk_gap_on':'mk_gap')+'</button>':'')+esc(g.what)+'<div class="src">'+esc(gapWhy(g.why))+(g.source_hint?' · '+esc(g.source_hint):'')+'</div>'+(g.answered_by?'<div class="small">'+esc(t('ans_by',g.answered_by))+'</div>':g.ask?'<div class="small"><b>'+t('ask_label')+'</b> '+esc(g.ask)+'</div>':'')+'</div>';}).join('');
  return '<div data-cellk="'+esc(k)+'">'+h+personasHtml(k)+'</div>';}
// Marks are clicked in place (matrix panel, judge mode): the DOM is updated here, no redraw.
document.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('[data-drv],[data-gapi],[data-view],[data-star],[data-brk]');if(!b)return;
  var w=b.closest('[data-cellk]');if(!w)return;var k=w.getAttribute('data-cellk'), slug=k.split('::')[0], cid=k.split('::')[1];ev.preventDefault();
  if(b.hasAttribute('data-drv')){var r=b.getAttribute('data-drv');toggleDriver(k,r);var on=((calls[k]||{}).drivers||[]).indexOf(r)>=0;
    b.classList.toggle('on',on);b.setAttribute('aria-pressed',on);b.textContent=t(on?'mk_drv_on':'mk_drv');b.parentNode.classList.toggle('drv-on',on);}
  else if(b.hasAttribute('data-gapi')){var gi=+b.getAttribute('data-gapi'), cur=(calls[k]||{}).gap;setMark(k,'gap',cur===gi?null:gi);
    Array.prototype.forEach.call(w.querySelectorAll('[data-gapi]'),function(x){var o=(calls[k]||{}).gap===+x.getAttribute('data-gapi');x.classList.toggle('on',o);x.textContent=t(o?'mk_gap_on':'mk_gap');x.parentNode.classList.toggle('gap-on',o);});}
  else if(b.hasAttribute('data-view')){var pv=b.getAttribute('data-view').split(':'), vs=JSON.parse(JSON.stringify((calls[k]||{}).views||{}));
    if(pv[1]==='both')delete vs[pv[0]];else vs[pv[0]]=pv[1];setMark(k,'views',vs);
    Array.prototype.forEach.call(b.parentNode.children,function(x){x.classList.toggle('on',x===b);});}
  else if(b.hasAttribute('data-brk')){setMark(k,'breaker',b.getAttribute('data-brk')==='1');
    Array.prototype.forEach.call(b.parentNode.children,function(x){x.classList.toggle('on',x===b);});}
  else if(b.hasAttribute('data-star')){if(!toggleStar(slug,cid)){b.classList.add('shake');setTimeout(function(){b.classList.remove('shake');},400);b.nextSibling.textContent=t('mk_star_full',MAX_STARS);return;}
    var son=starsOf(slug).indexOf(cid)>=0;b.classList.toggle('on',son);b.setAttribute('aria-pressed',son);b.innerHTML=(son?'★ ':'☆ ')+t('mk_star');}});
function panel(k){
  var p=k.split('::'), cr=crit(p[1]), v=calls[k]||{};
  var h='<button class="close" data-close>'+t('close')+'</button><h2 style="margin-top:0">'+esc(nm(p[0]))+' × '+esc(cr.label)+'</h2>'+cellBody(k);
  if(na(p[0],p[1])||cr.area){openPanel(h);return;}
  h+='<div class="decide"><b>'+t('my_call')+'</b><div style="margin-top:8px">';
  ['fit','unsure','no-fit'].forEach(function(c){h+='<label><input type="radio" name="call" value="'+c+'" '+(v.call===c?'checked':'')+'> '+t('k_'+c)+'</label>';});
  h+='<label><input type="radio" name="call" value="" '+(!v.call?'checked':'')+'> '+t('k_blank')+'</label></div><textarea id="note" placeholder="'+esc(t('why_words'))+'">'+esc(v.note||'')+'</textarea>';
  h+='<div style="margin-top:8px"><button class="primary" id="save">'+t('save')+'</button> <span id="saved" class="small muted"></span></div></div>';
  openPanel(h);
  document.getElementById('save').onclick=function(){
    var c=(document.querySelector('input[name=call]:checked')||{}).value||'', n=document.getElementById('note').value;
    var ok=saveCall(k,c,n);ON_CHANGE();panel(k);
    document.getElementById('saved').textContent=APP?t('saved_run'):(ok?t('saved_browser'):t('save_fail'));};
}
function exportCalls(){
  var out={run:D.run.id,thesis:TH.name,thesis_version:TH.version,cells:calls,companies:nexts,history:HISTORY,
           exported_from:document.body.dataset.kind+'.html',exported_at:new Date().toISOString()};
  var blob=new Blob([JSON.stringify(out,null,2)],{type:'application/json'}), a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download='decider-'+D.run.id+'.json';document.body.appendChild(a);a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},500);}
function importHint(){if(APP)return '';
  return '<p class="note">'+t('import_hint','<code>python3 system/scripts/evaluate.py decide '+esc(D.run.id)+' --import &lt;file&gt;</code>')+'</p>';}
// ── blocks shared by the matrix and the report ───────────────────────────────
// The person's own context for a company: the deal terms they typed, the market they confirmed,
// and when new material came in. Shown, never weighed.
function contextLine(co){var r=D.run||{}, dl=r.deal||{}, parts=[];
  var terms=[dl.round,dl.valuation].filter(Boolean).join(' · ');
  if(terms)parts.push('<span class="ctx"><span class="ctx-k">'+t('deal_l')+'</span>'+esc(terms)+'</span>');
  if(co&&co.market&&co.market.definition)parts.push('<span class="ctx"><span class="ctx-k">'+t('mkt_l')+'</span>'+esc(co.market.definition)+'</span>');
  if(UPD.last)parts.push('<span class="ctx"><span class="ctx-k">'+t('upd_new')+'</span>'+esc(t('upd_line',String(UPD.last.at||'').slice(0,10),(UPD.last.files||[]).join(', ')))+'</span>');
  return parts.length?'<div class="ctxline">'+parts.join('')+'</div>':'';}
function refLink(slug,ref){var x=itemByRef(slug,ref);if(!x)return '<span class="refc">'+esc(ref)+'</span>';
  return '<button class="refc refc-'+x.side+'" data-k="'+esc(slug+'::'+x.cell.criterion)+'" title="'+esc(x.it.claim)+'">'+esc(ref)+'<span>'+esc(t(x.side==='for'?'cl_side_for':'cl_side_against'))+'</span></button>';}
// Every self-reported claim with where the public record stands on it, in thesis order.
function claimsHtml(slug){var L=claimsOf(slug);
  if(!L.length)return '<p class="small muted">'+t('cl_none')+'</p>';
  return '<ul class="claims">'+L.map(function(c){var cr=crit(c.criterion);
    return '<li><button class="claim-b" data-k="'+esc(slug+'::'+c.criterion)+'"><span class="claim-t">'+esc(c.claim)+'</span>'+
      '<span class="claim-m">'+claimChip(c)+'<span class="small muted">'+esc(cr.label)+' · '+esc(c.ref)+(c.source?' · '+esc(/^input:/.test(c.source)?t('from_material'):String(c.source).replace(/^https?:\/\/(www\.)?/,'').split('/')[0]):'')+'</span>'+
      (c.blocked?'<span class="small" style="color:var(--warn)">'+esc(t('cl_blocked'))+'</span>':'')+'</span></button></li>';}).join('')+'</ul>';}
// The company's own stated ambition and what would have to hold for it, each pointing at evidence.
function upsideHtml(slug){var u=((EV.upside)||[]).filter(function(x){return x.company===slug;})[0];if(!u)return '';
  var h='<div class="upside"><p class="up-claim">“'+esc(u.claim)+'”</p><p class="small muted">'+(/^input:/.test(u.source||'')?esc(t('from_material'))+' · '+esc(String(u.source).slice(6)):link(u.source))+'</p>';
  h+='<div class="up-h">'+t('up_cond')+'</div><ol class="up-conds">'+(u.conditions||[]).map(function(c){var rs=c.refs||[];
    return '<li><span>'+esc(c.what)+'</span><span class="up-refs">'+(rs.length?rs.map(function(r){return refLink(slug,r);}).join(''):'<span class="small muted">'+t('up_none')+'</span>')+'</span></li>';}).join('')+'</ol></div>';
  return h;}
function areasHtml(slug){var A=areaCells(slug);if(!A.length)return '';
  return '<div class="areas">'+A.map(function(a){var k=slug+'::'+a, c=CELLS[k]||{}, f=items(c,'for'), g=items(c,'against');
    return '<button class="area" data-k="'+esc(k)+'"><b>'+esc(t('area_'+a))+'</b><span class="small muted">'+esc(t('aread_'+a))+'</span><span class="mx-n"><span class="nf">'+t('n_for',f.length)+'</span><span class="na">'+t('n_against',g.length)+'</span></span><span class="mx-fl">'+((c.gaps||[]).length?'<span class="fl">'+t('n_gaps',c.gaps.length)+'</span>':'')+((c.conflicts||[]).length?'<span class="fl fl-conf">'+t('n_conf',c.conflicts.length)+'</span>':'')+'</span></button>';}).join('')+'</div>';}
