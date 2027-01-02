# SPEC: yRocket's Engineering Praxis: Posts and Codes 홈페이지

| 항목 | 값 |
|---|---|
| 대상 | https://ykim2718.github.io/ |
| 저장소 | `ykim2718/ykim2718.github.io`, branch `main` |
| 이 SPEC이 기술하는 페이지 | Version 38 |
| SPEC 작성일 | 2026-12-31 |

이 문서는 spec의 네 요소로 구성한다.

| 장 | 요소 | 내용 |
|---|---|---|
| 1 | Scope and Context | 작업 원칙, 파일 구성, 대상 repo |
| 2 | Data Schema | 페이지가 읽는 데이터의 형식과 만드는 규칙, 폴더 카드 목록 |
| 3 | Behavior | 화면의 구성과 동작, 디자인, 자동 갱신 |
| 4 | Acceptance Criteria | 완료로 볼 수 있는 확인 항목 |

## 1. Scope and Context (범위와 배경)

### 1.1 운영 원칙 (SPEC as SOURCE)

1. 이 문서가 원본이고, 코드는 이 문서를 구현한 결과다.
2. 변경은 SPEC을 먼저 고친 뒤 코드에 반영하고, 둘을 같은 commit에 넣는다.
3. SPEC과 코드가 다르면 SPEC이 맞다. 코드를 SPEC에 맞춘다.
4. 페이지를 고칠 때마다 Version을 1 올리고 Updated 시각을 바꾼다. 매일 자동 갱신되는 데이터와 OPERATIONS-SPEC.md 3.2의 새 폴더 카드 추가는 여기에 해당하지 않는다.
5. 반영 후 4장의 확인 항목을 모두 통과해야 완료다.

### 1.2 파일 구성

```
ykim2718.github.io/
├─ SPEC.md                              이 문서 (개발 SPEC)
├─ OPERATIONS-SPEC.md                   운영 SPEC
├─ CLAUDE.md                            작업 규칙 (SPEC 먼저 수정, 항상 main에 push)
├─ index.html                           페이지 전체 (CSS, JavaScript 포함)
├─ manifest.json                        휴대폰 홈 화면에 추가할 때의 이름과 아이콘
├─ apple-touch-icon.png                 아이폰 홈 화면 아이콘 (180×180)
├─ icon-192.png, icon-512.png           안드로이드 홈 화면과 브라우저 탭 아이콘
├─ contributions.json                   기여 달력 데이터 (자동 생성)
├─ recent.json                          Recent Posts 데이터 (자동 생성)
├─ notes.json                           문서 목록 데이터 (자동 생성)
├─ excerpts.json                        글 요약 데이터 (자동 생성)
├─ log.json                             업데이트 기록 (자동 생성)
├─ scripts/contributions.py             앞의 세 JSON을 만드는 스크립트
├─ scripts/daily.py                     매일 갱신을 시작할 시각인지 정하는 스크립트
├─ scripts/new_folders.py               새 폴더를 찾고 폴더 카드의 규칙을 검사하는 스크립트
├─ scripts/add_folder_cards.py          Claude에게 새 폴더의 설명과 그림을 받아 검사하고 추가하는 스크립트
├─ scripts/add_excerpts.py              Claude에게 글 요약을 받아 검사하고 excerpts.json에 넣는 스크립트
├─ scripts/update_log.py                무엇이 바뀌었는지 세어 log.json에 적는 스크립트
├─ scripts/check_operations.py          운영 SPEC의 합격 기준을 검사하고, 되돌리고, 알리는 스크립트
├─ scripts/diagnose_operations.py       Claude에게 불합격의 원인과 SPEC 수정안을 받아 issue에 쓰는 스크립트
├─ .github/workflows/daily.yml          매일 04:00에 아래 작업을 시작하는 예약
├─ .github/workflows/contributions.yml  자동 갱신 작업
├─ thumbs/<repo>/<폴더>.svg              폴더 카드 그림
├─ thumbs/folder.svg                    그림이 아직 없는 새 폴더의 기본 그림
├─ .claude/skills/spec-driven-operation/SKILL.md  SPEC대로 코드를 맞추는 작업 순서
├─ .claude/skills/new-folder-cards/SKILL.md  새 폴더 카드를 추가하는 작업 순서
└─ .claude/skills/sdo/SKILL.md         위 작업의 짧은 이름 (/sdo)
```

- 외부 라이브러리와 빌드 과정 없이 `index.html` 하나로 동작한다.
- GitHub Pages가 `main` branch를 그대로 게시한다.
- 자동 생성 파일은 손으로 고치지 않는다.

### 1.3 대상 repo

AIML, MLOps, Semiconductor, Snippets, MongoDB, SandBox4Python, Math의 7개다. 카드, 문서 목록, 기여 달력, Recent Posts, 검색이 모두 이 7개만 다룬다.

## 2. Data Schema (데이터 형식)

### 2.1 문서 목록 (`notes.json`)

매일 자동으로 갱신된다. 폴더 설명은 `index.html`의 `FOLDERS`에 두며, 새 폴더의 설명은 OPERATIONS-SPEC.md 3.2의 작업이 추가한다.

