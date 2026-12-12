"""수능 꼴 실전 모의고사 자료의 공통 검사(국어·수학·한국사·통합사회·통합과학). 영어는 영어 검사기가 본다.

사용법: python scripts/suneung/check_mock.py <과목> <자료.json>
보는 것: 문항 번호(1부터 이어서), 발문 꼴(맨 위 조각은 사전), 선지 다섯, 정답 꼴, 과목 배점 값(2028 수능 체제),
발문에 적은 배점 = score(발문 줄에만, 국어·한국사는 [3점]만), 정답 번호 고르게(번호마다 차이 1 이내),
ㄱ·ㄴ·ㄷ 해설 판정 ↔ 정답 선지(같은 보기 묶음의 선지 둘, 보기에 없는 글자도), 오답 풀이(why)가 정답 아닌 선지를 모두 다루는지, 쓸 수 없는 태그·$ 짝,
자료 표 칸 수, 발문 조각 꼴(문제지에 찍히지 않는 칸은 틀림), 국어 세트(지문 조각 꼴·세트 머리). 하나라도 어긋나면 "틀림" 줄을 보이고 끝내기 번호 1.
"알림" 줄은 멈추지 않고 다시 볼 곳만 알린다("틀림"이 없을 때만): 수능 차례(보기 수 → ㄱㄴㄷ 차례)가 아닌 ㄱ·ㄴ·ㄷ 선지, 꼴이 틀리거나 고르기 문항이 아닌데 적은 key,
핵심 보기("key": ["ㄱ"], 그 문항이 묻는 개념을 판단하는 보기)를 판단하지 않아도 답이 정해지는 선지 짝(12-12 검토에서 거듭 나온 지적).
잘못된 자료에서도 예외로 멈추지 않고 어느 문항이 왜 틀렸는지 보인다.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

CIRCLED = "①②③④⑤"
SCORES = {          # 2028학년도 수능 체제(평가원 2028 예시문항 안내)
    "국어": (2, 3), "수학": (2, 3, 4), "한국사": (2, 3), "통합사회": (1.5, 2, 2.5), "통합과학": (1.5, 2, 2.5)}
MARK_ALL = ("수학", "통합사회", "통합과학")              # 모든 문항에 배점 표시(국어·한국사는 [3점]만)
POINTS = re.compile(r"\[(\d(?:\.5)?)점\]")
BOGI_LINE = re.compile(r"^([ㄱ-ㅎ])\.\s")
VERDICT = re.compile(r"\((옳음|옳지 않음)\)\s*$")
TAG = re.compile(r"<(?!/?u>)[a-zA-Z/][^>]*>")          # <u>…</u> 밑줄만 쓴다
MATH = re.compile(r"\$[^$]*\$")                          # 수식 속 0<x<2 의 부등호는 태그로 보지 않는다
LETTERS = re.compile(r"[ㄱ-ㅎ]")
PASSAGE_KEYS = {"label", "verse", "t", "mark", "talk", "gap", "src", "note"}
PASSAGE_MAIN = {"label", "verse", "t", "talk", "gap", "src", "note"}   # 지문 조각마다 이 가운데 꼭 하나
SET_NO = re.compile(r"^\s*\[\d")
STEM_MAIN = ("eq", "t", "img", "scene", "frame", "fig", "grid", "box", "bogi", "pair", "talk")   # 발문 조각마다 이 가운데 꼭 하나(조판기가 찍는 차례)
STEM_EXTRA = {"grid": {"note"}, "pair": {"caps"}, "img": {"w", "cap", "credit"},                  # 함께 찍히는 덧칸
              "frame": {"title", "sub", "head", "tabs", "on", "body"}}
FACES = ("teacher", "boy", "girl", "man", "woman", "oldman", "oldwoman")   # 인물 그림(assets/clipart, OpenMoji)
FRAMES = ("news", "screen", "card")                                      # 자료 틀: 가상 신문, 웹 화면(탭), 탐구 카드
FRAME_KEYS = {"news": {"title", "sub", "head"}, "screen": {"title", "tabs", "on"}, "card": {"title"}}   # 틀 종류마다 조판기가 찍는 칸(+body)
PHOTO = re.compile(r"^(?![\\/])(?!.*\.\.)[^:*?\"<>|\r\n]+\.(jpe?g|png)\Z", re.IGNORECASE)   # 자료 json 폴더 기준 상대 경로
GRID_KEYS = {"rows", "cols", "head", "px"}
CC_WORD = re.compile(r"\bCC\b", re.IGNORECASE)
CC_LICENSE = re.compile(r"\bCC[ -](BY(?:-(?:SA|NC|ND))*)[ -](\d\.\d)(?: (KR))?\b", re.IGNORECASE)   # 해설지 '자료 출처'의 사용권 주소
SHORT = re.compile(r"[0-9]{1,3}")


def items_of(data: dict, subject: str) -> list[dict]:
    """문항 목록. 국어는 세트(sets)를 차례로 편다. 꼴이 틀린 곳은 건너뛰고(검사가 따로 알린다) 사전만 돌려준다."""
    if subject == "국어":
        found = [it for s in listed_raw(data.get("sets")) if isinstance(s, dict) for it in listed_raw(s.get("items"))]
    else:
        found = listed_raw(data.get("items"))
    return [it for it in found if isinstance(it, dict)]


def texts(parts: list) -> list[str]:
    """발문 조각 속 모든 글 줄(상자·보기·나란히 자료 안까지)."""
    out: list[str] = []
    for x in parts or []:
        if isinstance(x, str):
            out.append(x)
            continue
        if not isinstance(x, dict):
            continue
        if "t" in x:
            out.append(str(x["t"]))
        out += [str(x[k]) for k in ("cap", "title", "sub", "head") if isinstance(x.get(k), str)]
        out += [str(s) for s in listed_raw(x.get("tabs"))]
        for r in listed_raw(x.get("scene")):
            if isinstance(r, dict):
                out += [str(r[k]) for k in ("name", "say") if k in r]
        for key in ("box", "bogi", "body"):
            out += texts(listed_raw(x.get(key)))
        for side in listed_raw(x.get("pair")):
            out += texts(listed_raw(side))
        out += [str(c) for c in listed_raw(x.get("caps"))]                       # (가)(나) 제목도 찍힌다
        out += [str(s) for r in listed_raw(x.get("talk")) if isinstance(r, (list, tuple)) for s in r]   # 화자 이름과 말
        if isinstance(x.get("grid"), dict):
            out += [str(c) for row in listed_raw(x["grid"].get("rows")) if isinstance(row, list) for c in row]
        if x.get("note"):
            out.append(str(x["note"]))
    return out


def check_parts(parts, where: str = "발문") -> list[str]:
    """발문 조각 꼴: 조각마다 찍히는 칸 하나(덧칸은 STEM_EXTRA: grid의 note, pair의 caps, img의 w·cap·credit, frame의 틀 칸). 문제지에 찍히지 않는 칸은
    조판기가 소리 없이 버리지만 정답 가린 검토 묶음으로 샐 수 있어 틀림으로 본다(12-12 리뷰)."""
    bad: list[str] = []
    for x in listed_raw(parts):
        if isinstance(x, str) or not isinstance(x, dict):
            continue                                   # 맨 위 맨 글은 check_shape가 따로 알린다
        main = [k for k in STEM_MAIN if k in x]
        if len(main) != 1:
            bad.append(f"{where} 조각마다 {'·'.join(STEM_MAIN)} 가운데 꼭 하나: {sorted(x)}")
            continue
        k = main[0]
        if extra := sorted(set(x) - {k} - STEM_EXTRA.get(k, set())):
            bad.append(f"{where} 조각에 문제지에 찍히지 않는 칸 {extra}")
        v = x[k]
        if k in ("box", "bogi"):
            bad += check_parts(v, f"{where} {k}") if isinstance(v, list) else [f"{where}의 {k}는 조각 목록이어야 함"]
        elif k == "pair":
            if not isinstance(v, list) or not all(isinstance(side, list) for side in v):
                bad.append(f"{where}의 pair는 칸(조각 목록)들의 목록이어야 함")
            else:
                bad += [e for side in v for e in check_parts(side, f"{where} pair")]
        elif k == "grid":
            if not isinstance(v, dict):
                bad.append(f"{where}의 grid는 사전이어야 함")
            else:
                if extra := sorted(set(v) - GRID_KEYS):
                    bad.append(f"{where} 자료 표에 문제지에 찍히지 않는 칸 {extra}")
                if not isinstance(v.get("rows"), list):
                    bad.append(f"{where} 자료 표의 rows는 줄 목록이어야 함")
        elif k == "talk" and not isinstance(v, list):
            bad.append(f"{where}의 talk는 [이름, 말] 줄 목록이어야 함")
        elif k == "img":
            bad += check_img(x, where)
        elif k == "scene":
            bad += check_scene(v, where)
        elif k == "frame":
            bad += check_frame(x, where)
    return bad


def check_img(x: dict, where: str) -> list[str]:
    bad = [] if isinstance(x["img"], str) and PHOTO.match(x["img"]) else [f"{where}의 사진(img)은 자료 json 폴더 기준 상대 경로(jpg·png): {x['img']!r}"]
    if "w" in x and not (isinstance(x["w"], (int, float)) and 30 <= x["w"] <= 300):
        bad.append(f"{where}의 사진 너비 w는 30~300(px): {x['w']!r}")
    bad += [f"{where}의 사진 {k}는 글이어야 함" for k in ("cap", "credit") if k in x and not isinstance(x[k], str)]
    if not (isinstance(x.get("credit"), str) and x["credit"].strip()):        # 해설지 끝 '자료 출처'에 찍힘. 사용권이 출처 표시를 요구
        bad.append(f"{where}의 사진에 credit(작가·기관, 사용권)이 없음. 직접 찍은 사진이면 '강사 촬영'처럼 적는다")
    elif CC_WORD.search(x["credit"]) and not CC_LICENSE.search(x["credit"]):   # 사용권 주소를 뽑지 못하는 표기
        bad.append(f"{where}의 사진 credit의 CC 사용권은 'CC BY-SA 4.0'처럼 적는다(나라 판은 'CC BY 2.0 KR'): {x['credit']!r}")
    return bad


def check_scene(v, where: str) -> list[str]:
    if not isinstance(v, list) or not v:
        return [f"{where}의 scene은 사람(사전) 목록이어야 함"]
    bad = []
    for r in v:
        if not isinstance(r, dict) or not isinstance(r.get("say"), str):
            bad.append(f"{where}의 scene 사람마다 face·say(말) 칸: {r!r}"[:120])
            continue
        if "name" in r and not isinstance(r["name"], str):
            bad.append(f"{where}의 scene 이름(name)은 글이어야 함: {r['name']!r}")
        if r.get("face") not in FACES:
            bad.append(f"{where}의 scene 얼굴(face)은 {'·'.join(FACES)} 가운데 하나: {r.get('face')!r}")
        if extra := sorted(set(r) - {"face", "name", "say"}):
            bad.append(f"{where}의 scene에 문제지에 찍히지 않는 칸 {extra}")
    return bad


def check_frame(x: dict, where: str) -> list[str]:
    bad = [] if x["frame"] in FRAMES else [f"{where}의 자료 틀(frame)은 {'·'.join(FRAMES)} 가운데 하나: {x['frame']!r}"]
    if x["frame"] in FRAMES and (extra := sorted(set(x) - {"frame", "body"} - FRAME_KEYS[x["frame"]])):
        bad.append(f"{where}의 자료 틀({x['frame']})에 문제지에 찍히지 않는 칸 {extra}")     # 검토 묶음으로 새지 않게(12-12 코드 리뷰)
    if not isinstance(x.get("body"), list) or not x["body"]:
        return bad + [f"{where}의 자료 틀에 body(조각 목록)가 없음"]
    tabs = x.get("tabs", [])
    if not isinstance(tabs, list) or not all(isinstance(s, str) for s in tabs):
        bad.append(f"{where}의 자료 틀 tabs는 글 목록이어야 함")
    elif "on" in x and not (isinstance(x["on"], int) and 0 <= x["on"] < len(tabs)):
        bad.append(f"{where}의 자료 틀 on은 tabs 안의 번호(0부터): {x['on']!r}")
    return bad + check_parts(x["body"], f"{where} 틀")


def bogi_letters(stem: list) -> list[str]:
    return [m[1] for t in texts(stem) if (m := BOGI_LINE.match(t.strip()))]


def verdicts(solution: list[str]) -> dict[str, bool]:
    """해설의 'ㄱ. … (옳음)' 줄 → {ㄱ: 참}."""
    out = {}
    for line in solution:
        m, v = BOGI_LINE.match(str(line).strip()), VERDICT.search(str(line).strip())
        if m and v:
            out[m[1]] = v[1] == "옳음"
    return out


def score_text(s: float) -> str:
    return f"{s:g}"


def is_answer(a) -> bool:
    return isinstance(a, str) and len(a) == 1 and a in CIRCLED


def listed_raw(x) -> list:
    """목록이면 그대로, 아니면 빈 목록: 꼴이 틀린 조각에서 예외로 멈추지 않게(검사가 따로 알린다)."""
    return x if isinstance(x, list) else []


def listed(x) -> list[str]:
    """글 줄 목록(아니면 빈 목록): 꼴이 틀린 자료에서 예외 대신 다른 검사가 '틀림'을 알리게."""
    return [str(v) for v in x] if isinstance(x, list) else []


def grids(parts: list) -> list[dict]:
    """발문 조각 속 자료 표(grid) 모두(상자·나란히 자료 안까지)."""
    out = []
    for x in parts or []:
        if not isinstance(x, dict):
            continue
        if isinstance(x.get("grid"), dict):
            out.append(x["grid"])
        for key in ("box", "bogi", "body"):          # body: 자료 틀(frame) 안(12-12 코드 리뷰)
            out += grids(listed_raw(x.get(key)))
        for side in listed_raw(x.get("pair")):
            out += grids(listed_raw(side))
    return out


def check_shape(it: dict, subject: str, no: int) -> list[str]:
    """번호·열쇠·배점 값·발문 꼴·배점 표시·자료 표·태그·$ 짝."""
    bad: list[str] = []
    say = bad.append
    if it.get("no") != no:
        say(f"번호가 {no}이어야 하는데 {it.get('no')}")
    for key in ("score", "type", "stem", "answer", "solution"):
        if key not in it:
            say(f"{key}가 없음")
    if bad:
        return bad
    if not isinstance(it["stem"], list) or not it["stem"]:
        return ["stem은 조각 목록이어야 함"]
    if not isinstance(it["solution"], list):
        say("solution은 줄 목록이어야 함")
    if it["score"] not in SCORES[subject]:
        say(f"배점 {it['score']}은 {subject}에 없음(쓸 수 있는 값 {', '.join(map(score_text, SCORES[subject]))})")
    loose = [x for x in it["stem"] if not isinstance(x, dict)]
    if loose:
        say(f'발문 맨 위 조각은 {{"t": …}} 같은 사전이어야 함(맨 글 {str(loose[0])[:20]!r})')
    bad += check_parts(it["stem"])
    top = [str(x["t"]) for x in it["stem"] if isinstance(x, dict) and "t" in x]
    written = [float(m) for t in top for m in POINTS.findall(t)]
    inner = [m for t in texts(it["stem"]) for m in POINTS.findall(t)]
    if len(inner) != len(written):
        say("배점 표시는 상자·보기 안이 아니라 발문 줄에만 씀")
    if written and isinstance(it["score"], (int, float)) and written != [float(it["score"])]:
        say(f"발문의 배점 표시 {written}가 score {it['score']}와 다름")
    if written and subject not in MARK_ALL and it["score"] != 3:
        say(f"{subject}는 [3점]만 적음(2점 문항에 배점 표시를 쓰지 않음)")
    for g in grids(it["stem"]):
        cols = g.get("cols") or []
        if not isinstance(cols, list):
            say("자료 표의 cols는 칸 너비 목록이어야 함")
        elif any(not isinstance(r, list) or len(r) != len(cols) for r in listed_raw(g.get("rows"))):
            say(f"자료 표의 줄마다 칸 수가 cols({len(cols)}칸)와 같아야 함")
    lines = [*texts(it["stem"]), *listed(it.get("choices")), *listed(it.get("solution")), *listed(it.get("why"))]
    for t in map(str, lines):
        if tag := TAG.search(MATH.sub("", t)):
            say(f"쓸 수 없는 태그(밑줄 <u>만 씀): {tag[0]}")
        if t.count("$") % 2:
            say(f"$ 짝이 안 맞음: {t[:30]}")
    return bad


def check_choices(it: dict, subject: str) -> list[str]:
    """선지·정답 꼴. 단답형(수학)은 1~999 자연수."""
    choices = it.get("choices")
    if choices is not None and not isinstance(choices, list):
        return ["choices는 선지 목록이어야 함"]
    if choices is None and subject == "수학":
        return ['단답형도 "choices": [] 를 적음']
    if not choices:
        if subject != "수학":
            return ["선지가 없음(단답형은 수학에만 있음)"]
        ans = str(it["answer"]).strip("$ ")                    # 28 또는 "$28$"
        return [] if SHORT.fullmatch(ans) and 1 <= int(ans) <= 999 else [f"단답형 정답은 1~999 자연수: {it['answer']}"]
    bad = []
    if len(choices) != 5:
        bad.append(f"선지가 {len(choices)}개(다섯이어야 함)")
    if len(set(map(str, choices))) != len(choices):
        bad.append("같은 선지가 둘 있음")
    if not is_answer(it["answer"]):
        bad.append(f"정답 꼴은 ①~⑤ 가운데 하나: {it['answer']!r}")
    return bad


def check_bogi(it: dict) -> list[str]:
    """ㄱ·ㄴ·ㄷ 고르기: 해설의 (옳음)/(옳지 않음) 판정이 정답 선지와 맞는지."""
    choices, letters = listed(it.get("choices")), bogi_letters(it["stem"])
    if not letters or not choices or not all(LETTERS.search(c) and not LETTERS.sub("", c).replace(",", "").strip() for c in choices):
        return []
    got = verdicts(listed(it.get("solution")))
    if set(got) != set(letters):
        return [f"해설의 판정 줄(ㄱ. … (옳음)/(옳지 않음))이 보기 {letters}와 맞지 않음: {sorted(got)}"]
    sets = [frozenset(LETTERS.findall(c)) for c in choices]
    if len(set(sets)) != len(sets):
        return ["같은 보기 묶음의 선지가 둘('ㄱ, ㄴ'과 'ㄴ, ㄱ'처럼): 복수 정답"]
    if stray := sorted(set().union(*sets) - set(letters)):
        return [f"선지에 보기에 없는 글자가 있음: {', '.join(stray)}"]
    right = {k for k, v in got.items() if v}
    hit = [k for k, c in enumerate(choices) if set(LETTERS.findall(c)) == right]
    if not hit:
        return [f"해설 판정으로 맞는 보기 {sorted(right)}가 어느 선지에도 없음"]
    return [] if CIRCLED[hit[0]] == it["answer"] else [f"해설 판정으로는 {CIRCLED[hit[0]]}인데 정답이 {it['answer']}"]


def combo_sets(it: dict) -> list[frozenset[str]] | None:
    """ㄱ·ㄴ·ㄷ 고르기 선지의 보기 묶음들(그 꼴이 아니면 None)."""
    choices = listed(it.get("choices"))
    if not bogi_letters(it.get("stem") or []) or len(choices) != 5:
        return None
    if not all(LETTERS.search(c) and not LETTERS.sub("", c).replace(",", "").strip() for c in choices):
        return None
    return [frozenset(LETTERS.findall(c)) for c in choices]


def skippable(letters: list[str], sets: list[frozenset[str]], right: set[str]) -> list[str]:
    """판단하지 않아도 답이 정해지는 보기: 나머지 보기의 참거짓만으로 맞는 선지가 하나로 줄어든다."""
    out = []
    for letter in letters:
        others = [x for x in letters if x != letter]
        keep = [s for s in sets if all((x in s) == (x in right) for x in others)]
        if len(keep) == 1:
            out.append(letter)
    return out


def combo_notices(it: dict) -> list[str]:
    """ㄱ·ㄴ·ㄷ 선지 짝 알림. 수능에도 보기 하나는 건너뛰는 문항이 흔하므로 멈추지 않고 알린다."""
    sets = combo_sets(it)
    key_raw = it.get("key")
    key_ok = key_raw is None or (isinstance(key_raw, list) and key_raw and all(isinstance(k, str) for k in key_raw))
    out = [] if key_ok else ['key는 ["ㄱ"] 꼴의 글자 목록']
    if sets is None:
        return out + (["key는 ㄱ·ㄴ·ㄷ 고르기 문항에만 씀"] if key_raw is not None and key_ok else [])
    if mixed := [c for c in listed(it.get("choices")) if c != ", ".join(sorted(LETTERS.findall(c)))]:
        out.append(f"선지 안 글자 꼴이 'ㄱ, ㄴ'(ㄱㄴㄷ 차례, 쉼표 뒤 한 칸)이 아님: {mixed[0]}")
    order = sorted(sets, key=lambda s: (len(s), sorted(s)))
    if sets != order:
        shown = " ".join(f"{CIRCLED[k]} {', '.join(sorted(s))}" for k, s in enumerate(order))
        out.append(f"선지가 수능 차례(보기 수 → ㄱㄴㄷ 차례)가 아님: {shown} 꼴로")
    got = verdicts(listed(it.get("solution")))
    letters = bogi_letters(it["stem"])
    key = listed(key_raw) if key_ok else []
    if stray := [k for k in key if k not in letters]:
        out.append(f"key의 {', '.join(stray)}이(가) 보기에 없음")
    if key and set(got) == set(letters):        # 보기가 셋이면 둘만 알아도 답이 나오는 일이 흔하므로 핵심 보기만 본다
        skip = [k for k in skippable(letters, sets, {k for k, v in got.items() if v}) if k in key]
        if skip:
            out.append(f"핵심 보기 {', '.join(skip)}을(를) 판단하지 않아도 답이 정해짐: 선지 짝을 바꿈")
    return out


def notices(data: dict, subject: str) -> list[str]:
    """멈추지 않는 알림(다시 볼 곳)."""
    items = items_of(data, subject) if isinstance(data, dict) and subject in SCORES else []
    return [f"{it.get('no', k)}번: {x}" for k, it in enumerate(items, 1)
            if isinstance(it.get("stem"), list) for x in combo_notices(it)]


def check_why(it: dict) -> list[str]:
    """오답 풀이: 정답 아닌 선지마다 '① …' 한 줄, 정답은 넣지 않음."""
    why = [] if it.get("why") is None else it["why"]
    if not isinstance(why, list):
        return ["why는 줄 목록이어야 함(정답 아닌 선지마다 '① …' 한 줄)"]
    lines = [str(w).strip() for w in why]
    bad = ["오답 풀이(why)에 빈 줄이 있음"] if not all(lines) else []
    covered = {s[0] for s in lines if s and s[0] in CIRCLED}
    missed = [c for c in CIRCLED[:len(it["choices"])] if c != it["answer"] and c not in covered]
    if missed:
        bad.append(f"오답 풀이(why)에 없는 선지: {' '.join(missed)}(정답 아닌 선지마다 '① …'처럼 한 줄씩)")
    if it["answer"] in covered:
        bad.append(f"오답 풀이에 정답 {it['answer']}이 들어 있음")
    return bad


STD_DIR = Path(__file__).resolve().parents[2] / "references" / "standards"
STD_MAX = 3


def standards(subject: str) -> dict[str, dict]:
    """과목의 2022 개정 성취기준(코드 → {course, unit, text, suneung}). tools/make_standards.py가 공식 문서에서 뽑은 것."""
    f = STD_DIR / f"{subject}.json"
    if not f.is_file():
        return {}
    return {x["code"]: x for x in json.loads(f.read_text(encoding="utf-8"))["standards"]}


def check_std(it: dict, subject: str) -> list[str]:
    """문항마다 성취기준 코드 1~3개(std). 첫 코드는 2028 수능 출제 과목(수학은 공통수학1·2를 둘째부터 덧붙일 수 있음).
    12-12 사용자: "문제를 출제하면 항상 대상 학년의 수준에 맞는지, 교육과정-성취수준-성취기준에 적합한지 검토를 해야함"."""
    table = standards(subject)
    if not table:
        return []
    std = it.get("std")
    if not (isinstance(std, list) and 1 <= len(std) <= STD_MAX and all(isinstance(c, str) for c in std)):
        return [f"성취기준 std가 없거나 꼴이 틀림: 코드 1~{STD_MAX}개 목록(예: [\"{next(iter(table))}\"]), references/standards/{subject}.json"]
    bad = [f"모르는 성취기준 코드 {c}(references/standards/{subject}.json에 없음)" for c in std if c not in table]
    if not bad and not table[std[0]]["suneung"]:
        bad.append(f"첫 성취기준 {std[0]}({table[std[0]]['course']})은 2028 수능 출제 과목이 아님")
    return bad


def check_item(it: dict, subject: str, no: int) -> list[str]:
    bad = check_shape(it, subject, no) + check_std(it, subject)
    if bad and any(x.endswith("가 없음") or x.startswith("stem") for x in bad):
        return bad
    bad += check_choices(it, subject)
    if not isinstance(it.get("choices"), list) or not it["choices"] or not is_answer(it["answer"]) or not isinstance(it["solution"], list):
        return bad
    return bad + check_bogi(it) + check_why(it)


def check_passage(k: int, paras: list) -> list[str]:
    bad = []
    for x in paras:
        if isinstance(x, str):
            parts = [x]
        elif isinstance(x, dict):
            if not set(x) <= PASSAGE_KEYS:
                bad.append(f"{k}번째 세트: 모르는 지문 조각 {sorted(set(x) - PASSAGE_KEYS)}")
            if len(set(x) & PASSAGE_MAIN) != 1:
                bad.append(f"{k}번째 세트: 지문 조각마다 {'·'.join(sorted(PASSAGE_MAIN))} 가운데 꼭 하나: {sorted(x)}")
            parts = texts([x]) + listed_raw(x.get("verse")) + [str(x.get(key, "")) for key in ("label", "gap", "src", "note")]
        else:
            bad.append(f"{k}번째 세트: 지문 조각은 글이나 사전이어야 함")
            continue
        bad += [f"{k}번째 세트 지문: 쓸 수 없는 태그 {TAG.search(str(t))[0]}" for t in parts if TAG.search(str(t))]
    return bad


def check_sets(data: dict) -> list[str]:
    bad = []
    for k, s in enumerate(data.get("sets") or [], 1):
        if not isinstance(s, dict):
            bad.append(f"{k}번째 세트가 사전이 아님")
            continue
        if not isinstance(s.get("items"), list) or not s["items"]:
            bad.append(f"{k}번째 세트: 문항이 없음(items는 문항 목록)")
        if SET_NO.match(str(s.get("head", ""))):
            bad.append(f"{k}번째 세트: head에 [1~3] 같은 번호를 쓰지 않음(조판기가 붙임)")
        p = s.get("passage")
        if p is None:
            continue
        paras = p.get("paras") if isinstance(p, dict) else None
        if not isinstance(paras, list) or not paras:
            bad.append(f"{k}번째 세트: 지문 문단(paras)이 없음")
            continue
        if extra := sorted(set(p) - {"paras"}):
            bad.append(f"{k}번째 세트: 지문(passage)에 문제지에 찍히지 않는 칸 {extra}")
        bad += check_passage(k, paras)
    return bad


def even_answers(items: list[dict]) -> list[str]:
    got = Counter(it["answer"] for it in items if it.get("choices") and is_answer(it.get("answer")))
    if not got:
        return []
    counts = [got.get(c, 0) for c in CIRCLED]
    if max(counts) - min(counts) > 1:
        return [f"정답 번호가 고르지 않음: {' '.join(f'{c}{n}' for c, n in zip(CIRCLED, counts))}(번호마다 차이 1 이내)"]
    return []


def check(data: dict, subject: str) -> list[str]:
    if subject not in SCORES:
        return [f"모르는 과목: {subject}"]
    if not isinstance(data, dict):
        return ["자료는 {meta, items} 꼴의 사전이어야 함"]
    if subject == "국어" and "sets" not in data:
        return ["국어 자료는 {meta, sets} 꼴(references/suneung.md '국어')"]
    items = items_of(data, subject)
    if not items:
        return ["문항이 없음"]
    out = check_sets(data) if subject == "국어" else []
    if subject == "국어" and '"img"' in json.dumps(data, ensure_ascii=False):
        out.append("국어 문항에는 사진(img)을 쓰지 않는다(사진은 한국사·통합사회·통합과학)")
    for k, it in enumerate(items, 1):
        out += [f"{it.get('no', k)}번: {x}" for x in check_item(it, subject, k)]
    return out + even_answers(items)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    subject, path = sys.argv[1], Path(sys.argv[2])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"틀림 · 자료를 읽지 못함: {path} ({e})")
        return 1
    bad = check(data, subject)
    for x in bad:
        print(f"틀림 · {x}")
    note = [] if bad else notices(data, subject)
    for x in note:
        print(f"알림 · {x}")
    items = items_of(data, subject) if isinstance(data, dict) else []
    total = sum(it.get("score", 0) for it in items if isinstance(it.get("score", 0), (int, float)))
    print(f"{subject} 공통 검사 · {'통과' if not bad else f'문제 {len(bad)}건'}{f' · 알림 {len(note)}건' if note else ''}"
          f" · {len(items)}문항 {score_text(total)}점")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
