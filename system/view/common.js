var D = JSON.parse(document.getElementById('data').textContent);
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function link(u,txt){if(!u)return '';if(/^https?:\/\//.test(u))return '<a href="'+esc(u)+'" target="_blank" rel="noopener">'+esc(txt||u)+'</a>';return esc(txt||u);}
// A source as a small link mark: the host on hover, the page one click away. Company files read as such.
function host(u){return String(u||'').replace(/^https?:\/\/(www\.)?/,'').split('/')[0];}
function srcMark(u,date){if(!u)return '';var m=/^input:(.+)$/.exec(u);
  if(m)return '<span class="sm sm-file" title="'+esc(m[1])+'">'+esc(t('r_company_file',m[1]))+'</span>';
  if(/^https?:\/\//.test(u))return '<a class="sm" href="'+esc(u)+'" target="_blank" rel="noopener" title="'+esc(u+(date?' · '+date:''))+'">'+esc(host(u))+'<span aria-hidden="true">↗</span></a>';
  return '<span class="sm" title="'+esc(u)+'">'+esc(u.length>28?u.slice(0,27)+'…':u)+'</span>';}
function chip(text,cls){return '<span class="chip '+(cls||'')+'">'+esc(text)+'</span>';}
// The one place persistence lives. A desktop shell replaces get/set with file I/O.
var store = {
  get:function(k){try{var v=localStorage.getItem(k);return v?JSON.parse(v):null;}catch(e){return null;}},
  set:function(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true;}catch(e){return false;}}
};
function bannerLines(){
  var b=D.banner_data;
  if(!b)return D.banner||[];
  var out=[];
  if(b.pending&&b.pending.length)out.push(t('banner_pending',b.thesis,b.pending.map(function(c){return t('c_'+c);}).join(', ')));
  if(b.undecided&&b.undecided.length)out.push(t('banner_undecided',b.undecided.join(', ')));
  return out;}
// The bar over every result page: back to the runs list, the page switch for an evaluate run,
// theme and language. Translucent, so the page scrolls under it.
function mountNav(){var el=document.getElementById('pnav');if(!el)return;var app=!!window.DEALGATE_LOCAL, r=D.run;
  var ch='<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
  var back=app?'<a class="pnav-back" href="/#runs">'+ch+'<span>'+t('nav_runs')+'</span></a>':
    (history.length>1?'<a class="pnav-back" href="#" onclick="history.back();return false">'+ch+'<span>'+t('nav_back')+'</span></a>':'<span></span>');
  var mid='<span></span>';if(r&&r.mode==='evaluate')mid='<div class="seg pnav-seg">'+['matrix','report'].map(function(v){return '<a href="'+v+'.html"'+(D.kind===v?' class="on" aria-current="page"':'')+'>'+t('nav_'+v)+'</a>';}).join('')+'</div>';
  el.innerHTML='<div class="pnav-in">'+back+mid+langButton()+'</div>';}
function header(title, sub, extra){
  mountNav();
  var r=D.run, h='<div class="titlebar"><h1>'+esc(title)+'</h1></div><div class="meta">';
  if(r.mode==='evaluate')h+='<span class="chip basis'+(r.basis==='materials'?' mat':'')+'">'+t(r.basis==='materials'?'basis_materials':'basis_public')+'</span>';
  h+='<span>'+t('run')+' '+esc(r.id)+'</span><span title="v'+esc(D.thesis.version)+'">'+t('thesis')+' '+esc(D.thesis.name)+'</span>';
  if(r.thesis_version && r.thesis_version!==D.thesis.version) h+='<span style="color:var(--warn)">'+t('thesis_changed',esc(r.thesis_version))+'</span>';
  h+='<span>'+t('generated')+' '+esc(String(D.generated_at||'').replace('T',' ').slice(0,16))+'</span>'+(sub||'')+'</div>'+(extra||'');
  var lines=bannerLines();
  if(lines.length){h+='<div class="banner">'+lines.map(function(b){return '<p>'+esc(b)+'</p>';}).join('')+'</div>';}
  return h;
}
var PANEL_FROM=null;
function openPanel(html){var p=document.getElementById('panel');if(p.hidden)PANEL_FROM=document.activeElement;
  p.innerHTML=html;p.hidden=false;p.setAttribute('role','dialog');p.setAttribute('aria-modal','true');
  var h=p.querySelector('h2');if(h){h.id='panel-title';p.setAttribute('aria-labelledby','panel-title');}
  document.getElementById('scrim').hidden=false;p.scrollTop=0;var c=p.querySelector('[data-close]');if(c)c.focus();}
function closePanel(){var p=document.getElementById('panel');if(p.hidden)return;p.hidden=true;document.getElementById('scrim').hidden=true;
  if(PANEL_FROM&&document.body.contains(PANEL_FROM))PANEL_FROM.focus();PANEL_FROM=null;}
document.addEventListener('click',function(e){if(e.target.id==='scrim'||(e.target.closest&&e.target.closest('[data-close]')))closePanel();});
document.addEventListener('keydown',function(e){if(e.key==='Escape')closePanel();});
// One-line explanations of the terms the pages keep (the person chose to keep the terms).
function glossary(keys){return '<details class="gloss"><summary>'+t('gl_title')+'</summary><dl>'+keys.map(function(k){
  return '<dt>'+t('glt_'+k)+'</dt><dd>'+t('gld_'+k)+'</dd>';}).join('')+'</dl></details>';}

// A hard filter by name, not by id: "Stage", "Indonesia structure" (the thesis keeps its full rule).
function filterName(id){var f=(((typeof D!=='undefined'&&D.thesis)||{}).hard_filters||[]).filter(function(x){return x.id===id;})[0]||{};
  if(id==='stage'||f.kind==='stage')return t('flt_stage');
  if(f.region)return t('flt_region',f.region);
  return f.label||id;}
