# 국어 지문 자료·변형 문제

쪽 차례(수능형): 풀기(지문과 문항, 시험지 꼴 두 단) → 구조 한 장 → 본문 → 정리(문학만) → 문항 → 확인 → 정답. 서술형은 내신형에만 낸다.

## 파일

| 파일 | 내용 |
|---|---|
| `<지문 자료>.json` | `meta`(exam, exam_dir, grade, copyright, canvas_title, canvas_note)와 `passages` |
| `<보충 자료>.json` | 지문 id → 수능형 차례에만 쓰는 자료. 여기에 있는 지문만 만든다 |
| `국어_문제지.txt`, `국어_정답표.txt` | 시험지 글자와 정답표(`번호 정답 배점`). `meta.exam_dir` 폴더(자료 파일에서의 길) |

검사기는 문장·발문·<보기>·선지·안내 글을 시험지 글자와 대조하고, 정답·배점·보충 자료를 확인한다.

## 지문 자료 `passages[]`

- `id`, `no`("14~17"), `badge_px`(번호가 길면 15), `type`, `title`, `subtitle`, `source`, `unit`(문단·장면·연), `legend`, `lead`(안내 글), `by`(작가와 작품), `form`("verse"면 시)
- `underlines`: 시험지의 기호 밑줄(`"㉠밑줄 친 말"`), `boxes`: 네모 친 말. 지문에 처음 나오는 곳 하나에만 그린다. 못 그리면 멈춘다.
- `paragraphs[]`: name, gist, `sentences`(원문 그대로. `{1:구절}`은 풀이 번호, 앞의 `¶`는 새 문단), `notes` [{n, lines: [[이름표, 풀이]]}], right(○ 선지), trap([× 선지, 바꾼 곳]), mark([A]), open·close, modern(현대어 풀이)
  - 이름표: 뜻·표현·낱말·이음·구실·전략·개념·관계·조건·예·정서·인물·서술·배경·문법. 풀이 한 줄은 스물네 자 안팎, 문단마다 둘에서 아홉.
- `overview`: facts [[이름, 값]], flow 3~4, flow_title, pair(표나 도식, 여럿이면 목록)
- `depth`: 표나 도식 목록. 표는 {title, note, cols, head, rows}(첫 칸은 여섯 글자까지, cols는 첫 칸을 뺀 너비). 도식은 kind relation(인물 관계도)·chain(이어지는 과정)·tree(나무꼴).
- `grades`: A·B·C·D 네 줄. `questions[]`: no, kind, score, answer, ask, path(푸는 길 한 줄), bogi 또는 bogi_html(시험지에 그림으로 실린 자료면 `bogi_image: true`. `div`·`span`·`b`·`svg`만 쓴다: 표 태그·목록·img·취소선은 hwpx로 옮기지 못해 저장이 멈춘다. svg 속 글은 그림이 되어 고칠 수 없으므로 글은 `div`로 쓴다), choices 다섯 {text, ok, where(근거 자리), why, trap(틀린 선지의 함정 이름), view(옛한글 등 다르게 실을 때)}, aid(풀이 표).

## 보충 자료

| 열쇠 | 뜻 |
|---|---|
| `stages` | 머리의 단계 이름. 풀기·본문·문항·확인은 꼭, 정리를 쓰면 정리도 |
| `facts` | 구조 한 장에 실을 핵심 정리 이름 |
| `tables`, `uses`, `relation` | 새 표, 원자료에서 가져올 표 제목, 관계도를 싣는지 |
| `points` | 출제 포인트 [[말, 번호]] |
| `wrong` | 문항 → {선지 번호: 틀린 말(여럿이면 차례대로 목록, 그을 말이 없으면 "")}. 틀린 선지를 하나도 빠뜨리지 않는다. 맞는 선지에는 적지 않는다 |
| `keep_aid`, `aid_from` | 풀이 표를 그대로 싣는 문항, 원자료 표를 가져다 쓰는 문항 |
| `check_table`(tables의 번호) 또는 `check_title` | 확인 쪽에서 다시 쓰는 표 |
| `blank` | 빈칸 [행, 열] 목록. 드러난 칸이 빈칸 답을 알려 주지 않게 짝이 되는 칸은 함께 비운다 |
| `ox` | [[문장, "○" 또는 "× (고친 말)"]] 다섯쯤. **표에 없는 내용만** 묻고, ○×의 차례를 지문마다 다르게 |
| `notes`, `skip_signs`, `causes`, `tidy`, `tidy_rows` | 풀이 보태기, ○× 선지를 빼는 짧은 장면, 사건의 까닭을 놓을 장면, 정리 쪽 표와 줄 |

## 변형 세트

`passage_file`·`passage_id`로 지문을 가져온다. `title`, `canvas_title`, `canvas_note`, `drop`(지울 원래 기호), `marks`([[기호, 구절]], 지문에 없는 구절이면 멈춘다), `keep_mark`([A]를 남기면 true), `notes`(원래 문항과 다르게 낸 점).

- `items[]`: no, kind(지문 자료 `grades`에 있는 유형 이름 하나), score, answer(1~5), target(노린 곳), trap_used(쓴 함정), ask, path, bogi, choices(지문 자료와 같은 꼴)
- `writing[]`: no, score, target, ask, conditions, lines(답 줄 수), answer, scoring(요소 목록), minus(감점)

원래 문항과 같은 것을 묻지 않는다.

## 오답을 만드는 법

반대로 바꾸기, 인물·대상 바꾸기, 까닭과 결과 뒤집기, 범위 넓히기, 짝 개념 바꿔치기, 없는 내용 넣기, 일부만 맞기, 관점 바꾸기. 선지 길이를 고르게 하고 정답만 길거나 짧지 않게 한다.
