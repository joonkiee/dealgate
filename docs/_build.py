#!/usr/bin/env python3
"""Writes docs/index.html (English) and docs/ko/index.html (Korean). Run: python3 docs/_build.py docs"""
import os, sys

DOCS = sys.argv[1]
GH = "https://github.com/joonkiee/dealgate"
ZIP = GH + "/archive/refs/heads/main.zip"
E1 = "runs/evaluate/2026-11-27-e1/"
D1 = "runs/discover/2026-11-27-d1/"
ARR = '<span class="arr"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12L12 4M6 4h6v6"/></svg></span>'
DL = '<span class="arr"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v10M4 9l4 4 4-4"/></svg></span>'
GLOBE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>'

T = {
 "en": dict(
  out="index.html", up="", sb="sample/en/", img="site/", other="ko/", other_lang="ko", other_name="한국어",
  canonical="https://joonkiee.github.io/dealgate/", og="og.png",
  title="dealgate · Screen startups against your own thesis",
  desc="dealgate is a free, open-source screening app for early-stage investors. It finds companies, lines up the evidence for and against each of your criteria, and turns your calls into an IC memo draft.",
  ogdesc="Find companies, line up the evidence against your thesis, make your calls, get an IC memo draft. Free and open source, runs on your Mac.",
  nav=[("#how", "How it works"), ("#install", "Install"), ("#faq", "FAQ")],
  h1='Screen startups against<br>your own <span class="split-u">thesis</span>',
  sub="dealgate finds companies, lines up the evidence for and against each of your criteria, and turns your calls into an IC memo draft. The AI does the research. The calls are yours.",
  cta1="Download for Mac", cta2="See a sample",
  fine=["Free and open source", "Mac", "Needs Claude Code on your Claude plan"],
  bar=["Thesis", "Discover", "Evaluate", "IC memo"],
  hero_alt="The evidence matrix for one company: what to read first, then each criterion with evidence for and against",
  how_tag="How it works", how_h="Four steps you<br>already know",
  how_aside="The same order as your deal process. You decide at every step; the AI collects and organises what you decide on.",
  open="Open this in the sample →",
  steps=[
   dict(id="thesis", t="Write your thesis", img="thesis",
        p="Pick the rounds you invest in, the checkpoints that matter at that stage, and your regions. For each checkpoint, write what would count for it and what would count against it.",
        r="Your criteria, in your words. The app suggests wording; it never decides it for you.", link=None),
   dict(id="discover", t="Discover companies", img="landscape",
        p="Name an industry or a problem, and a region. Separate agents search funding records, research output, buyers, registries and people, and return a landscape of who is doing what.",
        r="Companies are cut only by filters you switched on, and the page lists the sources it could not reach.", link=D1 + "landscape.html"),
   dict(id="evaluate", t="Evaluate against your thesis", big=True,
        p="Send companies over from the landscape, or name your own. For every criterion you see the evidence for and against side by side, then make the call: fit, unsure or no-fit.",
        li=["Every claim is graded: independent, self-reported or unverified", "Gaps become questions for your next meeting with the founder",
            "After a first meeting, add the deck and your notes: each claim is checked against public sources"],
        r="The AI never scores or recommends. Where sources disagree, both numbers stay, with what each one counts.",
        figs=[("judge", "Judge one criterion at a time: both sides, then your call."), ("table", "See the whole company: how much evidence each criterion has, and your calls.")],
        link=E1 + "matrix.html"),
   dict(id="memo", t="Get an IC memo draft", img="report",
        p="Your calls become a draft laid out like an investment committee memo: summary, problem, market, team, risks and conditions, with every source linked. Edit any part, then export to Word or PDF.",
        r="The memo only puts your calls into words. Every sentence is checked against its sources before you see it.", link=E1 + "report.html"),
  ],
  inst_tag="Install", inst_h="What you need,<br>then two steps",
  inst_aside="Research runs through Claude Code on your own Mac, under your own Claude plan. No API key, no server, no account with us.",
  prereq=[("Mac", "macOS. Windows is not supported yet.", None, None),
          ("Claude Code", "Installed and signed in with a Claude plan that includes Claude Code. This is what does the research.", "https://claude.com/claude-code", "Get Claude Code →"),
          ("Python 3.8+", "Usually already on your Mac. If not, Terminal offers to install it the first time.", "https://www.python.org/downloads/macos/", "python.org →")],
  steps2=[("Download and unzip", "Download the ZIP below and double-click it in Downloads. You get a folder called <code>dealgate-main</code>."),
          ("Run one line in Terminal", "It checks your setup, runs a quick self-test and opens the app in your browser."),
          ("Write your thesis", "Everything from here happens in the app: your thesis, runs, calls and the memo.")],
  pre='<span class="c"># open Terminal, then paste:</span>\ncd ~/Downloads/dealgate-main\nbash trial.command            <span class="c"># add --phone to use it on your phone too</span>',
  zip="Download ZIP", gh="View on GitHub",
  faq_tag="FAQ", faq_h="Questions",
  faq=[("Do I need to know how to code?", "No. You paste one line into Terminal to start it. After that everything happens in the app, in your browser."),
       ("Will it tell me whether to invest?", "No. It never writes a score, a rank or a recommendation, and the code refuses one if an agent tries. You make each call and set the next step for each company."),
       ("Where does my data go?", "Your theses, calls, notes and uploaded decks stay in the dealgate folder on your Mac. Research runs through Claude Code under your own plan, which sends prompts to Anthropic and reads public web sources."),
       ("What does it cost?", "dealgate is free and open source (Apache 2.0). Research uses your Claude plan's usage, like any other Claude Code session."),
       ("Can I use it on my phone?", "Yes. Start it with <code>--phone</code> and open the private link on your phone, over Tailscale or the same Wi-Fi. Your Mac does the work."),
       ("Does it work in Korean?", "The app and its pages switch between English and Korean, and the memo can be written in either. Sources are always read in the language they were published in."),
       ("Is the sample real?", "No. Every company, figure and source in the sample, and in the screenshots on this page, is invented.")],
  end_h="Screen your next deal", end_p="Free and open source. The calls stay yours.",
  foot_by="by", issues="Report a problem",
 ),
 "ko": dict(
  out="ko/index.html", up="../", sb="../sample/ko/", img="../site/", other="../", other_lang="en", other_name="English",
  canonical="https://joonkiee.github.io/dealgate/ko/", og="og-ko.png",
  title="dealgate · 내 투자 논지로 스타트업을 심사하는 앱",
  desc="dealgate는 초기 투자자를 위한 무료 오픈소스 심사 앱이에요. 회사를 찾고, 내 기준마다 찬반 근거를 정리하고, 내 판정을 IC 메모 초안으로 만들어요.",
  ogdesc="회사를 찾고, 내 투자 논지 기준으로 근거를 정리하고, 판정하면 IC 메모 초안이 나와요. 무료 오픈소스, 내 Mac에서 돌아가요.",
  nav=[("#how", "사용 순서"), ("#install", "설치"), ("#faq", "FAQ")],
  h1='내 <span class="split-u">투자 논지</span>로<br>스타트업을 심사해요',
  sub="회사를 찾고, 내 기준마다 찬반 근거를 정리하고, 내 판정을 IC 메모 초안으로 만들어요. 조사는 AI가 하고, 판정은 내가 해요.",
  cta1="Mac용 내려받기", cta2="예시 보기",
  fine=["무료 오픈소스", "Mac", "Claude 요금제의 Claude Code 필요"],
  bar=["투자 논지", "발굴", "평가", "IC 메모"],
  hero_alt="한 회사의 근거 매트릭스: 먼저 볼 것과 기준별 찬반 근거",
  how_tag="사용 순서", how_h="이미 아는<br>네 단계 그대로",
  how_aside="평소 딜 검토 순서와 같아요. 단계마다 결정은 내가 하고, AI는 결정에 필요한 걸 모아서 정리해요.",
  open="예시에서 열어보기 →",
  steps=[
   dict(id="thesis", t="투자 논지 쓰기", img="thesis",
        p="투자하는 라운드, 그 단계에서 볼 체크포인트, 지역을 골라요. 체크포인트마다 무엇이 찬성 근거이고 무엇이 반대 근거인지 적어요.",
        r="기준은 내 말로 적어요. 앱은 문구를 제안할 뿐, 대신 정하지 않아요.", link=None),
   dict(id="discover", t="회사 발굴", img="landscape",
        p="산업이나 문제, 지역을 정하면 에이전트들이 투자 기록, 연구 성과, 구매처, 등기부, 사람을 각자 찾아요. 결과는 누가 무엇을 하는지 보여주는 회사 지도로 나와요.",
        r="내가 켠 조건으로만 회사를 걸러요. 닿지 못한 출처도 페이지에 적어줘요.", link=D1 + "landscape.html"),
   dict(id="evaluate", t="내 투자 논지로 평가", big=True,
        p="발굴 결과에서 회사를 넘기거나 직접 이름을 넣어요. 기준마다 찬반 근거를 나란히 보고, 적합·불확실·부적합으로 판정해요.",
        li=["주장마다 등급이 붙어요: 독립 확인, 회사 주장, 미확인", "빈칸은 다음 창업자 미팅에서 물어볼 질문이 돼요",
            "첫 미팅 뒤에는 피치덱과 메모를 넣으면, 주장 하나하나를 공개 자료와 대조해요"],
        r="AI는 점수를 매기거나 추천하지 않아요. 출처끼리 숫자가 다르면 둘 다 남기고, 각각 무엇을 센 건지 적어요.",
        figs=[("judge", "기준 하나씩 판정해요. 양쪽 근거를 보고 내가 고르면 돼요."), ("table", "회사 하나를 한눈에. 기준별 근거의 양과 내 판정이 보여요.")],
        link=E1 + "matrix.html"),
   dict(id="memo", t="IC 메모 초안 받기", img="report",
        p="내 판정이 투자심의위원회(IC) 메모 형식의 초안이 돼요. 요약, 문제, 시장, 팀, 리스크, 투자 조건이 들어가고 출처는 모두 링크로 걸려요. 어디든 고친 뒤 Word나 PDF로 내보내요.",
        r="메모는 내 판정을 글로 옮길 뿐이에요. 문장마다 출처와 맞는지 확인한 뒤에 보여줘요.", link=E1 + "report.html"),
  ],
  inst_tag="설치", inst_h="필요한 것 세 가지,<br>그리고 두 단계",
  inst_aside="조사는 내 Mac의 Claude Code가 내 Claude 요금제로 해요. API 키도, 서버도, 따로 가입할 계정도 없어요.",
  prereq=[("Mac", "macOS. Windows는 아직 지원하지 않아요.", None, None),
          ("Claude Code", "Claude Code가 포함된 Claude 요금제로 설치하고 로그인해 둬요. 실제 조사를 하는 부분이에요.", "https://claude.com/claude-code", "Claude Code 받기 →"),
          ("Python 3.8 이상", "대부분 Mac에 이미 있어요. 없으면 처음 실행할 때 터미널이 설치를 안내해요.", "https://www.python.org/downloads/macos/", "python.org →")],
  steps2=[("내려받고 압축 풀기", "아래 ZIP을 받아 다운로드 폴더에서 더블클릭하면 <code>dealgate-main</code> 폴더가 생겨요."),
          ("터미널에 한 줄", "설정을 확인하고, 짧은 자체 테스트를 돌린 뒤 브라우저에서 앱을 열어요."),
          ("투자 논지 쓰기", "그다음부터는 투자 논지, 실행, 판정, 메모까지 모두 앱 화면에서 해요.")],
  pre='<span class="c"># 터미널을 열고 붙여 넣으세요</span>\ncd ~/Downloads/dealgate-main\nbash trial.command            <span class="c"># 휴대폰으로도 쓰려면 --phone</span>',
  zip="ZIP 내려받기", gh="GitHub에서 보기",
  faq_tag="FAQ", faq_h="자주 묻는 질문",
  faq=[("코딩을 몰라도 쓸 수 있나요?", "네. 처음 켤 때 터미널에 한 줄만 붙여 넣으면 돼요. 그다음부터는 모두 브라우저의 앱 화면에서 해요."),
       ("투자할지 말지 알려주나요?", "아니요. 점수, 순위, 추천을 쓰지 않고, 에이전트가 쓰려 하면 코드가 막아요. 판정과 회사별 다음 단계는 내가 정해요."),
       ("내 데이터는 어디로 가나요?", "투자 논지, 판정, 메모, 올린 피치덱은 내 Mac의 dealgate 폴더에 남아요. 조사는 내 요금제의 Claude Code로 하기 때문에 프롬프트가 Anthropic으로 가고, 공개된 웹 자료를 읽어요."),
       ("비용이 드나요?", "dealgate는 무료 오픈소스예요(Apache 2.0). 조사에는 다른 Claude Code 작업처럼 내 Claude 요금제의 사용량이 쓰여요."),
       ("휴대폰으로도 쓸 수 있나요?", "네. <code>--phone</code>으로 켜고 비공개 링크를 휴대폰에서 열어요. Tailscale이나 같은 Wi-Fi로 연결되고, 일은 Mac이 해요."),
       ("영어로도 쓸 수 있나요?", "앱과 결과 페이지는 한국어와 영어를 오가고, 메모도 둘 중 하나로 쓸 수 있어요. 출처는 항상 원래 언어로 읽어요."),
       ("예시는 실제 데이터인가요?", "아니요. 예시와 이 페이지 스크린샷에 나오는 회사, 숫자, 출처는 모두 지어낸 거예요.")],
  end_h="다음 딜을 심사해 보세요", end_p="무료 오픈소스. 판정은 계속 내 것이에요.",
  foot_by="", issues="문제 신고",
 ),
}


