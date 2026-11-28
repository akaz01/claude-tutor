"""분석 자료(한 지문 json)가 원문·형식과 맞는지 검사.

사용법: python validate_passage.py <지문 자료.json>
검사: 글자 일치(meta의 source_text에 적은 원문 자료, 없으면 같은 폴더의 src_*.json), 문장 칸(chunks·lit·ko·grammar·tags·check), 문항(선지 5개·정답 하나), 요약(recap)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

from parts import slot_errors

ROLES = {"S", "V", "O", "C", "M", None}
TAGS = {"주제문", "빈칸", "문장 삽입", "순서", "서술형", "요지·주제·제목", "요약", "어법", "어휘", "지칭", "세부 내용"}
TYPES = {"주제", "요지", "제목", "어법", "어휘", "빈칸", "무관", "순서", "삽입", "요약", "주장", "함축"}


def letters(s: str) -> str:
    """띄어쓰기만 없앤 글자. 부호(쉼표·줄표·따옴표)와 대소문자까지 원문과 같아야 한다."""
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "—").replace("―", "—")
    return re.sub(r"\s+", "", s)


def sentence_text(s: dict) -> str:
    return " ".join(c[0] for c in s["chunks"])


def check_sentences(p: dict, errors: list[str]) -> None:
    for s in p["sentences"]:
        where = f'{s.get("n")}번 문장'
        bad_role = [c[1] for c in s["chunks"] if c[1] not in ROLES]
        if bad_role:
            errors.append(f"{where}: 성분 기호 {bad_role}는 S·V·O·C·M·null만")
        pieces = s["lit"].split(" / ")
        if len(pieces) != len(s["chunks"]):
            errors.append(f"{where}: lit의 조각 수({len(pieces)})와 chunks 수({len(s['chunks'])})가 다름")
        if not s["ko"].strip():
            errors.append(f"{where}: 해석이 빔")
        if not s["grammar"]:
            errors.append(f"{where}: 문법 풀이가 없음")
        unknown = [t for t in s["tags"] if t not in TAGS]
        if unknown:
            errors.append(f"{where}: 모르는 태그 {unknown}")
        q = s.get("check", {})
        if not (q.get("ask") and q.get("q") and q.get("a")):
            errors.append(f"{where}: check(묻는 점, (a / b) 문제, 답)를 확인")
        else:
            errors += [f"{where}: {e}" for e in slot_errors(q)]


def check_question(p: dict, errors: list[str]) -> None:
    q = p["question"]
    right = [c for c in q["choices"] if c[1]]
    if len(q["choices"]) != 5 or len(right) != 1:
        errors.append(f"문항: 선지 {len(q['choices'])}개, 정답 {len(right)}개 (5개와 1개여야 함)")
    marks = [k for k, c in enumerate(q["choices"], 1) if c[1]]
    if len(marks) == 1 and "①②③④⑤".find(str(q["answer"])[:1]) + 1 != marks[0]:
        errors.append(f"문항: 정답 {q['answer']}과 정답으로 표시한 선지 {marks[0]}번이 다름")
    if any(not c[2].strip() for c in q["choices"]):
        errors.append("문항: 선지마다 풀이 한 줄이 있어야 함")
    if len(q.get("choices_ko", [])) != 5:
        errors.append("문항: choices_ko 5개 필요(표지 선지는 빈 문자열 가능)")


def check_text(p: dict, src: dict, errors: list[str]) -> None:
    ours, want = letters(" ".join(sentence_text(s) for s in p["sentences"])), letters(src["text"])
    if ours != want:
        k = next((i for i, (a, b) in enumerate(zip(ours, want)) if a != b), min(len(ours), len(want)))
        errors.append(f"글자가 원문과 다름({len(ours)} / {len(want)}): 우리 …{ours[max(0, k - 25):k + 25]}… "
                      f"원문 …{want[max(0, k - 25):k + 25]}…")


def validate_one(p: dict, sources: dict) -> list[str]:
    errors: list[str] = []
    src = sources.get(str(p["no"]))
    if src:
        check_text(p, src, errors)
    else:
        errors.append("원문 자료에 이 번호가 없어 글자를 견주지 못함")
    check_sentences(p, errors)
    check_question(p, errors)
    if p["type"] not in TYPES:
        errors.append(f"type '{p['type']}'은 {sorted(TYPES)} 중 하나여야 함")
    if len(p["flow"]) not in (3, 4) or any(len(f) != 3 for f in p["flow"]):
        errors.append("flow: [단계, 문장 범위, 내용] 3~4개")
    if not p.get("recap", {}).get("keywords") or "map" not in p.get("recap", {}):
        errors.append("recap: keywords·quote·bullets·map 필요")
    missing = [k for k in ("title_en", "title_ko", "gist", "summary", "vocab", "type", "score") if not p.get(k)]
    if missing:
        errors.append(f"빠진 항목: {missing}")
    return errors


def load_sources(path: Path, meta: dict) -> dict:
    """원문 자료(번호 → {text}): 지문 글자를 이것과 견준다."""
    name = meta.get("source_text")
    files = [path.parent / name] if name else sorted(path.parent.glob("src_*.json"))[:1]
    if files and not files[0].exists():
        raise SystemExit(f"고칠 것 · meta의 source_text 파일이 없음: {files[0]}")
    return json.loads(files[0].read_text(encoding="utf-8")) if files else {}


def validate(path: str, sources: dict | None = None) -> list[str]:
    """파일 안 모든 지문을 검사한다."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not data["passages"]:
        return ["passages가 비어 있음"]
    known = sources if sources is not None else load_sources(Path(path), data["meta"])
    return [f'{p["no"]}번 {e}' for p in data["passages"] for e in validate_one(p, known)]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = validate(sys.argv[1])
    print("\n".join(f"고칠 것 · {e}" for e in found) or "통과")
    sys.exit(1 if found else 0)
