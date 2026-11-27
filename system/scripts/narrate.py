#!/usr/bin/env python3
"""narrate.py — the report's prose, written from the person's own calls and marks, and checked.

The person judges in the matrix: a call per cell, and optionally the evidence that drove it
(`drivers`), the gap that would settle an *unsure* (`gap`), whether a *no-fit* is a deal breaker
(`breaker`), which figure to go by where sources disagree (`views`), and two or three key criteria
per company (`stars`). The model only puts those into sentences. It does not judge.

Nothing it writes is shown until `check` passes. Every sentence names the cell it describes and
the refs it rests on, so the code can test it against the record:
  * facts: every ref exists in that cell; every number is in a cited claim; a BLOCKER is never
    stated as established; company-only support is said to be the company's;
  * direction: no positive conclusion on a *no-fit*, no negative conclusion on a *fit* (outside the
    one counter sentence), no certainty on an *unsure*, no lean at all on an uncalled cell;
  * scope: no recommendation, score, rank or next step; key points come only from starred
    criteria, deal breakers only from the person's own marks, conditions only from the gap they
    picked;
  * balance: the strongest piece of evidence against their call that they did not pick gets one
    counter sentence; disagreeing figures are both cited.
A block that fails is written again once with the errors; if it fails again it is left out and the
report shows the evidence instead. A separate review then flags sentences that misstate a call.

    narrate.py packet <evaluate-run-dir> <company>   # what the model is given (debug)
    narrate.py check <evaluate-run-dir> <company> <narrative.json>
"""
import hashlib
import json
import os
import re
import sys

import core
import thesis as T

# The memo's sections that carry prose, and which criteria answer each (by checkpoint id, then by
# A/B/C/D coordinate). report.js reads the resulting map from the page data: one source.
SECTIONS = [
    ("problem", ["PROB"], None), ("solution", ["EDGE"], "B"), ("whynow", ["A1"], "A"),
    ("market", ["MKT"], None), ("comp", ["COMP", "MOAT"], "C"), ("team", ["D1", "D3", "TEAM"], "D"),
    ("traction", ["SIG", "PMF", "DUR"], None), ("model", ["UE", "PROF"], None), ("ask", ["VAL"], None),
    ("exit", ["EXIT"], None), ("other", [], None)]
SUMMARY = ("merits", "risks", "breakers", "conditions")
# memo areas (facts gathered for the memo, no call) and the section each one fills
MEMO_SECTION = {"MPROB": "problem", "MPROD": "solution", "MMKT": "market", "MBIZ": "model",
                "MTEAM": "team", "MCOMP": "comp", "MRND": "ask", "MEXIT": "exit"}
MEMO_LABEL = {"MPROB": ("The problem", "문제"), "MPROD": ("Product", "제품"), "MMKT": ("Market", "시장"),
              "MBIZ": ("Business model", "사업 모델"), "MTEAM": ("Team", "팀"), "MCOMP": ("Competitors", "경쟁사"),
              "MRND": ("Funding and the round", "투자 이력과 라운드"), "MEXIT": ("Exits in the space", "엑시트 사례")}

BANNED = ["투자해야", "투자할 만", "투자 가치가", "투자를 진행", "추천", "권고", "권장", "매력적", "강력히", "놓쳐",
          "유망", "최고의", "탁월", "점수", "순위", "다음 단계", "추가 검토", "보류해야", "패스해야", "투자하지 말",
          "invest in", "should invest", "recommend", "attractive", "compelling", "must-have", "score", "rank",
          "next step", "pass on", "worth investing"]
POS = ["강점", "탄탄", "충분", "입증됐", "입증되었", "입증했", "입증됨", "입증함", "우수", "뛰어나", "뛰어남",
       "경쟁력이 있", "경쟁력 있", "유리", "성공적", "검증됐", "검증되었", "검증했", "검증됨", "검증함", "strong", "proven", "robust", "sufficient",
       "excellent", "validated"]
NEG = ["약점", "부족", "불충분", "취약", "미흡", "실패", "의문", "우려", "입증되지", "검증되지", "근거가 약", "weak",
       "insufficient", "lacking", "unproven", "concern", "doubtful"]
ASSERT = ["확실", "분명", "틀림없", "명백", "반드시", "clearly", "certainly", "definitely",
          "undoubtedly", "obviously"]
