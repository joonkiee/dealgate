(function(){
// The report: the person's own thesis line, calls and notes per company, with the evidence each
// call stands on. Composed in code from decider.json + evidence.json — no AI text is added here.
// Guards: criteria sit in memo sections by what they ask, in thesis order within each (never grouped or sorted by call), calls are never counted
// up per company, and for / against evidence sit side by side at the same weight.
var BY=(D.decider||{}).by||'';
function progress(slug){var tot=0,made=0;applicableCR(slug).forEach(function(cr){tot++;if((calls[slug+'::'+cr.id]||{}).call)made++;});return {tot:tot,made:made};}
function done(slug){var p=progress(slug), n=nexts[slug]||{};return p.made===p.tot&&!!n.next;}
function lastAt(){var a='';Object.keys(calls).forEach(function(k){if((calls[k]||{}).at>a)a=calls[k].at;});
  Object.keys(nexts).forEach(function(k){if((nexts[k]||{}).at>a)a=nexts[k].at;});return a;}
function day(s){return s?s.replace('T',' ').slice(0,16):'—';}
function pill(call){return call?'<span class="rp rp-'+esc(call)+'">'+esc(lbl('k_',call))+'</span>':'<span class="rp rp-none">'+t('r_not_called')+'</span>';}
// A source shown as where it came from (the site, or the company's own file), linked to the full address.
function srcText(u){if(!u)return '';var m=/^input:(.+)$/.exec(u);if(m)return '<span class="rsrc">'+esc(t('r_company_file',m[1]))+'</span>';
  if(/^https?:\/\//.test(u)){var host=u.replace(/^https?:\/\/(www\.)?/,'').split('/')[0];
    return '<a class="rsrc" href="'+esc(u)+'" target="_blank" rel="noopener" title="'+esc(u)+'">'+esc(host)+'</a>';}
  return '<span class="rsrc">'+esc(u)+'</span>';}
function evItem(it){var bl=it.verifier&&it.verifier.status==='blocker', chk=it.verifier&&it.verifier.status==='check';
  var meta=['<span class="rg rg-'+esc(it.grade)+'">'+esc(lbl('g_',it.grade))+'</span>',srcMark(it.source,it.date)].filter(Boolean).join(' ');
  var h='<li class="'+(bl?'bl':'')+'"><p>'+esc(it.claim)+'</p><div class="rmeta">'+meta+'</div>';
  if(bl||chk)h+='<div class="rwarn">'+esc(t('verifier')+': '+lbl('v_',it.verifier.status)+(bl?', '+t('not_established'):''))+(it.verifier.note?' — '+esc(it.verifier.note):'')+'</div>';
  return h+'</li>';}
function evSide(c,s){var l=(c[s]||[]);
  return '<div class="rcol rcol-'+(s==='for'?'for':'against')+'"><div class="rcol-h">'+t(s==='for'?'side_for':'side_against')+'<span>'+l.length+'</span></div>'+
    (l.length?'<ul>'+l.map(evItem).join('')+'</ul>':'<p class="rnone">'+t('nothing')+'</p>')+'</div>';}
function counts(c){return t('r_counts',(c['for']||[]).length,(c.against||[]).length);}
function basisBlock(co,cr){var k=co.slug+'::'+cr.id, c=CELLS[k]||{}, v=calls[k]||{};
  // open when the person made a call there; the rest stay one line until clicked (print opens all)
  var h='<details class="rb" id="r-'+esc(co.slug)+'-'+esc(cr.id)+'"'+(v.call?' open':'')+'><summary><span class="rb-name">'+esc(cr.label)+'</span>'+pill(v.call)+'<span class="rb-count">'+counts(c)+'</span></summary><div class="rb-body">';
  if(v.note)h+='<div class="rb-note"><span class="rk">'+t('r_my_note')+'</span>'+fmt(v.note)+'</div>';
  h+='<div class="rcols">'+evSide(c,'for')+evSide(c,'against')+'</div>';
  if((c.conflicts||[]).length)h+='<div class="rb-extra"><b>'+t('disagree')+'</b>'+c.conflicts.map(function(x){return '<p>'+esc(x.a)+' vs '+esc(x.b)+': '+esc(x.what_each_measures)+'</p>';}).join('')+'</div>';
  if((c.gaps||[]).length)h+='<div class="rb-extra"><b>'+t('gaps')+'</b><p>'+c.gaps.map(function(g){return esc(g.what);}).join(' · ')+'</p></div>';
  return h+'</div></details>';}
function areaBlock(co,a){var c=CELLS[co.slug+'::'+a]||{};
  var h='<details class="rb"><summary><span class="rb-name">'+esc(t('area_'+a))+'</span><span class="rb-count">'+counts(c)+'</span></summary><div class="rb-body"><p class="rhint">'+esc(t('aread_'+a))+'</p>';
  h+='<div class="rcols">'+evSide(c,'for')+evSide(c,'against')+'</div>';
  if((c.gaps||[]).length)h+='<div class="rb-extra"><b>'+t('gaps')+'</b><p>'+c.gaps.map(function(g){return esc(g.what);}).join(' · ')+'</p></div>';
  return h+'</div></details>';}
function tile(co,cr){var k=co.slug+'::'+cr.id, v=calls[k]||{};
  return '<button class="rt'+(v.call?' on':'')+'" data-k="'+esc(k)+'"><span class="rt-name">'+esc(cr.label)+'</span><span class="rt-call">'+(v.call?esc(lbl('k_',v.call)):t('r_not_called'))+'</span>'+(v.note?'<span class="rt-note">'+esc(v.note)+'</span>':'')+(AFTER[k]?'<span class="fl fl-upd">'+t('upd_after')+'</span>':'')+'</button>';}
function questionGroups(slug){var g=[], by={};
  questions(slug).forEach(function(x){if(!by[x.crit]){by[x.crit]=[];g.push(x.crit);}by[x.crit].push(x.text);});
  return g.map(function(c){return {crit:c, qs:by[c]};});}
// The memo's sections, in the order of an investment memo. A criterion sits in the section its
// checkpoint answers (or its A/B/C/D coordinate); within a section criteria keep thesis order.
// Sections marked own hold the person's own text only; nothing here is written by an agent.
var MEMO=[
  {id:'thesis', own:['thesis']},
  {id:'angle', own:['angle']},
  {id:'problem', crit:1, areas:['MPROB']},
  {id:'solution', crit:1, areas:['MPROD']},
  {id:'whynow', crit:1, areas:['REG']},
  {id:'market', crit:1, extra:'market', areas:['MMKT']},
  {id:'comp', crit:1, areas:['MCOMP']},
  {id:'team', crit:1, areas:['MTEAM']},
  {id:'traction', crit:1, extra:'traction'},
  {id:'model', crit:1, areas:['MBIZ']},
  {id:'ask', crit:1, extra:'ask', areas:['MRND']},
  {id:'other', rest:true},
  {id:'risks', own:['risks','must'], areas:['LEG']},
  {id:'exit', crit:1, own:['exit'], areas:['MEXIT']},
  {id:'decision', extra:'decision', own:['conditions']},
  {id:'path', extra:'path', own:['entry'], areas:['CAP']}];
// which section a criterion answers comes from narrate.section_map (one source, in the page data)
function secOf(cr){return (D.memo_map||{})[cr.id]||'other';}
// ── prose written from the person's calls and marks (narrative.json, checked by narrate.py) ──
var NAR=D.narrative||{};
// Korean prose reads in 개조식 lines, English in a paragraph: by the language it was written in
function listProse(slug){var r=NAR[slug];return ((r&&r.lang)||PROSE_LANG)==='ko';}
// the person's calls beside each criterion's name: the prose never restates them
function callsLine(slug,list){var st=starsOf(slug);return '<div class="pcalls">'+list.map(function(cr){var v=calls[slug+'::'+cr.id]||{};
  return '<span class="pcall">'+(st.indexOf(cr.id)>=0?'<span class="pstar" title="'+esc(t('mk_star'))+'">★</span>':'')+esc(cr.label)+' '+pill(v.call)+'</span>';}).join('')+'</div>';}
function Notes(){var order=[], at={};return {n:function(slug,r){if(!at[r]){order.push(r);at[r]=order.length;}return at[r];},order:order};}
var ITEMS={};(EV.cells||[]).forEach(function(c){['for','against'].forEach(function(sd){(c[sd]||[]).forEach(function(it){ITEMS[c.company+'::'+it.ref]=it;});});});
// a note number that opens its source; the claim is on hover
function fnLink(slug,r,n){var it=ITEMS[slug+'::'+r]||{}, u=it.source||'', tip=(it.claim||r)+(u?' — '+host(u):'');
  return /^https?:\/\//.test(u)?'<a class="fn" href="'+esc(u)+'" target="_blank" rel="noopener" title="'+esc(tip)+'">'+n+'</a>':'<a class="fn" href="#n-'+esc(slug)+'-'+n+'" title="'+esc(tip)+'">'+n+'</a>';}
function sentenceHtml(slug,b,s,i,FN,flags){var f=flags.filter(function(x){return x.block===b&&x.i===i;})[0];
  var fn=(s.refs||[]).map(function(r){return fnLink(slug,r,FN.n(slug,r));});
  return '<span class="ps'+(f?' flagged':'')+'"'+(f?' title="'+esc(t('pr_flag',f.why))+'"':'')+'>'+(f?'<span class="pflag">⚠</span>':'')+esc(s.text)+(fn.length?'<span class="fns">'+fn.join('')+'</span>':'')+'</span> ';}
function proseHtml(slug,b,FN,asList){
  var own=((nexts[slug]||{}).prose||{})[b], rec=NAR[slug], ss=rec&&rec.blocks&&rec.blocks[b], stale=rec&&rec.stale;
  if(own==null&&!ss)return '';
  var h='<div class="mprose'+(own!=null?' own':'')+'" data-pb="'+esc(b)+'" data-ps="'+esc(slug)+'">';
  if(own!=null)h+='<div class="mprose-t">'+fmt(own)+'</div>';
  else if(asList||listProse(slug)){var fr=ss[0]&&ss[0].frame?ss[0]:null;
    if(fr)h+='<p class="mprose-lead">'+esc(fr.text)+'</p>';
    h+='<ul class="mprose-l">'+ss.map(function(s,i){return fr&&i===0?'':'<li'+(s.counter?' class="pc"':'')+'>'+sentenceHtml(slug,b,s,i,FN,rec.flags||[])+'</li>';}).join('')+'</ul>';}
  else h+='<p class="mprose-t">'+ss.map(function(s,i){return sentenceHtml(slug,b,s,i,FN,rec.flags||[]);}).join('')+'</p>';
  h+='<div class="mprose-meta"><span>'+t(own!=null?'pr_own':'pr_auto')+'</span>'+(stale?'<span class="pwarn">'+t(own!=null?'pr_own_stale':'pr_stale')+'</span>':'')+
    '<button type="button" class="mown-e" data-pedit>'+t('pr_edit')+'</button>'+(own!=null&&ss?'<button type="button" class="mown-e" data-preset>'+t('pr_reset')+'</button>':'')+'</div>';
  return h+'</div>';}
function failedNote(slug,b){var rec=NAR[slug];return rec&&(rec.failed||[]).indexOf(b)>=0?'<p class="pfail">'+t('pr_failed')+'</p>':'';}
function langPick(slug){var rec=NAR[slug];
  return '<span class="plang"><span class="small muted">'+t('pr_lang')+'</span><span class="seg mini">'+['ko','en'].map(function(l){
    return '<button type="button" data-plang="'+l+'"'+(PROSE_LANG===l?' class="on"':'')+'>'+(l==='ko'?'한국어':'English')+'</button>';}).join('')+'</span>'+
    (rec&&rec.lang&&rec.lang!==PROSE_LANG?'<span class="small muted">'+t('pr_lang_now',rec.lang==='ko'?'한국어':'English')+'</span>':'')+'</span>';}
// facts for the memo: one research job per company (screener in memo mode, verifier, integrator), then the prose
var MEMO_JOBS={};
function hasMemoFacts(slug){return (EV.cells||[]).some(function(c){return c.company===slug&&/^M[A-Z]+$/.test(c.criterion)&&(AREA_IDS.indexOf(c.criterion)>=0);});}
function memoResearch(slug){
  fetch('/api/jobs',{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':APP.token},body:JSON.stringify({kind:'memo',run:D.run.id,company:slug,lang:PROSE_LANG})})
    .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||r.status);return j;});})
    .then(function(j){MEMO_JOBS[slug]={status:'running',id:j.job};draw();(function poll(){fetch('/api/jobs/'+j.job).then(function(r){return r.json();}).then(function(x){
      MEMO_JOBS[slug]={status:x.status,id:j.job,line:(x.lines||[]).slice(-1)[0]||''};
      if(x.status==='running'){draw();setTimeout(poll,4000);return;}
      if(x.status==='done')requestProse(slug,function(){location.reload();});else draw();}).catch(function(){setTimeout(poll,6000);});})();})
    .catch(function(e){MEMO_JOBS[slug]={status:'failed',line:e.message};draw();});}