def pic(t, name, alt, lazy=True):
    lang = "ko" if t["out"].startswith("ko") else "en"
    return ('<picture><source srcset="%s%s-%s-dark.webp" media="(prefers-color-scheme: dark)">'
            '<img src="%s%s-%s-light.webp" alt="%s" width="1600" height="1000"%s></picture>'
            % (t["img"], name, lang, t["img"], name, lang, alt, ' loading="lazy"' if lazy else ""))


def page(lang):
    t = T[lang]
    nav = "".join('<a href="%s">%s</a>' % x for x in t["nav"])
    bar = '<span class="arrow">→</span>'.join(
        '<a href="#%s"%s><b>%d</b>%s</a>' % (s["id"], ' class="hl"' if s.get("big") else "", i + 1, t["bar"][i])
        for i, s in enumerate(t["steps"]))
    steps = []
    flip = False
    for i, s in enumerate(t["steps"]):
        num = '<span class="snum"><b>%d</b>%s</span>' % (i + 1, t["bar"][i])
        link = '<a class="slink" href="%s%s">%s</a>' % (t["sb"], s["link"], t["open"]) if s.get("link") else ""
        if s.get("big"):
            li = "<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in s["li"])
            figs = "".join('<figure class="sfig">%s<figcaption>%s</figcaption></figure>' % (pic(t, n, c), c) for n, c in s["figs"])
            steps.append('''<div class="step big" id="%s">
        <div class="stxt"><div>%s<h3>%s</h3><p>%s</p></div><div>%s<div class="rule1">%s</div>%s</div></div>
        <div class="figs2">%s</div>
      </div>''' % (s["id"], num, s["t"], s["p"], li, s["r"], link, figs))
        else:
            steps.append('''<div class="step%s" id="%s">
        <div class="stxt">%s<h3>%s</h3><p>%s</p><div class="rule1">%s</div>%s</div>
        <figure class="sfig">%s</figure>
      </div>''' % (" flip" if flip else "", s["id"], num, s["t"], s["p"], s["r"], link, pic(t, s["img"], s["t"])))
            flip = not flip
    prereq = "".join('<div class="pq"><small>%d</small><h3>%s</h3><p>%s</p>%s</div>'
                     % (i + 1, h, p, ('<a href="%s">%s</a>' % (u, l)) if u else "") for i, (h, p, u, l) in enumerate(t["prereq"]))
    steps2 = "".join('<div class="st"><small>/0%d</small><h3>%s</h3><p>%s</p></div>' % (i + 1, h, p) for i, (h, p) in enumerate(t["steps2"]))
    faq = "".join("<details><summary>%s</summary><p>%s</p></details>" % q for q in t["faq"])
    fine = "".join("<span>%s</span>" % x for x in t["fine"])
    up = t["up"]
    return '''<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canonical)s">
<link rel="alternate" hreflang="en" href="https://joonkiee.github.io/dealgate/">
<link rel="alternate" hreflang="ko" href="https://joonkiee.github.io/dealgate/ko/">
<link rel="alternate" hreflang="x-default" href="https://joonkiee.github.io/dealgate/">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0d0f0e" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="dealgate">
<meta property="og:url" content="%(canonical)s">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(ogdesc)s">
<meta property="og:image" content="https://joonkiee.github.io/dealgate/%(og)s">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:,">
<link rel="preload" href="%(up)sfonts/geist-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="%(up)ssite.css">
</head>
<body>

<div class="hero" id="top">
  <div class="w">
    <nav>
      <a class="brand" href="#top" aria-label="dealgate">deal<b>gate</b></a>
      <div class="links">%(nav)s</div>
      <div class="navr">
        <details class="lang"><summary aria-label="Language" title="Language">%(globe)s</summary><div class="langmenu">%(langmenu)s</div></details>
        <a class="btn plain" href="%(gh_url)s">GitHub</a>
      </div>
    </nav>
    <div class="htop">
      <h1>%(h1)s</h1>
      <p class="hsub">%(sub)s</p>
      <div class="hcta">
        <a class="btn dark" href="#install">%(cta1)s%(dl)s</a>
        <a class="btn plain" href="%(sb)s%(e1)smatrix.html">%(cta2)s</a>
      </div>
      <div class="fine">%(fine)s</div>
      <div class="stepbar">%(bar)s</div>
    </div>
    <div class="shot">%(hero)s</div>
  </div>
</div>

<main>
  <section id="how">
    <div class="w">
      <div class="split">
        <div><span class="tag">%(how_tag)s</span><h2>%(how_h)s</h2></div>
        <p class="aside">%(how_aside)s</p>
      </div>
      %(steps)s
    </div>
  </section>

  <section id="install">
    <div class="w">
      <div class="split">
        <div><span class="tag">%(inst_tag)s</span><h2>%(inst_h)s</h2></div>
        <p class="aside">%(inst_aside)s</p>
      </div>
      <div class="prereq">%(prereq)s</div>
      <div class="steps">%(steps2)s</div>
      <div class="hcta" style="justify-content:flex-start"><a class="btn dark" href="%(zip_url)s">%(zip)s%(dl)s</a><a class="btn plain" href="%(gh_url)s">%(gh)s</a></div>
<pre>%(pre)s</pre>
    </div>
  </section>

  <section id="faq">
    <div class="w faq">
      <div><span class="tag">%(faq_tag)s</span><h2>%(faq_h)s</h2></div>
      <div>%(faq)s</div>
    </div>
  </section>
</main>

<div class="end">
  <h2>%(end_h)s</h2>
  <p>%(end_p)s</p>
  <div class="hcta">
    <a class="btn dark" href="%(zip_url)s">%(zip)s%(dl)s</a>
    <a class="btn plain" href="%(sb)s%(e1)smatrix.html">%(cta2)s</a>
  </div>
</div>

<footer>
  <div class="w">
    <span>dealgate · Apache 2.0 · %(foot_by)s <a href="https://github.com/joonkiee">Jun Ki Shin</a></span>
    <span><a href="%(gh_url)s">GitHub</a><span class="sep">·</span><a href="%(gh_url)s/issues">%(issues)s</a><span class="sep">·</span><a href="%(other)s" lang="%(other_lang)s">%(other_name)s</a></span>
  </div>
</footer>
</body>
</html>
''' % dict(t, lang=lang, nav=nav, bar=bar, steps="\n      ".join(steps), prereq=prereq, steps2=steps2, faq=faq, fine=fine,
           globe=GLOBE, dl=DL, gh_url=GH, zip_url=ZIP, e1=E1, hero=pic(t, "matrix", t["hero_alt"], lazy=False),
           langmenu=('<a href="./" lang="en" aria-current="page">English</a><a href="ko/" lang="ko" hreflang="ko">한국어</a>' if lang == "en"
                     else '<a href="../" lang="en" hreflang="en">English</a><a href="./" lang="ko" aria-current="page">한국어</a>'))


for lang in ("en", "ko"):
    with open(os.path.join(DOCS, T[lang]["out"]), "w", encoding="utf-8") as f:
        f.write(page(lang))
    print("wrote", T[lang]["out"])