SELF_MARK = ["회사 자료", "회사 주장", "자체 주장", "회사에 따르면", "회사가 밝", "회사는", "회사가", "회사 측", "회사 설명",
             "피치덱", "덱 기준", "덱에 따르면", "회사 블로그", "미팅에서", "창업자는", "창업자가", "창업자 설명", "self-reported",
             "according to the company", "the company says", "company's own"]
# the call is shown beside the criterion, so the prose never restates it
RESTATE = ["판정했", "판정함", "판정하였", "판정은", "적합으로", "부적합으로", "불확실로", "we called", "called it"]
# 개조식: a Korean line ends in a noun form, never a plain "-다" sentence
PLAIN_END = re.compile(r"다[.!]?\s*$")
BLOCK_MARK = ["성립 안 됨", "성립하지 않", "확인 안 됨", "not established"]
REF_RE = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")


def section_map(th):
    """criterion id -> memo section id, for every criterion in the thesis."""
    out = {}
    for c in th.get("criteria") or []:
        cp, coord = c.get("from_checkpoint") or c["id"], str(c.get("coordinate") or "")[:1]
        sec = next((s for s, cps, _ in SECTIONS if cp in cps), None) or \
            next((s for s, _, L in SECTIONS if L and L == coord), None) or "other"
        out[c["id"]] = sec
    out.update(MEMO_SECTION)
    return out


def _has(text, words):
    low = text.lower()
    return [w for w in words if w.lower() in low]


def load(run_dir):
    """The run's records, read once (render.py reuses them for every company)."""
    run = core.load_run(run_dir)
    dpath = os.path.join(run_dir, "decider.json")
    return {"th": T.load(run["thesis"]), "ev": core.read_json(os.path.join(run_dir, "evidence.json")),
            "dec": core.read_json(dpath) if os.path.exists(dpath) else {"cells": {}},
            "comps": core.read_json(os.path.join(run_dir, "companies.json"))["companies"]}


def packet(run_dir, slug, rec=None, lang=None):
    """Everything the model may use for one company, and nothing else."""
    rec = rec or load(run_dir)
    th, ev, dec = rec["th"], rec["ev"], rec["dec"]
    comp = next(c for c in rec["comps"] if c["slug"] == slug)
    appl = T.applicable(th, [comp]).get(slug, {}).get("criteria") or [c["id"] for c in th.get("criteria") or []]
    smap, crit = section_map(th), {c["id"]: c for c in th.get("criteria") or []}
    cells = {}
    for cid in appl:
        if cid not in crit:
            continue
        cell = next((c for c in ev.get("cells") or [] if c.get("company") == slug and c.get("criterion") == cid), {})
        v = (dec.get("cells") or {}).get("%s::%s" % (slug, cid)) or {}
        items = [{"ref": it["ref"], "side": side, "claim": it.get("claim", ""), "says": _says(it.get("claim", "")),
                  "grade": it.get("grade"),
                  "source": it.get("source"), "kind": it.get("kind"),
                  "blocker": (it.get("verifier") or {}).get("status") == "blocker",
                  "verifier_note": (it.get("verifier") or {}).get("note") if (it.get("verifier") or {}).get("status") == "check" else None}
                 for side in ("for", "against") for it in cell.get(side) or []]
        cells[cid] = {
            "label": crit[cid].get("label"), "section": smap[cid], "call": v.get("call") or "",
            "note": v.get("note") or "", "drivers": [r for r in v.get("drivers") or [] if r in {i["ref"] for i in items}],
            "gap": v.get("gap") if v.get("call") == "unsure" and isinstance(v.get("gap"), int)
            and v["gap"] < len(cell.get("gaps") or []) and not (cell.get("gaps") or [])[v["gap"]].get("answered_by") else None,
            "breaker": bool(v.get("breaker")) and v.get("call") == "no-fit",
            "items": items,
            "gaps": [{"i": i, "what": g.get("what"), "answered": bool(g.get("answered_by"))}
                     for i, g in enumerate(cell.get("gaps") or [])],
            "conflicts": [{"a": c.get("a"), "b": c.get("b"), "what": c.get("what_each_measures"),
                           "view": ((v.get("views") or {}).get(str(i)) or "both")}
                          for i, c in enumerate(cell.get("conflicts") or [])]}
    lang = lang if lang in ("en", "ko") else core.lang("ui")
    for aid, sec in MEMO_SECTION.items():
        cell = next((c for c in ev.get("cells") or [] if c.get("company") == slug and c.get("criterion") == aid), None)
        if not cell:
            continue
        cells[aid] = {"label": MEMO_LABEL[aid][1 if lang == "ko" else 0], "section": sec, "call": "", "note": "",
                      "facts": True, "drivers": [], "gap": None, "breaker": False,
                      "items": [{"ref": it["ref"], "side": side, "claim": it.get("claim", ""), "says": _says(it.get("claim", "")),
                                 "grade": it.get("grade"), "source": it.get("source"), "kind": it.get("kind"),
                                 "blocker": (it.get("verifier") or {}).get("status") == "blocker",
                  "verifier_note": (it.get("verifier") or {}).get("note") if (it.get("verifier") or {}).get("status") == "check" else None}
                                for side in ("for", "against") for it in cell.get(side) or []],
                      "gaps": [{"i": i, "what": g.get("what"), "answered": bool(g.get("answered_by"))}
                               for i, g in enumerate(cell.get("gaps") or [])],
                      "conflicts": [{"a": c.get("a"), "b": c.get("b"), "what": c.get("what_each_measures"), "view": "both"}
                                    for c in cell.get("conflicts") or []]}
    stars = [c for c in ((dec.get("companies") or {}).get(slug) or {}).get("stars") or [] if c in cells]
    return {"company": {"slug": slug, "name": comp.get("name"), "one_line": comp.get("one_line"), "market": (comp.get("market") or {}).get("definition")},
            "lang": lang, "stars": stars, "cells": cells,
            "sections": {s: [c for c in cells if cells[c]["section"] == s] for s, _, _ in SECTIONS}}