function memoButton(slug){if(!APP)return '';var j=MEMO_JOBS[slug]||{};
  if(j.status==='running')return '<span class="pjob"><span class="chat-dots"><i></i><i></i><i></i></span>'+t('mr_running')+'</span>';
  return '<button type="button" class="pbtn" data-memo="'+esc(slug)+'" title="'+esc(t('mr_tip'))+'">'+t(hasMemoFacts(slug)?'mr_again':'mr_go')+'</button>'+(j.status==='failed'?'<span class="pwarn">'+esc(t('mr_fail',j.line||''))+'</span>':'');}
function narrStatus(slug){var j=NARR_JOBS[slug]||{}, rec=NAR[slug];
  if(j.status==='running')return '<span class="pjob"><span class="chat-dots"><i></i><i></i><i></i></span>'+t('pr_step_'+(j.step||'write'))+'</span>';
  var h=j.status==='failed'?'<span class="pwarn">'+esc(t('pr_job_fail',j.error||''))+'</span>':'';
  var other=rec&&rec.lang&&rec.lang!==PROSE_LANG;
  if(APP)h+=langPick(slug)+'<button type="button" class="'+(rec&&!rec.stale&&!other?'':'primary ')+'pbtn" data-narr="'+esc(slug)+'">'+t(rec?(other?'pr_rewrite_in':'pr_rewrite'):'pr_write',PROSE_LANG==='ko'?'한국어':'English')+'</button>';
  else if(!rec)h+='<span class="small muted">'+t('pr_app_only')+'</span>';
  h+=memoButton(slug);
  return h;}
