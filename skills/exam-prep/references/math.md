# 수학 문제지와 해설지

문제지: 실전 개념과 대표 문항 → 유제(한 단에 한 문항, 단 전체가 빈 풀이 자리) → 서술형. 해설지: 빠른 정답 → 대표 문항(발상 → 풀이 → 그림 → 다른 풀이 → 검산 → 함정) → 유제 → 서술형 답안, 두 단 작은 글자. 문제지에는 선도 메모 글자도 길잡이도 없다.

## 문항 자료 `items[]` (`examples/math/item.json`)

- `id`, `no`, `type`(단원), `source`, `score`, `answer`(선택형은 1~5 또는 ①~⑤, 단답형은 수나 `$식$`), `title`, `stem` [{t: 글} 또는 {eq: 따로 놓는 식}], `choices`(단답형은 []), `figure`(문제 그림, 없으면 뺀다)
- `concepts` [[이름, 내용, 이 문항에 넣은 값]]. 셋째 칸은 문제지에 싣지 않는다.
- `signal` [{see, do, why}]: 갈림마다 하나. `conditions` [[번호, 조건, 수학으로 옮기면, 알아챌 것]], `steps` [[이름 여섯 자 이하, [식 줄…], 쓴 조건 번호]]. 모든 조건이 한 번은 쓰여야 한다.
- `annot`(해설 그림), `check`(검산, ` / `로 나눔), `other` [[이름, 글]], `mistakes` [[이름, 어디서, 나오는 값, 선지 또는 "–", 막는 법]]: 실제로 계산해 나오는 값만.
- `variants` 넷: 쌍둥이 둘, 유사 하나, 발전 하나. {no, level, stem, choices, answer, solution, why(실수에서 나온 선지만), same, diff}. 같은 수준이 이웃하지 않게, 정답 번호가 몰리지 않게.
- `writing`: {ask, subs, score, answers, scoring [[요소, 내용, "2점"]]}. **대표 문항이나 유제의 발상·경우 나눔을 알려 주는 물음을 내지 않는다.** "…뿐이다", "존재하지 않는다"처럼 결론을 미리 말하는 발문도 조심한다.

## 동형·실전 예상 (`gen_math_set.py`)

`python scripts/math/gen_math_set.py <자료.json> <출력폴더>`. 자료 {meta, kind, title, no, round, items}. items는 `variants`와 같은 꼴(no 1부터 이어서, stem, choices, answer, solution, why) + score, type.

- **동형**(`kind: "동형"`, `no`: 원본 번호): 원본 문항과 같은 유형·풀이 구조에 수·조건만 바꾼 새 문항. 문항마다 `original`(원본 문항 번호, "3"이나 "3번" — 문항 꼬리표에 "3번 동형"으로 나옴), `same`, `diff`. 해설지에 원본과의 대응 표.
- **실전 예상**(`kind: "예상"`, `round`: 회, 정수, 꼭 적음): 시험 범위 유형으로 새로 낸 문항. `score` 2·3·4(다른 값이면 멈춤, 없으면 2점), `type`(단원). 3점·4점은 생성기가 발문 끝에 [3점]·[4점]을 붙인다(발문에 직접 쓰면 score와 같아야 한다). 해설지에 출제 구성표.
- 문제지: 한 단에 한 문항, 아래는 풀이 자리. 해설지: 빠른 정답 → 구성표 → 문항 풀이(두 단).
- 검산은 대표 문항과 같다: 문항마다 verify 파일로 풀이와 다른 길로 답을 구하고 `check_lines`로 풀이 식을 다시 계산한다. 본보기 `examples/math/isomorph_1.json`·`mock_01.json`과 `verify_isomorph_1.py`·`verify_mock_01.py`.

## 수식

`$…$` 안에 작은 LaTeX: `\frac` `\sqrt` `\abs` `\log` `\lim` `\sum` `\int` `\begin{cases}` `\pt{P}` `\text{한글}` `\vec` `\overline` `\binom`, 첨자와 관계 기호. 모르는 명령과 `# & ~` 같은 글자는 멈춘다(`&`는 cases 안에서만). 왼쪽 첨자는 `{}_nC_r`, 겹친 절댓값은 `\abs{…}`, 조건의 세로줄은 `|` 하나나 `\mid`, 수식 속 한글은 `\text{…}`. hwpx에는 한글 수식으로 들어간다.

## 그래프

`view` [x0, x1, y0, y1, 너비, 높이], `curves`(log·line·exp·poly; poly의 `c`는 상수항부터), `points`(name에 적은 좌표는 자리와 같아야 한다), `labels`, `arrows`, `polygons`.

## 검산

문항마다 `verify_<이름>.py`를 쓴다. 본보기 `examples/math/verify_item.py`.
- 발문의 수를 자료에서 읽어 **풀이와 다른 길**(훑기, 수치, 전수)로 답을 구해 답이 하나인지 본다.
- `verify_common.check_lines`로 해설 글의 등식과 부등식을 모두 다시 계산하고, `check_final`로 풀이 끝의 값을, `check_labels`로 그림의 글자를, `check_clues`·`check_score`·`check_conditions`로 나머지를 본다. 견준 식이 거의 없으면 검산이 아니다(`least`를 준다).
- 어긋남을 보이려고 놓은 식(`$a_8=a_3$이면`)은 저절로 건너뛰고, 다른 것은 `skip`에 적는다.
- 검산이 통과해도 검토 담당이 정답을 보지 않고 한 번 더 푼다.