SOURCE_PREFIX = re.compile(r"^\s*[^:：.。]{1,24}[:：]\s+")


def _says(claim):
    """The claim without its source prefix ("피치덱 7쪽: ..."): the source is in the note."""
    out = SOURCE_PREFIX.sub("", claim or "", count=1)
    return out if len(out) > 8 else claim


def basis(pk):
    """A hash of everything the prose rests on: when it changes, the prose is out of date."""
    return hashlib.sha1(json.dumps([pk["stars"], pk["cells"]], sort_keys=True, ensure_ascii=False)
                        .encode("utf-8")).hexdigest()[:12]


def expected_blocks(pk):
    C = pk["cells"]
    out = ["sec:" + s for s, cs in pk["sections"].items() if any(C[c]["items"] or C[c]["call"] for c in cs)]
    if any(C[c]["call"] == "fit" for c in pk["stars"]):
        out.append("sum:merits")
    if any(C[c]["call"] in ("no-fit", "unsure") for c in pk["stars"]):
        out.append("sum:risks")
    if any(v["breaker"] for v in C.values()):
        out.append("sum:breakers")
    if any(v["gap"] is not None for v in C.values()):
        out.append("sum:conditions")
    return out


def _counter_pool(cell):
    """The evidence against the person's call that they did not pick: independent first."""
    side = {"fit": "against", "no-fit": "for"}.get(cell["call"])
    if not side:
        return []
    pool = [i for i in cell["items"] if i["side"] == side and i["ref"] not in cell["drivers"] and not i["blocker"]]
    ind = [i for i in pool if i["grade"] == "independent"]
    return ind or pool


