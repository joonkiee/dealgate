// UI strings in English and Korean. Data values (fit, independent, dig …) never change;
// only their labels do. Language: a per-browser choice, else the one the page was built with.
var I18N = {};
function addStrings(o){for(var k in o)I18N[k]=o[k];}
addStrings({
th_lane:['Lane','경로'],
only_one_lane:['found by one lane only','한 경로에서만 찾음'], lanes_h:['Results by lane','경로별 결과'],

lane_counts:['%1 found, %2 only here','%1곳 찾음, 이 경로에서만 %2곳'], lane_missing:['did not finish','끝나지 않음'],
lane_found:['found','찾은 회사'], lane_only:['only here','여기서만'], only_here:['no other lane found it','다른 경로엔 없음'],
lanes_run:['Lanes: %1','경로: %1'], problem_line:['Problem: %1','문제: %1'], ls_from_problem:['from a problem','문제에서 시작'],
all_lanes:['All lanes','모든 경로'], only_one_filter:['Found by one lane only','한 경로에서만 찾은 회사만'],
basis_public:['Research only, before contact','리서치만 (접촉 전)'], basis_materials:['After first contact, with company material','첫 미팅 이후 (회사 자료 포함)'],
from_material:['company material','회사 자료'], rf_only:['Supported only by the company’s own material (%1)','회사 자료로만 뒷받침되는 칸 (%1)'],

q_title_next:['Questions for the next meeting','다음 미팅에서 물어볼 것'],
bal_for:['merits','투자 포인트'], bal_against:['risks','리스크'], legend_bal:['Bar length: number of items (same scale across the page)','막대 길이: 항목 수 (페이지 전체 같은 기준)'],
lens_skeptic:['Devil’s advocate','반론자'], 
stage_at:['Evaluated as %1 · %2 (%3)','%1 기준으로 평가 · %2 (%3)'], stage_at1:['Evaluated as %1 (%2)','%1 기준으로 평가 (%2)'], how_raising:['round it is raising','지금 받는 라운드'], how_next:['assumed: the round after its last','추정: 마지막 라운드의 다음'],
stage_unknown:['Round unknown, so every criterion applies','라운드 미확인: 모든 기준 적용'], 
na_cell:['not at this stage','이 단계엔 해당 없음'], 

w_public:['public','공개 자료'], w_founder:['ask the founder','창업자에게 확인'], w_both:['public + founder','공개 + 창업자'],
ask_label:['To ask:','물어볼 것:'],
q_title:['Questions for the meeting','미팅에서 물어볼 것'], 
q_h:['Questions for the meeting (%1)','미팅 질문 (%1)'], q_none:['Nothing left to ask from the evidence.','근거로 보면 더 물어볼 게 없어요.'],
q_gap:['%1. Can you share this?','%1. 공유해 주실 수 있나요?'], 

q_hint:['(Usually shown by: %1)','(흔히 보는 근거: %1)'], q_copy:['Copy questions','질문 복사'], q_copied:['Copied','복사했어요'],
run:['run','실행'], generated:['generated','생성'], thesis:['thesis','투자 논지'],
thesis_changed:['Thesis edited since this run','이 실행 이후 투자 논지가 수정됐어요'],
close:['Close ✕','닫기 ✕'], lang_menu:['Language','언어'],

c_hard_filters:['fund conditions','펀드 조건'], c_hunt:['search focus','탐색 좌표'], c_criteria:['criteria','기준'],
g_independent:['independent','독립 출처'], 'g_self-reported':['self-reported','회사 자료'], g_unverified:['unverified','미확인'],
k_fit:['fit','적합'], k_unsure:['unsure','불확실'], 'k_no-fit':['no-fit','부적합'], k_blank:['blank','비어 있음'],
n_dig:['Look deeper','추가 검토'], n_hold:['Hold','보류'], n_pass:['Pass','패스'],
f_met:['met','충족'], 'f_not-met':['not met','미충족'], f_unknown:['not confirmed','확인 안 됨'],
t_pilot:['pilot','파일럿'], t_paying:['paying','유료 고객'], 't_repeat-paying':['repeat paying','반복 유료'], t_other:['other','기타'],
s_swept:['swept','탐색 완료'], s_partial:['partial','일부만'], s_unreachable:['unreachable','접근 불가'], s_skipped:['skipped','건너뜀'],
v_check:['Check','확인 필요'], v_blocker:['Blocker','성립 안 됨']
});
addStrings({
ls_title:['Landscape: %1 / %2','발굴 결과: %1 / %2'], hunting:['searching for %1','탐색 좌표: %1'],
cov_title:['Coverage: what was searched and what was not','탐색 범위: 찾아본 곳과 못 본 곳'],
seen:['seen','검토한 회사'], on_landscape:['on the landscape','발굴 결과에 오름'], cut:['cut','제외'], 
channels:['Channels','채널'], th_channel:['Channel','채널'], th_layer:['Layer','층위'], th_region:['Region','지역'], th_status:['Status','상태'], th_note:['Note','메모'],
th_source:['Source','출처'], th_access:['Access','접근'], th_use:['Use','용도'], th_company:['Company','회사'], th_filter:['Filter','펀드 조건'], th_reason:['Reason','사유'],

cuts_summary:['Cuts (%1)','제외한 회사 (%1)'], 
companies_h:['Companies (%1)','회사 (%1)'], 
search:['Search','검색'], all_regions:['All regions','모든 지역'], all_layers:['All layers','모든 층위'], flagged_only:['Flagged only','표시된 회사만'], order_found:['Order found','발견 순서'], by_name:['Name','이름순'],
empty_landscape:['No companies here. An empty result is a valid result.','해당하는 회사가 없어요. 빈 결과도 정상이에요.'],

flag_region:['%1 fund condition not decided (not applied)','%1 펀드 조건 미정 (적용 안 함)'],
region_q:['region ?','지역 ?'], stage_q:['stage ?','단계 ?'], raising:['raising %1','%1 유치 중'],
dt_what:['What it does','하는 일'], dt_why:['Why now','왜 지금'], dt_team:['Team','팀'], dt_traction:['Traction','트랙션'], dt_links:['Links','링크'], source:['source','출처'],
picked:['%1 picked','%1곳 선택'],
send:['Send to evaluate','평가로 보내기'], home:['dealgate home','dealgate 홈'], sent:['Created evaluate run %1.','평가 실행을 만들었어요: %1'], run_from_home:['Run it from home →','홈에서 실행 →'],
copy_cmd:['Copy command','명령 복사'], copied:['Copied','복사했어요'], tell_agent:['or tell the agent: %1','또는 에이전트에게: %1']
});
addStrings({
your_def:['Your definition','내 정의'], counts_for:['Counts as a merit','투자 포인트로 볼 것'], counts_against:['Counts as a risk','리스크로 볼 것'], unwritten:['(unwritten)','(미작성)'],
side_for:['Merits','투자 포인트'], side_against:['Risks','리스크'], nothing:['Nothing found.','찾지 못했어요.'],
disagree:['Sources that disagree','출처가 엇갈리는 지점'], gaps:['Gaps','확인 필요'], verifier:['verifier','검증'], not_established:['not established','입증 안 됨'],
lenses:['Investor lenses (AI-simulated)','투자자 관점 (AI 가상)'], lenses_opt:['optional, %1 view(s)','선택, %1개'],

would_lean:['would lean: %1','기우는 쪽: %1'], based_on:['based on %1','근거 %1'],
my_call:['My call','내 판정'], why_words:['Why (in your words)','이유 (내 말로)'], save:['Save','저장'],
saved_run:['Saved to the run.','실행 기록에 저장했어요.'], save_fail:['This browser could not save it. Export now.','브라우저에 저장하지 못했어요. 지금 내보내세요.'],
export:['Export my calls','내 판정 내보내기'], sync_err:['Could not save to the run. Is the app still running?','실행 기록에 저장하지 못했어요. 앱이 켜져 있나요?'], saving:['saving…','저장 중…'],
browser_only:['saved in this browser only; export to keep it with the run','이 브라우저에만 저장됨 (내보내기 필요)'], in_sync:['in sync with the run','실행 기록과 동기화됨'],
back_home:['← dealgate home','← dealgate 홈'],
matrix_title:['Evidence matrix: %1','근거 매트릭스: %1'], to_decisions:['Decisions dashboard →','결정 대시보드 →'],
read_first:['Read first','먼저 볼 것'], rf_conf:['Sources that disagree (%1)','출처가 엇갈리는 지점 (%1)'], rf_blk:['Flagged by the verifier, not established (%1)','검증에서 걸림, 입증 안 됨 (%1)'],
rf_gap:['Gaps only a person can close (%1)','사람만 확인할 수 있는 것 (%1)'], 
matrix_h:['Matrix','매트릭스'], show_grades:['Show grades:','표시할 등급:'], outline_gaps:['Outline gaps','확인 필요 강조'],
rows_given:['Rows: as given','행: 입력 순서'], rows_name:['Rows: name','행: 이름순'], rows_calls:['Rows: by my calls','행: 내 판정순'], none_yet:[' (none yet)',' (아직 없음)'],
legend_shade:['Shade: amount of evidence, not its direction','음영: 근거의 양 (방향 아님)'],

company:['Company','회사'], n_for:['merits %1','투자 포인트 %1'], n_against:['risks %1','리스크 %1'],
n_gaps:['%1 gap(s)','확인 필요 %1'], n_conf:['%1 conflict(s)','출처 엇갈림 %1'], my_call_chip:['my call: %1','내 판정: %1'], n_lenses:['%1 lens(es)','투자자 관점 %1']
});
addStrings({
decisions_title:['Decisions: %1','결정: %1'], to_matrix:['← Evidence matrix','← 근거 매트릭스'],
st_companies:['companies','회사'], st_cells:['cells with your call','판정한 칸'], st_next:['next steps set','다음 단계를 정한 회사'], st_gaps:['gaps only you can close','직접 확인할 것'],
by_company:['By company','회사별'], 
next_label:['Next step (yours)','다음 단계 (내가 정함)'], not_decided:['Not decided','미정'], evidence_n:['evidence: %1 merits, %2 risks','근거: 투자 포인트 %1, 리스크 %2'], lenses_word:['lenses','투자자 관점'],
company_note:['Your note on this company','이 회사에 대한 메모'], still_open:['Still open','남은 일'], no_call:['Cells without a call (%1)','판정 안 한 셀 (%1)'], none:['None.','없음.'],
you_gaps:['Gaps only you can close (%1)','직접 확인할 것 (%1)'], flagged_v:['Flagged by the verifier (%1)','검증에서 걸림 (%1)'],
changes:['Changes','변경 이력'], when:['When','일시'], what:['What','항목'], from:['From','이전'], to:['To','이후'], next_step_word:['next step','다음 단계']
});
// Languages: add a code here, its name below, and a column in every string table.
var LANGS=['en','ko'], LANG_NAMES={en:'English',ko:'한국어'};
function uiLang(){
  var o=null;try{o=localStorage.getItem('dealgate:ui');}catch(e){}
  if(o&&LANGS.indexOf(o)>=0)return o;
  var d=(window.DEALGATE_LOCAL&&window.DEALGATE_LOCAL.ui)||(typeof D!=='undefined'&&D&&D.ui_lang)||'en';
  return LANGS.indexOf(d)>=0?d:'en';}