// the person's text: lines that start with "- " become a list
function fmt(txt){var out=[], list=false;
  String(txt||'').split('\n').forEach(function(l){var m=/^\s*[-•*]\s+(.*)/.exec(l);
    var e=function(x){return esc(x).replace(/ -&gt; /g,' → ');};
    if(m){if(!list){out.push('<ul>');list=true;}out.push('<li>'+e(m[1])+'</li>');return;}
    if(list){out.push('</ul>');list=false;}if(l.trim())out.push('<p>'+e(l)+'</p>');});
  if(list)out.push('</ul>');return out.join('');}
function ownBlock(slug,f,solo){var n=nexts[slug]||{}, txt=f==='thesis'?n.thesis:f==='note'?n.note:memoOf(slug)[f];
  return '<div class="mown'+(solo?' solo':'')+'"><div class="mown-h"><span class="rk">'+(solo?'':t('m_f_'+f))+'</span><button class="mown-e" data-edit="'+esc(slug)+'" data-focus="'+f+'">'+t(txt?'m_edit':'m_write')+'</button></div>'+
    (txt?'<div class="mown-t">'+fmt(txt)+'</div>':'<p class="mown-none">'+t('m_empty')+'</p>')+'</div>';}
var KIND_ORDER=['repeat-paying','paying','pilot','los','loi','mou','other'];
function tractionTable(slug){var rows=[];
  applicableCR(slug).forEach(function(cr){var c=CELLS[slug+'::'+cr.id]||{};
    ['for','against'].forEach(function(s){(c[s]||[]).forEach(function(it){if(it.kind)rows.push(it);});});});
  if(!rows.length)return '';
  rows.sort(function(a,b){return KIND_ORDER.indexOf(a.kind)-KIND_ORDER.indexOf(b.kind);});
  return '<div class="tbl"><table class="plain mtbl"><tr><th>'+t('m_kind')+'</th><th>'+t('m_what')+'</th><th>'+t('m_grade')+'</th><th>'+t('m_src')+'</th></tr>'+
    rows.map(function(it){return '<tr><td>'+esc(lbl('t_',it.kind))+'</td><td>'+esc(it.claim)+' <span class="rref">'+esc(it.ref)+'</span></td><td><span class="rg rg-'+esc(it.grade)+'">'+esc(lbl('g_',it.grade))+'</span></td><td>'+srcText(it.source)+'</td></tr>';}).join('')+'</table></div>';}
function kv(rows){rows=rows.filter(function(r){return r[1];});
  return rows.length?'<table class="mkv">'+rows.map(function(r){return '<tr><th>'+r[0]+'</th><td>'+r[1]+'</td></tr>';}).join('')+'</table>':'';}
function dealRows(co){var dl=(D.run||{}).deal||{};
  return [[t('m_round'),esc([dl.round||co.raising,dl.instrument,dl.size].filter(Boolean).join(' · '))],[t('m_valuation'),esc(dl.valuation||'')]];}