- 형식: `{asof, total: {posts, code, charts, slides}, repos: {repo: {n: {폴더: 파일 수}, d: {문서 경로: 제목}, b: [문서의 Git 값]}}}`. `b`는 `d`와 같은 순서이며 내용이 바뀐 문서를 셀 때(2.5) 쓴다
- 2.6에 없는 새 폴더나 2.6에 있는데 repo에서 없어진 폴더는 자동 갱신 작업에 경고로 남긴다.
- 폴더 안에 있는 파일만 대상이다. 이름이 `.`으로 시작하는 최상위 폴더는 뺀다.
- 문서는 `.md` 파일이다. 제목은 문서의 첫 `#` 제목에서 `*`, 백틱, 그림 문자를 지운 것이며 `$R^2$`는 `R²`로 바꾼다. `#` 제목이 없으면 파일 이름을 쓴다.
- Snippets는 최상위 폴더 이름만 싣고 파일 수는 0으로 둔다.
- `total`은 달력 밑의 전체 통계다. 이름이 `.`으로 시작하는 최상위 폴더는 뺀다.

| 항목 | 세는 것 |
|---|---|
| posts | 모든 카드의 문서. 영어판과 한국어판은 한 문서로 센다 |
| code | 폴더 안의 코드 파일. Snippets도 센다. 종류는 스크립트의 `CODE`에 둔다. 내려받은 라이브러리와 자동으로 만든 파일이 든 폴더(`node_modules`, `packages`, `build`, `dist`)는 뺀다 |
| charts | 폴더 안의 HTML 파일 중 움직여 볼 수 있는 그래프. Plotly나 Bokeh로 그렸거나, SVG 그림과 값을 바꾸는 막대(`type="range"`)가 함께 있는 파일이다. 파일 이름에 `slides`가 있는 강의 슬라이드와 Snippets는 뺀다 |
| slides | 폴더 안의 슬라이드 파일. 쪽수가 아니라 파일 수다. PowerPoint 파일(`.pptx`, `.ppt`)과 이름에 `slides`가 있는 HTML 파일을 센다. Snippets는 뺀다 |

- 다음 문서는 제목을 직접 정한다. 스크립트의 `TITLES`에 둔다.

| repo | 문서 | 제목 |
|---|---|---|
| AIML | `Metrics/R2/R2-MAPE/r2-vs-mape-ko.md` | Relationship Between R² and MAPE: Experiment and Derivation |
| AIML | `Prompt-Engineering/ChatGPT-Debugging/chatgpt-debugging-ko.md` | How to Use ChatGPT for Debugging |
| AIML | `Prompt-Engineering/RM-AI-Prompt/literary-analysis-ko.md` | RM AI Prompt: Literary Analysis of a Novel |
| AIML | `Prompt-Engineering/RM-AI-Prompt/math-problem-generation-ko.md` | RM AI Prompt: Math Problem Generation for Middle and High School |
| AIML | `Prompt-Engineering/RM-AI-Prompt/youtube-lecture-extraction-ko.md` | RM AI Prompt: Extracting Material from English YouTube Lectures |
| MLOps | `Ubuntu/ubuntu-nomachine-remote-setup-ko.md` | Ubuntu Remote Access Server Setup with NoMachine |
| MLOps | `Workflow/Prefect/sow-ko.md` | Statement of Work |
| SandBox4Python | `yPython on Deep Learning/YOLO-Carparts/README.md` | YOLO Training Material: 10 Tasks on Carparts-seg |

### 2.2 기여 달력 (`contributions.json`)

- 기여 1건은 대상 repo의 기본 branch에 있는 commit 중 GitHub가 작성자를 `ykim2718`로 연결한 것 1개다. Claude가 작성자인 commit, issue, PR은 세지 않는다.
- 날짜는 commit에 적힌 현지 날짜다.
- 색 4단계는 그해 기여가 있는 날들의 기여 수를 4등분하는 세 값으로 나눈다. 세 값 중 그날의 기여 수보다 작은 값의 개수에 1을 더한 것이 단계다. 그래서 기여 수가 고르지 않은 해에는 쓰이지 않는 단계가 있다.
- 형식: `{asof, years: {연도: [날마다의 색 단계 0~4, 날마다의 기여 수]}}`

### 2.3 Recent Posts (`recent.json`)

- 문서가 있는 repo의 폴더 안 `.md`가 대상이며 `README.md`는 뺀다.
- 내용이 바뀐 마지막 commit의 시각으로 순서를 정한다. 이름이나 위치만 바뀐 것은 변경으로 보지 않는다.
- 영어판과 한국어판은 한 문서로 세고, 둘 중 늦게 바뀐 시각을 쓴다. 연결은 영어판을 우선한다.
- 제목은 2.1의 목록과 같다.
- `added`는 문서가 그 repo에 처음 올라온 날짜다. 영어판과 한국어판 중 이른 날짜를 쓰고, 이름이나 위치가 바뀐 것은 이어서 본다. 이름과 함께 내용을 고쳤어도 절반 이상이 같으면 같은 문서로 본다.
- 형식: `[{repo, title, path, date, added}]`, 최신순. 최근 10개와, 그 밖에 14일 이내에 바뀐 문서 전부를 싣는다

### 2.4 글 요약 (`excerpts.json`)

- 2.1의 모든 문서를 영문 약 50단어로 요약한다. 40~60단어를 허용한다. 한국어 문서도 영문으로 요약한다.
- 영어판을 읽고, 없으면 한국어판을 읽는다. 길이와 관계없이 끝까지 읽는다.
- 형식: `{<repo>/<-ko와 .md를 뺀 문서 경로>: {blob, text}}`. `blob`은 요약한 파일의 내용이 바뀌었는지 알아보는 Git 값이다.
- 요약할 내용이 없는 문서는 `text`를 비워 둔다.