var LANG=uiLang();
function t(key){var e=I18N[key];var s=e?(e[LANGS.indexOf(LANG)]||e[0]):key;
  for(var i=1;i<arguments.length;i++)s=s.split('%'+i).join(String(arguments[i]));return s;}
function lbl(prefix,v){return I18N[prefix+v]?t(prefix+v):v;}
function setLang(l){
  try{localStorage.setItem('dealgate:ui',l);}catch(e){}
  var A=window.DEALGATE_LOCAL;
  if(A&&A.token){fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json','X-Dealgate-Token':A.token},body:JSON.stringify({ui:l})})
    .then(function(){location.reload();},function(){location.reload();});}
  else location.reload();}
// Theme: light / dark / follow the system. Kept per browser; every page and the app read it.
var THEME_KEY='dealgate:theme';
function getTheme(){try{return localStorage.getItem(THEME_KEY)||'system';}catch(e){return 'system';}}
function applyTheme(m){var r=document.documentElement;if(m==='light'||m==='dark')r.setAttribute('data-theme',m);else r.removeAttribute('data-theme');}
function cycleTheme(){var order=['system','light','dark'], m=order[(order.indexOf(getTheme())+1)%3];try{localStorage.setItem(THEME_KEY,m);}catch(e){}applyTheme(m);
  Array.prototype.forEach.call(document.querySelectorAll('.themebtn'),function(b){b.innerHTML=themeIcon(m);b.title=t('theme_'+m);b.setAttribute('aria-label',t('theme_'+m));});}
