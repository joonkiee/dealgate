#!/usr/bin/env python3
"""Rebuild the synthetic example under system/examples/sample/.

Every company, person, number and source below is invented to show what the pages look like.
Sources point at example.com on purpose. Run:

    python3 system/examples/build_sample.py
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import core  # noqa: E402

ROOT = os.path.join(HERE, "sample")
if os.path.isdir(ROOT):
    shutil.rmtree(ROOT)
os.makedirs(os.path.join(ROOT, "theses"))
core.set_root(ROOT)
core.write_json(core.CONFIG_PATH, {
    "decider": {"name": "예시 심사역", "role": "Partner"},
    "language": {"conversation": "ko", "artifacts": "ko", "briefs": "en", "ui": "ko"},
    "default_thesis": "seed-series-a",
    "_provenance": {"reviewed": ["decider", "language"]},
})
core.reset_cache()

import discover  # noqa: E402
import evaluate  # noqa: E402
import thesis as T  # noqa: E402

X = "https://example.com/sample/"


# ── thesis: picked on the simple screen, a few lines rewritten, confirmed ─────────────
th = T.from_rounds("seed-series-a", ["seed", "series-a"],
                   core.read_json(os.path.join(core._CODE_ROOT, "theses", "default.json")), "ko")
th["regions"] = {"SG": True, "ID": True}
for f in th["hard_filters"]:
    if f["kind"] == "stage":
        f["enabled"] = True
    if f.get("id") == "pre-id":
        f["enabled"] = True
crit = {c["id"]: c for c in th["criteria"]}
crit["D1"]["evidence_for"] = "창업자가 병원·클리닉 운영이나 의료 IT 현장에서 3년 이상 일했고, 그때 본 문제를 구체적으로 설명한다."
crit["SIG"]["evidence_against"] = "파일럿이 모두 무상이고, 유료 전환 조건이 정해진 곳이 없다."
th["_provenance"]["reviewed"] = ["hard_filters", "hunt", "criteria"]
T.save(th)


# ── discover: wide, six lanes, Singapore + Indonesia, started from a problem ─────────
rid_d, dpath = discover.create_run("seed-series-a", ["Biotech & healthcare"], ["Singapore", "Indonesia"],
                                   depth="wide", problem="동남아 1·2차 의료기관의 진료 기록이 아직 종이와 엑셀에 있다")
os.makedirs(os.path.join(dpath, "work"))


def co(slug, name, one, region, what, why, team, stage, layer, detail, traction=(), links=()):
    return {"slug": slug, "name": name, "one_line": one, "region": region, "what_they_do": what,
            "why_now": why, "team": team, "stage": stage, "found_via": {"layer": layer, "detail": detail},
            "traction": list(traction), "links": list(links)}


rekam = co("rekam-health", "Rekam Health", "인도네시아 1차 클리닉용 전자의무기록(EMR)과 청구 소프트웨어", "Indonesia",
           "종이 차트를 쓰는 소규모 클리닉에 모바일 EMR을 제공하고, 국민건강보험(BPJS) 청구 서류를 자동으로 만든다.",
           "2024년 보건부의 SATUSEHAT 연동 의무화로 클리닉이 전자 기록을 갖춰야 한다.",
           "공동창업자 2명: 전 대형 병원 체인 IT 책임자, 전 핀테크 엔지니어링 리드.",
           {"last_completed": "Pre-seed", "date": "2025-06", "raising": "Seed"}, "L4", "보건부 SATUSEHAT 연동 인증 목록",
           [{"claim": "연동 인증을 받은 EMR 공급사 목록에 올라 있음", "kind": "other", "grade": "independent", "source": X + "satusehat-list"},
            {"claim": "클리닉 120곳이 사용 중이라고 회사 블로그에 게시", "kind": "paying", "grade": "self-reported", "source": X + "rekam-blog"}],
           [X + "rekam-site", X + "rekam-demo-video"])
sora = co("sora-diagnostics", "Sora Diagnostics", "흉부 X선 판독 우선순위를 정하는 AI 소프트웨어", "Singapore",
          "판독 대기열에서 이상 소견 가능성이 높은 영상을 먼저 올려 영상의학과의 판독 시간을 줄인다.",
          "싱가포르 보건과학청(HSA)이 2024년 AI 의료기기 심사 지침을 정비했다.",
          "창업자: 대학병원 영상의학과 전문의, 국립대 컴퓨터비전 연구실 출신 CTO.",
          {"last_completed": "Seed", "date": "2024-11", "raising": "Series A"}, "L4", "A*STAR 기술이전 공고")
L = {
    "money": [dict(rekam, found_via={"layer": "L4", "detail": "Komdigi 디지털 헬스 지원 사업 선정 목록"}),
              dict(sora, found_via={"layer": "L4", "detail": "Startup SG Tech 지원금 수혜 목록"}),
              co("klinika", "Klinika", "클리닉 예약·대기 관리 앱", "Indonesia", "환자가 앱으로 대기 순서를 받고, 클리닉은 일정을 관리한다.",
                 "", "창업자 1명: 전 차량호출 플랫폼 PM.", {"last_completed": "Seed"}, "L4", "Antler Indonesia 기수")],
    "tech": [dict(sora, found_via={"layer": "L4", "detail": "A*STAR 기술이전 공고"}),
             co("lumen-path", "Lumen Pathology", "디지털 병리 슬라이드 분석", "Singapore",
                "병리 슬라이드 이미지를 분석해 암 조직 영역을 표시한다.", "", "창업자: 국립대 의생명공학 박사 2명.",
                {"last_completed": "Pre-seed"}, "L4", "IPOS 특허 출원인 목록")],
    "demand": [dict(rekam, found_via={"layer": "L4", "detail": "BPJS 청구 연동 공급사 공고"}),
               co("medsupply", "MedSupply ID", "클리닉 의약품 공동구매 플랫폼", "Indonesia",
                  "클리닉 여러 곳의 의약품 주문을 묶어 유통사와 단가를 협상한다.", "", "창업자: 전 제약 유통 영업 총괄.",
                  {"last_completed": "Seed", "raising": "Series A"}, "L2", "구글플레이 의료 카테고리 순위")],
    "entity": [co("carebridge", "CareBridge Asia", "의료 데이터 국가 간 이전 동의 관리", "Singapore",
                  "환자 동의를 기록하고, 국가별 개인정보 규정에 맞춰 의료 데이터 이전을 관리한다.", "", "창업자: 전 MAS 규제 담당 변호사.",
                  {"last_completed": "Pre-seed"}, "L4", "ACRA 신규 법인 등록 (2025년 9월)")],
    "people": [dict(sora, found_via={"layer": "L2", "detail": "MyCareersFuture 의료영상 엔지니어 채용 급증"})],
    "offframe": [co("tenun-care", "Tenun Care", "농촌 지역 방문 간호사 일정·기록 앱", "Indonesia",
                    "지방 보건소 간호사의 방문 일정과 기록을 오프라인에서도 관리한다.", "",
                    "창업자: 전 NGO 공중보건 프로그램 매니저.", {"last_completed": "Grant only"}, "L3", "현지 지역 신문 기사")],
}
CH = {
    "money": [("Startup SG Tech 지원금 수혜 목록", "L4", "Singapore", "swept"), ("Komdigi 디지털 헬스 지원 사업", "L4", "Indonesia", "partial")],
    "tech": [("A*STAR 기술이전 공고", "L4", "Singapore", "swept"), ("IPOS 특허 검색", "L4", "Singapore", "partial")],
    "demand": [("BPJS 연동 공급사 공고", "L4", "Indonesia", "swept"), ("앱 순위 (의료 카테고리)", "L2", "Indonesia", "swept")],
    "entity": [("ACRA BizFile+", "L4", "Singapore", "unreachable"), ("AHU Online", "L4", "Indonesia", "unreachable")],
    "people": [("MyCareersFuture", "L2", "Singapore", "swept"), ("LinkedIn 창업자 이동", "L2", "Indonesia", "partial")],
    "offframe": [("현지 언론 (Katadata, DailySocial)", "L3", "Indonesia", "swept")],
}
cuts = {"money": [{"name": "Halo Klinik", "filter_id": "stage", "reason": "마지막 완료 라운드가 Series C (2025-03)", "source": X + "halo-round"}]}
for lane, comps in L.items():
    core.write_json(discover.lane_file(dpath, lane), {
        "companies": comps,
        "channels": [{"name": n, "layer": ly, "region": rg, "status": stt} for n, ly, rg, stt in CH[lane]],
        "seen": 6 * len(comps) + 4, "cuts": cuts.get(lane, []),
        "notes": "ACRA·AHU 상세는 로그인이 필요해 사람이 확인해야 함" if lane == "entity" else ""})
core.write_json(os.path.join(dpath, "work", "segments.json"), {
    "rekam-health": "클리닉 진료기록·청구", "klinika": "클리닉 예약·운영", "tenun-care": "방문 간호·지역 보건",
    "sora-diagnostics": "진단 영상 AI", "lumen-path": "진단 영상 AI", "medsupply": "의약품 유통",
    "carebridge": "의료 데이터 이전·동의"})
discover.merge(dpath)


class _A:
    run = rid_d


discover.cmd_close(_A)


# ── evaluate 1: research only, two companies sent from the landscape ─────────────────
comps = core.read_json(os.path.join(dpath, "companies.json"))["companies"]
MKT = {"rekam-health": "인도네시아 1차 클리닉용 진료기록·청구 소프트웨어",
       "sora-diagnostics": "싱가포르 병원 영상의학과용 판독 우선순위 소프트웨어"}
picked = [dict(c, origin={"discover_run": rid_d}, market={"definition": MKT[c["slug"]], "confirmed_by": "the person"})
          for c in comps if c["slug"] in MKT]
rid_e = evaluate.create_run(picked, "seed-series-a", origin=rid_d)
epath = core.run_dir("evaluate", rid_e)


def it(ref, claim, grade, src, date="", **kw):
    d = {"ref": ref, "claim": claim, "grade": grade, "source": X + src}
    if date:
        d["date"] = date
    d.update(kw)
    return d


def cell(co_, cr, f=(), a=(), gaps=(), conflicts=()):
    return {"company": co_, "criterion": cr, "for": list(f), "against": list(a), "gaps": list(gaps),
            "conflicts": list(conflicts), "decider": None}


R, S_ = "rekam-health", "sora-diagnostics"
cells = [
    cell(R, "D1", [it("D1-1", "공동창업자 A는 2019–2023년 자카르타의 병원 체인(병원 14곳)에서 IT 책임자로 일했다.", "independent", "rekam-founder-profile", "2023")],
         [it("D1-2", "두 창업자 모두 클리닉(1차 의료) 운영 경험은 확인되지 않는다. 병원 체인과 소규모 클리닉은 구매 방식이 다르다.", "independent", "rekam-team-page")]),
    cell(R, "A1", [it("A1-1", "보건부 규정(2024)으로 모든 의료기관이 SATUSEHAT 플랫폼에 진료 기록을 전송해야 한다.", "independent", "moh-regulation", "2024-01")],
         [it("A1-2", "의무화 시한이 두 차례 연기됐고, 현재 소규모 클리닉에 대한 제재 규정은 없다.", "independent", "news-deadline-delay", "2025-08")]),
    cell(R, "SIG", [it("SIG-1", "회사 블로그: 클리닉 120곳이 사용 중이며 월 구독료는 IDR 350,000(약 USD 22).", "self-reported", "rekam-blog", "2025-10")],
         [it("SIG-2", "보건부 연동 인증 목록상 Rekam과 연결된 시설은 48곳이다.", "independent", "satusehat-list", "2025-10")], gaps=[{"what": "120곳 중 유료 고객 수와 해지율", "why": "not published", "ask": "120곳 중 지금 돈을 내는 곳은 몇 곳이고, 최근 6개월 해지율은 얼마인가요?"}],
         conflicts=[{"a": "SIG-1", "b": "SIG-2", "what_each_measures": "SIG-1은 회사가 말한 사용 클리닉 수, SIG-2는 연동 인증 목록에 있는 연결 시설 수(48곳)"}]),
    cell(R, "COMP", [it("COMP-1", "경쟁 EMR 3곳은 병원용이며 월 USD 150 이상 요금제만 있다.", "independent", "competitor-pricing", "2025")],
         [it("COMP-2", "정부가 무료 기본 EMR 앱을 2025년 말 배포할 계획이라고 발표했다.", "independent", "gov-free-emr", "2025-09"),
          it("COMP-3", "대형 플랫폼 기업이 클리닉 EMR을 무료로 제공하고 있다는 보도.", "unverified", "rumor-article",
             verifier={"status": "blocker", "note": "기사 원문에서 해당 내용을 찾을 수 없음"})]),
    cell(R, "D3", [], [], gaps=[{"what": "팀이 남들과 다르게 보는 점", "why": "not published", "ask": "다른 EMR 회사들이 클리닉 시장을 놓치고 있는 이유를 어떻게 보시나요?"}]),
    cell(S_, "D1", [it("D1-1", "CEO는 대학병원 영상의학과 전문의로 10년 근무했다.", "independent", "sora-ceo-profile")], []),
    cell(S_, "PMF", [it("PMF-1", "보도자료: 병원 3곳과 상용 계약, 연간 반복 매출 USD 1.2M.", "self-reported", "sora-press", "2025-07")],
         [it("PMF-2", "공공 조달 기록에서 확인되는 계약은 1건(파일럿, USD 80,000)뿐이다.", "independent", "gebiz-record", "2025-03")],
         gaps=[{"what": "계약별 갱신 여부", "why": "human-only: login", "ask": "첫 계약 병원은 갱신했나요? 갱신 조건이 바뀌었나요?"}]),
    cell(S_, "MOAT", [it("MOAT-1", "병원별 판독 데이터로 모델을 재학습하는 계약 조항이 있다고 회사가 설명.", "self-reported", "sora-blog")],
         [it("MOAT-2", "같은 기능의 상용 제품이 이미 HSA 등록을 마쳤다 (경쟁사 2곳).", "independent", "hsa-register")]),
    cell(S_, "EDGE", [it("EDGE-2", "회사 소개 페이지: 판독 대기시간을 30% 이상 줄인다.", "self-reported", "sora-site", "2025"),
                      it("EDGE-1", "독립 연구(2025)에서 판독 대기시간 31% 단축 결과.", "independent", "journal-study", "2025",
                         confirms=["EDGE-2"])], []),
]
core.write_json(os.path.join(epath, "evidence.json"), {"cells": cells, "filters": [
    {"company": R, "filter_id": "stage", "status": "met", "note": "지금 받는 라운드: Seed"},
    {"company": S_, "filter_id": "stage", "status": "met", "note": "지금 받는 라운드: Series A"},
    {"company": R, "filter_id": "pre-id", "status": "unknown", "note": "업종이 외국인 투자 제한 목록에 있는지 확인 필요"}]})
os.makedirs(os.path.join(epath, "work"), exist_ok=True)
core.write_json(os.path.join(epath, "work", "persona-skeptic.json"), {"cells": [
    {"company": R, "criterion": "SIG", "lean": "no-fit", "refs": ["SIG-1"],
     "why": "근거가 회사 블로그 하나뿐이고, 인증 목록상 연결 시설은 48곳이다. 이 반론이 깨지려면 유료 클리닉 수와 해지율이 회사 밖 자료로 확인돼야 한다."},
    {"company": S_, "criterion": "PMF", "lean": "unsure", "refs": ["PMF-1", "PMF-2"],
     "why": "공개 기록으로 보이는 건 파일럿 1건이다. 상용 계약 3건이 사실이면 이 반론은 약해진다."}]})
core.write_json(os.path.join(epath, "work", "persona-gurley.json"), {"cells": [
    {"company": R, "criterion": "SIG", "lean": "unsure", "refs": ["SIG-1"],
     "why": "월 22달러 구독이면 고객 획득 비용을 얼마나 써야 하는지가 핵심이다. 해지율 없이 판단하기 어렵다."}]})


class _E:
    run = rid_e


evaluate.cmd_close(_E)
evaluate.cmd_personas(_E)
core.write_json(os.path.join(epath, "decider.json"), {
    "run": rid_e,
    "cells": {"rekam-health::D1": {"call": "fit", "note": "병원 IT 경력은 충분. 클리닉 영업은 확인 필요.", "drivers": ["D1-1"], "at": "2026-11-06T09:10:00Z"},
              "rekam-health::A1": {"call": "unsure", "note": "규제 시한 연기가 반복됨.", "gap": 0, "at": "2026-11-06T09:11:00Z"},
              "rekam-health::SIG": {"call": "no-fit", "note": "숫자가 회사 주장뿐. 유료 전환 근거 없음.", "breaker": True, "at": "2026-11-06T09:12:00Z"},
              "sora-diagnostics::EDGE": {"call": "fit", "note": "독립 연구 결과가 있음.", "at": "2026-11-06T09:15:00Z"}},
    "companies": {"rekam-health": {"next": "dig", "note": "유료 클리닉 수와 해지율 받기", "stars": ["D1", "SIG"],
                                   "thesis": "보건부 연동 의무화로 인도네시아 소규모 클리닉이 처음으로 EMR을 사야 하는 시점이다. 병원 IT 출신 창업자가 청구까지 묶은 제품으로 먼저 자리 잡으면 BPJS 청구 데이터가 쌓이며 전환 비용이 생긴다. 이게 맞으려면 120곳 중 상당수가 실제로 돈을 내고 있어야 한다.",
                                   "at": "2026-11-06T09:20:00Z"},
                  "sora-diagnostics": {"next": "hold", "note": "갱신 여부 확인 후 다시",
                                       "thesis": "판독 대기열 우선순위는 병원이 바로 체감하는 문제이고, 독립 연구 결과가 있다. 다만 파일럿이 계약 갱신으로 이어지는지 아직 모른다.",
                                       "at": "2026-11-06T09:21:00Z"}},
    "history": [], "by": "예시 심사역"})
import render  # noqa: E402
render.render_matrix(epath)


# ── evaluate 2: after a first contact with Rekam Health (deck + call notes) ──────────
mco = evaluate.companies_from_names(["Rekam Health | Seed"])
mco[0]["market"] = {"definition": MKT["rekam-health"], "confirmed_by": "the person"}
rid_m = evaluate.create_run(mco, "seed-series-a", basis="materials",
                            deal={"round": "Seed", "valuation": "프리머니 USD 10M"})
mpath = core.run_dir("evaluate", rid_m)
evaluate.attach(mpath, [("Rekam_Seed_Deck.pdf", b"%PDF-1.4 sample")],
                "클리닉 210곳 사용, 이 중 유료 140곳이라고 함. 월 해지율 2%라고 함. 시드 USD 2.5M 모집 중.")
rk = "rekam-health"
mcells = [
    cell(rk, "SIG", [it("SIG-1", "피치덱 7쪽: 클리닉 210곳 사용, 유료 140곳.", "self-reported", "x", source="input:Rekam_Seed_Deck.pdf p.7"),
                     it("SIG-2", "미팅 메모: 월 해지율 2%.", "self-reported", "x", source="input:meeting-notes.md")],
         [], gaps=[{"what": "유료 140곳의 독립 확인", "why": "not published", "ask": "유료 클리닉 목록 일부와 청구 내역을 볼 수 있을까요?"}],
         conflicts=[{"a": "SIG-1", "b": "SIG-3", "what_each_measures": "SIG-1은 피치덱의 사용 클리닉 수(210), SIG-3은 공개 연동 인증 목록의 연결 시설 수(48)"}]),
    cell(rk, "D1", [it("D1-1", "공동창업자 A의 병원 체인 IT 책임자 경력이 공개 프로필과 일치한다.", "independent", "rekam-founder-profile")],
         [it("D1-2", "피치덱 3쪽: 공동창업자 B가 클리닉을 5년 운영했다. 공개 자료에서는 확인되지 않는다.", "self-reported", "x", source="input:Rekam_Seed_Deck.pdf p.3")]),
    cell(rk, "A1", [it("A1-1", "피치덱 5쪽: 모든 의료기관은 SATUSEHAT에 진료 기록을 전송해야 한다.", "self-reported", "x", source="input:Rekam_Seed_Deck.pdf p.5"),
                    it("A1-2", "보건부 규정(2024)으로 모든 의료기관의 SATUSEHAT 전송이 의무화됐다.", "independent", "moh-regulation", "2024-01",
                       confirms=["A1-1"])],
         [it("A1-3", "의무화 시한이 두 차례 연기됐고, 소규모 클리닉 제재 규정은 아직 없다.", "independent", "news-deadline-delay", "2025-08")]),
    # diligence checks: from the deck and public records, beside the thesis; no call is made on them
    cell(rk, "REG", [it("REG-1", "피치덱 9쪽: 보건부 전자의무기록 시스템으로 등록돼 있다.", "self-reported", "x", source="input:Rekam_Seed_Deck.pdf p.9"),
                     it("REG-2", "보건부 전자의무기록 공급자 등록 목록에 Rekam이 있다(2025-06 등록).", "independent", "moh-emr-register", "2025-06",
                        confirms=["REG-1"])], [],
         gaps=[{"what": "개인 의료정보 처리에 필요한 데이터 보호 인증 여부", "why": "not published", "source_hint": "Kominfo PSE 등록부",
                "ask": "개인 의료정보 처리에 필요한 등록이나 인증을 받았나요? 받았다면 언제, 어떤 범위인가요?"}]),
    cell(rk, "CAP", [it("CAP-1", "피치덱 14쪽: 창업자 지분 82%, 엔젤 투자자 3명.", "self-reported", "x", source="input:Rekam_Seed_Deck.pdf p.14")], [],
         gaps=[{"what": "최신 캡테이블 원본과 전환사채·SAFE 유무", "why": "not published",
                "ask": "최신 캡테이블 원본을 공유해 주실 수 있나요? 전환사채나 SAFE가 있다면 조건도 함께요."}]),
    cell(rk, "LEG", [it("LEG-1", "PT Rekam Sehat Indonesia, 2022년 설립, 법무부 법인 등록부에 등재.", "independent", "ahu-register", "2022")], [],
         gaps=[{"what": "싱가포르 지주회사 설립 여부", "why": "not published", "ask": "투자를 받을 법인은 인도네시아 법인인가요, 싱가포르 지주회사인가요?"}]),
]
for c in mcells:
    for side in ("for", "against"):
        for i in c[side]:
            if i["source"] == X + "x":
                i["source"] = ""
mcells[0]["for"].append(it("SIG-3", "보건부 연동 인증 목록상 Rekam과 연결된 시설은 48곳.", "independent", "satusehat-list", "2025-10"))
for c in mcells:
    for side in ("for", "against"):
        c[side] = [i for i in c[side] if i["source"]]
UPSIDE = {"company": rk, "claim": "피치덱 12쪽: 인도네시아 클리닉 6만 곳의 기본 진료·청구 시스템이 되겠다.",
          "source": "input:Rekam_Seed_Deck.pdf p.12", "grade": "self-reported",
          "conditions": [{"what": "사용 중인 클리닉의 다수가 유료로 전환한다", "refs": ["SIG-1", "SIG-3"]},
                         {"what": "연동 의무가 소규모 클리닉에도 실제로 적용된다", "refs": ["A1-1", "A1-3"]},
                         {"what": "창업팀이 클리닉 영업을 해낼 경험을 갖췄다", "refs": ["D1-1", "D1-2"]}]}
core.write_json(os.path.join(mpath, "evidence.json"), {"cells": mcells, "filters": [], "upside": [UPSIDE]})


class _M:
    run = rid_m


evaluate.cmd_close(_M)
# the person's calls after the first pass, then a second meeting adds material
core.write_json(os.path.join(mpath, "decider.json"), {
    "run": rid_m, "by": "예시 심사역", "history": [], "companies": {},
    "cells": {"rekam-health::SIG": {"call": "unsure", "note": "덱과 인증 목록 숫자가 너무 다름.", "at": "2026-11-07T10:00:00Z"},
              "rekam-health::A1": {"call": "fit", "note": "규정은 확인됨. 시한 연기는 감안.", "at": "2026-11-07T10:02:00Z"}}})
evaluate.add_material(mpath, [], "두 번째 미팅: 유료 클리닉 30곳 목록과 2025년 10월 청구 내역을 받음. 나머지 110곳은 다음 주에 보내주기로 함.")
ev = core.read_json(os.path.join(mpath, "evidence.json"))
for c in ev["cells"]:
    if c["criterion"] == "SIG":
        c["for"].append(it("SIG-4", "두 번째 미팅 메모: 유료 클리닉 30곳 목록과 2025년 10월 청구 내역을 받았다.", "self-reported", "x",
                           source="input:meeting-notes-2.md"))
        c["gaps"][0]["answered_by"] = "SIG-4"
core.write_json(os.path.join(mpath, "evidence.json"), ev)
evaluate.cmd_close(_M)
# an English reading of the sample (it is written in Korean), so the pages read in either language
import subprocess  # noqa: E402
_tr = core.read_json(os.path.join(HERE, "sample-i18n", "en.json"))
for _kind, _rid, _view in (("discover", rid_d, "landscape"), ("evaluate", rid_e, "matrix"), ("evaluate", rid_m, "matrix")):
    _rd = os.path.join(ROOT, "runs", _kind, _rid)
    core.write_json(os.path.join(_rd, "work", "i18n", "en.json"), {"lang": "en", "strings": _tr["strings"]})
    subprocess.check_call([sys.executable, os.path.join(HERE, "..", "scripts", "render.py"), _view, _rd],
                          env=dict(os.environ, DEALGATE_ROOT=ROOT), stdout=subprocess.DEVNULL)
print("sample rebuilt:", rid_d, rid_e, rid_m)