def check(pk, nar):
    """{block id: [error, ...]} for every block that fails, plus '*' for problems with the whole."""
    errs = {}

    def bad(b, msg):
        errs.setdefault(b, []).append(msg)

    blocks = (nar or {}).get("blocks")
    if not isinstance(blocks, dict):
        return {"*": ["the reply must be {\"blocks\": {...}}"]}
    C, want = pk["cells"], expected_blocks(pk)
    for b in want:
        if not blocks.get(b):
            bad(b, "missing: this block must be written")
    for b, sents in blocks.items():
        if b not in want:
            bad(b, "unknown or not needed block %r" % b)
            continue
        if not isinstance(sents, list) or not sents:
            bad(b, "a block is a non-empty list of sentences")
            continue
        sec = b[4:] if b.startswith("sec:") else None
        by_cell = {}
        for n, s in enumerate(sents):
            where = "%s[%d]" % (b, n)
            if not isinstance(s, dict) or not isinstance(s.get("text"), str) or not s["text"].strip():
                bad(b, "%s: each sentence is {text, cell, refs}" % where)
                continue
            text, refs = s["text"], s.get("refs") or []
            body = REF_RE.sub("", text)
            if pk["lang"] == "ko" and PLAIN_END.search(text.strip()):
                bad(b, "%s: write it as a 개조식 line (…함 / …임 / …음 / a noun), not a '-다' sentence" % where)
            hit = _has(text, BANNED) + _has(text, RESTATE)
            if hit:
                bad(b, "%s: no recommendation, score, rank, next step or restated call (%s)" % (where, ", ".join(hit)))
            # an opening line: no cell, no refs, no figures, no lean
            if s.get("frame"):
                if not sec or n != 0:
                    bad(b, "%s: only a section's first line may be an opening line" % where)
                plain0 = text
                for w in NEG + ["불확실"]:
                    plain0 = re.sub(re.escape(w), " ", plain0, flags=re.I)
                lean = _has(plain0, POS) + _has(text, NEG) + _has(plain0, ASSERT)
                if NUM_RE.search(body) or refs or lean:
                    bad(b, "%s: an opening line carries no figures, refs or judgement words (%s)" % (where, ", ".join(lean)))
                continue
            cids = s.get("cells") if isinstance(s.get("cells"), list) else [s.get("cell")]
            if not cids or any(c not in C for c in cids):
                bad(b, "%s: cell(s) %r are not criteria of this company" % (where, cids))
                continue
            if len(cids) > 2 or (len(cids) > 1 and (not sec or len({C[c]["call"] for c in cids}) > 1 or s.get("counter"))):
                bad(b, "%s: one line may join at most two criteria of the same call, in a section" % where)
                continue
            cid = cids[0]
            cell, call = C[cid], C[cid]["call"]
            for c in cids:
                by_cell.setdefault(c, []).append(s)
            for c in cids:
                if sec and C[c]["section"] != sec:
                    bad(b, "%s: %s belongs to section %s, not %s" % (where, c, C[c]["section"], sec))
            items = {i["ref"]: i for c in cids for i in C[c]["items"]}
            unknown = [r for r in refs if r not in items]
            if unknown:
                bad(b, "%s: refs %s are not in %s" % (where, ", ".join(map(str, unknown)), "/".join(cids)))
            cited = [items[r] for r in refs if r in items]
            if not cited and b != "sum:conditions":
                bad(b, "%s: every line rests on at least one ref of its criterion" % where)
            # facts
            pool = " ".join(i["claim"] for i in cited)
            if b == "sum:conditions":
                pool += " " + " ".join(g["what"] or "" for g in cell["gaps"])
            pool = pool.replace(",", "")
            for num in NUM_RE.findall(body):
                if num.replace(",", "") not in pool:
                    bad(b, "%s: the number %s is not in the cited claims" % (where, num))
            if any(i["blocker"] for i in cited) and not _has(text, BLOCK_MARK):
                bad(b, "%s: a BLOCKER ref is cited without saying it is not established" % where)
            if cited and not s.get("counter") and all(i["grade"] == "self-reported" for i in cited) \
                    and not _has(text, SELF_MARK):
                bad(b, "%s: rests only on the company's own material and must say so" % where)
            # direction
            plain = text
            for w in NEG:
                plain = re.sub(re.escape(w), " ", plain, flags=re.I)
            pos, neg = _has(plain, POS), _has(text, NEG)
            sure = _has(re.sub("불확실", " ", text), ASSERT)
            if s.get("counter"):
                if call not in ("fit", "no-fit"):
                    bad(b, "%s: a counter sentence is only for a fit or no-fit call" % where)
                opp = {"fit": "against", "no-fit": "for"}.get(call)
                if opp and any(i["side"] != opp for i in cited):
                    bad(b, "%s: a counter sentence cites only evidence against the call" % where)
            elif call == "no-fit" and pos:
                bad(b, "%s: reads as positive on a cell called not fit (%s)" % (where, ", ".join(pos)))
            elif call == "fit" and neg:
                bad(b, "%s: reads as negative on a cell called fit (%s)" % (where, ", ".join(neg)))
            if call == "unsure" and sure:
                bad(b, "%s: states certainty on a cell called unsure (%s)" % (where, ", ".join(sure)))
            if not call and (pos or neg or sure):
                bad(b, "%s: leans on a cell the person has not called (%s)" % (where, ", ".join(pos + neg + sure)))
            # summary scope
            if b == "sum:merits" and (cid not in pk["stars"] or call != "fit"):
                bad(b, "%s: key points for come only from starred criteria called fit" % where)
            if b == "sum:risks" and (cid not in pk["stars"] or call not in ("no-fit", "unsure")):
                bad(b, "%s: key risks come only from starred criteria called not fit or unsure" % where)
            if b == "sum:breakers" and not cell["breaker"]:
                bad(b, "%s: only the person marks a deal breaker" % where)
            if b == "sum:conditions" and (cell["gap"] is None or s.get("gap") != cell["gap"]):
                bad(b, "%s: a condition is only the gap the person picked on an unsure cell" % where)
        # per cell, within a section: their drivers lead, the strongest unpicked counter is there,
        # disagreeing figures are both cited, an uncalled cell shows both sides
        if sec:
            for cid in pk["sections"].get(sec) or []:
                cell, ss = C[cid], by_cell.get(cid) or []
                if not ss:
                    if cell["call"] or cell["items"]:
                        bad(b, "%s: say what the record holds and the call (or that it is not called)" % cid)
                    continue
                cited = {r for x in ss for r in x.get("refs") or []}
                if cell["drivers"] and not cited & set(cell["drivers"]):
                    bad(b, "%s: lead with the evidence the person picked (%s)" % (cid, ", ".join(cell["drivers"])))
                pool = _counter_pool(cell)
                if pool and not any(x.get("counter") and set(x.get("refs") or []) & {i["ref"] for i in pool}
                                    for x in ss):
                    bad(b, "%s: one counter sentence citing %s is required" % (cid, " or ".join(i["ref"] for i in pool)))
                for cf in cell["conflicts"]:
                    if not {cf["a"], cf["b"]} <= cited:
                        bad(b, "%s: sources disagree; cite both %s and %s" % (cid, cf["a"], cf["b"]))
                if not cell["call"]:
                    sides = {i["side"] for i in cell["items"] if i["ref"] in cited}
                    if {i["side"] for i in cell["items"]} == {"for", "against"} and sides != {"for", "against"}:
                        bad(b, "%s: not called; give both sides" % cid)
    for b in SUMMARY:
        bid = "sum:" + b
        if bid not in want or bid not in blocks or bid in errs:
            continue
        got = {s.get("cell") for s in blocks[bid] if isinstance(s, dict)}
        need = {c for c in C if (b == "merits" and c in pk["stars"] and C[c]["call"] == "fit")
                or (b == "risks" and c in pk["stars"] and C[c]["call"] in ("no-fit", "unsure"))
                or (b == "breakers" and C[c]["breaker"]) or (b == "conditions" and C[c]["gap"] is not None)}
        if need - got:
            bad(bid, "missing cells: %s" % ", ".join(sorted(need - got)))
    return errs