### 2.5 업데이트 기록 (`log.json`)

- 작업(`OPERATIONS-SPEC.md`)을 한 번 실행할 때마다 한 건, 페이지의 새 버전마다 한 건을 적는다. 페이지를 고친 직후의 작업은 바뀐 항목도 실패도 없으면 적지 않는다. 예약 작업과 손으로 실행한 작업은 바뀐 것이 없어도 적는다.
- 작업을 시작하기 전과 끝난 뒤의 데이터를 비교해 다음을 센다. 이 수를 모두 더한 것이 항목 수다.

| 세는 것 | 기준 |
|---|---|
| posts added, changed, removed | 2.1의 문서. 영어판과 한국어판은 한 문서로 세고, 둘 중 하나라도 내용이 바뀌면 changed다. 위치나 이름이 바뀐 문서는 removed와 added로 센다 |
| folder cards added | OPERATIONS-SPEC.md 3.2에서 추가한 카드 |
| excerpts written, removed | OPERATIONS-SPEC.md 3.3에서 새로 쓰거나 지운 요약 |
| contributions added | 2.2의 기여 합계가 늘어난 수 |

- 새 버전의 내용은 그 버전을 처음 올린 commit의 제목이다. 그래서 commit 제목은 바뀐 점을 알 수 있는 영어로 쓴다.
- 최신 300건만 둔다.
- 운영 검사의 결과는 그 실행의 기록에 `check`로 넣는다. `OPERATIONS-SPEC.md` 3.10을 따른다.
- `check`의 형식: `{at, spec, operations, passed, failed: [{id, name, seen, due}], cause, response, verified}`. `name`, `cause`, `response`는 영어다. `due`는 `OPERATIONS-SPEC.md` 4장 C1의 한계 시각이며 C1에만 있다. 없는 옛 기록은 `04:30`으로 본다. `verified`는 되돌린 뒤의 검사에 합격했는지이며, 되돌리지 않았으면 없다
- `by`는 매일 갱신을 시작시킨 쪽이다: `claude`, `github`, `person`. `kind`가 `scheduled`인 기록에만 있고, 없는 옛 기록은 `github`로 본다
- 형식: `[{at, kind, by, n, changes: [{text, names}], failed, check}]`, 최신순. 새 버전은 `{at, kind: "page", version, text}`

### 2.6 폴더 카드 목록

설명과 그림의 규칙은 다음과 같다. `scripts/new_folders.py`가 검사한다.

| 항목 | 규칙 |
|---|---|
| 설명 | 폴더의 내용을 알리는 짧은 영어 구. 60자 이하이며 마침표를 붙이지 않는다. `<`, `>`, `\|`, `"`, `\`, 백틱은 쓰지 않는다 |
| 그림 파일 | `thumbs/<repo>/<폴더>.svg`. `viewBox`는 `0 0 400 400`, `title`은 폴더 이름, `desc`는 설명과 같다 |
| 그림 내용 | 검은 바탕에 폴더 주제를 나타내는 선과 도형. 글자는 꼭 필요할 때만 짧게 쓴다 |
| 색 | 바탕 `#000000`, 주된 색 `#56b4e9` `#ff9f1c` `#1fc18e`, 보조 색 `#ece133` `#e08fd0` `#3b86b5`, 축과 배경 요소 `#7d8aa0` `#1d2430`, 글자 `#ffffff` |
| 요소 | `g`, `rect`, `path`, `circle`, `ellipse`, `text`만 쓴다. 속성은 기존 그림에 쓰인 모양과 색 속성만 쓰고, 링크, 스크립트, `style`은 쓰지 않는다 |