function themeIcon(m){var p=m==='dark'?'<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>':m==='light'?'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>':'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>';
  return '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+p+'</svg>';}
applyTheme(getTheme());
function themeButton(){var m=getTheme();return '<button class="iconbtn themebtn" type="button" onclick="cycleTheme()" title="'+t('theme_'+m)+'" aria-label="'+t('theme_'+m)+'">'+themeIcon(m)+'</button>';}
// The language menu: a globe button that opens a short list, so more languages fit later.
var GLOBE='<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.5 3.9 5.5 3.9 9s-1.3 6.5-3.9 9c-2.6-2.5-3.9-5.5-3.9-9S9.4 5.5 12 3z"/></svg>';
function langMenu(){return '<details class="langmenu"><summary class="iconbtn" title="'+t('lang_menu')+'" aria-label="'+t('lang_menu')+'">'+GLOBE+'</summary><div class="langlist" role="menu">'+
  LANGS.map(function(l){return '<button type="button" role="menuitemradio" aria-checked="'+(l===LANG)+'" onclick="setLang(\''+l+'\')"'+(l===LANG?' class="on"':'')+'><span>'+LANG_NAMES[l]+'</span>'+(l===LANG?'<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>':'')+'</button>';}).join('')+'</div></details>';}
function langButton(){return '<span class="hdr-tools">'+themeButton()+langMenu()+'</span>';}
document.addEventListener('click',function(e){Array.prototype.forEach.call(document.querySelectorAll('details.langmenu[open]'),function(d){if(!d.contains(e.target))d.removeAttribute('open');});});
document.addEventListener('keydown',function(e){if(e.key==='Escape')Array.prototype.forEach.call(document.querySelectorAll('details.langmenu[open]'),function(d){d.removeAttribute('open');});});
document.documentElement.lang=LANG;
// A run's translation (work/i18n/<lang>.json): swap free text for the reader's language. The
// record stays as written; the person's own notes and calls are never touched.
var PLACE_KO={'South Korea':'한국','Korea':'한국','Singapore':'싱가포르','Indonesia':'인도네시아','Vietnam':'베트남','Thailand':'태국','Malaysia':'말레이시아','Philippines':'필리핀','China':'중국','United States':'미국','USA':'미국','US':'미국','Israel':'이스라엘','Japan':'일본','India':'인도','Europe':'유럽','United Kingdom':'영국','UK':'영국','Germany':'독일','France':'프랑스','Netherlands':'네덜란드','Taiwan':'대만','Hong Kong':'홍콩','Australia':'호주','Canada':'캐나다','Switzerland':'스위스','Sweden':'스웨덴','Finland':'핀란드','Denmark':'덴마크','Spain':'스페인','Italy':'이탈리아','Belgium':'벨기에','Ireland':'아일랜드','Southeast Asia':'동남아시아','Global':'전 세계'};
// Round names read in Korean too; matching is exact, so comparisons between data values still hold.
var ROUND_KO={'Pre-seed':'프리시드','Pre-Seed':'프리시드','Seed':'시드','Pre-Series A':'프리 시리즈 A','Series A':'시리즈 A','Series B':'시리즈 B',
  'Series C':'시리즈 C','Series D':'시리즈 D','Series E':'시리즈 E','Growth':'그로스','Grant only':'지원금만','Angel':'엔젤','Friends & family':'지인 투자','Bridge':'브리지','IPO':'상장'};
(function(){if(typeof D==='undefined'||!D)return;var T=(D.i18n||{})[LANG], C=(D.catalog_text||{})[LANG];if(!T&&!C&&LANG!=='ko'&&!((D.run||{}).titles))return;
  var M={};if(C)Object.keys(C).forEach(function(k){M[k]=C[k];});
  var R=D.run||{};if(R.title&&(R.titles||{})[LANG])M[R.title]=R.titles[LANG];  // the automatic run name, in the reader's language
  if(LANG==='ko'){[PLACE_KO,ROUND_KO,D.menu_ko||{}].forEach(function(src){Object.keys(src).forEach(function(k){M[k]=src[k];});});}if(T)Object.keys(T).forEach(function(k){M[k]=T[k];});
  function w(x){if(Array.isArray(x)){for(var i=0;i<x.length;i++){if(typeof x[i]==='string'){if(M[x[i]])x[i]=M[x[i]];}else w(x[i]);}return;}
    if(x&&typeof x==='object')Object.keys(x).forEach(function(k){if(k==='decider'||k==='i18n'||k==='menu_ko'||k==='catalog_text')return;var v=x[k];if(typeof v==='string'){if(M[v])x[k]=M[v];}else w(v);});}
  w(D);D.translated=!!T;})();
addStrings({
report_title:['Report: %1','보고서: %1'], to_report:['Report →','보고서 →'], jm_start:['Judge one by one','하나씩 판정하기'], jm_exit:['‹ Back to the list','‹ 목록으로'], jm_count:['%1 of %2','%2개 중 %1번째'], jm_progress:['Criteria','기준'],
jm_prev:['Previous','이전'], jm_next:['Next','다음'],
jm_done_h:['%1: every criterion seen','%1: 모든 기준을 봤어요'], jm_left:['%1 still without a call.','아직 판정하지 않은 기준이 %1개 있어요.'], jm_all:['Every criterion has a call.','모든 기준을 판정했어요.'],
jm_to_left:['Go to the first one left','남은 기준으로'], jm_next_co:['Next: %1','다음 회사: %1'], jm_to_report:['To the report','보고서로'],
nav_runs:['Runs','실행 목록'], nav_back:['Back','뒤로'], nav_matrix:['Matrix','매트릭스'], nav_report:['Report','보고서'], to_decisions_r:['← Decisions','← 결정 대시보드'],
open_report:['Open the report','보고서 보기'],


r_who:['Calls by %1 · last change %2','판정: %1 · 마지막 수정 %2'], r_decider:['the decider','심사역'],

r_thesis_h:['The thesis these calls were made against','이 판정의 바탕이 된 투자 논지'],

r_criterion:['Criterion','기준'], r_my_note:['My note','내 메모'], r_ev:['Evidence','근거'],
r_done:['Complete: %1 of %2 cells called, next step set','완료: %2칸 중 %1칸 판정, 다음 단계 지정됨'],
r_draft:['Draft: %1 of %2 cells called','작성 중: %2칸 중 %1칸 판정'],
r_my_thesis:['My investment thesis','내 투자 논지'],

r_overview:['Calls at a glance','기준별 판정 한눈에'], r_basis:['Evidence behind each call','판정별 근거'],
r_no_note:['No note.','메모 없음.'], r_not_called:['not called','판정 안 함'], r_counts:['merits %1 · risks %2','투자 포인트 %1 · 리스크 %2'], r_company_file:['company file: %1','회사 자료: %1'],
r_empty_list:['No evidence and no call yet','근거도 판정도 아직 없는 기준'], r_eyebrow:['SCREENING REPORT','심사 보고서'], r_appx:['Appendix: the criteria as defined in the thesis','부록: 투자 논지에 적어 둔 기준'],
r_about_short:['',''], r_empty_cell:['No evidence found and no call yet.','찾은 근거도, 판정도 아직 없어요.'], r_def:['My definition of this criterion','이 기준에 대한 내 정의'],
r_open:['To check at the next meeting','다음 미팅에서 확인할 것'],

});
addStrings({
judge_btn:['Make a call','판정하기'], n_blk:['%1 not established','입증 안 됨 %1'],

rf_conf_h:['Sources disagree','출처가 엇갈림'], rf_only_h:['Only the company’s own material says so','회사 자료만 그렇게 말함'],
rf_blk_h:['Flagged by the verifier','검증에서 걸림'], rf_gap_h:['Only you can check','직접 확인해야 함'], 



mx_off:['Not at this stage (%1)','이 단계엔 해당 없음 (%1)'],

mx_step1:['Read “Read first”: where sources disagree or a claim failed a check.','“먼저 볼 것”에서 출처가 엇갈리거나 검증에서 걸린 곳을 확인하세요.'],
mx_step2:['Click a criterion, read its merits and risks, and make your call.','기준을 누르고 투자 포인트와 리스크를 읽은 뒤 판정하세요.'],
mx_step3:['Open the %1 to set the next step and write your thesis on the company.','%1에서 다음 단계를 정하고 내 투자 논지를 적으세요.'], report_word:['report','보고서'],
mx_compare:['Compare all','전체 비교'], mx_progress:['cells called','칸 판정함'], mx_opts:['View options','보기 옵션'],
gl_title:['What the terms mean','용어 설명'],
glt_grade:['Grade','근거 등급'], gld_grade:['Independent: a source with no stake in the company (registry, regulator, press). Self-reported: the company’s own words, including its deck. Unverified: could not be traced to a source.','독립 출처: 회사와 이해관계가 없는 곳(등기, 규제기관, 언론). 회사 자료: 회사가 직접 한 말(피치덱 포함). 미확인: 출처를 찾지 못한 것.'],
glt_conf:['Sources disagree','출처가 엇갈림'], gld_conf:['Two sources give different figures. Neither is picked; the difference is often the finding.','두 출처의 수치가 다른 경우예요. 어느 한쪽을 고르지 않아요. 그 차이가 중요한 발견인 경우가 많아요.'],
glt_blk:['Not established','입증 안 됨'], gld_blk:['The verifier could not confirm the claim at its source. It stays on the page, struck through.','검증에서 원문으로 확인하지 못한 주장이에요. 지우지 않고 취소선으로 남겨요.'],
glt_gap:['Gap','확인 필요'], gld_gap:['Something the evidence does not show yet. Each gap becomes a question for the meeting.','근거로 아직 확인되지 않은 것이에요. 항목마다 미팅 질문이 하나씩 생겨요.'],
gld_filter:['A condition your fund sets before any company is judged: the round stage it invests at, and in some countries the legal structure it can hold (e.g. an offshore holding company). Discover cuts on it only if you enabled it; evaluate only shows it.','회사를 보기 전에 펀드가 정해 둔 조건이에요. 투자하는 라운드 단계, 그리고 일부 국가에서는 투자할 수 있는 법인 구조(예: 해외 지주회사)예요. 발굴은 켜 둔 조건으로만 제외하고, 평가는 충족 여부만 보여줘요.'],
glt_lens:['Investor lens','투자자 관점 (AI 가상)'], gld_lens:['Optional. AI-simulated investor viewpoints that argue from the cell’s own evidence. Folded, labelled, never your call.','선택 기능이에요. AI가 투자자 관점을 흉내 내 그 칸의 근거로만 의견을 적어요. 접혀 있고 AI 가상이라고 표시되며, 판정이 되지 않아요.'],
glt_thesis:['Thesis','투자 논지'], gld_thesis:['Your criteria, and what counts as a merit or a risk under each. The rows of the matrix.','회사를 볼 기준과, 기준마다 무엇을 투자 포인트·리스크로 볼지 적은 것이에요. 매트릭스의 줄이 돼요.'],
glt_next:['Next step','다음 단계'], gld_next:['Your own choice per company: look deeper, hold or pass. It is never worked out from your calls.','회사마다 내가 직접 고르는 것(추가 검토 / 보류 / 패스)이에요. 판정에서 자동으로 정해지지 않아요.'],
});
addStrings({
r_edit:['Edit next step and thesis','다음 단계·투자 논지 수정'], to_matrix_r:['← Back to the matrix to judge','← 매트릭스에서 판정하기'],

});
addStrings({
glt_coverage:['Coverage','탐색 범위'], gld_coverage:['What was searched and what was not. Read it first: a company missing from the list may be missing because a source was not reached.','어디를 찾았고 어디를 못 찾았는지예요. 목록에 없는 회사가 정말 없는 건지, 출처를 못 봐서 빠진 건지 알 수 있으니 먼저 보세요.'],
glt_lane:['Lane','경로'], gld_lane:['One direction of search, run on its own with its own sources: funding & selection, papers/patents/code, customers & procurement, registries & licences, talent moves, off the usual map. Each run sweeps all six.','회사를 찾는 방향 하나예요. 방향마다 쓰는 출처가 달라요: 투자·선정 기록, 논문·특허·코드, 고객·조달, 법인·인허가 등록, 인재 이동, 의외의 곳. 매 발굴마다 6개를 모두 돌려요.'],
glt_cut:['Cut','제외'], gld_cut:['A company set aside, only by a fund condition you switched on or a mechanical reason (out of scope, duplicate, defunct). Every cut is logged with its reason.','켜 둔 펀드 조건이나 기계적 이유(범위 밖, 중복, 폐업)로만 제외한 회사예요. 모두 이유와 함께 기록돼요.'],
glt_layer:['L1–L4','L1–L4'], gld_layer:['How early a source sees a company. L1 round records and press see it late; L4 papers, code, patents and grants see it earliest.','출처가 회사를 얼마나 일찍 보는지예요. L1(투자 기록, 언론)은 늦게, L4(논문, 코드, 특허, 정부 과제)는 가장 일찍 봐요.'],
glt_only:['Found one way only','한 경로에서만 발견'], gld_only:['Found by one lane and no other. These are the companies a usual search would miss.','한 경로에서만 나온 회사예요. 평소 방식으로 찾았다면 놓쳤을 회사들이에요.'],
});
addStrings({
ls_sum_h:['This run in three lines','이번 발굴 요약'],
ls_sum1:['%1 companies found.','회사 %1곳을 찾았어요.'], 
ls_sum2:['%1 were found by one lane only.','%1곳은 한 경로에서만 나왔어요.'], ls_show_them:['Show only these','이 회사들만 보기'],
ls_sum3b:['A company missing from the list may be there.','목록에 없는 회사가 거기 있을 수 있어요.'], ls_see_where:['See where the run looked ↓','어디를 찾았는지 보기 ↓'],
ls_notes:['Notes from the run','실행 메모'],

ls_by_seg:['Grouped by space','비슷한 회사끼리'], ls_seg_note:['',''], ls_no_seg:['Not labelled','분류 없음'],
ls_col_co:['Company','회사'], ls_col_reg:['Country','국가'], ls_col_stage:['Stage (last → raising)','단계 (최근 → 유치 중)'], ls_col_lanes:['Where it turned up','발견된 경로'], ls_col_tr:['Traction','트랙션'],
ls_no_traction:['none found','찾지 못함'], ls_pick:['Put in an evaluation','평가에 넣기'], ls_unpick:['Take out','빼기'],
ls_found:['Where it turned up','발견된 경로'], ls_check:['Check','확인할 것'],
ls_where_h:['Search coverage','탐색 범위'], ls_where_sub:['',''],

ls_total:['Found / only here','찾음 / 여기서만'], ls_lane_tot:['%1 / %2','%1 / %2'], ls_lane_miss:['Not run: %1','실행 안 된 경로: %1'],

need_person:['to check yourself','직접 확인할 곳'],
pick_hint:['Press + on a row to put a company in an evaluation.','줄의 +를 눌러 평가에 넣을 회사를 담으세요.'],
});
addStrings({ls_lane_bar:['%1 found · %2 only here','%1곳 발견 · 여기서만 %2곳'], ls_lane_none:['None found','찾은 회사 없음'], ls_by_co:['Lanes by company','회사별 경로 보기'], dt_sources:['Sources','출처'], src_found:['found here','발견한 곳'], src_tr:['traction','트랙션 근거'], src_link:['link','관련 링크'], ls_src_n:['%1 sources','출처 %1개'], ls_n_of:['%1 of %2 lanes','%2개 경로 중 %1개'], ls_lane_how:['How it was found','어떻게 찾았나'], ls_dots:['','']});
addStrings({lay_always:['always-on','상시']});
addStrings({ls_title_short:['Landscape','발굴 결과'], sc_ind:['Industries','산업'], sc_geo:['Regions','지역'], sc_problem:['Problem','문제'], sc_hunt:['Search focus','탐색 좌표'], sc_lanes:['Lanes','경로'], stage_assumed:['Pre-seed (assumed)','프리시드 (추정)'], ls_more:['+%1 more','외 %1'], ls_scope_all:['Scope: %1 / %2','범위: %1 / %2']});
addStrings({
ho_summary:['Sources to check yourself (%1)','직접 확인할 곳 (%1)'],

th_why:['Why the agent could not','에이전트가 못 연 이유'], th_route:['What the agent can use instead','에이전트가 대신 쓸 수 있는 것'],
ho_no_route:['No agent route found yet: open it yourself.','아직 대안이 없어요. 직접 열어 보세요.'],
access_human:['needs a person','사람이 열어야 함'], access_partial:['partly readable','일부만 읽힘'],
});
addStrings({theme_system:['Theme: follows the system (click for light)','테마: 시스템 설정 따름 (누르면 밝게)'],theme_light:['Theme: light (click for dark)','테마: 밝게 (누르면 어둡게)'],theme_dark:['Theme: dark (click to follow the system)','테마: 어둡게 (누르면 시스템 설정)']});
// Claim check, thin cells, updates, the company's own upside, diligence areas, deal and market.
addStrings({
cl_h:['The company’s claims, checked','회사 주장 점검'],

cl_confirmed:['Confirmed by a public source','공개 출처로 확인됨'], cl_conflict:['Sources differ','출처가 엇갈림'], cl_open:['Not yet confirmed','아직 확인 안 됨'],
cl_by:['see %1','%1 참고'], cl_blocked:['the verifier could not confirm the claim itself','검증에서 주장 자체를 확인하지 못함'],
cl_none:['No self-reported claims on record.','기록된 회사 주장이 없어요.'], cl_side_for:['merit','투자 포인트'], cl_side_against:['risk','리스크'],
confirms_l:['confirms %1','%1 확인'], 
up_h:['The upside the company describes','회사가 말하는 업사이드'],

up_cond:['What would have to hold','그러려면 성립해야 할 것'], up_none:['No evidence linked yet','아직 연결된 근거 없음'],
areas_h:['Diligence checks','실사 점검'], 
area_REG:['Regulation & licences','규제·인허가'], area_CAP:['Cap table','캡테이블'], area_LEG:['Legal standing','법인·법무'],
aread_REG:['Which rules and licences the business needs, and whether they are held.','사업에 필요한 규제와 인허가, 그리고 실제로 갖췄는지.'],
aread_CAP:['Ownership, dilution and investors on record.','지분 구조, 희석, 기록상의 투자자.'],
aread_LEG:['Incorporation, entity, legal standing and disputes on record.','법인 설립, 법인 구조, 법적 지위, 기록상의 분쟁.'],

thin_company_only:['company’s word only','회사 자료만'], thin_one_source:['one source','출처 1곳'],
upd_new:['new material','새 자료'], upd_after:['evidence added after your call','판정 후 근거 추가'],
rf_after_h:['New evidence arrived after your call','판정 뒤에 새 근거가 들어온 칸'],

deal_l:['Deal terms','딜 조건'], deal_by:['as you entered them','직접 입력'], mkt_l:['Market (as you confirmed it)','시장 정의 (직접 확인)'],
r_word:['Export to Word','Word로 내보내기'], r_word_sub:['Opens in Word, Pages or Google Docs.','Word, Pages, Google Docs에서 열려요.'],
glt_claim:['Claim check','주장 점검'], gld_claim:['A claim the company makes about itself, and whether an independent source confirms it, differs from it, or has not been found. Worked out from the links in the evidence, not written by an agent.','회사가 스스로에 대해 한 주장을 독립 출처가 확인하는지, 다르게 말하는지, 아직 못 찾았는지예요. 에이전트가 쓰지 않고 근거 사이의 연결로 정해져요.'],
glt_thin:['Thin evidence','근거 부족'], gld_thin:['Only the company’s own word, or a single source. Cells like this get one more search pass before the page is made.','회사 자료만 있거나 출처가 하나뿐인 칸이에요. 페이지를 만들기 전에 한 번 더 찾아봐요.'],
});
addStrings({q_answered:['(the company answered in %1 — check it)','(회사가 %1에서 답함 — 확인 필요)']});
// Plain wording: labels say what a thing is; the explanation lines under them are gone.
addStrings({
rf_only_sub:['',''], rf_sub:['',''], gl_conf:['',''], gl_blk:['',''], gl_hgap:['',''], gl_filter:['',''],
q_title_sub:['',''], q_sub:['',''], ho_sub:['',''], cl_sub:['',''], areas_sub:['',''], mx_table_help:['',''],
r_about:['',''], r_basis_hint:['',''], r_foot:['',''], r_tiles_hint:['',''], r_thesis_sub:['',''], by_company_note:['',''],
ls_co_help:['',''], ls_lanes_help:['',''], lanes_sub:['',''], companies_note:['',''], cuts_sub:['Cut on fund conditions you turned on.','켜 둔 펀드 조건으로 뺀 회사'],
lensd_skeptic:['A role, not a person: the strongest case against.','실제 인물이 아닌 역할. 가장 강한 반대 논리.'],
stage_outside:['%1: outside the thesis stages, all criteria shown','%1: 투자 논지의 단계 밖, 모든 기준 표시'],
na_note:['Criterion of another stage (%1).','다른 단계의 기준 (%1)'],
stage_hint:['Common at this stage (a hint, not evidence): %1','이 단계의 흔한 신호 (참고): %1'],
q_conf:['Sources differ (%1 vs %2): %3. Which figure holds?','출처마다 달라요 (%1 / %2): %3. 어느 수치가 맞나요?'],
q_blk:['“%1” — what is the source?','“%1”의 출처가 있나요?'],
q_empty:['Nothing confirmed yet. What can you show?','확인된 내용이 없어요. 보여주실 자료가 있나요?'],
q_empty_pub:['Nothing public found. Is anything published?','공개 자료에서 찾지 못했어요. 공개된 자료가 있나요?'],
banner_pending:['Thesis “%1” not confirmed yet: %2. Confirm it in Thesis.','투자 논지 “%1” 미확정: %2. 투자 논지 화면에서 확정하세요.'],
banner_undecided:['Undecided fund conditions, not applied: %1','미정 펀드 조건, 적용 안 함: %1'],
flag_stage:['%1: outside the thesis stages (kept)','%1: 투자 논지의 단계 밖 (남겨 둠)'],
lenses_note:['AI-simulated views. Not advice.','AI 가상 관점. 추천 아님.'],
saved_browser:['Saved in this browser only. Export to keep it.','이 브라우저에만 저장됨. 내보내야 남아요.'],
saved_auto:['Saved','저장됨'],
import_hint:['After exporting, run %1','내보낸 뒤 %1 실행'],
rf_filt:['Fund conditions not met or unknown (shown, not applied: %1)','펀드 조건 미충족·확인 불가 (표시만, %1)'],
no_criteria:['The thesis has no criteria. Add them in Thesis.','투자 논지에 기준이 없어요. 투자 논지 화면에서 추가하세요.'],
jm_note_ph:['Reason (optional)','이유 (선택)'],
thesis_line_label:['My investment thesis','내 투자 논지'],
thesis_line_ph:['Why it could work, what must be true','왜 될 수 있는지, 무엇이 사실이어야 하는지'],
r_print:['Print → Save as PDF','인쇄 → PDF로 저장'],
r_no_thesis:['Not written yet','아직 없음'],
mx_col_crit:['Criterion','기준'], mx_col_ev:['Evidence','근거'], mx_col_call:['My call','내 판정'],
ls_sum1b:['of %1 reviewed; %2 cut on your fund conditions (listed below).','검토 %1곳 중 펀드 조건으로 %2곳 제외 (아래 기록)'],
ls_sum2b:['Likely missed by a usual search.','평소 방식이면 놓쳤을 회사예요.'],
ls_sum3:['To check by hand: %1 · channels not reached: %2','직접 확인할 곳 %1 · 닿지 못한 채널 %2'],
up_sub:['In the company’s words, with what would have to hold. Not a forecast.','회사의 말과, 그러려면 성립해야 할 것. 전망 아님.'],
ans_by:['Answered in the company’s material (%1) — to check','회사 자료에서 답함 (%1) — 확인 필요'],
area_note:['Diligence check · no call','실사 항목 · 판정 없음'],
});
addStrings({no_evidence:['no evidence','근거 없음'], rf_filt_h:['Fund conditions not met or unknown','펀드 조건 미충족·확인 불가']});
addStrings({r_filters:['Fund conditions','펀드 조건'], glt_filter:['Fund condition','펀드 조건']});
addStrings({upd_line:['%1 · %2','%1 · %2']});
addStrings({
ch_open:['Ask about this page','질문하기'], ch_title:['Ask','질문하기'], ch_close:['Close','닫기'],
ch_scope_run:['run %1','실행 %1'], ch_scope_all:['all runs','전체 실행'],
ch_hint_run:['Ask about this run: a claim, a source, what is missing, how two cells differ.','이 실행에 대해 물어보세요. 주장, 출처, 빈 곳, 두 칸의 차이 등.'],
ch_hint_all:['Ask across your runs: e.g. which companies raised a seed, where sources differ.','전체 실행에 대해 물어보세요. 예: 시드를 받은 회사, 출처가 엇갈리는 곳.'],
ch_ph:['Ask a question','질문 입력'], ch_send:['Send','보내기'], ch_clear:['Clear','대화 지우기'],
ch_only:['Only the run records (no web search)','실행 기록만 (웹 검색 안 함)'], ch_only_tag:['records only','실행 기록만'],
ch_wait:['Thinking…','생각 중…'], ch_s_search:['Searching: %1','검색: %1'], ch_s_open:['Opening %1','여는 중: %1'], ch_s_read:['Reading %1','읽는 중: %1'],
ch_fail:['Could not answer (%1).','답하지 못했어요 (%1).'], ch_lost:['Stopped when the page was closed.','페이지를 닫아 중단됐어요.'],
});
addStrings({jm_cta:['%1 of %2 criteria called','기준 %2개 중 %1개 판정']});
addStrings({
x_menu:['Export','내보내기'],
x_word:['Word','Word'], x_word_sub:['.doc, opens in Word, Pages, Google Docs','.doc · Word, Pages, Google Docs'],
x_pdf:['PDF','PDF'], x_pdf_sub:['Print dialog → Save as PDF','인쇄 창에서 PDF로 저장'],
x_html:['HTML','HTML'], x_html_sub:['One file, opens in any browser','브라우저에서 바로 열리는 파일 하나'],
x_md:['Markdown','Markdown'], x_md_sub:['.md, for Notion, Obsidian, GitHub','.md · Notion, Obsidian, GitHub'],
ed_kicker:['My view','내 판단'], ed_next_mine:['Your call only','직접 정해요'],
ed_draft:['Auto draft','자동 초안'],

ed_draft_none:['Make some calls first; the draft is written from them.','판정을 먼저 해 주세요. 초안은 판정을 바탕으로 써요.'],
ed_draft_btn:['Draft','초안 만들기'], ed_redraft:['Draft again','다시 만들기'],
ed_drafting:['Drafting from your calls…','판정을 바탕으로 쓰는 중…'], ed_fail:['Could not draft (%1).','초안을 만들지 못했어요 (%1).'],
ed_tag:['Draft','초안'], ed_note_ph:['One or two lines on this company','이 회사에 대한 한두 줄'],
ed_reasons:['Reasons for my calls','판정 이유'], ed_reasons_sub:['Unticked ones stay as they are','체크 해제하면 그대로 둬요'],
ed_was:['Now','현재'],
});
addStrings({
m_kicker:['INVESTMENT MEMO','투자 메모'], m_by:['Prepared by','작성'], m_date:['Date','날짜'], m_round:['Stage / round','단계·라운드'],
m_valuation:['Valuation','밸류에이션'], m_sector:['Market','시장'], m_stage:['Criteria applied','적용 기준'], m_decision:['My decision','내 결정'],
m_progress:['Calls','판정'], m_edit_all:['Edit memo','메모 수정'], m_edit:['Edit','수정'], m_write:['Write','쓰기'], m_empty:['Not written yet','아직 안 씀'],
m_no_crit:['No criterion in this thesis covers this section.','이 투자 논지에는 이 항목을 다루는 기준이 없어요.'],
m_no_terms:['No terms on record yet.','라운드 조건이 아직 없어요.'],
m_traction_tbl:['Traction by kind','트랙션 종류별'], m_kind:['Kind','종류'], m_what:['What','내용'], m_grade:['Grade','등급'], m_src:['Source','출처'],
m_appx_calls:['Appendix: my calls by criterion','부록: 기준별 내 판정'], m_sources:['Appendix: sources','부록: 출처 목록'],
m_g_decision:['Decision','결정'], m_g_thesis:['Thesis','투자 논지'], m_g_risks:['Risks and exit','리스크·엑시트'], m_g_path:['Path to a deal','딜 경로'],
m_s_thesis:['Thesis — why this deal','투자 논지'], m_s_angle:['Why this company — my angle','내 관점'], m_s_problem:['Problem','문제'],
m_s_solution:['Solution and product','솔루션·제품'], m_s_whynow:['Why now','왜 지금'], m_s_market:['Market','시장'],
m_s_comp:['Competition and moat','경쟁과 해자'], m_s_team:['Team — founder-market fit','팀'], m_s_traction:['Traction','트랙션'],
m_s_model:['Business model and unit economics','사업 모델·유닛 이코노믹스'], m_s_ask:['The round and the ask','라운드 조건'],
m_s_other:['Other criteria','그 밖의 기준'], m_s_risks:['Risks — what would kill this','리스크'], m_s_exit:['Exit','엑시트'],
m_s_decision:['My decision','내 결정'], m_s_path:['Path to a deal','딜까지의 경로'],
m_q_problem:['What is broken, who feels it, how badly, and what they do today.','무엇이 불편한가, 누가 얼마나 겪는가, 지금은 어떻게 버티는가.'],
m_q_solution:['What they sell, how it works, and what is clearly better than the alternatives.','무엇을 파나, 어떻게 작동하나, 기존 대안보다 무엇이 확실히 나은가.'],
m_q_whynow:['Why this was not possible five years ago: technology, rules, behaviour.','5년 전엔 안 됐던 이유. 기술·규제·행동의 변화.'],
m_q_market:['Where the market is going, not only its size. Independent figures or the deck?','크기보다 방향. 수치가 독립 출처인지, 회사 자료인지.'],
m_q_comp:['Who fights for the same budget, the do-nothing option, and what defends it once it works.','같은 예산을 두고 싸우는 곳, 아무것도 안 하는 선택, 잘되면 무엇이 지켜주나.'],
m_q_team:['Why this team for this problem, and what is missing.','왜 이 팀이 이 문제에 맞나, 무엇이 비어 있나.'],
m_q_traction:['Numbers, not adjectives. Paid and repeat apart from pilots and MOUs.','형용사 말고 숫자. 유료·반복과 파일럿·MOU를 나눠서.'],
m_q_model:['Who pays how much, and whether margins improve with scale.','누가 얼마를 내나, 커지면 마진이 좋아지나.'],
m_q_ask:['Amount, instrument, valuation, and what the money proves.','조달 금액, 조건, 밸류에이션, 그 돈으로 무엇을 증명하나.'],
m_q_other:['Criteria of mine that fit none of the sections above.','위 항목에 들어가지 않는 내 기준.'],
m_q_risks:['',''], m_q_exit:['Who would buy it, and is an IPO realistic.','누가 인수할 만한가, 상장이 현실적인가.'],
m_q_decision:['My next step and its conditions.','다음 단계와 그 조건.'],
m_q_path:['The next raise, who is already in, and how to get into the deal.','다음 라운드, 이미 들어온 투자자, 들어갈 길.'],
m_f_thesis:['My thesis','내 투자 논지'], m_f_angle:['My angle','내 관점'], m_f_risks:['Risks','리스크'], m_f_must:['The one thing that must go right','반드시 맞아야 하는 것'],
m_f_exit:['My exit view','엑시트 견해'], m_f_conditions:['Conditions','결정 조건'], m_f_entry:['How to get in','들어갈 길'], m_f_note:['Decision note','결정 메모'],
m_ph_thesis:['Why this deal: what makes the problem urgent now, and why this team wins','왜 이 딜인가: 무엇이 이 문제를 지금 급하게 만들고, 왜 이 팀이 이기는가'],
m_ph_angle:['Why this sector and region, and what I see that a generalist would miss','이 분야·지역을 고른 이유, 내가 남보다 잘 보는 것'],
m_ph_risks:['Risks that could make this a zero, and what would de-risk each. Most important first','0이 될 수 있는 리스크와 각각 무엇을 보면 안심되는지. 중요한 순서로'],
m_ph_must:['If one bet has to pay off, which','하나만 맞아야 한다면 무엇인가'],
m_ph_exit:['Likely acquirers, IPO or not, the base case','인수할 만한 곳, 상장 가능성, 기본 시나리오'],
m_ph_conditions:['What I need to see to go ahead, and what would change my mind','무엇을 확인하면 진행하고, 무엇을 보면 생각이 바뀌나'],
m_ph_entry:['Timing of the next round, who is in, lead or co-invest, a warm path','다음 라운드 시점, 기존 투자자, 리드·공동투자, 소개받을 길'],
m_ph_note:['One or two lines on this company','이 회사에 대한 한두 줄'],
ed_draft_sub:['Drafts the note, thesis, why this company, risks, conditions and the reasons for your %1 calls. Nothing is saved until you press Save.','메모, 투자 논지, 내 관점, 리스크, 결정 조건과 판정 %1개의 이유를 초안으로 써요. 저장을 눌러야 반영돼요.'],
});
addStrings({
cancel:['Cancel','취소'],
mk_drv:['Drove my call','판정 근거'], mk_drv_on:['✓ Drove my call','✓ 판정 근거'], mk_drv_tip:['Mark the evidence your call rests on; the report leads with it','내 판정이 기대는 근거를 표시해요. 보고서 서술이 이 근거로 시작해요'],
mk_star:['Key criterion','핵심 기준'], mk_star_sub:['Up to %1 per company; the summary is built from these','회사당 %1개까지. 핵심 요약이 이 기준에서 나와요'], mk_star_full:['Already %1 key criteria; unstar one first','이미 %1개예요. 하나를 먼저 빼주세요'],
mk_brk_q:['A deal breaker if not resolved?','해결 안 되면 딜 브레이커?'], mk_yes:['Yes','예'], mk_no:['No','아니오'],
mk_gap:['Settles it','이걸로 결정'], mk_gap_on:['✓ Settles it','✓ 이걸로 결정'], mk_gap_hint:['Pick the one check that would settle this call.','이 판정을 가를 확인 항목 하나를 골라주세요.'],
mk_gap_ask:['Which check would settle this?','무엇을 확인하면 결정되나요?'], mk_gap_go:['Pick from the list','목록에서 고르기'], mk_go_on:['Next','다음'],
mk_view:['Figure to go by','따를 수치'], mk_view_both:['Both','둘 다'],
pr_sum:['Summary','핵심 요약'], pr_merits:['Key points for','핵심 투자 포인트'], pr_risks:['Key risks','핵심 리스크'], pr_breakers:['Deal breakers','딜 브레이커'], pr_conditions:['What would settle it','결정 조건'],
pr_auto:['Written from my calls','내 판정을 옮긴 글'], pr_own:['Edited by me','내가 고친 글'], pr_auto_at:['Prose written from my calls · %1','내 판정을 옮긴 서술 · %1'],
pr_stale:['Calls changed since; rewrite to match','이후 판정이 바뀌었어요. 다시 쓰면 맞춰져요'], pr_own_stale:['Calls changed since; check this still matches','판정이 바뀌었어요. 고친 글이 판정과 맞는지 확인하세요'],
pr_edit:['Edit','고치기'], pr_reset:['Back to the generated text','자동 서술로 되돌리기'],
pr_failed:['This prose did not pass the checks, so the evidence is shown instead.','서술이 검사를 통과하지 못해 근거만 보여요.'],
pr_flag:['A second check thinks this may misstate the call: %1','두 번째 검토에서 판정과 어긋날 수 있다고 본 문장: %1'],
pr_write:['Write the prose','서술 쓰기'], pr_rewrite:['Rewrite','다시 쓰기'], pr_app_only:['Prose is written in the local app.','서술은 앱에서 써요.'],
pr_step_write:['Writing from my calls…','판정을 문장으로 옮기는 중…'], pr_step_rewrite:['Checks failed; rewriting…','검사 통과 못 한 부분 다시 쓰는 중…'], pr_step_review:['Second check…','두 번째 검토 중…'],
pr_job_fail:['Could not write (%1)','서술을 쓰지 못했어요 (%1)'],
pr_no_stars:['Mark 2–3 key criteria (★) in the matrix and the summary is built from them.','매트릭스에서 핵심 기준(★)을 2~3개 표시하면 여기에 정리돼요.'],
pr_evidence:['Evidence behind this section (%1 criteria)','이 섹션의 근거 (기준 %1개)'], pr_notes:['Notes','주석'],
});
addStrings({flt_stage:['Round stage','투자 단계'], flt_region:['%1 investment structure','%1 투자 구조'], m_fund:['Fund conditions','펀드 조건'], m_fund_tip:['Conditions your fund sets before any company is judged (stage, and in some countries the legal structure)','회사를 보기 전에 펀드가 정해 둔 조건 (라운드 단계, 일부 국가의 법인 구조)']});
addStrings({pr_sec_none:['The sections below turn into prose once it is written from your calls.','아래 섹션은 내 판정으로 서술을 쓰면 줄글로 정리돼요.'], pr_notes_n:['Notes (%1)','주석 (%1)']});
addStrings({gw_np:['nothing public found','공개 자료 없음'], gw_human:['a person has to check','직접 확인 필요']});
addStrings({pr_lang:['Write in','서술 언어'], pr_lang_now:['now in %1','지금은 %1'], pr_rewrite_in:['Rewrite in %1','%1로 다시 쓰기']});
addStrings({
mr_go:['Research for the memo','IC 메모 자료 조사'], mr_again:['Research again','자료 다시 조사'],
mr_tip:['Searches public sources for the facts an investment memo needs (problem, product, market size, business model, team, competitors, funding, exits), checks them, then rewrites the prose from your calls. Takes about 10–15 minutes and uses Claude.','IC 메모에 필요한 사실(문제, 제품, 시장 규모, 사업 모델, 팀, 경쟁사, 투자 이력, 엑시트 사례)을 공개 자료에서 찾고 검증한 뒤, 내 판정으로 서술을 다시 써요. 10~15분쯤 걸리고 Claude 사용량을 써요.'],
mr_running:['Researching for the memo… (10–15 min; you can leave this page)','IC 메모 자료 조사 중… (10~15분, 페이지를 닫아도 돼요)'],
mr_fail:['Research stopped (%1)','자료 조사가 멈췄어요 (%1)'],
pr_facts:['Facts gathered for the memo','메모용 조사 자료'],
area_MPROB:['The problem','문제'], aread_MPROB:['Who has the problem, how often, what it costs, what they use today','누가, 얼마나 자주 겪고, 비용이 얼마이며, 지금은 무엇을 쓰는지'],
area_MPROD:['Product','제품'], aread_MPROD:['What it is and does, what is live vs announced, IP','무엇이고 무엇을 하는지, 출시된 것과 발표만 된 것, 지식재산'],
area_MMKT:['Market','시장'], aread_MMKT:['Size with source and method, growth, direction','출처와 산정 방식이 있는 규모, 성장률, 방향'],
area_MBIZ:['Business model','사업 모델'], aread_MBIZ:['Who pays, pricing, contract form, revenue or usage figures','누가 내는지, 가격, 계약 형태, 매출·사용량 수치'],
area_MTEAM:['Team','팀'], aread_MTEAM:['Founders and key hires, past roles, headcount, advisors, gaps','창업자와 핵심 인력의 이력, 인원, 자문, 빈자리'],
area_MCOMP:['Competitors','경쟁사'], aread_MCOMP:['Named competitors: offer, price, funding, size','실명 경쟁사: 제품, 가격, 투자 규모, 회사 규모'],
area_MRND:['Funding and the round','투자 이력과 라운드'], aread_MRND:['Funding history, current raise, valuation, investors, grants','투자 이력, 현재 라운드, 밸류에이션, 투자자, 지원금'],
area_MEXIT:['Exits in the space','엑시트 사례'], aread_MEXIT:['Comparable acquisitions and listings, likely acquirers','유사 인수·상장 사례, 인수 후보'],
});