function extraHtml(co,x){var slug=co.slug, n=nexts[slug]||{};
  if(x==='market'){var h=co.market&&co.market.definition?kv([[t('mkt_l'),esc(co.market.definition)]]):'';
    var up=upsideHtml(slug);if(up)h+='<h4>'+t('up_h')+'</h4><p class="rhint">'+t('up_sub')+'</p>'+up;return h;}
  if(x==='traction'){var tt=tractionTable(slug), h2=tt?'<h4>'+t('m_traction_tbl')+'</h4>'+tt:'';
    if(claimsOf(slug).length)h2+='<h4>'+t('cl_h')+'</h4><p class="rhint">'+t('cl_sub')+'</p>'+claimsHtml(slug);return h2;}
  if(x==='ask'){var k=kv(dealRows(co));return k||'<p class="mown-none">'+t('m_no_terms')+'</p>';}
  if(x==='decision')return '<div class="mdec"><span class="rk">'+t('next_label')+'</span><span class="rnext-v'+(n.next?'':' none')+'">'+(n.next?esc(lbl('n_',n.next)):t('not_decided'))+'</span></div>'+ownBlock(slug,'note');
  if(x==='path'){var gq=questionGroups(slug);
    return '<h4>'+t('r_open')+'</h4>'+(gq.length?'<div class="rqs">'+gq.map(function(g){return '<div class="rqg"><div class="rqg-c">'+esc(g.crit)+'</div><ul>'+g.qs.map(function(q){return '<li>'+esc(q)+'</li>';}).join('')+'</ul></div>';}).join('')+'</div>':'<p class="muted">'+t('q_none')+'</p>');}
  return '';}
function company(co,i){
  var slug=co.slug, n=nexts[slug]||{}, p=progress(slug), crs=applicableCR(slug), fin=done(slug), by={};
  crs.forEach(function(cr){var s=secOf(cr);(by[s]=by[s]||[]).push(cr);});
  var h='<section class="rco memo" id="co-'+esc(slug)+'">';
  // cover: what the company does, the terms, and the person's own decision
  h+='<header class="mcover"><p class="mkicker">'+t('m_kicker')+(CO.length>1?' · '+(i+1)+'/'+CO.length:'')+'</p><h2>'+esc(co.name)+'</h2>'+(co.one_line?'<p class="rone">'+esc(co.one_line)+'</p>':'');
  var stx=stageText(slug), fl=FILT[slug]||[];
  h+=kv([[t('m_by'),esc(BY||t('r_decider'))],[t('m_date'),esc(day(lastAt()).slice(0,10))]].concat(dealRows(co)).concat([
    [t('m_sector'),esc(co.market&&co.market.definition||'')],[t('m_stage'),esc(stx)],
    [t('m_decision'),'<b class="mcall'+(n.next?'':' none')+'">'+(n.next?esc(lbl('n_',n.next)):t('not_decided'))+'</b>'],
    [t('m_progress'),'<span class="rstate'+(fin?' ok':'')+'">'+t(fin?'r_done':'r_draft',p.made,p.tot)+'</span>'],
    [t('m_fund'),fl.map(function(f){return '<span class="fcond fc-'+esc(f.status)+'" title="'+esc(f.note||t('m_fund_tip'))+'">'+esc(filterName(f.filter_id))+': '+esc(lbl('f_',f.status))+'</span>';}).join('')]]));

  h+='<div class="mcover-foot"><button class="redit primary" data-edit="'+esc(slug)+'">'+t('m_edit_all')+'</button></div></header>';
  var FN=Notes(), rec=NAR[slug];
  // key points: the prose of the person's starred calls and their deal breakers, nothing chosen for them
  h+='<section class="msec msum" id="m-'+esc(slug)+'-summary"><h3>'+t('pr_sum')+'</h3><div class="pstat">'+(rec?'<span class="small muted">'+t('pr_auto_at',esc(day(rec.at)))+'</span>':'')+(rec&&rec.stale?'<span class="pwarn">'+t('pr_stale')+'</span>':'')+narrStatus(slug)+'</div>';
  h+=kv([[t('m_decision'),'<b class="mcall'+(n.next?'':' none')+'">'+(n.next?esc(lbl('n_',n.next)):t('not_decided'))+'</b>']]);
  var any=false;
  [['merits','pr_merits'],['risks','pr_risks'],['breakers','pr_breakers']].forEach(function(x){var ph=proseHtml(slug,'sum:'+x[0],FN,true);
    if(ph){any=true;h+='<h4>'+t(x[1])+'</h4>'+ph;}else h+=failedNote(slug,'sum:'+x[0]);});
  if(!any&&rec&&!starsOf(slug).length)h+='<p class="mown-none">'+t('pr_no_stars')+'</p>';
  if(!rec)h+='<p class="mown-none">'+t('pr_sec_none')+'</p>';
  h+='</section>';
  var num=0;
  MEMO.forEach(function(sec){
    var list=sec.rest?(by.other||[]):(by[sec.id]||[]), areas=(sec.areas||[]).filter(function(a){return CELLS[slug+'::'+a];});
    if(sec.rest&&!list.length)return;
    num++;
    h+='<section class="msec" id="m-'+esc(slug)+'-'+sec.id+'"><h3><span class="mnum">'+num+'</span>'+t('m_s_'+sec.id)+'</h3>';
    var prose=(sec.crit||sec.rest)&&(list.length||areas.length)?proseHtml(slug,'sec:'+sec.id,FN):'';
    if(!prose&&(!sec.own||sec.crit||sec.extra))h+='<p class="rhint">'+t('m_q_'+sec.id)+'</p>';
    if(prose)h+=(list.length?callsLine(slug,list):'')+prose;
    (sec.own||[]).forEach(function(f){if(sec.id!=='decision')h+=ownBlock(slug,f,sec.own.length===1&&!sec.crit&&!sec.extra);});
    if(sec.id==='decision'){var cp=proseHtml(slug,'sum:conditions',FN,true);h+=extraHtml(co,sec.extra);if(cp)h+='<h4>'+t('pr_conditions')+'</h4>'+cp;else h+=failedNote(slug,'sum:conditions');
      (sec.own||[]).forEach(function(f){h+=ownBlock(slug,f);});}
    else if(sec.extra)h+=extraHtml(co,sec.extra);
    if(sec.crit||sec.rest){
      if(list.length){var blocks=list.map(function(cr){return basisBlock(co,cr);}).join('');
        h+=failedNote(slug,'sec:'+sec.id);
        // no prose yet: the person's calls and notes, one line each; the evidence stays folded
        if(!prose)h+='<ul class="mcalls">'+list.map(function(cr){var v=calls[slug+'::'+cr.id]||{};
          return '<li><span class="mcalls-n">'+esc(cr.label)+'</span>'+pill(v.call)+(v.note?'<span class="mcalls-t">'+esc(v.note.split('\n')[0].replace(/^\s*[-•]\s*/,''))+'</span>':'')+'</li>';}).join('')+'</ul>';
        h+='<details class="mev"><summary>'+t('pr_evidence',list.length)+'</summary><div class="mcrit">'+blocks+'</div></details>';}
      else if(!areas.length)h+='<p class="mnone">'+t('m_no_crit')+'</p>';}
    if(areas.length)h+=(prose?'':failedNote(slug,'sec:'+sec.id))+'<details class="mev"'+(prose?'':' open')+'><summary>'+t('pr_facts')+'</summary><div class="mcrit">'+areas.map(function(a){return areaBlock(co,a);}).join('')+'</div></details>';
    h+='</section>';});
  // notes: every ref the prose cites, numbered in the order it first appears
  if(FN.order.length){var IT={};(EV.cells||[]).forEach(function(c){if(c.company!==slug)return;['for','against'].forEach(function(sd){(c[sd]||[]).forEach(function(it){IT[it.ref]=it;});});});
    h+='<details class="msec mnotes"><summary><h3>'+t('pr_notes_n',FN.order.length)+'</h3></summary><ol>'+FN.order.map(function(r,i){var it=IT[r]||{};
      return '<li id="n-'+esc(slug)+'-'+(i+1)+'"><span>'+esc(it.claim||r)+'</span> <span class="small muted">'+esc(lbl('g_',it.grade||''))+'</span> '+srcMark(it.source||'',it.date)+'</li>';}).join('')+'</ol></details>';}
  // appendix: every call in thesis order — the person's calls, never a score
  h+='<section class="msec mappx"><h3>'+t('m_appx_calls')+'</h3><p class="rhint">'+t('r_tiles_hint')+'</p><div class="rtiles">'+crs.map(function(cr){return tile(co,cr);}).join('')+'</div></section>';
  return h+'</section>';}
