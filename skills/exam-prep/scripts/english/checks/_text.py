"""단서 검사들이 함께 쓰는 글 다루기: 낱말 나누기, 흔한 낱말, 겹치는 낱말 덩이, 문법 틀.

밑줄(__말__)·번호(①)·별표는 지우고, 빈칸(____)은 덩이가 건너가지 못하게 끊는다.
"""
from __future__ import annotations

import re
from typing import Iterable

BREAK = "#"                                      # 빈칸 자리: 이 표시를 지나는 덩이는 세지 않는다
WORD = re.compile(rf"[a-z0-9]+(?:[-'][a-z0-9]+)*|[가-힣]+|{BREAK}")
BLANK = re.compile(r"_{3,}")
MARKS = re.compile(r"[①-⑤㉠-㉭*_]|\(\s*[A-C]\s*\)")
RUN = 3                                          # 낱말 덩이는 이만큼 이어져야 단서로 본다(짧은 틀은 FRAMES가 맡는다)

COMMON = frozenset("""
a an the this that these those it its they them their theirs he him his she her hers we us our you your i me my mine
one ones some any all each every no not nor and or but so if then than as of to in on at by for from with into onto
over under about after before through during within without between among up down out off again also too very just
is are was were be been being am do does did done have has had having will would shall should can could may might must
'll 's 're 've 'd there here what which who whom whose when where why how such more most much many other own same only
even still yet both either neither
수 있다 있는 것 것을 것이 것은 더 한다 된다 할 하는 그 이 있을 위해 때 등
""".split())


def tokens(text: str) -> list[str]:
    """소문자 낱말 줄. 빈칸은 BREAK 하나로 남는다."""
    text = MARKS.sub(" ", BLANK.sub(f" {BREAK} ", text.replace("’", "'").replace("‘", "'")))   # (A) 표시는 소문자로 바꾸기 전에 지운다
    return WORD.findall(text.lower())


def flat(text: str) -> str:
    """틀(정규식)을 찾을 때 쓰는 꼴: 낱말을 빈칸 하나로 이은 글."""
    return " ".join(tokens(text))


def has_content(gram: Iterable[str]) -> bool:
    """흔한 낱말·숫자만으로 된 덩이가 아님."""
    return any(w not in COMMON and w != BREAK and not w.isdigit() for w in gram)


def grams(words: list[str], n: int = RUN) -> set[tuple[str, ...]]:
    return {g for k in range(len(words) - n + 1) if BREAK not in (g := tuple(words[k:k + n]))}


def gram_set(segments: Iterable[str], n: int = RUN) -> set[tuple[str, ...]]:
    """조각마다 따로 만든 덩이(조각 사이를 건너가는 덩이는 없다)."""
    return set().union(*(grams(tokens(s), n) for s in segments))


def contains(segments: Iterable[str], phrase: list[str]) -> bool:
    """낱말 줄 phrase가 어느 조각에 그대로 이어서 나오는지."""
    want = " " + " ".join(phrase) + " "
    return any(want in f" {flat(s)} " for s in segments)


def runs(words: list[str], seen: set, own: set, core: tuple[int, int] | None = None, cover: bool = False) -> list[str]:
    """words에서 seen에 있고 own에 없는, 내용어가 든 RUN낱말 덩이들을 이어 붙인 덩이.

    core: 덩이가 걸쳐야 하는 자리 [시작, 끝). cover이면 그 자리를 다 덮어야 하고, 아니면 한 낱말이라도 걸치면 된다.
    """
    def wanted(k: int) -> bool:
        g = tuple(words[k:k + RUN])
        if BREAK in g or g not in seen or g in own or not has_content(g):
            return False
        if core is None:
            return True
        start, end = core
        return k <= start and k + RUN >= end if cover else k < end and k + RUN > start
    hits = [k for k in range(len(words) - RUN + 1) if wanted(k)]
    spans: list[list[int]] = []
    for k in hits:
        if spans and k <= spans[-1][1]:
            spans[-1][1] = k + RUN
        else:
            spans.append([k, k + RUN])
    return [" ".join(words[a:b]) for a, b in spans]


# ---------------------------------------------------------------- 문법 틀(서술형 모범 답의 핵심 구문)

PREP = r"(?:in|on|at|by|with|for|from|to|of|through|under|into|about|during|within|without|between|among)"
COMPARATIVE = r"(?:\w+er|better|worse|more \w+|less \w+)"
NOT_DET = r"(?!the\b|a\b|an\b|their\b|its\b|our\b|his\b|her\b|my\b|your\b|this\b|that\b)"     # to 뒤가 한정사면 전치사 to
NOT_LINK = (r"(?!seems?\b|appears?\b|is\b|are\b|was\b|were\b|going\b|used\b|has\b|have\b|had\b|tends?\b|needs?\b"
            r"|about\b|supposed\b|able\b|likely\b)")                                          # be going to 등은 틀이 아니다
CAUSE_VERBS = ("lead|leads|led|leading|allow|allows|allowed|enable|enables|enabled|cause|causes|caused|force|forces|forced"
               "|encourage|encourages|encouraged|want|wants|wanted|ask|asks|asked|expect|expects|expected|tell|tells|told"
               "|get|gets|got|require|requires|required|persuade|persuades|persuaded|inspire|inspires|inspired|urge|urges|urged")
