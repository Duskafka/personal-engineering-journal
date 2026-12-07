# Personal Engineering Journal

개발자로서 마주하는 기술적 질문을 매일 하나씩 고민하고, 그 사고 과정을 공개적으로 기록하는 저장소입니다.

매일 아침 Gemini가 정답이 하나로 정해지지 않는 기술 질문을 GitHub Issue로 던집니다. 저는 Issue 댓글로 생각을 쓰고, Gemini는 결론 대신 반론과 후속 질문만 돌려줍니다. Issue를 닫으면 토론 전체가 `topics/` 아래 Markdown 파일로 정리되어 커밋됩니다.

- 진행 중인 고민: [`topic` 라벨이 붙은 열린 Issue](../../issues?q=is%3Aissue+label%3Atopic+is%3Aopen)
- 분야별 보기: [Labels](../../labels)에서 `database`, `distributed-systems` 같은 분야 라벨을 고르면 해당 분야의 고민만 모아 볼 수 있습니다.
- 정리된 기록: [`topics/`](topics/)

## 동작 방식

```text
매일 08:00 KST (또는 수동 실행)
  └─ daily-topic.yml
       ├─ Gemini로 주제 생성 (config.json 분야 순환, 최근 주제와 중복 회피)
       ├─ topics/YYYY/MM/YYYY-MM-DD-slug.md 커밋
       └─ Issue 생성: topic 라벨 + Gemini가 config 목록에서 고른 분야 라벨 1~3개

내가 Issue에 댓글 작성
  └─ discussion.yml (reply)
       └─ Gemini가 반론·후속 질문으로 답글 (결론은 내지 않음)

내가 Issue Close
  └─ discussion.yml (archive)
       └─ 토론 전체를 주제 파일의 "토론 기록" 섹션으로 커밋
```

## 사용법

### 1. 처음 설정 (한 번만)

**① GitHub 저장소 만들기**

GitHub에서 **Public** 저장소를 만듭니다. README, .gitignore, License는 추가하지 않고 빈 저장소로 만듭니다.

**② 코드 올리기**

```bash
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/<사용자명>/<저장소명>.git
git push -u origin main
```

**③ Gemini API 키 발급**