RULES_TEXT = """You put a person's investment calls into memo prose. You do not judge, and you add no fact.
Use ONLY the JSON packet below: no other knowledge, no web, no tools.

%(style)s

Return ONLY JSON: {"blocks": {"<block id>": [<line>, ...]}}
A line is {"text": "...", "cell": "<criterion id>", "refs": ["<ref>", ...]}, plus "counter": true for the
balancing line, or "cells": ["<id>", "<id>"] instead of "cell" to join two criteria that carry the SAME call in
the same section, or {"text": "...", "frame": true} for a section's opening line (no cell, no refs).
Blocks to write: %(blocks)s
- "sec:<section>": the body of that memo section, covering every criterion listed for it in packet.sections that has
  evidence or a call. Usually 3-8 lines; up to 12 where the section carries facts for the memo.
  Cells marked "facts": true hold facts gathered for the memo, with no call: they are the section's substance. Write
  them out concretely (names, figures, dates, prices, who and how many), group related facts in one line, and give
  both sides where both exist, without judging them. Order: an opening line, the facts, then the person's criteria.
  The person's call is printed beside each criterion's name, so do NOT restate it ("적합으로 판정" and the like are
  refused); write WHY it holds, from their note and the evidence, starting with the refs they picked ("drivers").
  The first line may be an opening line ("frame": true) that frames the section in words only.
- "sum:merits": one line per starred criterion called fit. "sum:risks": one per starred criterion called not fit
  or unsure. "sum:breakers": one per criterion the person marked as a deal breaker. "sum:conditions": one per unsure
  criterion with a picked gap: what would need to be seen, from that gap; add "gap": <its i>.

Each item gives "claim" (as recorded, with its source) and "says" (the same without the source prefix). Work from
"says" and put it in your own words; the source goes in the note, never in the text.

Hard rules (a program checks every line; one failure and the block is thrown away):
1. Every line except an opening line cites at least one ref of its criterion (sum:conditions may cite none).
2. Any number in "text" must appear exactly as written in a cited claim. No arithmetic, no rounding, no new figures.
   Do not write refs or note marks inside "text". An opening line has no numbers at all.
3. Never state an item with "blocker": true as fact; if you cite it, say it is not established ("성립 안 됨").
   An item with a "verifier_note" was only partly confirmed: state it as the verifier's note corrects it (e.g. an
   MOU, not an agreement; planned, not running), never in the screener's stronger form.
4. If every ref a line cites is grade "self-reported", the text attributes it to the company
   (e.g. "회사는 ~라고 밝힘", "피치덱 기준", "회사 측 설명으로는", "according to the company").
5. Direction must match the person's call:
   - called "no-fit": none of %(pos)s.  - called "fit": none of %(neg)s.
   - called "unsure": none of %(sure)s.  - not called: none of those three lists; give both sides when both exist.
   An opening line uses none of them.
6. Balance: for a fit or no-fit criterion, if the packet lists evidence on the other side that the person did not
   pick, add exactly one line with "counter": true citing the strongest such item (grade "independent" first).
   Open it with a plain connector (다만 / 반면 / 한편; however / by contrast), never a label like "반대 근거:".
7. Where a criterion has "conflicts", cite both refs; if "view" is "a" or "b" lead with that figure and say the other
   source gives a different one; if "both", give both and what each measures.
8. Never: %(banned)s; never restate the call (%(restate)s). No recommendation, score, rank, overall verdict or next
   step. Do not rank risks.

Packet:
%(packet)s
"""