| repo | 폴더 | 설명 |
|---|---|---|
| AIML | Active-Learning | Choosing the next experiment |
| AIML | AI Assistant | How Claude Code loads its rules |
| AIML | AIOps | Running the work around a model |
| AIML | Deployment | Drift detection and correction after deployment |
| AIML | EDA | Data types, outliers, noise and variability |
| AIML | Feature-Engineering | From raw traces to features |
| AIML | Marketing | Marketing work that uses AI |
| AIML | Metrics | Agreement between prediction and measurement |
| AIML | Models | Neural networks, regression, validation and uncertainty |
| AIML | Prompt-Engineering | Writing prompts and reducing hallucination |
| MLOps | Data-Infrastructure | Databases, queues and streams |
| MLOps | Docker | Containers for the MLOps stack |
| MLOps | GitHub | Git and GitHub Actions |
| MLOps | Ubuntu | Ubuntu command line and remote access |
| MLOps | VS-Code | VS Code with Docker Desktop |
| MLOps | Windows | Windows, SSH and network drives |
| MLOps | Workflow | Prefect workflows for AI/ML |
| Semiconductor | AI-Aided-Design | AI-aided semiconductor design |
| Semiconductor | AI-Device-Modeling | AI-powered device modeling |
| Semiconductor | AI-Variability-Modeling | Variability modeling with AI |
| Semiconductor | AI-Yield-Prediction-Market | Companies in AI yield prediction |
| Semiconductor | MPC-vs-MPW | Multi-project chip and multi-project wafer |
| Semiconductor | nvSRAM | Non-volatile SRAM technology |
| Semiconductor | STDF | Standard Test Data Format |
| Semiconductor | TSMC-AI-FinFET-GAA | FinFET and gate-all-around transistors |
| Snippets | Awk | Column extraction scripts |
| Snippets | Bash | Shell script |
| Snippets | Bootstrap | Web page layout examples |
| Snippets | C++ | Windows desktop programs in C++ |
| Snippets | CShell | C shell script |
| Snippets | Excel | VBA macros and ribbon |
| Snippets | Fortran | Fortran, also called from Python |
| Snippets | HTML | Network diagram page |
| Snippets | Javascript | JavaScript and a REST API |
| Snippets | KShell | Korn shell scripts |
| Snippets | Node.js | Server-side JavaScript |
| Snippets | Perl | Text processing scripts |
| Snippets | Powershell | Windows automation scripts |
| Snippets | Python | Python grammar, modules and GUI |
| Snippets | React.js | Component-based web pages |
| MongoDB | backup | Dump and restore scripts |
| MongoDB | data-ops | Field and collection edits |
| MongoDB | Mongo_REST_API | Read-only REST API |
| MongoDB | service | Windows service and port watchdog |
| MongoDB | setup | First connection and path setup |
| MongoDB | sharding | Sharded cluster scripts |
| SandBox4Python | Inbox | Python scripts by topic, waiting to be sorted |
| SandBox4Python | yPython on Deep Learning | CNN basics, YOLO tasks and datasets |
| SandBox4Python | yPython on Machine Learning | A place for machine learning code |
| SandBox4Python | Zen-of-Python | The guiding principles of Python |
| Math | Bayesian | Prior, posterior and marginal likelihood |
| Math | Distributions | The chi-squared distribution |
| Math | DOE | Design of experiments |
| Math | F1-Score | F1 from recall and false positive rate |
| Math | Geometry | Simplex and ternary diagram |
| Math | Graph-Theory | Bipartite graphs |
| Math | Hypothesis-Testing | Chi-squared test in SciPy |
| Math | Linear-Algebra | Vectors, rank, null space and SVD |
| Math | Notation | Conditioning and parameterization symbols |
| Math | Numerics | Area under a curve and log spacing |
| Math | Optimization | Lagrange multipliers |
| Math | R2-Aggregation | R² by aggregation level |
| Math | R2-Between-Within-Wafer | Between-wafer and within-wafer R² |
| Math | R2-Excel-vs-Sklearn | Why Excel and scikit-learn differ on R² |
| Math | Regression | OLS, PLS and regularization |
| Math | Relative-Error-Band | Relative error band on the 1:1 line |
| Math | Shapley-Decomposition | Splitting a total into fair shares |
| Math | Sharp-Upper-Bound | A bound that is attained |
| Math | Standard-Deviation-of-Standard-Deviations | How much a standard deviation varies |
| Math | Statistical Process Control | Control charts, capability and uniformity |
| Math | Time-Series | Stationary and non-stationary series |
| Math | Turing-Pattern | Spots, stripes and mazes from reaction and diffusion |
| Math | ZScore | z-scores and standard error |

## 3. Behavior (기능과 동작)

### 3.1 화면

위에서 아래로 3.1.1부터 3.1.7의 순서로 놓고, 3.1.8은 버튼을 눌렀을 때 그 위에 뜬다. 화면 문구는 영어로 쓴다.

#### 3.1.1 머리말

| 항목 | 내용 |
|---|---|
| 제목 (브라우저 탭 제목도 같음) | yRocket's Engineering Praxis: Posts and Codes |
| 버전 줄 (제목 바로 밑) | `Version 38 \| Created 2026-12-30 \| Updated 2027-01-02 1:35 AM CST` |
| `Log` 버튼 | 제목과 같은 줄의 오른쪽 끝. 누르면 업데이트 기록(3.1.8)이 뜬다 |
| 소개 | Posts and code on machine learning, mathematics, semiconductors and programming, collected from my GitHub repositories. |

- Created는 바꾸지 않는다.
- Updated는 미국 중부 시각이다. 겨울은 CST, 여름은 CDT로 쓴다.

#### 3.1.2 기여 달력

| 항목 | 규칙 |
|---|---|
| 위치 | 카드 위 |
| 왼쪽 | 연도 선택 목록과 그해 기여 합계. 최신 연도가 맨 위이며 기본 선택. 연도 상자, 합계 숫자, `contributions`는 가운데를 맞춘다. 좁은 화면에서는 상자 옆에 놓인 숫자와 `contributions`끼리 맞춘다 |
| 오른쪽 | 하루 한 칸의 1년 달력. 위에 월 이름, 왼쪽에 요일 이름 |
| 요일 | Sun, Mon, Tue, Wed, Thu, Fri, Sat 7개를 모두 표시. 가로로 밀어도 고정 |
| 칸 색 | 기여 없음 1단계와 기여 있음 4단계 |
| 칸에 마우스를 올릴 때 | `3 contributions on December 30, 2026` 형식. 없으면 `No contributions on …` |
| 달력 밑의 전체 통계 | 한 줄. `235 posts \| 2,775 code files \| 5 interactive charts \| 4 slide decks` 형식. 연도를 바꿔도 그대로다. 세는 기준은 2.1. 데이터를 못 읽으면 표시하지 않는다 |
| 데이터를 못 읽을 때 | `Contributions could not be loaded.` |

#### 3.1.3 분야 카드

카드 4개를 아래 순서로 놓는다. 이 카드는 흔들리지 않는다.