function writeProse(slug){requestProse(slug,function(x){if(x.status==='done')location.reload();});}
// The person may rewrite any prose block; their text then stands in for it, as their own words.
function editProse(w){var slug=w.dataset.ps, b=w.dataset.pb, own=((nexts[slug]||{}).prose||{})[b];
  var cur=own!=null?own:Array.prototype.map.call(w.querySelectorAll('.ps'),function(x){return x.textContent.replace(/^⚠/,'').trim();}).join(' ');
  if(w.querySelector('.mprose-l')){var ld=w.querySelector('.mprose-lead');cur=(ld?ld.textContent.trim()+'\n':'')+Array.prototype.map.call(w.querySelectorAll('.mprose-l li'),function(x){return '- '+x.textContent.replace(/^⚠/,'').trim();}).join('\n');}
  w.innerHTML='<textarea class="ed-ta" rows="5">'+esc(cur)+'</textarea><div class="mprose-meta"><button type="button" class="primary pbtn" data-psave>'+t('save')+'</button><button type="button" class="mown-e" data-pcancel>'+t('cancel')+'</button></div>';
  var ta=w.querySelector('textarea');ta.focus();
  w.querySelector('[data-psave]').onclick=function(){setProse(slug,b,ta.value.trim()||null);draw();};
  w.querySelector('[data-pcancel]').onclick=function(){draw();};}
function draw(){
  var r=D.run, la=lastAt();
  mountNav();
  var h='<header class="rhead">';
  h+='<h1>'+esc(r.title||CO.map(function(x){return x.name;}).join(', '))+'</h1>';
  h+='<p class="rmeta-line">'+[t('r_who',esc(BY||t('r_decider')),esc(day(la))),t(r.basis==='materials'?'basis_materials':'basis_public'),t('thesis')+' '+esc(TH.name),t('run')+' '+esc(r.id)].join('<span class="dot">·</span>')+'</p>';
  h+='<div class="rbar">'+(CO.length>1?'<nav class="rtoc">'+CO.map(function(co){return '<a href="#co-'+esc(co.slug)+'">'+esc(co.name)+'</a>';}).join('')+'</nav>':'<span></span>')+
    '<div class="toolbar rtools">'+(APP?'':'<button id="export">'+t('export')+'</button>'+syncNote())+exportMenu()+'</div></div>';
  h+='</header>';
  h+=CO.map(function(co,i){return company(co,i);}).join('');
  // the definitions the calls were made against, as an appendix
  h+='<section class="rappx"><h2>'+t('r_appx')+'</h2><p class="muted">'+t('r_thesis_sub')+'</p><dl>';
  CR.forEach(function(cr){h+='<dt>'+esc(cr.label)+'</dt><dd><span class="rk">'+t('counts_for')+'</span>'+esc(cr.evidence_for||t('unwritten'))+'</dd><dd><span class="rk">'+t('counts_against')+'</span>'+esc(cr.evidence_against||t('unwritten'))+'</dd>';});
  h+='</dl></section>';
  // printing opens every folded block, so the PDF holds all of the evidence
  if(HISTORY.length){h+='<details class="gloss rhist"><summary>'+t('changes')+' ('+HISTORY.length+')</summary><div class="tbl"><table class="plain"><tr><th>'+t('when')+'</th><th>'+t('what')+'</th><th>'+t('from')+'</th><th>'+t('to')+'</th></tr>';
    HISTORY.slice().reverse().forEach(function(x){var isCell=x.key.indexOf('::')>0, p=x.key.split('::'), what=isCell?esc(nm(p[0]))+' · '+esc(crit(p[1]).label):esc(nm(x.key))+' · '+t('next_step_word');
      var v=function(z){return z?esc(isCell?lbl('k_',z):lbl('n_',z)):t('k_blank');};
      h+='<tr><td class="small">'+esc(day(x.at))+'</td><td>'+what+'</td><td>'+v(x.from)+'</td><td>'+v(x.to)+'</td></tr>';});
    h+='</table></div></details>';}
  h+=glossary(['thesis','next','grade','conf','blk','gap','filter']);
  window.onbeforeprint=function(){Array.prototype.forEach.call(document.querySelectorAll('details.rb'),function(d){d.open=true;});};
  h+='<footer class="rfoot"><p>'+t('r_foot')+'</p><p>'+t('r_print')+'</p></footer>';
  document.getElementById('app').innerHTML=h;
  Array.prototype.forEach.call(document.querySelectorAll('[data-k]'),function(b){b.onclick=function(){panel(b.dataset.k);};});
  if(!APP)document.getElementById('export').onclick=exportCalls;
  wireExports();
  Array.prototype.forEach.call(document.querySelectorAll('[data-edit]'),function(b){b.onclick=function(){editCompany(b.dataset.edit,b.dataset.focus);};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-narr]'),function(b){b.onclick=function(){writeProse(b.dataset.narr);};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-memo]'),function(b){b.onclick=function(){memoResearch(b.dataset.memo);};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-plang]'),function(b){b.onclick=function(){setProseLang(b.dataset.plang);draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-pedit]'),function(b){b.onclick=function(){editProse(b.closest('.mprose'));};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-preset]'),function(b){b.onclick=function(){var w=b.closest('.mprose');setProse(w.dataset.ps,w.dataset.pb,null);draw();};});}
