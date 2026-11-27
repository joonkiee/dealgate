(function(){
// The judging workspace. Default view: one company at a time, one row per criterion, so the
// page reads top to bottom. A comparison table shows every company side by side.
// Every count here is HOW MUCH evidence there is, never which way it points; the rows keep
// the thesis order and are never sorted by evidence.
var st={view:'company', co:(CO[0]||{}).slug, sort:'given'};
try{var h0=(location.hash||'').slice(1);if(h0==='table')st.view='table';else if(CO.some(function(c){return c.slug===h0;}))st.co=h0;}catch(e){}
function flags(cell,k){var g=(cell&&cell.gaps||[]).length, cf=(cell&&cell.conflicts||[]).length, bl=0, th=(k&&THIN[k])||[];
  ['for','against'].forEach(function(s){((cell&&cell[s])||[]).forEach(function(it){if(it.verifier&&it.verifier.status==='blocker')bl++;});});
  return [cf?'<span class="fl fl-conf">'+t('n_conf',cf)+'</span>':'',bl?'<span class="fl fl-blk">'+t('n_blk',bl)+'</span>':'',g?'<span class="fl">'+t('n_gaps',g)+'</span>':'',
    th.filter(function(r){return r==='company_only';}).map(function(r){return '<span class="fl fl-thin">'+t('thin_'+r)+'</span>';}).join(''),
    k&&AFTER[k]?'<span class="fl fl-upd">'+t('upd_after')+'</span>':k&&UPD.cells&&UPD.cells[k]?'<span class="fl fl-new">'+t('upd_new')+'</span>':''].join('');}
function callBtn(k,v){return v&&v.call?'<span class="rp rp-'+esc(v.call)+'">'+esc(lbl('k_',v.call))+'</span>':'<span class="mx-judge">'+t('judge_btn')+'</span>';}
function made(){var tot=0,m=0;CO.forEach(function(co){applicableCR(co.slug).forEach(function(cr){tot++;if((calls[co.slug+'::'+cr.id]||{}).call)m++;});});return {tot:tot,m:m};}
function readFirst(only){
  var conf=[],blk=[],hgap=[],fl=[],mat=[], isMat=D.run.basis==='materials';
  (EV.cells||[]).forEach(function(c){if(only&&c.company!==only)return;
    var where='<button class="linkish" data-k="'+esc(c.company+'::'+c.criterion)+'">'+(only?'':esc(nm(c.company))+' · ')+esc(crit(c.criterion).label)+'</button>';
    (c.conflicts||[]).forEach(function(x){conf.push('<li>'+where+' '+esc(x.a)+' vs '+esc(x.b)+': '+esc(x.what_each_measures)+'</li>');});
    ['for','against'].forEach(function(s){(c[s]||[]).forEach(function(it){if(it.verifier&&it.verifier.status==='blocker')blk.push('<li>'+where+' '+esc(it.claim)+(it.verifier.note?' <span class="muted">('+esc(it.verifier.note)+')</span>':'')+'</li>');});});
    if(isMat&&(c['for']||[]).length&&(c['for']||[]).every(function(it){return /^input:/.test(it.source||'');}))mat.push('<li>'+where+'</li>');
    (c.gaps||[]).forEach(function(g){if(/human/i.test(g.why||''))hgap.push('<li>'+where+' '+esc(g.what)+(g.source_hint?' <span class="muted">('+esc(g.source_hint)+')</span>':'')+'</li>');});});
  (EV.filters||[]).filter(filterShown).forEach(function(f){if(only&&f.company!==only)return;if(f.status!=='met')fl.push('<li><b>'+esc(nm(f.company))+'</b> '+esc(filterName(f.filter_id))+': '+esc(lbl('f_',f.status))+(f.note?' · '+esc(f.note):'')+'</li>');});
  var aft=(UPD.after_call||[]).filter(function(k){return !only||k.split('::')[0]===only;}).map(function(k){var p=k.split('::');
    return '<li><button class="linkish" data-k="'+esc(k)+'">'+(only?'':esc(nm(p[0]))+' · ')+esc(crit(p[1]).label)+'</button> '+esc((UPD.cells[k]||[]).join(', '))+'</li>';});
  var n=conf.length+blk.length+hgap.length+fl.length+mat.length+aft.length;
  if(!n)return '';
  var h='<details class="mx-rf" open><summary><b>'+t('read_first')+'</b><span class="mx-count">'+n+'</span></summary><div class="mx-rf-body">';
  var grp=function(title,help,list){return list.length?'<div class="mx-rf-g"><h4>'+title+' <span class="muted">'+list.length+'</span></h4><ul>'+list.join('')+'</ul></div>':'';};
  h+=grp(t('rf_after_h'),'',aft)+grp(t('rf_conf_h'),t('gl_conf'),conf)+grp(t('rf_only_h'),t('rf_only_sub'),mat)+grp(t('rf_blk_h'),t('gl_blk'),blk)+grp(t('rf_gap_h'),t('gl_hgap'),hgap)+grp(t('rf_filt_h'),t('gl_filter'),fl);
  return h+'</div></details>';}
function companyView(co){
  var stx=stageText(co.slug), crs=applicableCR(co.slug), off=CR.filter(function(c){return na(co.slug,c.id);});
  var h='<div class="mx-co-head"><div><h2>'+esc(co.name)+'</h2><p class="muted">'+esc(co.one_line||'')+'</p>'+(stx?'<p class="small">'+esc(stx)+'</p>':'')+contextLine(co)+'</div></div>';
  h+=readFirst(co.slug);
  // the way into judging sits right above the criteria it walks through
  var done=crs.filter(function(cr){return (calls[co.slug+'::'+cr.id]||{}).call;}).length;
  h+='<div class="jm-cta"><span><b>'+t('jm_cta',done,crs.length)+'</b></span><button class="primary" id="jm-start">'+t('jm_start')+' →</button></div>';
  h+='<div class="mx-rows"><div class="mx-row mx-row-h" aria-hidden="true"><span>'+t('mx_col_crit')+'</span><span>'+t('mx_col_ev')+'</span><span>'+t('mx_col_call')+'</span></div>';
  crs.forEach(function(cr){var k=co.slug+'::'+cr.id, cell=CELLS[k], f=items(cell,'for'), a=items(cell,'against'), v=calls[k];
    h+='<button class="mx-row'+(v&&v.call?' on':'')+'" data-k="'+esc(k)+'"><span class="mx-crit"><b>'+esc(cr.label)+'</b></span>';
    h+='<span class="mx-ev">'+(f.length+a.length?'<span class="mx-n"><span class="nf">'+t('n_for',f.length)+'</span><span class="na">'+t('n_against',a.length)+'</span></span>':'<span class="muted">'+t('no_evidence')+'</span>')+'<span class="mx-fl">'+flags(cell,k)+((PBY[k]||[]).length?'<span class="fl">'+t('n_lenses',PBY[k].length)+'</span>':'')+'</span></span>';
    h+='<span class="mx-call">'+callBtn(k,v)+(v&&v.note?'<span class="mx-note">'+esc(v.note)+'</span>':'')+'</span></button>';});
  h+='</div>';
  if(off.length)h+='<p class="small muted mx-off">'+t('mx_off',stx||'')+': '+off.map(function(c){return esc(c.label);}).join(', ')+'</p>';
  if(claimsOf(co.slug).length)h+='<h3 class="mx-h3">'+t('cl_h')+'</h3><p class="gl">'+t('cl_sub')+'</p>'+claimsHtml(co.slug);
  var up=upsideHtml(co.slug);if(up)h+='<h3 class="mx-h3">'+t('up_h')+'</h3><p class="gl">'+t('up_sub')+'</p>'+up;
  var ar=areasHtml(co.slug);if(ar)h+='<h3 class="mx-h3">'+t('areas_h')+'</h3><p class="gl">'+t('areas_sub')+'</p>'+ar;
  h+='<h3 class="mx-h3">'+t(D.run.basis==='materials'?'q_title_next':'q_title')+'</h3><p class="gl">'+t('q_title_sub')+'</p>'+questionsHtml(co.slug,true);
  return h;}
function tableView(){
  var r=CO.slice();
  if(st.sort==='name')r.sort(function(a,b){return a.name.localeCompare(b.name);});
  var h=readFirst(null)+'<p class="gl">'+t('mx_table_help')+'</p><div class="mx-wrap"><table class="mx mx-simple"><thead><tr><th class="rowh">'+t('company')+'</th>';
  CR.forEach(function(c){h+='<th>'+esc(c.label)+'</th>';});
  h+='</tr></thead><tbody>';
  r.forEach(function(co){
    h+='<tr><th class="rowh"><b>'+esc(co.name)+'</b><div class="small muted">'+esc(stageText(co.slug))+'</div></th>';
    CR.forEach(function(cr){var k=co.slug+'::'+cr.id, cell=CELLS[k], f=items(cell,'for'), a=items(cell,'against'), v=calls[k];
      if(na(co.slug,cr.id)){h+='<td class="na"><span class="small muted">'+t('na_cell')+'</span></td>';return;}
      h+='<td><button class="cellbtn" data-k="'+esc(k)+'">'+(f.length+a.length?'<span class="mx-n"><span class="nf">'+t('n_for',f.length)+'</span><span class="na">'+t('n_against',a.length)+'</span></span>':'<span class="muted small">'+t('no_evidence')+'</span>')+'<span class="mx-fl">'+flags(cell,k)+'</span>'+callBtn(k,v)+'</button></td>';});
    h+='</tr>';});
  h+='</tbody></table></div>';
  h+='<h3 class="mx-h3">'+t(D.run.basis==='materials'?'q_title_next':'q_title')+'</h3>';
  r.forEach(function(co){h+='<div class="card"><b>'+esc(co.name)+'</b>'+questionsHtml(co.slug)+'</div>';});
  return h;}
// Judging mode: one criterion at a time, as a card. Read, press a call, and the next one opens.
// Keys: 1 fit · 2 unsure · 3 no fit · 0 clear · ← → move · Esc back to the list.
var JCALLS=['fit','unsure','no-fit'];
function jList(slug){return applicableCR(slug);}
function judgeView(co){
  var L=jList(co.slug), i=Math.max(0,Math.min(st.ji||0,L.length));
  if(!L.length)return '<p class="empty">'+t('no_criteria')+'</p>';
  var dots='<ol class="jm-dots" aria-label="'+esc(t('jm_progress'))+'">'+L.map(function(cr,j){var on=(calls[co.slug+'::'+cr.id]||{}).call;
    return '<li><button class="jm-dot'+(on?' done':'')+(j===i?' cur':'')+'" data-ji="'+j+'" title="'+esc(cr.label)+'" aria-label="'+esc(cr.label)+'"></button></li>';}).join('')+'</ol>';
  var h='<div class="jm"><div class="jm-top"><button class="linkish" id="jm-exit">'+t('jm_exit')+'</button><span class="jm-count">'+t('jm_count',Math.min(i+1,L.length),L.length)+'</span>'+dots+'</div>';
  if(i>=L.length){var left=L.filter(function(cr){return !(calls[co.slug+'::'+cr.id]||{}).call;}).length, nxt=CO[CO.indexOf(co)+1];
    h+='<div class="card jm-card jm-done"><h2>'+t('jm_done_h',esc(co.name))+'</h2><p class="muted">'+(left?t('jm_left',left):t('jm_all'))+'</p><div class="row">'+
      (left?'<button data-ji="'+L.indexOf(L.filter(function(cr){return !(calls[co.slug+'::'+cr.id]||{}).call;})[0])+'">'+t('jm_to_left')+'</button>':'')+
      (nxt?'<button class="primary" id="jm-nextco">'+t('jm_next_co',esc(nxt.name))+'</button>':'<a class="btn main" href="report.html">'+t('jm_to_report')+'</a>')+'</div></div></div>';
    return h;}
  var cr=L[i], k=co.slug+'::'+cr.id, v=calls[k]||{};
  h+='<div class="card jm-card"><div class="jm-h"><span class="small muted">'+esc(co.name)+'</span><h2>'+esc(cr.label)+'</h2></div>'+cellBody(k)+'</div>';
  h+='<div class="jm-bar"><div class="jm-in"><textarea id="jm-note" rows="1" placeholder="'+esc(t('jm_note_ph'))+'">'+esc(v.note||'')+'</textarea>'+
    '<div class="jm-calls">'+JCALLS.map(function(c,n){return '<button class="jm-call'+(v.call===c?' on':'')+'" data-jcall="'+c+'"><kbd>'+(n+1)+'</kbd>'+t('k_'+c)+'</button>';}).join('')+
    '<button class="jm-call jm-clear'+(!v.call?' on':'')+'" data-jcall=""><kbd>0</kbd>'+t('k_blank')+'</button></div>'+
    jFollow(k,v)+'<div class="jm-nav"><button id="jm-prev"'+(i===0?' disabled':'')+' aria-label="'+esc(t('jm_prev'))+'">‹</button><button id="jm-next" aria-label="'+esc(t('jm_next'))+'">›</button></div></div></div></div>';
  return h;}
// the judge bar's height, so the chat button can sit above it
function barHeight(){var b=document.querySelector('.jm-bar');if(b)document.body.style.setProperty('--bar-h',b.offsetHeight+'px');}
window.addEventListener('resize',barHeight);
function jFollow(k,v){
  if(v.call==='no-fit')return '<div class="jm-follow" data-cellk="'+esc(k)+'"><span>'+t('mk_brk_q')+'</span><span class="seg mini"><button type="button" data-brk="1"'+(v.breaker?' class="on"':'')+'>'+t('mk_yes')+'</button><button type="button" data-brk="0"'+(v.breaker?'':' class="on"')+'>'+t('mk_no')+'</button></span><button type="button" class="linkish" id="jm-on">'+t('mk_go_on')+' ›</button></div>';
  if(v.call==='unsure'&&((CELLS[k]||{}).gaps||[]).some(function(g){return !g.answered_by;}))
    return '<div class="jm-follow"><span>'+t('mk_gap_ask')+'</span><button type="button" class="linkish" id="jm-gaps">'+t('mk_gap_go')+' ↑</button><button type="button" class="linkish" id="jm-on">'+t('mk_go_on')+' ›</button></div>';
  return '';}
// on a phone the run header would push the card below the fold: go straight to the card
function jGo(n){st.ji=n;draw();var c=window.innerWidth<720&&document.querySelector('.jm');if(c)c.scrollIntoView({block:'start'});else window.scrollTo(0,0);}
function jCall(co,c){var L=jList(co.slug), cr=L[st.ji||0];if(!cr)return;var k=co.slug+'::'+cr.id, nt=document.getElementById('jm-note');
  saveCall(k,c,nt?nt.value:((calls[k]||{}).note||''));
  // an unsure with open gaps, or a no-fit, stays put: the follow-up mark is asked right here
  var openGaps=((CELLS[k]||{}).gaps||[]).some(function(g){return !g.answered_by;});
  if(c&&!(c==='no-fit'||(c==='unsure'&&openGaps)))setTimeout(function(){jGo((st.ji||0)+1);},180);else draw();}
function firstOpen(slug){var L=jList(slug);for(var j=0;j<L.length;j++)if(!(calls[slug+'::'+L[j].id]||{}).call)return j;return 0;}
document.addEventListener('keydown',function(e){if(st.view!=='judge')return;var co=CO.filter(function(c){return c.slug===st.co;})[0];if(!co)return;
  var inText=/^(TEXTAREA|INPUT|SELECT)$/.test((e.target||{}).tagName||'');
  if(inText){if(e.key==='Escape')e.target.blur();if((e.metaKey||e.ctrlKey)&&e.key==='Enter'){var cur=(calls[co.slug+'::'+(jList(co.slug)[st.ji||0]||{}).id]||{}).call;if(cur)jCall(co,cur);}return;}
  if(e.metaKey||e.ctrlKey||e.altKey)return;
  if(e.key==='1'||e.key==='2'||e.key==='3'){e.preventDefault();jCall(co,JCALLS[+e.key-1]);}
  else if(e.key==='0'){e.preventDefault();jCall(co,'');}
  else if(e.key==='ArrowRight'){e.preventDefault();jGo(Math.min((st.ji||0)+1,jList(co.slug).length));}
  else if(e.key==='ArrowLeft'){e.preventDefault();jGo(Math.max((st.ji||0)-1,0));}
  else if(e.key==='Escape'){st.view='company';draw();}});
function draw(){
  var p=made();
  var h=header(D.run.title||t('matrix_title',CO.map(function(c){return c.name;}).join(', ')));
  h+='<div class="mx-bar"><div class="mx-tabs" role="tablist">';
  CO.forEach(function(co){var on=(st.view==='company'||st.view==='judge')&&st.co===co.slug, pp=applicableCR(co.slug).filter(function(cr){return (calls[co.slug+'::'+cr.id]||{}).call;}).length;
    h+='<button role="tab" aria-selected="'+on+'" class="mx-tab'+(on?' on':'')+'" data-co="'+esc(co.slug)+'">'+esc(co.name)+'<span>'+pp+'/'+applicableCR(co.slug).length+'</span></button>';});
  if(CO.length>1)h+='<button role="tab" aria-selected="'+(st.view==='table')+'" class="mx-tab'+(st.view==='table'?' on':'')+'" data-view="table">'+t('mx_compare')+'</button>';
  h+='</div><div class="mx-prog">'+(st.view==='table'&&CR.length?'<button class="primary jm-start" id="jm-start">'+t('jm_start')+'</button>':'')+'<b>'+p.m+' / '+p.tot+'</b> '+t('mx_progress')+' '+syncNote()+(APP?'':' <button id="export" class="primary">'+t('export')+'</button>')+'</div></div>';
  var co=CO.filter(function(c){return c.slug===st.co;})[0];
  if(!CR.length)h+='<p class="empty">'+t('no_criteria')+'</p>';
  else h+=st.view==='judge'&&co?judgeView(co):st.view==='table'?tableView():(co?companyView(co):'');
  if(st.view!=='judge'){h+='<details class="mx-opts"><summary class="small muted">'+t('mx_opts')+'</summary><div class="toolbar"><span class="small muted">'+t('show_grades')+'</span>';
  ['independent','self-reported','unverified'].forEach(function(g){h+='<label><input type="checkbox" data-grade="'+g+'" '+(GRADES[g]?'checked':'')+'> '+t('g_'+g)+'</label>';});
  if(st.view==='table')h+='<select id="sort"><option value="given">'+t('rows_given')+'</option><option value="name"'+(st.sort==='name'?' selected':'')+'>'+t('rows_name')+'</option></select>';
  h+='</div></details>';
  h+=glossary(['grade','claim','thin','conf','blk','gap','filter','lens'])+importHint();}
  document.getElementById('app').innerHTML=h;
  Array.prototype.forEach.call(document.querySelectorAll('[data-grade]'),function(cb){cb.onchange=function(){if(cb.checked)GRADES[cb.dataset.grade]=1;else delete GRADES[cb.dataset.grade];draw();};});
  var so=document.getElementById('sort');if(so)so.onchange=function(e){st.sort=e.target.value;draw();};
  if(!APP)document.getElementById('export').onclick=exportCalls;
  var js=document.getElementById('jm-start');if(js)js.onclick=function(){if(st.view==='table')st.co=st.co||CO[0].slug;st.view='judge';jGo(firstOpen(st.co));};
  if(st.view==='judge'){var jco=CO.filter(function(c){return c.slug===st.co;})[0];
    Array.prototype.forEach.call(document.querySelectorAll('[data-jcall]'),function(b){b.onclick=function(){jCall(jco,b.dataset.jcall);};});
    Array.prototype.forEach.call(document.querySelectorAll('[data-ji]'),function(b){b.onclick=function(){jGo(+b.dataset.ji);};});
    var jp=document.getElementById('jm-prev');if(jp)jp.onclick=function(){jGo(Math.max((st.ji||0)-1,0));};
    var jn=document.getElementById('jm-next');if(jn)jn.onclick=function(){jGo((st.ji||0)+1);};
    barHeight();
    var jo=document.getElementById('jm-on');if(jo)jo.onclick=function(){jGo((st.ji||0)+1);};
    var jg=document.getElementById('jm-gaps');if(jg)jg.onclick=function(){var g=document.getElementById('gaps-h');if(g)g.scrollIntoView({behavior:'smooth',block:'start'});};
    var jx=document.getElementById('jm-exit');if(jx)jx.onclick=function(){st.view='company';draw();};
    var nc=document.getElementById('jm-nextco');if(nc)nc.onclick=function(){st.co=CO[CO.indexOf(jco)+1].slug;st.ji=firstOpen(st.co);draw();window.scrollTo(0,0);};
    var nt=document.getElementById('jm-note');if(nt){nt.onchange=function(){var cr=jList(jco.slug)[st.ji||0];if(!cr)return;var k=jco.slug+'::'+cr.id, v=calls[k]||{};if(v.call||nt.value)saveCall(k,v.call||'',nt.value);};}}
  Array.prototype.forEach.call(document.querySelectorAll('[data-co]'),function(b){b.onclick=function(){st.view=st.view==='judge'?'judge':'company';st.co=b.dataset.co;if(st.view==='judge')st.ji=firstOpen(st.co);try{history.replaceState(null,'','#'+st.co);}catch(e){}draw();window.scrollTo(0,0);};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-view]'),function(b){b.onclick=function(){st.view='table';try{history.replaceState(null,'','#table');}catch(e){}draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-k]'),function(b){b.onclick=function(){panel(b.dataset.k);};});
  wireCopy();
}
ON_CHANGE=draw;
draw();
})();