| 카드 | repo | repo 설명 |
|---|---|---|
| Machine Intelligence | AIML | Data analysis, features, models, metrics and deployment, with Python scripts |
| Machine Intelligence | MLOps | Running models with Docker, Prefect and GitHub Actions |
| Semiconductors | Semiconductor | AI for chip design, devices and yield, plus non-volatile memory and test data |
| Programming | Snippets | Example code by language, from Python and C++ to Fortran and shell |
| Programming | MongoDB | Scripts to install, back up and restore MongoDB on Windows, and a REST API |
| Programming | SandBox4Python | Python practice code by topic, with deep learning courses on CNN and YOLO |
| Mathematics | Math | Linear algebra, statistics, process control and design of experiments, with worked examples |

- repo마다 이름, 설명, 문서 수를 표시한다. 문서가 없는 repo는 폴더 수를 표시한다.
- 누르면 같은 페이지의 해당 repo 구역으로 이동한다.

#### 3.1.4 Recent Posts

- 카드 밑에 가장 최근에 바뀐 문서 10개를 최신순으로 보인다.
- 한 줄의 왼쪽에 제목, 오른쪽 끝에 `<repo>/<최상위 폴더> | <날짜>`를 표시한다. 예: `Math/Statistical Process Control | 2026-12-30`. 폴더는 한 단계만, 실제 이름 그대로 쓰고 `|` 앞뒤에 빈칸을 하나씩 둔다.
- 제목을 누르면 GitHub 문서가 열린다.
- 목록은 새 문서가 더 많아도 10개만 보인다.
- **`Excerpt` 버튼:** 제목 뒤에 두며, `New`나 `Updated` 배지가 있으면 그 뒤에 둔다. 누르면 제목 아래에 영문 요약(2.4)이 펼쳐지고 다시 누르면 접힌다. 처음에는 접혀 있다. 요약이 아직 없는 문서와 `excerpts.json`을 못 읽을 때는 버튼이 없다. 폴더 안의 문서 목록에도 똑같이 둔다.
- 제목 `Recent Posts` 옆에 작은 글씨로 `Latest 10 | 82 new and 60 updated in the last 14 days`처럼 배지가 붙는 전체 문서 수를 쓴다. 한쪽이 없으면 그쪽을 빼고, 둘 다 없으면 `Latest 10`만 쓴다.
- **`New`와 `Updated` 배지:** 한 문서에는 둘 중 하나만 붙인다. 10개가 넘어도 해당하는 모든 문서에 붙인다.

| 배지 | 기준 |
|---|---|
| `New` | 그 repo에 처음 올라온 지 14일 이내인 문서. 올린 뒤에 고쳤어도 `New`다 |
| `Updated` | 처음 올라온 지는 14일이 넘었고, 14일 이내에 내용이 바뀐 문서 |

- 14일은 페이지를 연 날(미국 중부 날짜)에서 그 날짜를 뺀 값이 14 이하인 것이고, 15일째부터 배지가 없어진다. 배지를 붙이는 곳은 다음 세 곳이다.
  - Recent Posts: 제목 바로 뒤
  - 폴더 안의 문서 목록: 제목 바로 뒤
  - 폴더 카드의 그림: 해당 문서가 하나라도 든 폴더의 왼쪽 위. `New 3`, `Updated 5`처럼 문서 수를 함께 쓰고, 숫자만 굵게 한다. 둘 다 있으면 `New`를 앞에 두고, 폭이 모자라면 `Updated`를 아래로 내린다. 영어판과 한국어판은 한 문서로 센다
- 데이터를 못 읽으면 이 구역을 없앤다.

#### 3.1.5 검색

- 입력란 문구는 `Search titles and folders`이며, 페이지를 내려도 화면 위에 고정한다.
- 대소문자를 구분하지 않고 `-`와 `_`는 빈칸으로 본다.
- 여러 단어를 넣으면 모두 들어 있는 항목만 보인다.
- 폴더는 repo 이름, 폴더 이름, 폴더 설명에서 찾는다. 맞으면 그 안의 문서를 모두 보이고 폴더를 펼친다.
- 문서는 repo 이름, 제목, 경로에서 찾는다. 맞은 문서만 보이고 폴더를 펼친다.
- 검색 중에는 기여 달력, 분야 카드, Recent Posts를 숨기고 결과 수를 표시한다. 없으면 `No results`다.

#### 3.1.6 폴더 카드와 문서 목록

repo마다 구역을 하나 두고, 폴더마다 그림 카드 하나를 놓는다. 구역은 3.1.3의 카드 순서를, 폴더는 대소문자를 구분하지 않은 이름 순서를 따른다. 문서 목록 데이터를 못 읽으면 3.1.3의 카드와 폴더 카드를 그리지 않고 `Posts could not be loaded.`를 표시한다.