// Exports. Word and HTML are the page as it stands — every fold open, buttons left out; Word opens
// an HTML document saved as .doc (so do Pages and Google Docs). PDF is the browser's print, which
// opens every fold (onbeforeprint). Markdown is written from the data, in the same order.
function staticBody(doc){  // doc: a document to read, so the folded evidence stays out (it is in the notes)
  var src=document.getElementById('app').cloneNode(true);
  if(doc)Array.prototype.forEach.call(src.querySelectorAll('details.mev'),function(d){d.remove();});
  Array.prototype.forEach.call(src.querySelectorAll('details'),function(d){d.setAttribute('open','');});
  Array.prototype.forEach.call(src.querySelectorAll('.rtools,.redit,.mown-e,.mcover-foot,.msec>.rhint,.pstat,.mprose-meta,.pfail,.marks,button.copyq,.gloss:not(.rhist),script'),function(x){x.remove();});
  Array.prototype.forEach.call(src.querySelectorAll('button'),function(b){var s=document.createElement('span');s.className=b.className;s.innerHTML=b.innerHTML;b.parentNode.replaceChild(s,b);});
  return src.innerHTML;}
function download(name,type,text,bom){
  var blob=new Blob(bom?['\ufeff',text]:[text],{type:type}), a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},500);}
function fileBase(){return 'report-'+D.run.id;}
function exportWord(){
  var css='body{font-family:Calibri,Arial,sans-serif;font-size:10.5pt;color:#1d1d1f}h1{font-size:18pt}h2{font-size:14pt;margin-top:18pt}h3{font-size:12pt;margin-top:14pt}'+
    'summary{font-weight:bold;margin-top:8pt}.rcols{margin:4pt 0}.rcol-h{font-weight:bold;margin-top:6pt}.rmeta,.small,.muted,.rhint{color:#6e6e73;font-size:9pt}'+
    'li{margin-bottom:4pt}.cl{font-weight:bold}.rsec{display:none}.ctx-k{font-weight:bold;margin-right:4pt}.ctx{display:block}'+
    '.mkicker{color:#00684b;font-weight:bold;font-size:9pt;letter-spacing:1pt}.mkv{border-collapse:collapse;margin:6pt 0}.mkv th{text-align:left;color:#6e6e73;padding:3pt 12pt 3pt 0;border-top:1px solid #ddd}.mkv td{padding:3pt 0;border-top:1px solid #ddd}'+
    '.mnum{color:#00684b;margin-right:6pt}.mown{border-left:3pt solid #00684b;padding-left:8pt;margin:6pt 0}.mown .rk{color:#00684b;font-weight:bold;font-size:9pt}.mown-none,.mnone{color:#6e6e73}'+
    'table.plain{border-collapse:collapse}table.plain td,table.plain th{border:1px solid #ddd;padding:3pt 5pt;text-align:left}.rco{page-break-before:always}';
  download(fileBase()+'.doc','application/msword','<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="utf-8"><title>'+esc(D.run.title||D.run.id)+'</title><style>'+css+'</style></head><body>'+staticBody(true)+'</body></html>',true);}
function exportHtml(){
  // the page's own styles, no script: it opens anywhere and carries no app token or chat
  var css=(document.querySelector('head style')||{}).textContent||'';
  download(fileBase()+'.html','text/html','<!doctype html><html lang="'+esc(document.documentElement.lang||'')+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(D.run.title||D.run.id)+'</title><style>'+css+'</style></head><body data-kind="report"><div id="app">'+staticBody()+'</div></body></html>');}
