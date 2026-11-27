(function(){
// The discover page. A coverage document first — but the coverage is said in three lines at
// the top, so the companies come straight after; the detail of what was swept sits below.
// Companies are one row each (click to open), in the order found or grouped by the space they
// work in. Nothing is ranked.
var C=D.companies, cov=D.coverage||{}, sc=D.run.scope||{}, APP=window.DEALGATE_LOCAL||null;
var KEY='dealgate:pick:'+D.run.id, picked=store.get(KEY)||{};
var st={q:'',region:'',lane:'',onlyOne:false,flagOnly:false,view:'found',open:{}};
var LN=D.lane_names||{}, LANES=(cov.lanes||[]).filter(function(x){return x.status==='run';}).map(function(x){return x.lane;}), RAN=LANES.length;
var HAS_SEG=C.some(function(c){return c.segment;});
function laneN(id){return (LN[id]&&(LN[id][LANG]||LN[id].en))||id;}
function onlyOne(c){return RAN>1&&(c.lanes||[]).length===1;}
function flags(c){var f=[], stg=(c.stage&&c.stage.last_completed)||'';
  if(D.thesis.flag_stages.indexOf(stg)>=0) f.push(t('flag_stage',stg));
  if(c.region && D.thesis.undecided_regions.indexOf(c.region)>=0) f.push(t('flag_region',c.region));
  return f;}
function host(u){return /^https?:\/\//.test(u||'')?u.replace(/^https?:\/\/(www\.)?/,'').split('/')[0]:(u||'');}
function srcLink(u,label){return u?'<a href="'+esc(u)+'" target="_blank" rel="noopener" title="'+esc(u)+'">'+esc(label||host(u))+'</a>':'';}
// A table whose columns drop out when no row has anything in them (older runs have no lane per
// channel). Short columns never wrap; long text columns take the room.
var COLS={th_why:'long',th_route:'long',th_lane:'nw',th_layer:'nw',th_region:'nw',th_status:'nw',th_access:'nw',th_filter:'nw',th_channel:'name',th_source:'name',th_company:'name',th_note:'long',th_use:'long',th_reason:'long'};
function table(head, rows){
  var txt=function(x){return String(x||'').replace(/<[^>]*>/g,'').trim();};
  var keep=head.map(function(_,i){return rows.some(function(r){return txt(r[i]);});});
  var h='<div class="tbl ls-tbl"><table class="plain ls-t"><tr>'+head.map(function(x,i){return keep[i]?'<th class="'+(COLS[x]||'')+'">'+esc(t(x))+'</th>':'';}).join('')+'</tr>';
  rows.forEach(function(r){h+='<tr>'+r.map(function(c,i){return keep[i]?'<td class="'+(COLS[head[i]]||'')+'">'+(c||'')+'</td>':'';}).join('')+'</tr>';});
  return h+'</table></div>';}
function layerN(x){return x==='always-on'?t('lay_always'):(x||'');}
// 1. the three-line summary
function summary(){
  var cuts=(cov.cuts||[]).length, ho=(cov.human_only||[]).length, one=C.filter(onlyOne).length;
  var miss=(cov.channels||[]).filter(function(x){return x.status==='unreachable'||x.status==='skipped';}).length;
  var h='<section class="ls-sum"><h2>'+t('ls_sum_h')+'</h2><ul>';
  h+='<li><b>'+t('ls_sum1',C.length)+'</b> '+t('ls_sum1b',cov.seen==null?'?':cov.seen,cuts)+'</li>';
  if(RAN>1)h+='<li><b>'+t('ls_sum2',one)+'</b> '+t('ls_sum2b')+(one?' <button class="linkish" id="go-one">'+t('ls_show_them')+'</button>':'')+'</li>';
  h+='<li><b>'+t('ls_sum3',ho,miss)+'</b> '+t('ls_sum3b')+' <a href="#where">'+t('ls_see_where')+'</a></li>';
  h+='</ul>';
  if(cov.notes)h+='<details class="ls-notes"><summary>'+t('ls_notes')+'</summary><p>'+esc(cov.notes).replace(/^\[([a-z-]+)\]/gm,function(m,l){var n=LN[l];return n?'<b>'+esc(LANG==='ko'?n.ko:n.en)+'</b> ·':m;}).replace(/\n/g,'<br>')+'</p></details>';
  return h+'</section>';}
// 2. one company per row
// Every web source behind a record, each once: where it was found, the traction it backs, the
// company's own pages. A link the reader can open, with what it is for.
function sources(c){var seen={},out=[];function add(u,k,w){if(!/^https?:\/\//.test(u||'')||seen[u])return;seen[u]=1;out.push({u:u,k:k,w:w||''});}
  ((c.found_via_all&&c.found_via_all.length)?c.found_via_all:[c.found_via||{}]).forEach(function(x){add(x.url,t('src_found'),x.detail);});
  (c.traction||[]).forEach(function(x){add(x.source,t('src_tr'),x.claim);});
  (c.links||[]).forEach(function(u){add(u,t('src_link'));});
  return out;}
function pathOf(u){var p=String(u).replace(/^https?:\/\/[^\/]+/,'').replace(/[?#].*$/,'');return p&&p!=='/'?(p.length>38?p.slice(0,36)+'…':p):'';}
// No round found: shown as Pre-seed, marked as an assumption (it never applies a filter).
// Not on a venture-round path at all (listed, subsidiary, bootstrapped): N.A.
function stageLine(c){var s=c.stage||{};
  if(s.na)return 'N.A.';
  if(!s.last_completed)return s.raising?t('raising',s.raising):t('stage_assumed');
  return s.last_completed+(s.raising?' → '+s.raising:'');}
function firstTraction(c){var x=(c.traction||[])[0];return x?'<span class="ls-tk">'+esc(lbl('t_',x.kind))+'</span> '+esc(x.claim):'<span class="muted">'+t('ls_no_traction')+'</span>';}
function row(c){
  var on=!!picked[c.slug], op=!!st.open[c.slug], fl=flags(c);
  var h='<div class="ls-row'+(op?' open':'')+(on?' picked':'')+'">';
  h+='<div class="ls-main"><button class="ls-pick'+(on?' on':'')+'" data-pick="'+esc(c.slug)+'" aria-pressed="'+on+'" aria-label="'+esc(t(on?'ls_unpick':'ls_pick')+': '+c.name)+'" title="'+esc(t(on?'ls_unpick':'ls_pick'))+'">'+(on?'✓':'+')+'</button>';
  h+='<button class="ls-open" data-open="'+esc(c.slug)+'" aria-expanded="'+op+'">';
  h+='<span class="ls-name"><b>'+esc(c.name)+'</b><span class="ls-one">'+esc(c.one_line||'')+'</span></span>';
  h+='<span class="ls-reg">'+esc(c.region||t('region_q'))+'</span><span class="ls-stg">'+esc(stageLine(c))+(fl.length?'<span class="ls-flag" title="'+esc(fl.join(' · '))+'">!</span>':'')+'</span>';
  if(RAN)h+='<span class="ls-lanes">'+(c.lanes||[]).map(function(l){return '<span class="ls-lc">'+esc(laneN(l))+'</span>';}).join('')+'</span>';
  h+='<span class="ls-tr">'+firstTraction(c)+'</span><span class="ls-chev" aria-hidden="true"></span></button></div>';
  if(op){var fv=c.found_via||{};
    h+='<div class="ls-detail"><dl>';
    if(c.what_they_do)h+='<dt>'+t('dt_what')+'</dt><dd>'+esc(c.what_they_do)+'</dd>';
    if(c.why_now)h+='<dt>'+t('dt_why')+'</dt><dd>'+esc(c.why_now)+'</dd>';
    if(c.team)h+='<dt>'+t('dt_team')+'</dt><dd>'+esc(c.team)+'</dd>';
    if((c.traction||[]).length)h+='<dt>'+t('dt_traction')+'</dt><dd><ul>'+c.traction.map(function(x){return '<li><span class="ls-tk">'+esc(lbl('t_',x.kind))+'</span> '+esc(x.claim)+' <span class="muted small">'+esc(lbl('g_',x.grade))+' · '+srcLink(x.source)+'</span></li>';}).join('')+'</ul></dd>';
    var fva=(c.found_via_all&&c.found_via_all.length)?c.found_via_all:(fv.detail||fv.lane?[fv]:[]);
    h+='<dt>'+t('ls_lane_how')+'</dt><dd><ul class="ls-how">'+(fva.length?fva.map(function(x){return '<li>'+(x.lane?'<span class="ls-lc">'+esc(laneN(x.lane))+'</span> ':'')+esc(x.detail||'')+(x.url?' '+srcLink(x.url):'')+'</li>';}).join(''):(c.lanes||[]).map(function(l){return '<li><span class="ls-lc">'+esc(laneN(l))+'</span></li>';}).join(''))+'</ul></dd>';
    if(fl.length)h+='<dt>'+t('ls_check')+'</dt><dd class="ls-warn">'+fl.map(esc).join('<br>')+'</dd>';
    var ss=sources(c);
    if(ss.length)h+='<dt>'+t('dt_sources')+'</dt><dd><ul class="ls-srcs">'+ss.map(function(x){return '<li><span class="ls-sk">'+esc(x.k)+'</span><a href="'+esc(x.u)+'" target="_blank" rel="noopener">'+esc(host(x.u))+'<span class="ls-path">'+esc(pathOf(x.u))+'</span></a>'+(x.w?'<span class="ls-sw">'+esc(x.w)+'</span>':'')+'</li>';}).join('')+'</ul></dd>';
    h+='</dl></div>';}
  return h+'</div>';}
function listHead(){return '<div class="ls-row ls-head" aria-hidden="true"><div class="ls-main"><span class="ls-pick-h"></span><span class="ls-open"><span class="ls-name">'+t('ls_col_co')+'</span><span class="ls-reg">'+t('ls_col_reg')+'</span><span class="ls-stg">'+t('ls_col_stage')+'</span>'+(RAN?'<span class="ls-lanes">'+t('ls_col_lanes')+'</span>':'')+'<span class="ls-tr">'+t('ls_col_tr')+'</span><span class="ls-chev"></span></span></div></div>';}
function rows(){
  return C.filter(function(c){
    if(st.region&&c.region!==st.region)return false;
    if(st.flagOnly&&!flags(c).length)return false;
    if(st.lane&&(c.lanes||[]).indexOf(st.lane)<0)return false;
    if(st.onlyOne&&!onlyOne(c))return false;
    if(st.q&&JSON.stringify(c).toLowerCase().indexOf(st.q.toLowerCase())<0)return false;
    return true;});}
function list(r){
  if(!r.length)return '<p class="empty">'+t('empty_landscape')+'</p>';
  if(st.view!=='segment')return '<div class="ls-list'+(RAN?'':' ls-nl')+'">'+listHead()+r.map(row).join('')+'</div>';
  var g=[], by={};r.forEach(function(c){var k=c.segment||t('ls_no_seg');if(!by[k]){by[k]=[];g.push(k);}by[k].push(c);});
  return g.map(function(k){return '<h3 class="ls-seg">'+esc(k)+' <span class="muted">'+by[k].length+'</span></h3><div class="ls-list">'+by[k].map(row).join('')+'</div>';}).join('');}
// 3. where the run looked, in detail
function where(){
  var ch=cov.channels||[], cuts=cov.cuts||[], ho=cov.human_only||[];
  var h='<section id="where" class="ls-where"><h2>'+t('ls_where_h')+'</h2>';
  if(RAN){var LS=(cov.lanes||[]).filter(function(x){return x.status==='run';}), mx=Math.max.apply(null,[1].concat(LS.map(function(x){return x.found||0;})));
    h+='<h3>'+t('lanes_h')+'</h3><p class="gl">'+t('ls_lanes_help')+'</p><div class="ls-bars">'+LS.map(function(x){var f=x.found||0,o=x.only||0,d=LN[x.lane]&&LN[x.lane].finds;
      return '<div class="ls-bar"><div class="ls-bar-h"><b>'+esc(laneN(x.lane))+'</b><span>'+(f?t('ls_lane_bar',f,o):t('ls_lane_none'))+'</span></div>'+
        '<div class="ls-track"><i class="all" style="width:'+(100*f/mx)+'%"></i><i class="only" style="width:'+(100*o/mx)+'%"></i></div>'+(d?'<p class="ls-bar-d">'+esc(d[LANG]||d.en||'')+'</p>':'')+'</div>';}).join('')+'</div>';
    h+='<details class="ls-bymx"><summary>'+t('ls_by_co')+'</summary><div class="tbl ls-tbl"><table class="plain ls-dots"><tr><th>'+t('ls_col_co')+'</th>'+LANES.map(function(l){return '<th>'+esc(laneN(l))+'</th>';}).join('')+'</tr>';
    C.forEach(function(c){h+='<tr><td>'+esc(c.name)+'</td>'+LANES.map(function(l){return '<td>'+((c.lanes||[]).indexOf(l)>=0?'<i class="dot-on" aria-label="✓"></i>':'')+'</td>';}).join('')+'</tr>';});
    h+='<tr class="ls-tot"><td>'+t('ls_total')+'</td>'+LANES.map(function(l){var x=(cov.lanes||[]).filter(function(y){return y.lane===l;})[0]||{};return '<td>'+t('ls_lane_tot',x.found||0,x.only||0)+'</td>';}).join('')+'</tr></table></div></details>';
    var missing=(cov.lanes||[]).filter(function(x){return x.status!=='run';});
    if(missing.length)h+='<p class="small muted">'+t('ls_lane_miss',missing.map(function(x){return laneN(x.lane);}).join(', '))+'</p>';}
  if(ch.length)h+='<h3>'+t('channels')+'</h3>'+table(['th_channel','th_lane','th_layer','th_region','th_status','th_note'],ch.map(function(x){return [x.url?srcLink(x.url,x.name):esc(x.name),esc(x.lane?laneN(x.lane):''),esc(layerN(x.layer)),esc(x.region||''),'<span class="ls-st ls-st-'+esc(x.status)+'">'+esc(lbl('s_',x.status))+'</span>','<span class="small">'+esc(x.note||'')+'</span>'];}));
  if(ho.length)h+='<details><summary><b>'+t('ho_summary',ho.length)+'</b> '+t('ho_sub')+'</summary>'+table(['th_region','th_source','th_why','th_route'],ho.map(function(x){var w=x.why&&(x.why[LANG]||x.why.en), r=x.agent_route&&(x.agent_route[LANG]||x.agent_route.en);
      return [esc(x.region),link(x.url,x.name)+'<div class="small muted">'+t(x.access==='human'?'access_human':'access_partial')+'</div>','<span class="small">'+esc(w||x.use||'')+'</span>','<span class="small">'+esc(r&&!/^none found/i.test((x.agent_route||{}).en||'')?r:t('ho_no_route'))+'</span>'];}))+'</details>';
  if(cuts.length)h+='<details><summary><b>'+t('cuts_summary',cuts.length)+'</b> '+t('cuts_sub')+'</summary>'+table(['th_company','th_filter','th_reason','th_source'],cuts.map(function(x){return [esc(x.name),esc(filterName(x.filter_id)),esc(x.reason),'<span class="small">'+srcLink(x.source)+'</span>'];}))+'</details>';
  return h+'</section>';}
function uniq(f){var s={};C.forEach(function(c){var v=f(c);if(v)s[v]=1;});return Object.keys(s).sort();}
function opts(list,cur,all){return '<option value="">'+all+'</option>'+list.map(function(r){return '<option'+(r===cur?' selected':'')+'>'+esc(r)+'</option>';}).join('');}
function draw(){
  var lanes=D.run.lanes||[], sc2=sc;
  var row=function(label,list){return list&&list.length?'<div class="ls-scope-r"><span class="ls-scope-k">'+label+'</span><span class="ls-scope-v">'+list.map(function(x){return '<span class="ls-sc">'+esc(x)+'</span>';}).join('')+'</span></div>':'';};
  var scope='<div class="ls-scope">'+row(t('sc_ind'),sc2.industry)+row(t('sc_geo'),sc2.geography)+
    (sc2.problem?'<div class="ls-scope-r"><span class="ls-scope-k">'+t('sc_problem')+'</span><span class="ls-scope-v">'+esc(sc2.problem)+'</span></div>':'')+
    ((D.run.hunt||[]).length?row(t('sc_hunt'),D.run.hunt):'')+
    (lanes.length&&lanes.length<6?row(t('sc_lanes'),lanes.map(laneN)):'')+'</div>';
  var h=header(D.run.title||t('ls_title_short'),'',scope);
  h+=summary();
  h+='<h2 class="ls-co-h">'+t('companies_h',C.length)+'</h2><p class="gl">'+t('ls_co_help')+'</p>';
  h+='<div class="toolbar ls-tools">';
  if(HAS_SEG)h+='<div class="seg" role="group"><button data-view="found" class="'+(st.view==='found'?'on':'')+'">'+t('order_found')+'</button><button data-view="segment" class="'+(st.view==='segment'?'on':'')+'">'+t('ls_by_seg')+'</button></div>';
  h+='<input type="search" id="q" placeholder="'+esc(t('search'))+'" value="'+esc(st.q)+'">';
  h+='<select id="region">'+opts(uniq(function(c){return c.region;}),st.region,t('all_regions'))+'</select>';
  if(RAN){h+='<select id="lane"><option value="">'+t('all_lanes')+'</option>'+LANES.map(function(l){return '<option value="'+esc(l)+'"'+(st.lane===l?' selected':'')+'>'+esc(laneN(l))+'</option>';}).join('')+'</select>';
    if(RAN>1)h+='<label><input type="checkbox" id="onlyOne" '+(st.onlyOne?'checked':'')+'> '+t('only_one_filter')+'</label>';}
  h+='<label><input type="checkbox" id="flagOnly" '+(st.flagOnly?'checked':'')+'> '+t('flagged_only')+'</label></div>';
  h+=list(rows());
  h+=where();
  h+=glossary(['coverage','lane','only','layer','cut','filter']);
  document.getElementById('app').innerHTML=h;
  bar();
  ['region','lane'].forEach(function(id){var el=document.getElementById(id);if(el)el.onchange=function(e){st[id]=e.target.value;draw();};});
  var oo=document.getElementById('onlyOne');if(oo)oo.onchange=function(e){st.onlyOne=e.target.checked;draw();};
  var go=document.getElementById('go-one');if(go)go.onclick=function(){st.onlyOne=true;draw();document.querySelector('.ls-co-h').scrollIntoView();};
  var q=document.getElementById('q');q.oninput=function(){st.q=q.value;draw();var n=document.getElementById('q');n.focus();n.setSelectionRange(n.value.length,n.value.length);};
  document.getElementById('flagOnly').onchange=function(e){st.flagOnly=e.target.checked;draw();};
  Array.prototype.forEach.call(document.querySelectorAll('[data-view]'),function(b){b.onclick=function(){st.view=b.dataset.view;draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-open]'),function(b){b.onclick=function(){var s=b.dataset.open;if(st.open[s])delete st.open[s];else st.open[s]=1;draw();};});
  Array.prototype.forEach.call(document.querySelectorAll('[data-pick]'),function(b){b.onclick=function(){var s=b.dataset.pick;if(picked[s])delete picked[s];else picked[s]=1;store.set(KEY,picked);draw();};});
}
function bar(){
  var el=document.getElementById('sticky');if(!el){el=document.createElement('div');el.id='sticky';el.className='sticky';document.body.appendChild(el);}
  var s=Object.keys(picked).filter(function(k){return C.some(function(c){return c.slug===k;});});
  el.hidden=!s.length;if(!s.length){el.innerHTML='';return;}
  var names=s.map(function(k){return C.filter(function(c){return c.slug===k;})[0].name;});
  if(APP){el.innerHTML='<b>'+t('picked',s.length)+'</b><span class="small ls-picked">'+esc(names.join(', '))+'</span><button class="primary" id="send">'+t('send')+'</button><span class="small muted" id="sendmsg"></span>';
    document.getElementById('send').onclick=function(){var b=this;b.disabled=true;
      fetch('/api/send/'+encodeURIComponent(D.run.id),{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':APP.token},body:JSON.stringify({slugs:s})})
      .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||'failed');return j;});})
      .then(function(j){picked={};store.set(KEY,picked);draw();
        el.innerHTML='<span>'+esc(t('sent',j.run))+'</span><a class="btn" href="/#runs">'+t('run_from_home')+'</a>';})
      .catch(function(e){b.disabled=false;document.getElementById('sendmsg').textContent=e.message;});};
    return;}
  var cmd='python3 system/scripts/discover.py send '+D.run.id+' '+s.join(' ');
  el.innerHTML='<b>'+t('picked',s.length)+'</b><span class="small ls-picked">'+esc(names.join(', '))+'</span><code>'+esc(cmd)+'</code><button class="primary" id="copy">'+t('copy_cmd')+'</button>';
  document.getElementById('copy').onclick=function(){var b=this;try{navigator.clipboard.writeText(cmd).then(function(){b.textContent=t('copied');});}catch(e){}};
}
draw();
})();