| 항목 | 규칙 |
|---|---|
| 카드 내용 | 정사각형 그림, 폴더 이름, 설명, 문서 수 (문서가 없으면 파일 수, 파일 수도 없으면 `View on GitHub`) |
| New, Updated 배지 | 3.1.4의 규칙대로 카드의 그림과 문서 제목에 붙인다. `recent.json`을 못 읽으면 표시하지 않는다 |
| 새 폴더 | OPERATIONS-SPEC.md 3.2의 작업이 설명과 그림을 추가하기 전까지는 설명 없이 기본 그림 `thumbs/folder.svg`로 보인다 |
| 문서가 있는 폴더 | 누르면 그 자리에서 펼쳐 문서 목록을 보인다. 다시 누르면 접힌다 |
| 접는 버튼 | 펼친 카드의 문서 목록 오른쪽 위에 `Close` 버튼을 둔다. 누르면 접혀서 원래의 그림 카드로 돌아가고, 그 카드가 화면에 보인다. 목록이 길어 페이지를 내려도 검색 입력란 바로 밑에 계속 보인다 |
| 뒤로 돌아올 때 | 링크로 다른 화면에 갔다가 브라우저의 뒤로 버튼으로 돌아오면 펼친 카드, 펼친 요약, 보던 위치가 떠날 때와 같다. 새로 방문하면 모두 접혀 있다 |
| 문서가 없는 폴더 | 누르면 GitHub의 그 폴더가 열린다 |
| 흔들림 | 마우스를 올린 동안 0.3초 주기로 흔들린다. 펼친 카드, 마우스가 없는 기기, 움직임 줄이기를 켠 기기에서는 흔들리지 않는다 |

문서 한 줄의 규칙은 다음과 같다.

- 이름이 같고 `-ko`만 다른 두 파일은 한 문서로 묶는다. `-ko.md`가 한국어, 나머지가 영어다.
- 제목은 영어판 제목을 쓰고, 없으면 한국어판 제목을 쓴다. 제목을 누르면 영어판이 열리고, 없으면 한국어판이 열린다.
- 두 언어가 다 있으면 `English`, `Korean` 버튼을 둔다. 한국어판만 있으면 버튼 대신 `Korean` 글자만 표시한다. 영어판만 있으면 언어 표시가 없다.
- `Excerpt` 버튼은 3.1.4의 규칙대로 둔다.
- 연결된 웹 페이지가 있으면 언어 버튼 옆에 `Interactive chart` 또는 `Slides` 버튼을 둔다. 대상은 다음과 같다.

| 버튼 | repo | 문서 (`-ko`와 `.md` 제외) | 웹 페이지 |
|---|---|---|---|
| Slides | AIML | `Feature-Engineering/IGTD/image-generator-for-tabular-data` | `Feature-Engineering/IGTD/IGTD_Lecture_Slides.html` |
| Interactive chart | Math | `F1-Score/f1-score` | `F1-Score/f1-score.html` |
| Interactive chart | Math | `Geometry/simplex-representation-and-ternary-diagram` | `Geometry/simplex-representation-and-ternary-diagram-interactive-ko.html` |
| Interactive chart | Math | `Standard-Deviation-of-Standard-Deviations/standard-deviation-of-standard-deviations` | `Standard-Deviation-of-Standard-Deviations/standard-deviation-of-standard-deviations-interactive-ko.html` |
| Slides | Math | `Statistical Process Control/NU-Prediction-Model-Improvement/nu-prediction-model-improvement` | `Statistical Process Control/NU-Prediction-Model-Improvement/nu-prediction-model-improvement-slides-ko.html` |
| Interactive chart | Math | `Statistical Process Control/NU-Prediction-Model-Improvement/within-wafer-improvement-case-study` | `Statistical Process Control/NU-Prediction-Model-Improvement/within-wafer-improvement-case-study.html` |

주소는 `https://ykim2718.github.io/<repo>/<웹 페이지>`다.

#### 3.1.7 바닥글

`Every post opens on GitHub. Listing as of <목록 기준일>. Contributions to these repositories as of <기여 기준일>.`

데이터를 못 읽으면 그 데이터의 기준일 문장을 뺀다.

#### 3.1.8 업데이트 기록

`Log` 버튼을 누르면 화면 위에 창으로 뜬다. `Close` 버튼, Esc 키, 창 바깥을 누르면 닫힌다. 기록(2.5)을 최신순으로 한 건씩 보인다.

