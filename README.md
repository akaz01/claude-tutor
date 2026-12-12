<p align="center">
  <img src="docs/images/banner.svg" alt="Claude-Tutor: 학원·과외 강사를 위해 만든 시험 대비 자료 플러그인" width="100%">
</p>

<div align="center">

[![release](https://img.shields.io/github/v/release/akaz01/claude-tutor?label=release&color=2ea44f)](https://github.com/akaz01/claude-tutor/releases/latest)
[![license](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](LICENSE)
![subjects](https://img.shields.io/badge/%EA%B3%BC%EB%AA%A9-%EA%B5%AD%EC%96%B4%20%C2%B7%20%EC%98%81%EC%96%B4%20%C2%B7%20%EC%88%98%ED%95%99-blue)
![output](https://img.shields.io/badge/output-PDF%20%C2%B7%20hwpx-1f6feb)
![works with](https://img.shields.io/badge/%EC%82%AC%EC%9A%A9-Claude%20%EB%8D%B0%EC%8A%A4%ED%81%AC%ED%86%B1%20%EC%95%B1%20%C2%B7%20Claude%20Code-d97757)

**국어 · 영어 · 수학** | 분석 · 변형 · 예상 문제 | PDF와 한글(hwpx) | 강사용 · 학생용 | Claude 데스크톱 앱 · Claude Code

</div>

---

<br>

<p align="center"><b>교과서, 교재, 모의고사, 수능 문제를 올리면 수업 자료와 문제지를 만들어 드립니다.</b></p>

<p align="center">지문 분석지, 변형 문제, 예상 문제지, 해설지를 <b>강사용과 학생용</b>으로 함께 만듭니다.<br>
결과는 늘 <b>PDF</b>와, 한글에서 글자를 바로 고칠 수 있는 <b>hwpx</b> 두 파일입니다.<br>
<b>Claude 데스크톱 앱이나 Claude Code에 플러그인만 설치하면 됩니다.</b> 나머지 프로그램은 알아서 설치합니다.</p>

<table align="center">
<thead><tr><th>처음이세요?</th><th>쓰고 계세요?</th><th>쓰는 법</th><th>막히셨나요?</th></tr></thead>
<tbody>
<tr><td align="center"><b><a href="#설치하기">설치하기</a></b></td><td align="center"><b><a href="#최신판으로-업데이트하기">최신판으로 업데이트</a></b></td><td align="center"><b><a href="#이렇게-쓰세요">이렇게 쓰세요</a></b></td><td align="center"><b><a href="#자주-묻는-질문">자주 묻는 질문</a></b></td></tr>
<tr><td align="center">플러그인 하나 올리기</td><td align="center">같은 파일로 교체</td><td align="center">부르는 말과 요청 예시</td><td align="center">파일 · 설치 문제</td></tr>
</tbody>
</table>

<p align="center"><b><a href="#결과물-미리-보기">👀 결과물 미리 보기</a></b></p>

<p align="center">
  <img src="docs/images/flow.svg" alt="쓰는 흐름: 자료 올리기 → 말하기 → 받기" width="100%">
</p>

<br>

---

# 📘 소개

## 만들 수 있는 것

<table>
<thead><tr><th nowrap>부르는 말</th><th>영어</th><th>국어</th><th>수학</th></tr></thead>
<tbody>
<tr><td nowrap align="center"><kbd>분석:</kbd></td><td><b>지문분석</b>: 원본 문제, 수업자료(문장 카드), 단어 목록, 해석, 문장 요약, 단어 시험, 어법</td><td><b>지문 자료</b>: 풀기, 구조, 본문, 문항, 확인</td><td><b>문제지와 해설지</b>: 대표 문항, 유제, 서술형과 풀이</td></tr>
<tr><td nowrap align="center"><kbd>변형:</kbd></td><td><b>변형 문제</b>: 한 지문으로 2문항(선택형 1 + 서술형 1)</td><td><b>변형 문제</b>: 한 지문으로 변형 세트</td><td><b>유제</b>: 문제지 속 유제 네 문항</td></tr>
<tr><td nowrap align="center"><kbd>동형:</kbd></td><td><b>동형 문제</b>: 원본과 같은 발문·유형·글 구조로 <b>새로 쓴 지문</b> 2문항</td><td><b>동형 문제</b>: 원본과 같은 갈래·글 구조로 <b>새로 쓴 지문</b>에 원본과 같은 발문 유형의 문항, 원본과의 구조 대응표</td><td><b>동형 문제</b>: 원본과 같은 유형·풀이 구조에 수·조건만 바꾼 새 문항, 문제지와 해설지</td></tr>
<tr><td nowrap align="center"><kbd>예상:</kbd></td><td><b>실전 예상 문제지</b>: 시험 범위 지문을 모아 10문항씩 한 회로 만든 수능 꼴 2단 시험지(지문 하나에 한 문항, 원래 나온 유형은 빼고), 출제 구성표, 정답과 해설</td><td><b>실전 예상 문제지</b>: 시험 범위 지문 여럿에 새 문항을 붙여 한 회로, 출제 구성표, 정답과 해설</td><td><b>실전 예상 문제지</b>: 시험 범위 유형으로 새 문항, 배점 [3점]·[4점], 빠른 정답·출제 구성표·해설지</td></tr>
<tr><td nowrap align="center"><kbd>대비:</kbd></td><td>한 지문으로 <b>지문분석 → 변형 문제 → 동형 문제</b>를 차례로 만들어 한 세트로 묶습니다. 시험 범위 지문이 여럿이면 <b>실전 예상 문제지</b>까지 만듭니다.</td><td>한 지문으로 <b>지문 자료 → 변형 문제 → 동형 문제</b>를 차례로 만듭니다. 지문이 여럿이면 <b>실전 예상 문제지</b>까지 만듭니다.</td><td>문항마다 <b>문제지와 해설지</b>(유제 포함) → <b>동형 문제</b>를 만듭니다. 문항이 여럿이면 <b>실전 예상 문제지</b>까지 만듭니다.</td></tr>
</tbody>
</table>

> - **강사용과 학생용이 짝으로 나옵니다.** 강사용은 학생과 같은 문제에 문항마다 정답, 해설, 지도할 말이 붙습니다.
> - 영어 자료는 `1 수업`(원본 문제, 수업자료, 단어 목록), `2 복습`(해석, 문장 요약, 단어 시험, 어법), `3 평가`(변형 문제, 동형 문제, 실전 예상 문제) 폴더로 나뉘고, 강사용·학생용마다 **한 파일로 묶은 통합본 PDF**도 함께 나옵니다.

<p align="center">
  <img src="docs/images/sets.svg" alt="영어 한 지문으로 나오는 자료: 1 수업, 2 복습, 3 평가" width="100%">
</p>

## 결과물 미리 보기

플러그인이 직접 지은 짧은 본보기 지문으로 만든 실제 쪽입니다. 그림을 누르면 크게 볼 수 있습니다.

<table>
<thead><tr><th>영어 지문분석 · 강사용 문장 카드</th><th>영어 지문분석 · 학생용 수업자료</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/en-analysis-teacher.png" alt="영어 지문분석 강사용 문장 카드" width="100%"></td>
<td><img src="docs/images/pages/en-analysis-student.png" alt="영어 지문분석 학생용 수업자료" width="100%"></td>
</tr></tbody>
<thead><tr><th>영어 변형 문제 · 학생용</th><th>영어 변형 문제 · 강사용 해설과 강의</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/en-variant-student.png" alt="영어 변형 문제 학생용" width="100%"></td>
<td><img src="docs/images/pages/en-variant-teacher.png" alt="영어 변형 문제 강사용" width="100%"></td>
</tr></tbody>
<thead><tr><th>영어 동형 문제 · 학생용</th><th>영어 동형 문제 · 강사용 강의</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/en-isomorph-student.png" alt="영어 동형 문제 학생용" width="100%"></td>
<td><img src="docs/images/pages/en-isomorph-teacher.png" alt="영어 동형 문제 강사용" width="100%"></td>
</tr></tbody>
<thead><tr><th>영어 실전 예상 문제지 · 학생용</th><th>영어 실전 예상 문제지 · 강사용 정답과 해설</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/en-mock-student.png" alt="영어 실전 예상 문제지 학생용" width="100%"></td>
<td><img src="docs/images/pages/en-mock-teacher.png" alt="영어 실전 예상 문제지 강사용" width="100%"></td>
</tr></tbody>
<thead><tr><th>국어 지문 자료 · 풀기</th><th>국어 지문 자료 · 구조</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/ko-solve.png" alt="국어 지문 자료 · 풀기" width="100%"></td>
<td><img src="docs/images/pages/ko-structure.png" alt="국어 지문 자료 · 구조" width="100%"></td>
</tr></tbody>
<thead><tr><th>국어 변형 문제 · 학생용</th><th>국어 변형 문제 · 강사용 해설</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/ko-variant-student.png" alt="국어 변형 문제 · 학생용" width="100%"></td>
<td><img src="docs/images/pages/ko-variant-teacher.png" alt="국어 변형 문제 · 강사용 해설" width="100%"></td>
</tr></tbody>
<thead><tr><th>국어 동형 문제 · 새로 쓴 지문</th><th>국어 동형 문제 · 원본과의 구조 대응</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/ko-isomorph-student.png" alt="국어 동형 문제 · 새로 쓴 지문" width="100%"></td>
<td><img src="docs/images/pages/ko-isomorph-teacher.png" alt="국어 동형 문제 · 원본과의 구조 대응" width="100%"></td>
</tr></tbody>
<thead><tr><th>국어 실전 예상 문제지 · 학생용</th><th>국어 실전 예상 문제지 · 출제 구성표와 해설</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/ko-mock-student.png" alt="국어 실전 예상 문제지 · 학생용" width="100%"></td>
<td><img src="docs/images/pages/ko-mock-teacher.png" alt="국어 실전 예상 문제지 · 출제 구성표와 해설" width="100%"></td>
</tr></tbody>
<thead><tr><th>수학 문제지</th><th>수학 해설지</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/math-problem.png" alt="수학 문제지" width="100%"></td>
<td><img src="docs/images/pages/math-solution.png" alt="수학 해설지" width="100%"></td>
</tr></tbody>
<thead><tr><th>수학 동형 문제 · 문제지</th><th>수학 동형 문제 · 해설지</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/math-isomorph-problem.png" alt="수학 동형 문제 · 문제지" width="100%"></td>
<td><img src="docs/images/pages/math-isomorph-solution.png" alt="수학 동형 문제 · 해설지" width="100%"></td>
</tr></tbody>
<thead><tr><th>수학 실전 예상 문제지 · 문제지</th><th>수학 실전 예상 문제지 · 해설지</th></tr></thead>
<tbody><tr>
<td><img src="docs/images/pages/math-mock-problem.png" alt="수학 실전 예상 문제지 · 문제지" width="100%"></td>
<td><img src="docs/images/pages/math-mock-solution.png" alt="수학 실전 예상 문제지 · 해설지" width="100%"></td>
</tr></tbody>
</table>

> 영어 원본 문제 강사용(정답 근거와 오답 까닭)도 함께 나옵니다: [그림 보기](docs/images/pages/en-original-teacher.png)

## 이런 원칙으로 만들었습니다

- **올려 주신 자료만 씁니다**<br>
  지문과 선지는 시험지 글자 그대로 옮기고, 없는 지문을 지어내지 않습니다. 자료가 없으면 올려 달라고 합니다.

- **말씀하신 것만 만듭니다**<br>
  시험지 한 회나 교재 여러 쪽처럼 지문이 여럿이면, 몇 번(어느 쪽) 지문으로 무엇을 만들지 여쭤본 뒤 만듭니다. 모든 지문을 한꺼번에 만들지 않습니다.

- **문항끼리 답을 알려 주지 않게 합니다**<br>
  한 문항의 발문, 선지, 표가 다른 문항의 답을 알려 주지 않는지 따로 검사합니다. 정답 번호가 한쪽으로 몰리지 않게 고르게 놓습니다.

- **정답을 다시 풉니다**<br>
  자료를 만든 뒤 검사 도구를 돌리고, 정답을 가린 채 한 번 더 풀어 적힌 답과 맞춰 봅니다.

- **한글 프로그램이 없어도 hwpx가 나옵니다**<br>
  hwpx는 한글을 켜지 않고 만듭니다. 받은 hwpx를 한글에서 열어 쪽이 밀리지 않았는지 한 번 봐 주세요.

- **따로 설치할 것이 없습니다**<br>
  처음 쓸 때 필요한 프로그램(파이썬 꾸러미, 쪽을 그리는 브라우저)이 있는지 스스로 점검하고, 없으면 알아서 설치합니다. 글꼴도 플러그인 안에 들어 있습니다.

<br>

---

# 🧩 설치와 업데이트

## 설치하기

쓰시는 곳에 맞게 하나만 고르세요.

| 쓰는 곳 | 방법 |
|---|---|
| **Claude 데스크톱 앱** | 플러그인 zip 하나를 올립니다 |
| **Claude Code** (터미널) | 플러그인 명령 두 줄 |

### Claude 데스크톱 앱

<p align="center">
  <img src="docs/images/install.svg" alt="Claude 데스크톱 앱 설치 순서: zip 받기 → 플러그인 → 올리기 → 확인" width="100%">
</p>

#### 1단계: 앱 설치와 기능 켜기

[Claude 데스크톱 앱](https://claude.ai/download)을 설치하고 로그인합니다. 설정 → **기능**에서 **파일 생성 및 편집**과 **파일 생성 중 인터넷 사용**을 켭니다. 허용된 웹사이트는 기본값 그대로 두셔도 됩니다.

#### 2단계: 플러그인 zip 내려받기

[릴리스 페이지](https://github.com/akaz01/claude-tutor/releases/latest)의 **Assets**에서 `exam-prep.zip`을 내려받습니다.

> **주의:** `Source code`는 받지 않습니다.

#### 3단계: 플러그인 올리기

왼쪽 메뉴 **플러그인** → 오른쪽 위 **추가** → **플러그인 업로드**에서 `exam-prep.zip`을 고르고 **업로드**를 누릅니다. "Exam prep 플러그인이 추가되어 사용할 준비가 되었습니다"가 뜨면 끝입니다.

> **주의:** zip의 **압축을 풀지 말고** 그대로 올립니다.

#### 4단계: 확인하기

새 대화에서 아래처럼 써 보세요. 필요한 프로그램을 점검하고, 없으면 알아서 설치한 뒤 결과를 알려 드립니다.

```text
대비: 점검해 줘
```

### Claude Code (플러그인)

```text
# 마켓플레이스 추가
/plugin marketplace add akaz01/claude-tutor

# 플러그인 설치
/plugin install tutor-kit@claude-tutor
```

설치한 뒤 Claude Code를 다시 시작합니다. 컴퓨터에 파이썬이 없으면 처음 쓸 때 Claude가 알아서 설치합니다(관리자 암호가 필요 없는 방식).

## 최신판으로 업데이트하기

> 새 판이 나오면 [업데이트 소식](#업데이트-소식)에 무엇이 바뀌었는지 적어 둡니다. 지금 최신판: [![release](https://img.shields.io/github/v/release/akaz01/claude-tutor?label=&color=2ea44f)](https://github.com/akaz01/claude-tutor/releases/latest)

### Claude 데스크톱 앱

[릴리스 페이지](https://github.com/akaz01/claude-tutor/releases/latest)에서 새 `exam-prep.zip`을 받아 설치할 때처럼 **플러그인 → 추가 → 플러그인 업로드**로 올립니다. "기존 플러그인을 교체하시겠습니까?"가 뜨면 **교체**를 누릅니다.

### Claude Code (플러그인)

터미널에서 아래 두 줄을 입력하고 Claude Code를 다시 시작합니다.

```bash
claude plugin marketplace update claude-tutor
claude plugin update tutor-kit@claude-tutor
```

<br>

---

# ✍️ 사용하기

## 이렇게 쓰세요

자료 파일(교과서, 교재, 모의고사, 수능 문제)을 올리고, 대화의 첫 마디를 아래처럼 시작합니다. 말로 부탁하셔도 됩니다.

| 하고 싶은 일 | 이렇게 시작하세요 |
|---|---|
| 영어 지문분석 | `분석: 고2 3월 모의고사 영어 31번` |
| 국어 지문 자료 | `분석: 고3 수능 국어 독서 첫 지문` |
| 수학 문제지와 해설지 | `분석: 고1 중간고사 수학 12번` |
| 변형 문제 | `변형: 고2 3월 모의고사 영어 31번` |
| 동형 문제 | `동형: 고2 3월 모의고사 영어 31번`, `동형: 고1 중간고사 수학 12번` |
| 실전 예상 문제지 | `예상: 고3 영어 중간고사 범위 지문 10개`, `예상: 고2 국어 기말고사 범위` |
| 지문분석부터 변형·동형까지 한 번에 | `대비: 고2 3월 모의고사 영어 31번` |

- 지문이 여럿 든 자료를 올리면 **몇 번(어느 쪽) 지문으로 무엇을 만들지** 함께 말해 주세요. 말하지 않으시면 만들기 전에 여쭤봅니다.
- 과목, 학년, 시험 이름이나 교재 이름을 함께 알려 주시면 묻는 것이 줄어듭니다.

## 결과물 받기

- **Claude 데스크톱 앱:** 다 만들면 대화창에 파일이 뜨고 **모두 다운로드** 단추가 생깁니다.
- **Claude Code:** 작업 폴더 아래 `시험대비자료` 폴더가 저절로 생기고, 그 안에 강사용·학생용으로 나뉘어 저장됩니다.

## 자주 묻는 질문

**한글 프로그램이 꼭 있어야 하나요?**<br>
아닙니다. hwpx는 한글 없이 만들어집니다. 받은 뒤 한글에서 열어 쪽이 밀리지 않았는지 한 번 봐 주세요.

**"필요한 프로그램을 설치하고 있습니다"라고 나와요.**<br>
처음 쓸 때 한 번 나오는 정상 안내입니다. 데스크톱 앱에서는 Claude의 작업 공간에만 설치되고, 선생님 컴퓨터는 바뀌지 않습니다.

**설치가 안 된다고 나와요(데스크톱 앱).**<br>
설정 → 기능에서 **파일 생성 중 인터넷 사용**이 켜져 있는지 확인해 주세요.

**글꼴이 없다고 나와요.**<br>
플러그인 파일이 덜 올라간 것입니다. `exam-prep.zip`을 압축을 풀지 말고 다시 올려 주세요.

<br>

---

# 📣 소식

## 업데이트 소식

### 2026-12-12 갱신 (0.1.0)

- **수능 꼴 실전 모의고사**(`모의고사:`): 실제 수능 문제지 꼴(교시 타원, 영역 제목, 홀수형, 수험 번호 칸, 2단 문항)로 새 문항 한 회와 '정답 및 해설' 해설지를 만듭니다. 2028학년도 수능 체제의 국어·수학·영어·한국사·통합사회·통합과학. 예: `모의고사: 고3 영어 1회`
- **학원 시험지 꼴 선택**: 수능 꼴 문제지에서 교시 타원과 홀수형을 빼고, 짧은 문항이 많을 때 한 단에 문항을 더 넣고 (영어는) 글자를 한 단계 줄여 쪽 수를 줄일 수 있습니다. "교시·홀수형 빼고 쪽 수 줄여 줘"처럼 말하면 됩니다(영어 80문항이 25쪽에서 20쪽으로).
- **영어 변형 문제는 지문 문장도 바꿔 씁니다**: 문항 꼴만 바꾸지 않고 지문의 구문과 어휘를 바꿔 새 문장으로 냅니다(뜻과 사실, 묻는 자리와 근거 말은 그대로). 바꾼 뒤 해설이 예전 문장을 인용하고 있으면 검사가 잡습니다.
- **영어 선지 수준**: 요약문 완성 등의 선지를 고등 시험 수준 어휘와 그럴듯한 오답으로 씁니다. 대명사·삽입 문항에서 답이 둘로 읽히는 자리를 피하도록 출제 기준을 더했습니다.

### 0.1.0 (2026-11-28) — 첫 공개

- 국어·영어·수학 `분석:`, 변형 문제(`변형:`), 동형 문제(`동형:`), 실전 예상 문제지(`예상:`), `대비:`
  - 국어 동형 문제: 원본과 같은 갈래·글 구조로 새로 쓴 지문에 원본과 같은 발문 유형의 문항. 새 지문이 원본 문장을 옮겨 쓰면 멈춥니다.
  - 국어 실전 예상 문제지: 시험 범위 지문 여럿에 새 문항을 붙여 한 회로 묶습니다.
  - 수학 동형 문제·실전 예상 문제지: 원본과 같은 풀이 구조의 새 문항, 시험 범위 유형의 한 회 시험지(배점 [3점]·[4점]). 문항마다 검산합니다.
- 결과는 PDF와 hwpx, 강사용과 학생용
- Claude 데스크톱 앱과 Claude Code에서 플러그인 하나로 동작하고, 필요한 프로그램은 알아서 설치합니다
- 글꼴(Noto Sans KR, Noto Serif KR, STIX Two Math, Tinos)이 들어 있어 인터넷 글꼴을 받지 않습니다

**업데이트:** 데스크톱 앱은 새 `exam-prep.zip`을 올려 **교체**하고, Claude Code는 아래 두 줄을 입력합니다.

```bash
claude plugin marketplace update claude-tutor
claude plugin update tutor-kit@claude-tutor
```

<br>

---

# 🔒 안전하게 쓰기

## 꼭 확인해 주세요

> **결과물은 초안입니다.** 학생에게 나눠 주기 전에 정답과 해설을 한 번 확인해 주세요.

- **올리는 자료의 저작권:** 교과서, 교재, 모의고사, 수능 문제의 지문과 문항은 출판사와 출제 기관에 저작권이 있습니다. 만든 자료는 수업에만 쓰고, 다른 곳에 올리거나 팔지 마세요.
- **학생 정보:** 학생 이름, 연락처가 든 자료는 올리지 마세요.

<br>

---

# 📮 문의와 라이선스

## 문의와 오류 제보

> 사용 문의, 버그나 오류 제보: **akazhoon@gmail.com**

어떤 자료로 어떤 요청을 했는지, 어떤 결과가 나왔는지 적어 주시면 빨리 고칠 수 있습니다.

## 라이선스

Copyright (c) 2026 AkazHoon

claude-tutor는 [크리에이티브 커먼즈 저작자표시-비영리 4.0 국제 라이선스(CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.ko)를 따릅니다. 전문은 [LICENSE](LICENSE)에 있습니다.

- **할 수 있는 것:** 이 플러그인으로 만든 자료를 학원, 교습소, 공부방, 과외 수업에 쓰는 것은 따로 허락받지 않아도 됩니다. 출처(AkazHoon, claude-tutor)를 표시하면 비영리 목적으로 자유롭게 쓰고, 고치고, 나눌 수 있습니다.
- **허락이 필요한 것:** 플러그인 자체(스킬, 코드, 문서)를 팔거나 유료 서비스·유료 강의에 넣는 것

## 출처

아래 구성 요소는 claude-tutor의 라이선스가 아니라 각자의 원래 라이선스를 따릅니다.

- 글꼴: Noto Sans KR, Noto Serif KR, STIX Two Math, Tinos (SIL Open Font License 1.1). 라이선스 글은 `skills/exam-prep/assets/fonts/`의 `OFL-*.txt`에 있습니다.
- 한글 문서 골격: python-hwpx의 Skeleton.hwpx (Apache-2.0)

<br>

---

# 🛠 구성

```
skills/exam-prep/SKILL.md     스킬 본문
skills/exam-prep/references/  과목별 자료 꼴과 검토 기준
skills/exam-prep/scripts/     자료 만들기, 검사, PDF·hwpx 저장 도구
skills/exam-prep/assets/      글꼴
skills/exam-prep/examples/    직접 지은 짧은 본보기 자료
.claude-plugin/               Claude Code 플러그인과 마켓플레이스
```