STYLE_KO = """Write in Korean, 개조식 (bullet style used in Korean investment memos): every line ends in a noun form
(…함 / …임 / …음 / …됨 / a noun), never a "-다" sentence. One point per line, 60 characters or so. Concrete:
who, what, how many, since when. Plain words; no 번역투.
Avoid: "~하는 것으로 보인다/보임", "~에 있어서", "~를 통해", "~라고 할 수 있다", "~적인 측면에서", stacked nouns,
the passive where an active verb works, adjectives of praise or alarm.
Good and bad:
- 나쁨: "창업자-시장 적합은 적합으로 판정했다. 공동창업자 A는 2019–2023년 자카르타의 병원 체인(병원 14곳)에서 IT 책임자로 일했다."
  좋음: "공동창업자 A가 2019–2023년 자카르타 병원 체인(14곳)의 IT 책임자로 일함"
- 나쁨: "반대 근거: 두 창업자 모두 클리닉(1차 의료) 운영 경험은 확인되지 않는다."
  좋음: "다만 두 창업자 모두 1차 클리닉 운영 경험은 확인되지 않음"
- 나쁨: "회사 자료에 따르면 피치덱 7쪽: 클리닉 210곳 사용, 유료 140곳."
  좋음: "회사는 사용 클리닉 210곳, 유료 140곳이라고 밝힘"
- 나쁨: "규제 환경에 있어서 긍정적인 변화가 있는 것으로 보인다."
  좋음 (opening line): "의무화 규정은 나왔으나 시행 시점은 계속 밀리는 상황"
"""