| 항목 | 규칙 |
|---|---|
| 창 제목 | `Update log`. 그 밑에 `Scheduled runs start every day at 4:00 AM in Austin.` |
| 실행 현황 | 기록보다 위에 `Runs in the last 3 days` 구역을 둔다. 오늘부터 3일을 하루씩, 작업별로 실행됐는지와 안 됐는지를 보인다. 창을 열 때 GitHub의 공개 실행 목록을 직접 읽으므로, 작업이 아예 실행되지 않은 것도 나온다. 못 읽으면 `The runs could not be loaded from GitHub.` |
| 실행 현황: `Hourly Check by GitHub` | 예약 시각(매시 43분)마다 그때부터 1시간 안에 시작한 예약 실행이 있으면 실행된 것으로 센다. 예: `2 of 9 ran`, `Did not run: 1:43 AM to 3:43 AM, 5:43 AM`. 진행 중인 시간은 실행된 경우에만 센다. 이 작업이 생긴 2027-01-01 12 PM부터 센다. 2027-01-02 1:43 AM 전의 예약 시각은 정각으로 본다 |
| 실행 현황: `Hourly Check by Claude` | Claude 예약 작업이 시작시킨 그날 3 AM 이후의 첫 실행. `ran at 3:50 AM`에 결과를 붙인다. 이 실행이 그날 갱신을 시작했으면 `started the update`, 다른 실행이 이미 했으면 `already updated, nothing to do`, 진행 중이면 `in progress`, 끝났는데 그날 갱신이 없으면 `no update recorded`. 아직이면 `due at 4:00 AM`, 4:30 AM이 지나도 없으면 `Did not run`. 2027-01-02부터 보인다 |
| 실행 현황: `Homepage Update` | 그날 예약 갱신을 `ran at 4:00 AM`, `did not run`, 아직이면 `due at 4:00 AM`으로 쓴다. 4:30 AM 뒤에 시작했으면 `late`, 실패했으면 실패한 단계를 붙인다. 그 밖의 실행은 수와 마지막 시각, 실패한 수를 쓴다 |
| 이름표 | `Homepage Update (daily, by Claude)`와 `Homepage Update (daily, by GitHub)` 매일 정해진 시각의 갱신과 이를 시작시킨 쪽(사람이 `Hourly Check`를 실행했으면 `daily, by hand`), `Homepage Update (after new version)` 페이지를 고쳐 올린 직후의 자동 작업, `Homepage Update (manual)` 손으로 실행한 작업, `New version` 페이지 자체의 새 버전. 매일 갱신만 색을 채워 구별한다 |
| 시각 | 미국 중부 시각. 예: `2026-12-31 4:00 AM CST` |
| 항목 수 | `New version`이 아닌 기록에 `7 items`처럼 바뀐 항목의 합계를 쓴다. 없으면 `No changes` |
| 내용 | 종류별 수와 이름. 예: `2 posts changed: <제목>, <제목>`. 이름은 10개까지 쓰고 나머지는 `and 3 more`로 쓴다. `New version`은 `Version 20: <바뀐 내용>`이다 |
| 갱신 결과 | `New version`이 아닌 기록에 쓴다. 모든 단계가 끝났으면 `Update succeeded`, 아니면 실패한 단계를 `Failed: excerpts`처럼 쓴다. 운영 검사의 합격 여부와는 별개다 |
| 운영 검사 | 검사 결과가 있는 기록에 `Checks: 9 of 10 passed \| SPEC 33, operations SPEC 2`를 쓴다. 불합격은 실패와 같은 색으로 쓴다. 매일 갱신의 완료 시각은 `Late: daily update finished at 16:53, due by 04:30`, 아직 안 끝났으면 `Late: daily update not finished, due by 04:30`이다. 나머지는 `Failed checks: response time`처럼 이름을 쓴다. `C1` 같은 기준 번호는 쓰지 않는다. 그 밑에 `Cause:`와 `Response:`를 있는 것만 쓴다 |
| 데이터를 못 읽을 때 | `The log could not be loaded.` |

### 3.2 디자인

기기 설정에 따라 밝은 화면과 어두운 화면을 자동으로 쓴다.

| 용도 | 밝은 화면 | 어두운 화면 |
|---|---|---|
| 바탕 | `#fff` | `#0f1420` |
| 카드 바탕 | `#f8fafc` | `#182031` |
| 본문 글자 | `#0f172a` | `#e8edf6` |
| 보조 글자 | `#526077` | `#a3b0c5` |
| 구분선 | `#e2e8f0` | `#2b364b` |
| 강조 | `#4338ca` | `#a5b4fc` |
| 버튼 바탕 | `#eef2ff` | `#273057` |
| 버튼 글자 | `#3730a3` | `#d5dcff` |
| New 배지 바탕 (주황) | `#c6613f` | `#c6613f` |
| New 배지 글자 (흰색) | `#ffffff` | `#ffffff` |
| Updated 배지 바탕 (파랑) | `#1d4ed8` | `#1d4ed8` |
| Updated 배지 글자 (흰색) | `#ffffff` | `#ffffff` |
| 달력: 기여 없음 | `#ebedf0` | `#1d2638` |
| 달력 1단계 | `#9be9a8` | `#1b4a2a` |
| 달력 2단계 | `#40c463` | `#2f7a3c` |
| 달력 3단계 | `#30a14e` | `#46a355` |
| 달력 4단계 | `#216e39` | `#6fdc7c` |

| 화면 폭 | 분야 카드 | 그 밖의 변화 |
|---|---|---|
| 1000 px 초과 | 한 줄에 4개 | 본문 최대 폭 1160 px |
| 601~1000 px | 한 줄에 2개 | Recent Posts의 폴더와 날짜는 제목 아래로 이동 (600 px 이하도 같음) |
| 600 px 이하 | 한 줄에 1개 | 폴더 카드는 한 줄에 2개, 연도 선택은 달력 위로 이동 |

- 글꼴은 Inter, Segoe UI, Arial 순서다.
- 폴더 그림은 400×400 SVG이고 검은 바탕에 선과 도형으로 폴더 주제를 나타낸다. 파일 이름은 폴더 이름과 같다.
- **홈 화면 아이콘:** 휴대폰 홈 화면에 추가하면 이름은 `yRocket`, 그림은 `#4338ca` 바탕의 흰 로켓이다. 누르면 브라우저에서 페이지가 열린다. 브라우저 탭 아이콘도 같은 그림이다. `index.html`의 `<head>`에서 `manifest.json`, `apple-touch-icon.png`, `icon-192.png`를 연결한다.

### 3.3 자동 갱신

운영 절차, 합격 기준, 되돌리기, 알림은 `OPERATIONS-SPEC.md`에 있다.

## 4. Acceptance Criteria (합격 기준)