function exportPdf(){window.print();}
function exportMd(){
  var L=[], r=D.run;
  function own(txt){return txt?String(txt).trim():'_'+t('m_empty')+'_';}
  function ev(slug,cr){var c=CELLS[slug+'::'+cr.id]||{}, v=calls[slug+'::'+cr.id]||{};
    L.push('','#### '+cr.label+' — '+(v.call?lbl('k_',v.call):t('r_not_called')));
    if(v.note)L.push('',v.note.trim());
    ['for','against'].forEach(function(sd){var l=c[sd]||[];if(!l.length)return;
      L.push('','*'+t(sd==='for'?'side_for':'side_against')+'*');
      l.forEach(function(it){L.push('- '+it.claim+' ('+[lbl('g_',it.grade),it.source,it.ref].filter(Boolean).join(' · ')+')');});});
    if((c.gaps||[]).length)L.push('','*'+t('gaps')+'*: '+c.gaps.map(function(g){return g.what;}).join(' · '));}
  L.push('# '+(r.title||CO.map(function(x){return x.name;}).join(', ')));
  L.push('',[t('r_who',BY||t('r_decider'),day(lastAt())),t('thesis')+' '+TH.name,t('run')+' '+r.id].join(' · '));
  CO.forEach(function(co){var slug=co.slug, n=nexts[slug]||{}, M=memoOf(slug), by={};
    applicableCR(slug).forEach(function(cr){var x=secOf(cr);(by[x]=by[x]||[]).push(cr);});
    L.push('','---','','## '+co.name);if(co.one_line)L.push('','*'+co.one_line+'*');
    L.push('','| | |','|---|---|');
    [[t('m_by'),BY||t('r_decider')],[t('m_date'),day(lastAt()).slice(0,10)]].concat(dealRows(co).map(function(x){return [x[0],x[1]];}))
      .concat([[t('m_sector'),co.market&&co.market.definition||''],[t('m_decision'),n.next?lbl('n_',n.next):t('not_decided')]])
      .forEach(function(x){if(x[1])L.push('| **'+x[0]+'** | '+String(x[1]).replace(/&amp;/g,'&').replace(/\|/g,'/')+' |');});
    var FN=Notes(), P=function(b,asList){var own=((nexts[slug]||{}).prose||{})[b];if(own!=null)return own;var rec=NAR[slug], ss=rec&&rec.blocks&&rec.blocks[b];if(!ss)return '';
      var L2=asList||listProse(slug);return ss.map(function(x){if(x.frame)return x.text+(L2?'\n':'');var fn=(x.refs||[]).map(function(r){return FN.n(slug,r);});return (L2?'- ':'')+x.text+(fn.length?'[^'+fn.join('][^')+']':'');}).join(L2?'\n':' ');};
    L.push('','### '+t('pr_sum'));
    [['merits','pr_merits'],['risks','pr_risks'],['breakers','pr_breakers']].forEach(function(x){var tx=P('sum:'+x[0],true);if(tx)L.push('','**'+t(x[1])+'**','',tx);});
    var num=0;
    MEMO.forEach(function(sec){var list=sec.rest?(by.other||[]):(by[sec.id]||[]);
      if(sec.rest&&!list.length)return;num++;
      L.push('','### '+num+'. '+t('m_s_'+sec.id));
      if(sec.id==='decision')L.push('','**'+t('next_label')+':** '+(n.next?lbl('n_',n.next):t('not_decided')),'','**'+t('m_f_note')+'**','',own(n.note));
      if(sec.id==='ask'){var dr=dealRows(co).filter(function(x){return x[1];});dr.forEach(function(x){L.push('','**'+x[0]+':** '+x[1].replace(/&amp;/g,'&'));});}
      if(sec.id==='path'){var gq=questionGroups(slug);if(gq.length){L.push('','**'+t('r_open')+'**');gq.forEach(function(g){L.push('','*'+g.crit+'*');g.qs.forEach(function(q){L.push('- '+q);});});}}
      if(sec.id==='market'&&co.market&&co.market.definition)L.push('','**'+t('mkt_l')+':** '+co.market.definition);
      var solo=(sec.own||[]).length===1&&!sec.crit&&!sec.extra;
      (sec.own||[]).forEach(function(f){if(!solo)L.push('','**'+t('m_f_'+f)+'**');L.push('',own(f==='thesis'?n.thesis:M[f]));});
      if(sec.id==='decision'){var ct=P('sum:conditions',true);if(ct)L.push('','**'+t('pr_conditions')+'**','',ct);}
      var pt=(sec.crit||sec.rest)&&list.length?P('sec:'+sec.id):'';
      if(pt)L.push('','*'+list.map(function(cr){var v=calls[slug+'::'+cr.id]||{};return cr.label+': '+(v.call?lbl('k_',v.call):t('r_not_called'));}).join(' · ')+'*','',pt);else list.forEach(function(cr){ev(slug,cr);});
      if((sec.crit||sec.rest)&&!list.length)L.push('','_'+t('m_no_crit')+'_');});
    if(FN.order.length){var IT={};(EV.cells||[]).forEach(function(c){if(c.company!==slug)return;['for','against'].forEach(function(sd){(c[sd]||[]).forEach(function(it){IT[it.ref]=it;});});});
      L.push('');FN.order.forEach(function(r,i){var it=IT[r]||{};L.push('[^'+(i+1)+']: '+(it.claim||r)+' ('+[lbl('g_',it.grade||''),it.source,r].filter(Boolean).join(' · ')+')');});}
    L.push('','### '+t('m_appx_calls'),'');
    applicableCR(slug).forEach(function(cr){var v=calls[slug+'::'+cr.id]||{};L.push('- **'+cr.label+'** — '+(v.call?lbl('k_',v.call):t('r_not_called')));});});
  download(fileBase()+'.md','text/markdown',L.join('\n')+'\n');}
var EXPORTS=[['word',exportWord],['pdf',exportPdf],['html',exportHtml],['md',exportMd]];
function exportMenu(){
  return '<details class="xmenu"><summary>'+t('x_menu')+'</summary><div class="xmenu-list">'+EXPORTS.map(function(x){
    return '<button type="button" data-x="'+x[0]+'"><b>'+t('x_'+x[0])+'</b><span>'+t('x_'+x[0]+'_sub')+'</span></button>';}).join('')+'</div></details>';}
function wireExports(){
  var m=document.querySelector('.xmenu');if(!m)return;
  Array.prototype.forEach.call(m.querySelectorAll('[data-x]'),function(b){b.onclick=function(){m.open=false;
    EXPORTS.filter(function(x){return x[0]===b.dataset.x;})[0][1]();};});
}
document.addEventListener('click',function(ev){var m=document.querySelector('.xmenu');if(m&&m.open&&!m.contains(ev.target))m.open=false;});