STYLE_EN = """Write in English, short memo bullets: one point per line, active verbs, concrete (who, what, how many,
since when). No adjectives of praise or alarm, no hedging filler ("it appears that", "in terms of").
Good: "Co-founder A ran IT for a 14-hospital chain in Jakarta from 2019 to 2023."
Bad: "Founder-market fit was called a fit as the co-founder seems to have relevant experience."
"""


def prompt(pk, errors=None, only=None):
    p = RULES_TEXT % {"style": STYLE_KO if pk["lang"] == "ko" else STYLE_EN, "restate": ", ".join(RESTATE),
                      "blocks": ", ".join(only or expected_blocks(pk)),
                      "pos": ", ".join(POS), "neg": ", ".join(NEG), "sure": ", ".join(ASSERT),
                      "banned": ", ".join(BANNED), "packet": json.dumps(pk, ensure_ascii=False, indent=1)}
    if errors:
        p += "\nYour previous attempt failed these checks. Rewrite ONLY these blocks and fix every point:\n" + \
            "\n".join("%s: %s" % (b, "; ".join(e)) for b, e in errors.items())
    return p


def review_prompt(pk, blocks):
    calls = {c: {"label": v["label"], "call": v["call"] or "not called", "note": v["note"]} for c, v in pk["cells"].items()}
    lines = [{"block": b, "i": n, "cell": s.get("cell"), "counter": bool(s.get("counter")), "text": s.get("text")}
             for b, ss in blocks.items() for n, s in enumerate(ss)]
    return ("You check prose against a person's own calls. For each sentence, compare it with the call on its cell.\n"
            "Flag a sentence only if it misstates that call: softens a 'no-fit' into something hopeful, hedges a 'fit'\n"
            "into doubt, makes an 'unsure' sound settled, leans on a cell that is not called, or adds a judgement the\n"
            "person did not make (a recommendation, a ranking, an overall verdict, a next step). Sentences marked\n"
            "counter are meant to give the other side; flag them only if they argue against the call instead of\n"
            "stating the evidence.\nReturn ONLY JSON: {\"flags\": [{\"block\": \"...\", \"i\": 0, \"why\": \"...\"}]}\n"
            "Calls: %s\nSentences: %s\n" % (json.dumps(calls, ensure_ascii=False), json.dumps(lines, ensure_ascii=False)))


def parse(text):
    s = str(text or "").strip()
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j < i:
        raise ValueError("no JSON in the reply")
    return json.loads(s[i:j + 1])


def merge(pk, attempts):
    """attempts: the blocks of each try in order. A block is kept from the first try it passed.
    Returns (kept blocks, failed block ids, the last errors per failed block)."""
    keep, last = {}, {}
    for nar in attempts:
        errs = check(pk, nar)
        if "*" not in errs:
            for b, ss in (nar.get("blocks") or {}).items():
                if b not in errs and b not in keep:
                    keep[b] = ss
        last.update(errs)
    failed = [b for b in expected_blocks(pk) if b not in keep]
    return keep, failed, {b: last.get(b) or last.get("*") or [] for b in failed}


def clean_flags(blocks, flags):
    out = []
    for f in flags or []:
        if isinstance(f, dict) and f.get("block") in blocks and isinstance(f.get("i"), int) \
                and 0 <= f["i"] < len(blocks[f["block"]]):
            out.append({"block": f["block"], "i": f["i"], "why": str(f.get("why") or "")[:300]})
    return out


def save(pk, run_dir, keep, failed, errors, flags):
    path = os.path.join(run_dir, "narrative.json")
    data = core.read_json(path) if os.path.exists(path) else {"companies": {}}
    rec = {"at": core.now_iso(), "basis": basis(pk), "lang": pk["lang"], "blocks": keep, "failed": failed,
           "errors": errors, "flags": clean_flags(keep, flags)}
    data.setdefault("companies", {})[pk["company"]["slug"]] = rec
    core.write_json(path, data)
    return rec


def main():
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "packet":
        print(json.dumps(packet(os.path.abspath(a[1]), a[2]), ensure_ascii=False, indent=1))
        return 0
    if len(a) >= 4 and a[0] == "check":
        pk = packet(os.path.abspath(a[1]), a[2])
        errs = check(pk, core.read_json(a[3]))
        print(json.dumps(errs, ensure_ascii=False, indent=1) if errs else "ok")
        return 1 if errs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