[Google AI Studio](https://aistudio.google.com/)에 로그인하고 `Get API key`에서 키를 만듭니다. 무료 등급으로 충분합니다.

**④ 키를 GitHub Secret에 등록**

저장소의 `Settings → Secrets and variables → Actions → Secrets 탭 → New repository secret`

| Name | Secret |
|---|---|
| `GEMINI_API_KEY` | 발급받은 키 |

키는 이곳 외에 코드, 커밋, Issue, 채팅 어디에도 붙여넣지 않습니다.

**⑤ (선택) 모델 지정**

같은 화면의 `Variables 탭 → New repository variable`에 `GEMINI_MODEL`을 등록하면 기본 모델(`gemini-3.8-flash`) 대신 그 모델을 씁니다. 기본 모델이 폐기되어 `Gemini HTTP 404`가 나면 여기서 바꿉니다.

**⑥ 첫 실행으로 확인**

1. 저장소의 `Actions` 탭 → 왼쪽 `Daily Topic` → `Run workflow` → `Run workflow`.
2. 1분 정도 기다린 뒤 확인합니다.
   - `topics/YYYY/MM/` 아래에 새 파일이 커밋되었는가?
   - `Issues` 탭에 `topic` 라벨과 분야 라벨이 붙은 Issue가 생겼는가?
3. 그 Issue에 아무 댓글이나 달고 1분 안에 Gemini 답글이 오는지 확인합니다.

이후에는 매일 08:00 KST 전후로 자동 실행됩니다.

> 알림이 오지 않으면 저장소 상단 `Watch → All Activity`(또는 `Custom → Issues`)로 바꿉니다.
>
> 기본 브랜치에 "Pull Request 필수" 같은 보호 규칙을 걸면 봇의 커밋이 막힙니다. 보호 규칙을 쓴다면 `github-actions`를 예외로 허용합니다.

### 2. 매일 사용하기

1. **Issue 확인.** 아침에 새 Issue 알림이 옵니다.
2. **토론 전 생각 쓰기.** 첫 댓글에 찾아보기 전 지금 아는 것만으로 내 생각을 씁니다.
3. **반론에 답하기.** Gemini가 반례와 후속 질문으로 답합니다. 반박하거나, 조사한 내용과 참고 자료를 댓글로 이어 씁니다.
4. **최종 생각 쓰고 Close.** 마지막 댓글에 다음을 쓰고 Issue를 닫습니다.
   - 최종 생각
   - 처음 생각과 달라진 점
   - 아직 해결하지 못한 질문
5. **기록 확인.** 몇십 초 뒤 해당 주제 파일에 `## 토론 기록` 섹션이 커밋됩니다.

하루에 끝내지 않아도 됩니다. Issue를 열어 둔 채 며칠에 걸쳐 이어가도 됩니다. 다시 열었다가 닫으면 기록이 최신 내용으로 다시 정리됩니다.

> Gemini는 **저장소 소유자의 댓글에만** 답합니다. 다른 사람이 댓글을 달아도 실행되지 않고, 기록에도 포함되지 않습니다.
>
> 댓글은 공개되고 Gemini 무료 등급으로 전송됩니다. 회사 내부 정보나 개인정보는 쓰지 않습니다.

### 3. 원하는 주제 바로 받기

`Actions → Daily Topic → Run workflow`에서 입력값을 채워 실행합니다. 둘 다 비워도 됩니다.

| 입력 | 설명 | 예시 |
|---|---|---|
| `category` | `config.json`의 분야 이름 중 하나. 목록에 없으면 실패합니다 | `database` |
| `keyword` | 함께 고려할 자유 키워드. 목록에 없는 주제는 여기에 씁니다 | `낙관적 락` |

수동 실행은 같은 날 이미 주제가 있어도 새 주제를 만듭니다. 예약 실행은 그날 주제가 있으면 건너뜁니다.

### 4. 설정 바꾸기

| 바꿀 것 | 위치 | 방법 |
|---|---|---|
| 관심 분야 | `config.json` → `categories` | 영어 소문자 kebab-case로 추가·삭제. 예: `message-queue`. 이 이름이 그대로 Issue 라벨이 되고, 처음 쓰일 때 라벨이 자동 생성됩니다 |
| 난이도 | `config.json` → `difficulty` | `초급` / `중급` / `고급` |
| 실행 시각 | `.github/workflows/daily-topic.yml` → `cron` | UTC 기준이라 KST에서 9시간을 뺍니다. 예: 07:00 KST는 `0 22 * * *` |
| 모델 | Repository Variable `GEMINI_MODEL` | 코드 수정 없이 변경 |
| 질문 스타일 | `prompts/topic-generator.md` | 프롬프트만 고치면 됩니다 |
| 토론 스타일 | `prompts/discussion.md` | 프롬프트만 고치면 됩니다 |

분야를 목록에서 빼도 기존 라벨과 과거 Issue의 라벨은 남습니다. 필요하면 `Issues → Labels`에서 직접 지웁니다.

### 5. 로컬에서 확인하기

Python 3.11 이상이면 설치할 것이 없습니다.

```bash
# 로직 self-check (네트워크 사용 안 함)
python scripts/test_journal.py
```

실제 Gemini 호출까지 확인하려면 키를 환경 변수로 주고 실행합니다. `topics/` 아래에 실제 파일이 생기므로 확인 후 지우거나 커밋합니다.

```powershell
# PowerShell
$env:GEMINI_API_KEY = "<키>"
python scripts/journal.py topic
```

```bash
# bash
GEMINI_API_KEY="<키>" python scripts/journal.py topic
```

### 6. 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 아침에 Issue가 안 옴 | `Actions` 탭에서 실행 여부 확인. GitHub 예약 실행은 지연될 수 있으니 수동 실행 |
| `GEMINI_API_KEY is not set` | Secret 이름이 정확히 `GEMINI_API_KEY`인지 확인 |
| `Gemini HTTP 429` | 무료 한도 초과. 다음 날 재시도하거나 `GEMINI_MODEL` 변경 |
| `Gemini HTTP 404` | 모델 이름 폐기. [AI Studio](https://aistudio.google.com/)에서 현재 모델 확인 후 `GEMINI_MODEL` 설정 |
| `Unknown category` | 수동 입력한 `category`가 `config.json`에 없음 |
| 댓글에 답글이 안 옴 | 저장소 소유자 계정으로 댓글을 달았는지, Issue에 `topic` 라벨이 있는지, Issue가 열려 있는지 확인 |
| push 실패 | 브랜치 보호 규칙이 봇 커밋을 막는지 확인 |

## 구성

```text
.github/workflows/
├── daily-topic.yml     # 예약 + 수동 주제 생성
└── discussion.yml      # 댓글 답글, Close 시 기록 정리
scripts/
├── journal.py          # Gemini 호출과 텍스트 처리 (Python 표준 라이브러리만 사용)
└── test_journal.py     # self-check
prompts/
├── topic-generator.md  # 주제 생성 프롬프트
└── discussion.md       # 토론 상대 프롬프트
config.json             # 관심 분야 목록(영어, Issue 라벨로 사용)과 기본 난이도
topics/                 # 생성된 주제와 토론 기록
```

외부 패키지가 없습니다. GitHub I/O는 Runner에 설치된 `gh` CLI가, Gemini 호출은 `urllib`가 담당합니다.

## 범위

지금은 혼자 쓰는 도구입니다. 별도 서버, 데이터베이스, 로그인, 자체 UI, 다중 AI 제공자는 만들지 않습니다. 한 달 사용 후 필요성이 확인된 기능만 추가합니다.