// The person's own words for a company: next step, note, thesis line, the rest of their memo, and the
// reasons for their calls. "Draft" asks Claude Code on this computer to word them from the person's
// calls, notes and the cells' evidence; nothing is kept until they press Save. Never drafted: the next
// step, the one thing that must go right, their exit view and the path to a deal.
var DRAFTED={note:1,thesis:1,angle:1,risks:1,conditions:1};
function editCompany(slug,focus){var n=nexts[slug]||{}, M=memoOf(slug), nx=n.next||'';
  var called=applicableCR(slug).filter(function(cr){return (calls[slug+'::'+cr.id]||{}).call;});
  function val(f){return f==='note'?n.note:f==='thesis'?n.thesis:M[f];}
  function field(f,rows){return '<div class="ed-block"><label class="ed-h" for="ed-'+f+'">'+t('m_f_'+f)+'<span id="ed-'+f+'-tag"></span></label>'+
    '<textarea id="ed-'+f+'" class="ed-ta" rows="'+(rows||3)+'" placeholder="'+esc(t('m_ph_'+f))+'">'+esc(val(f)||'')+'</textarea></div>';}
  function seg(){return '<div class="seg ed-seg" role="radiogroup">'+[['',t('not_decided')],['dig',t('n_dig')],['hold',t('n_hold')],['pass',t('n_pass')]].map(function(x){
    return '<button type="button" role="radio" aria-checked="'+(nx===x[0])+'" data-n="'+x[0]+'"'+(nx===x[0]?' class="on"':'')+'>'+esc(x[1])+'</button>';}).join('')+'</div>';}
  var h='<button class="close" data-close>'+t('close')+'</button>';
  h+='<div class="ed"><p class="ed-kicker">'+t('m_kicker')+'</p><h2>'+esc(nm(slug))+'</h2>';
  if(APP)h+='<section class="ed-draft"><div><b>'+t('ed_draft')+'</b><p>'+t(called.length?'ed_draft_sub':'ed_draft_none',called.length)+(called.length?' <span class="plang-note">'+t('pr_lang')+': '+(PROSE_LANG==='ko'?'한국어':'English')+'</span>':'')+'</p></div>'+
    '<button type="button" id="ed-go" class="primary"'+(called.length?'':' disabled')+'>'+t('ed_draft_btn')+'</button><div id="ed-wait" class="ed-wait" hidden></div></section>';
  h+='<fieldset class="ed-grp"><legend>'+t('m_g_decision')+'</legend><div class="ed-block"><div class="ed-h">'+t('next_label')+'</div>'+seg()+'</div>'+field('note',2)+field('conditions',3)+'</fieldset>';
  h+='<fieldset class="ed-grp"><legend>'+t('m_g_thesis')+'</legend>'+field('thesis',5)+field('angle',3)+'</fieldset>';
  h+='<fieldset class="ed-grp"><legend>'+t('m_g_risks')+'</legend>'+field('risks',4)+field('must',2)+field('exit',3)+'</fieldset>';
  h+='<fieldset class="ed-grp"><legend>'+t('m_g_path')+'</legend>'+field('entry',3)+'</fieldset>';
  h+='<section class="ed-block" id="ed-reasons" hidden></section>';
  h+='<div class="ed-foot"><button class="primary" id="ed-save">'+t('save')+'</button><span id="ed-saved" class="small muted"></span></div></div>';
  openPanel(h);
  if(focus){var fe=document.getElementById('ed-'+focus);if(fe){fe.scrollIntoView({block:'center'});fe.focus();}}
  Array.prototype.forEach.call(document.querySelectorAll('.ed-seg button'),function(b){b.onclick=function(){nx=b.dataset.n;
    Array.prototype.forEach.call(document.querySelectorAll('.ed-seg button'),function(x){var on=x.dataset.n===nx;x.classList.toggle('on',on);x.setAttribute('aria-checked',on);});};});
  function showDraft(j){
    Object.keys(DRAFTED).forEach(function(f){if(j[f]){document.getElementById('ed-'+f).value=j[f];document.getElementById('ed-'+f+'-tag').innerHTML='<span class="ed-tag">'+t('ed_tag')+'</span>';}});
    var R=j.reasons||{}, rows=called.filter(function(cr){return R[slug+'::'+cr.id];});
    var box=document.getElementById('ed-reasons');
    if(!rows.length){box.hidden=true;return;}
    box.hidden=false;
    box.innerHTML='<div class="ed-h">'+t('ed_reasons')+'<span>'+t('ed_reasons_sub')+'</span></div>'+rows.map(function(cr){var k=slug+'::'+cr.id, v=calls[k];
      return '<div class="ed-r"><label class="ed-r-h"><input type="checkbox" data-r="'+esc(k)+'" checked><span class="ed-r-name">'+esc(cr.label)+'</span>'+pill(v.call)+'</label>'+
        (v.note?'<p class="ed-r-was"><span class="rk">'+t('ed_was')+'</span>'+esc(v.note)+'</p>':'')+
        '<textarea class="ed-ta" rows="3" data-rt="'+esc(k)+'">'+esc(R[k])+'</textarea></div>';}).join('');}
  function parse(a){var s=String(a||'').trim(), i=s.indexOf('{'), e=s.lastIndexOf('}');return JSON.parse(s.slice(i,e+1));}
  var go=document.getElementById('ed-go');
  if(go)go.onclick=function(){var w=document.getElementById('ed-wait');
    function fail(err){w.className='ed-wait err';w.textContent=t('ed_fail',err.message);go.disabled=false;}
    go.disabled=true;w.hidden=false;w.className='ed-wait';w.innerHTML='<span class="chat-dots"><i></i><i></i><i></i></span>'+t('ed_drafting');
    fetch('/api/draft/'+encodeURIComponent(D.run.id),{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':window.DEALGATE_LOCAL.token},body:JSON.stringify({company:slug,lang:PROSE_LANG})})
      .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||r.status);return j;});})
      .then(function(j){(function poll(){fetch('/api/chat/'+j.id).then(function(r){return r.json();}).then(function(x){
        if(x.status==='running'){setTimeout(poll,1200);return;}
        if(x.status!=='done')throw new Error(x.error||'');
        showDraft(parse(x.answer));w.hidden=true;go.disabled=false;go.textContent=t('ed_redraft');}).catch(fail);})();})
      .catch(fail);};
  document.getElementById('ed-save').onclick=function(){
    function v(f){return document.getElementById('ed-'+f).value;}
    Array.prototype.forEach.call(document.querySelectorAll('[data-r]'),function(c){if(!c.checked)return;var k=c.dataset.r, cv=calls[k];
      var txt=document.querySelector('[data-rt="'+k+'"]').value.trim();if(cv&&cv.call&&txt)saveCall(k,cv.call,txt);});
    var prevNx=(nexts[slug]||{}).next||'';setNext(slug,nx,v('note'));setThesisLine(slug,v('thesis'));
    var m={};MEMO_FIELDS.forEach(function(f){m[f]=v(f);});var ok=setMemo(slug,m);
    Array.prototype.forEach.call(document.querySelectorAll('[id$="-tag"]'),function(x){x.innerHTML='';});
    document.getElementById('ed-saved').textContent=APP?t('saved_run'):(ok?t('saved_browser'):t('save_fail'));
    if(APP&&nx&&nx!==prevNx)writeProse(slug);
    ON_CHANGE();};}
ON_CHANGE=draw;
draw();
})();
