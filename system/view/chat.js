// chat.js — a round button on every page of the local app: ask about what the app shows.
// Answers come from Claude Code on this computer, read-only, from the run records (and the web
// unless the person limits it to the records). No verdicts: the project rules load there too.
// Only in the local app (it needs the app's token); a page opened as a plain file has no chat.
(function(){
  var L=window.DEALGATE_LOCAL; if(!L||!L.token)return;
  function e(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  var RUN=L.run||null, RUN_NAME=(function(){try{return (D.run&&D.run.title)||RUN;}catch(x){return RUN;}})(), KEY='dg-chat-'+(RUN||'home'), ONLY_KEY='dg-chat-only';
  function load(k,d){try{var v=JSON.parse(sessionStorage.getItem(k));return v==null?d:v;}catch(x){return d;}}
  function save(k,v){try{sessionStorage.setItem(k,JSON.stringify(v));}catch(x){}}
  var msgs=load(KEY,[]), only=load(ONLY_KEY,false), busy=false, open=false;
  // a question left waiting when the page was closed will not come back
  msgs.forEach(function(m){if(!m.a&&!m.err)m.err=t('ch_lost');});

  // a little markdown: **bold**, `code`, links, bullets, paragraphs — everything escaped first
  function md(s){
    var out=[], list=false;
    e(s).split(/\n/).forEach(function(line){
      var l=line.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>')
        .replace(/(https?:\/\/[^\s)<]+)/g,'<a href="$1" target="_blank" rel="noopener">$1</a>');
      var b=/^\s*[-•*]\s+(.*)/.exec(l);
      if(b){if(!list){out.push('<ul>');list=true;}out.push('<li>'+b[1]+'</li>');return;}
      if(list){out.push('</ul>');list=false;}
      if(/^#{1,4}\s/.test(l))l='<b>'+l.replace(/^#{1,4}\s/,'')+'</b>';
      if(l.trim())out.push('<p>'+l+'</p>');});
    if(list)out.push('</ul>');
    return out.join('');}

  var fab=document.createElement('button'), box=document.createElement('section');
  fab.className='chat-fab';fab.type='button';fab.setAttribute('aria-label',t('ch_open'));
  fab.innerHTML='<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>';
  box.className='chat-box';box.hidden=true;box.setAttribute('aria-label',t('ch_title'));
  document.body.appendChild(box);document.body.appendChild(fab);
  // typing here must not reach page shortcuts (the matrix's 1/2/3 calls)
  box.addEventListener('keydown',function(ev){ev.stopPropagation();});

  function draw(){
    var h='<header class="chat-head"><div><b>'+t('ch_title')+'</b><span class="chat-scope">'+e(RUN?RUN_NAME:t('ch_scope_all'))+'</span></div>'+
      '<button class="chat-x" type="button" aria-label="'+e(t('ch_close'))+'">×</button></header>';
    h+='<div class="chat-log">';
    if(!msgs.length)h+='<p class="chat-empty">'+e(t(RUN?'ch_hint_run':'ch_hint_all'))+'</p>';
    msgs.forEach(function(m){
      h+='<div class="chat-q">'+e(m.q)+'</div>';
      if(m.a)h+='<div class="chat-a">'+md(m.a)+(m.only?'<span class="chat-tag">'+t('ch_only_tag')+'</span>':'')+'</div>';
      else if(m.err)h+='<div class="chat-a chat-err">'+e(m.err)+'</div>';
      else if(m.partial)h+='<div class="chat-a chat-partial">'+md(m.partial)+'<span class="chat-dots"><i></i><i></i><i></i></span></div>';
      else h+='<div class="chat-a chat-wait"><span class="chat-dots"><i></i><i></i><i></i></span>'+e(m.step||t('ch_wait'))+'</div>';});
    h+='</div><form class="chat-form"><label class="chat-only"><input type="checkbox"'+(only?' checked':'')+'> '+t('ch_only')+'</label>'+
      '<div class="chat-row"><textarea rows="1" placeholder="'+e(t('ch_ph'))+'"'+(busy?' disabled':'')+'></textarea>'+
      '<button class="chat-send" type="submit"'+(busy?' disabled':'')+' aria-label="'+e(t('ch_send'))+'">↑</button></div>'+
      (msgs.length&&!busy?'<button class="chat-clear" type="button">'+t('ch_clear')+'</button>':'')+'</form>';
    box.innerHTML=h;
    var log=box.querySelector('.chat-log');log.scrollTop=log.scrollHeight;
    box.querySelector('.chat-x').onclick=toggle;
    box.querySelector('.chat-only input').onchange=function(){only=this.checked;save(ONLY_KEY,only);};
    var c=box.querySelector('.chat-clear');if(c)c.onclick=function(){msgs=[];save(KEY,msgs);draw();};
    var ta=box.querySelector('textarea'), f=box.querySelector('form');
    ta.oninput=function(){ta.style.height='auto';ta.style.height=Math.min(ta.scrollHeight,120)+'px';};
    ta.onkeydown=function(ev){if(ev.key==='Enter'&&!ev.shiftKey&&!ev.isComposing){ev.preventDefault();f.requestSubmit?f.requestSubmit():ask(ta.value);}};
    f.onsubmit=function(ev){ev.preventDefault();ask(ta.value);};
    if(!busy)ta.focus();}

  function toggle(){open=!open;box.hidden=!open;fab.classList.toggle('on',open);if(open)draw();}
  fab.onclick=toggle;

  function stepText(s){if(!s)return t('ch_wait');
    return s.tool==='WebSearch'?t('ch_s_search',s.v):s.tool==='WebFetch'?t('ch_s_open',s.v.replace(/^https?:\/\/(www\.)?/,'').split('/')[0]):t('ch_s_read',s.v);}

  function ask(q){q=(q||'').trim();if(!q||busy)return;
    var m={q:q,only:only};msgs.push(m);busy=true;draw();
    var hist=msgs.slice(0,-1).filter(function(x){return x.a;}).slice(-6).map(function(x){return {q:x.q,a:x.a};});
    fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':L.token},
      body:JSON.stringify({question:q,run:RUN,history:hist,web:!only})})
      .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||r.status);return j;});})
      .then(function(j){poll(j.id,m);})
      .catch(function(err){m.err=t('ch_fail',err.message);busy=false;save(KEY,msgs);draw();});}

  function poll(id,m){
    fetch('/api/chat/'+id).then(function(r){return r.json();}).then(function(j){
      if(j.status==='running'){var s=(j.steps||[])[j.steps.length-1];var nt=stepText(s);
        if(nt!==m.step||j.partial!==m.partial){m.step=nt;m.partial=j.partial||'';if(open)draw();}setTimeout(function(){poll(id,m);},800);return;}
      m.partial='';if(j.status==='done')m.a=j.answer;else m.err=t('ch_fail',j.error||'');
      busy=false;save(KEY,msgs);if(open)draw();else fab.classList.add('new');})
    .catch(function(){setTimeout(function(){poll(id,m);},2500);});}
  fab.addEventListener('click',function(){fab.classList.remove('new');});
})();