FRAMES: tuple[tuple[str, re.Pattern], ...] = tuple((name, re.compile(rx)) for name, rx in (
    ("전치사 + 관계대명사", rf"\b{PREP} (?:which|whom)\b"),
    ("소유격 관계대명사 whose", r"\bwhose\b"),
    ("end up + -ing", r"\bend(?:s|ed|ing)? up \w+ing\b"),
    ("비교급 강조(much·even·far·still·a lot)", rf"\b(?:much|even|far|still|a lot) {COMPARATIVE}\b"),
    ("make + 목적어 + 비교급 + to부정사", rf"\b(?:make|makes|made|making) (?:\w+ ){{1,3}}?{COMPARATIVE} to \w+"),
    ("가목적어 it + 형용사 + to부정사", r"\b(?:make|makes|made|making|find|finds|found|think|thought|consider|considered|keep|kept) it \w+ (?:for \w+ )?to \w+"),
    ("가주어 it + 형용사 + to부정사", rf"\bit (?:is|was|may be|will be|can be|would be|seems|'s) {NOT_LINK}(?:\w+ )?\w+ (?:for \w+ )?to {NOT_DET}\w+"),
    ("It is p.p. that", r"\bit (?:is|was) (?:\w+ed|said|thought|known|believed) that\b"),
    ("It is ~ that·which·who 강조 구문", r"\bit (?:is|was) (?:not )?(?:the |a |an |his |her |their |only |just )?\w+(?: \w+)? (?:that|which|who)\b"),
    ("for + 의미상 주어 + to부정사", rf"\bfor (?:\w+ ){{1,4}}?to {NOT_DET}\w+"),
    ("목적어 + to부정사(lead·allow·cause 등)", rf"\b(?:{CAUSE_VERBS}) (?:\w+ ){{1,3}}?to {NOT_DET}\w+"),
    ("so that(목적)", r"\bso that\b"),
    ("so + 형용사·부사 + that", r"\bso (?!that\b)\w+ (?:\w+ )?that\b"),
    ("관계대명사·의문사 what절", r"\bwhat (?!to\b)(?:\w+ ){1,3}?(?:is|are|was|were|will|would|can|could|must|should|may|might|has|have|had|does|do|did|need|needs|become)\b"),
    ("too ~ to", r"\btoo \w+ to \w+"),
    ("~ enough to", r"\b\w+ enough to \w+"),
    ("not only ~ but also", r"\bnot only\b(?: \S+){1,20}? but also\b"),
    ("with + 명사 + 분사", r"\bwith (?:his|her|their|its|my|your|our|the|many|more|much) (?:\w+ ){0,2}?\w+(?:ed|ing)\b"),
    ("간접의문문(의문사 + 주어 + 동사)", r"\b(?:know|knows|knew|wonder|wondered|ask|asked|tell|told|understand|sure|explain"
     r"|check|checks|checked|remember|remembered|find out|found out"
     r"|depends? on|depended on|depending on) (?:\w+ly )?(?:when|where|why|how|what|who|whether|if) (?!to\b)\w+"),
    ("의문사 + to부정사", rf"\b(?:what|how|where|when|which|whether) (?:{NOT_LINK}\w+ )?to {NOT_DET}\w+"),
    ("조건 부사절의 현재 시제 + 주절 will", r"\bif (?:(?!will\b)\S+ ){1,10}?(?:will|\w+'ll)\b"),
    ("the 비교급, the 비교급", r"\bthe (?:more|less|\w+er)\b(?: \S+){1,10}? the (?:more|less|\w+er)\b"),
    ("as + 원급 + as", r"\bas (?!well\b)\w+ (?:\w+ )?as\b"),
    ("전치사 to + -ing", r"\b(?:used|forward|devoted|committed|object|objected|key|contribute|contributed) to \w+ing\b"),
    # 11-26 영어 29·32·40 서술형에서 더함(틀을 못 읽으면 같은 쪽 단서를 놓친다)
    ("대동사 do(than those who do)", r"\bthan (?:those|that|\w+)(?: who)? (?:do|does|did)(?: not)?\b"),
    ("help + 목적어 + 동사원형", r"\b(?:help|helps|helped|helping) (?:me|you|him|her|us|them|it|\w+s) (?!to\b)\w+"),
    ("사역 make + 목적어 + 동사원형", r"\b(?:make|makes|made|making) (?:me|you|him|her|us|them) (?!to\b|\w+er\b|more\b|less\b)\w+"),
    ("instead of + -ing", r"\binstead of \w+ing\b"),
    ("to부정사 목적어(choose·decide 등)", r"\b(?:choose|chooses|chose|decide|decides|decided|plan|plans|planned|hope|hoped|refuse|refused"
     r"|agree|agreed|promise|promised) to \w+"),
    ("명사 뒤 과거분사", r"\b\w+s (?:shown|given|taken|written|seen|known|called|chosen|built|left|found) (?!by\b)\w+"),
    ("lie in + -ing", r"\b(?:lie|lies|lay|lying) in \w+ing\b"),
    ("분사구문(thus·thereby + -ing)", r"\b(?:thus|thereby) \w+ing\b"),
    ("not A but B", r"\bnot (?!only\b)(?:\S+ ){1,12}?but (?!also\b)\w+"),
))


def frames(segments: Iterable[str]) -> dict[str, str]:
    """{틀 이름: 처음 찾은 글}."""
    found: dict[str, str] = {}
    for s in segments:
        text = flat(s)
        for name, rx in FRAMES:
            if name not in found and (m := rx.search(text)):
                found[name] = m.group(0)
    return found