1. 제목, 탭 제목, 버전 줄이 3.1.1과 같다. 페이지를 고쳤으면 Version과 Updated가 바뀌었다.
2. 달력에 7요일이 모두 보이고, 연도를 바꾸면 달력과 합계가 바뀐다. 달력 밑에 전체 통계 한 줄이 있다.
3. 분야 카드 4개의 순서가 3.1.3과 같다.
4. Recent Posts에 10개가 보이고 링크가 열린다.
5. 폴더 카드만 흔들리고, 분야 카드와 펼친 카드는 흔들리지 않는다. `New`와 `Updated` 배지가 3.1.4의 기준에 맞는 모든 문서와 그 문서가 든 폴더에 있고, 다른 곳에는 없다. 펼친 카드의 `Close` 버튼을 누르면 원래 카드로 접힌다. 펼친 카드의 링크를 열었다가 뒤로 돌아오면 카드가 펼쳐져 있다. 폴더 배지의 수가 폴더 안에서 배지가 붙은 문서 수와 같다.
6. `Excerpt` 버튼이 Recent Posts와 폴더 안 문서 목록에서 요약을 펼치고 접는다. `Interactive chart`와 `Slides` 버튼의 페이지가 모두 열린다.
7. 검색하면 3.1.5의 구역이 숨고, 지우면 다시 보인다.
8. 폭 1280 px와 375 px, 밝은 화면과 어두운 화면에서 깨지지 않고 브라우저 오류가 없다.
9. `Log` 버튼이 제목 오른쪽 끝에 있고, 누르면 최신 기록부터 보이며 닫힌다. 방금 올린 버전이 기록에 있다. 실행 현황이 GitHub의 Actions 화면과 같다.
10. 자동 갱신 작업이 성공으로 끝났고 `OPERATIONS-SPEC.md` 4장의 기준에 합격했다.

## 5. 변경 기록

| Version | 내용 |
|---|---|
| 1 | 기여 달력과 버전 줄 추가. Mathematics와 Semiconductors를 다른 카드로 분리 |
| 2 | 기여 달력 매일 자동 갱신. 7요일 모두 표시 |
| 3 | 기여 달력에 6개 repo의 기여만 표시 |
| 4 | 카드 이름을 AI and ML로 변경하고 카드 순서 변경 |
| 5 | `Interactive chart` 버튼 추가 |
| 6 | `Slides` 버튼, 최근 문서 10개, 흔들림 추가 |
| 7 | 제목을 yRocket's Posts and Codes로, 최근 문서 구역을 Recent Posts로 변경. 흔들림을 폴더 카드로 이동 |
| 8 | 폴더별 문서 목록 매일 자동 갱신 |
| 9 | Recent Posts에 문서의 최상위 폴더 표시 |
| 10 | Recent Posts에 나온 폴더의 그림에 `New` 배지 표시 |
| 11 | `New` 배지를 최근 14일 이내 문서로 한정하고 Recent Posts에도 표시 |
| 12 | 14일 이내 문서는 10개가 넘어도 모두 `New` 배지 표시. 폴더 안 문서 목록에도 표시 |
| 13 | 폴더 그림의 `New` 배지에 새 문서 수 표시 |
| 14 | `New` 배지를 노란 바탕에 빨간 글씨로 변경 |
| 15 | `New` 배지를 빨간 바탕에 노란 글씨로 변경 |
| 16 | Recent Posts 제목 옆에 새 문서 수 표시 |
| 17 | 폴더 그림의 `New` 배지에서 숫자만 굵게 표시 |
| 18 | 모든 글에 영문 요약을 펼치는 `Excerpt` 버튼 추가 |
| 19 | 휴대폰 홈 화면 아이콘과 브라우저 탭 아이콘 추가 |
| 20 | 업데이트 기록을 보는 `Log` 버튼 추가. 긴 글도 끝까지 읽고 요약 |
| 21 | SandBox4Python repo 추가 |
| 22 | 뒤로 돌아오면 펼친 카드와 보던 위치를 그대로 표시 |
| 23 | 펼친 카드에 접는 `Close` 버튼 추가 |
| 24 | 새로 올라온 글은 `New`, 고친 글은 `Updated` 배지로 구분 |
| 25 | `New` 배지를 주황 바탕에 흰 글씨로 변경 |
| 26 | 제목을 yRocket's Engineering Praxis: Posts and Codes로 변경 |
| 27 | 달력 밑에 전체 통계 한 줄 추가. 매일 갱신을 04:00에 맞춰 시작 |
| 28 | 전체 통계의 그림 수를 interactive chart 수로 변경 |
| 29 | 전체 통계에 슬라이드 수 추가 |
| 30 | 화면의 `note`를 모두 `post`로 변경 |
| 31 | 기여 합계 숫자를 연도 상자와 `contributions`의 가운데에 맞춤 |
| 32 | 카드 이름 AI and ML을 Machine Intelligence로 변경 |
| 33 | `Log` 창에 운영 검사의 결과, 원인, 대응 표시. 이 문서를 spec의 네 요소로 다시 구성 |
| 34 | `Log` 창에 `Hourly Check`와 `Homepage Update`가 실행됐는지 표시. 갱신 결과와 검사 측정값 표시 |
| 35 | `Log` 창에서 검사 번호를 빼고, 늦은 갱신을 끝난 시각과 기한으로 표시 |
| 36 | `Log` 창의 이름표를 `Homepage Update (daily)`, `(after new version)`, `(manual)`과 `New version`으로 변경 |
| 37 | 매일 갱신을 누가 시작했는지(Claude, GitHub) `Log` 창에 표시 |
| 38 | `Hourly Check`의 실행 여부를 매시 43분 기준으로 표시 |
