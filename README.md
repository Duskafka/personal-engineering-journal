# Personal Engineering Journal

개발자로서 마주하는 기술적 질문을 매일 하나씩 고민하고, 그 사고 과정을 공개적으로 기록하는 저장소입니다.

매일 아침 AI가 정답이 하나로 정해지지 않는 백엔드 기술 질문(Spring, JPA, DB, Redis, Kafka 등)을 GitHub Issue로 던집니다. 저는 Issue 댓글로 생각을 쓰고, AI는 결론 대신 반론 하나와 후속 질문 하나만 돌려줍니다. 충분히 깊어지면 AI가 최종 입장을 묻고, Issue를 Close해 결론을 정리하고, 토론 전체가 `topics/` 아래 Markdown 파일로 정리되어 커밋됩니다.

- 진행 중인 고민: [`topic` 라벨이 붙은 열린 Issue](../../issues?q=is%3Aissue+label%3Atopic+is%3Aopen)
- 분야별 보기: [Labels](../../labels)에서 `jpa`, `cache` 같은 분야 라벨을 고르면 해당 분야의 고민만 모아 볼 수 있습니다.
- 정리된 기록: [주제 색인](topics/README.md) (분야별 전체 목록)
- 웹 페이지: https://duskafka.github.io/personal-engineering-journal/

## 동작 방식

```text
매일 07:17 KST (또는 수동 실행, 또는 내가 연 "주제 요청" Issue)
  └─ daily-topic.yml
       ├─ 예약 실행만: 내 댓글 없이 skip_after_days일이 지난 주제를 건너뜀(not planned)으로 닫고 기록 커밋
       ├─ 예약 실행만: 요일(topic_days)·열린 주제 수(max_open_topics) 확인, 해당하면 건너뜀
       ├─ 로딩 Issue를 먼저 엶 (요청 Issue면 그 본문을 로딩으로 바꿈)
       ├─ AI로 주제 생성 (config.json 분야 순환, 최근 주제와 중복 회피)
       ├─ topics/YYYY/MM/YYYY-MM-DD-slug.md 커밋
       └─ 로딩 Issue를 주제 Issue로 변경
          topic 라벨 + AI가 config 목록에서 고른 분야 라벨 1~3개

내가 Issue에 댓글 작성
  └─ discussion.yml (reply)
       └─ 로딩 댓글 → AI 답글로 바뀜 (결론은 내지 않음, 단계와 논증 진행도는 답글에 보이지 않게 판단)
          반론 단계: 반론 하나 + 질문 하나 (질문이 2개 이상이면 한 번 다시 요청)
          기준(wrap_up)을 채우면 최종 입장을 묻는 수렴 질문 한 번, 그 답에는 AI 호출 없이 마무리 안내
          댓글 맨 앞 /hint, /deeper, /example, /interview로 답글 방식 변경

내가 댓글 맨 앞에 /end (또는 /end 내 결론)
  └─ discussion.yml (conclude)
       └─ 로딩 댓글 → 결론으로 바뀜 → Issue Close → 주제 파일에 "결론"과 "토론 기록" 섹션 커밋

내가 Issue를 Close (Close as completed, 또는 Close with comment)
  └─ discussion.yml (archive)
       └─ 로딩 댓글 → 결론으로 바뀜 (Close with comment의 댓글, 또는 바로 앞의 수렴 질문 답은 내 결론 문장) → "결론"과 "토론 기록" 섹션 커밋
          Close as not planned면 결론 없이 "토론 기록"만 커밋 (통계에서는 빠지고 색인에 '건너뜀'으로 표시)

AI 호출은 config.json의 provider_order 순서대로 시도 (기본값)
  Copilot CLI → Gemini → Groq → Cloudflare Workers AI
  fallback 모드: 키가 없으면 건너뛰고, 실패(한도 초과·오류)하면 다음 provider로 넘어감
  single 모드: 첫 번째 provider만 쓰고, 실패하면 그대로 실패
```

**로딩 표시**

AI가 글을 쓰는 1~5분 동안 글자 아트 애니메이션이 먼저 보입니다. 끝나면 그 자리가 결과로 바뀝니다. 그림은 로딩마다 `assets/loading/`의 8개 중 하나가 무작위로 나옵니다: 커피 머그잔, 키보드, 모래시계, 전구, 노트, DB, Kafka, 터미널.

- 댓글 답글과 결론은 로딩 댓글을 먼저 달고, 답이 나오면 그 댓글을 답으로 고칩니다.
- 예약·수동 주제는 제목이 "오늘의 주제를 고르는 중…"인 Issue를 먼저 열고, 주제가 나오면 제목·본문·라벨을 채웁니다. 요청 Issue는 본문이 로딩으로 바뀌었다가 주제로 바뀝니다.
- 실패하면 로딩 자리가 실행 로그 링크가 담긴 실패 안내로 바뀝니다. 예약·수동 주제의 로딩 Issue는 `not planned`로 닫히고, 요청 Issue는 원래 요청 본문으로 돌아갑니다.
- 할 일이 없는 실행(`/end` 댓글, 요일 제외, 이미 정리한 결론)에는 로딩을 띄우지 않습니다. Workflow가 먼저 `CHECK=1`로 AI 호출 직전까지만 실행해 확인합니다.
- AI가 쓴 글은 모두 `github-actions` 이름으로 올라갑니다. 어느 AI가 썼는지는 글 아래 서명으로 보입니다.
- 그림은 `raw.githubusercontent.com` 주소로 불러옵니다. push하면 최대 5분 뒤 반영됩니다.
- 그림은 `scripts/loading_art.py`가 만듭니다. 프레임마다 글자 격자를 그리는 Python 함수를 쓰고 `ARTS`에 넣은 뒤 `python scripts/loading_art.py`를 실행하면 `assets/loading/`에 SVG가 생깁니다. 폴더에 있는 SVG는 모두 무작위 목록에 들어가고, 함수가 돌려준 제목이 대체 텍스트가 됩니다. SVG를 직접 고치지 말고 함수를 고칩니다 (self-check가 둘이 같은지 확인).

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

**③ AI provider 키 준비**

아래 중 **최소 하나**만 있으면 동작합니다. 여러 개를 등록할수록 한 곳이 실패해도 다음 곳으로 넘어가 안정적입니다.

| provider | 준비 | 등록할 Secret |
|---|---|---|
| Gemini | [Google AI Studio](https://aistudio.google.com/) → `Get API key` | `GEMINI_API_KEY` |
| GitHub Copilot | GitHub 계정에 Copilot이 활성화되어 있으면 끝 (Free 플랜 가능). 키 불필요 | 없음 |
| Groq | [Groq Console](https://console.groq.com/) → `API Keys` → `Create API Key` | `GROQ_API_KEY` |
| Cloudflare Workers AI | Cloudflare 대시보드 → `Workers AI` → `Use REST API` → `Create a Workers AI API Token`. 같은 화면의 `Account ID`도 복사 | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` |

**④ 키를 GitHub Secret에 등록**

저장소의 `Settings → Secrets and variables → Actions → Secrets 탭 → New repository secret`에서 준비한 키를 위 표의 이름 그대로 등록합니다. 등록하지 않은 provider는 자동으로 건너뜁니다.

키는 이곳 외에 코드, 커밋, Issue, 채팅 어디에도 붙여넣지 않습니다.

**⑤ 첫 실행으로 확인**

1. 저장소의 `Actions` 탭 → 왼쪽 `Daily Topic` → `Run workflow` → `Run workflow`.
2. 1분 정도 기다린 뒤 확인합니다.
   - `topics/YYYY/MM/` 아래에 새 파일이 커밋되었는가? 파일 앞부분의 `model:`에 어떤 AI가 썼는지 기록됩니다.
   - `Issues` 탭에 `topic` 라벨과 분야 라벨이 붙은 Issue가 생겼는가? 주제 본문 바로 아래에 주제를 만든 AI가 `— copilot/auto`처럼 표시됩니다.
3. 그 Issue에 아무 댓글이나 달고 1분 안에 AI 답글이 오는지 확인합니다. 답글 끝에 답한 모델 이름이 붙습니다.

이후에는 매일 07:17 KST 이후 자동 실행됩니다. GitHub 예약 실행은 몇 시간까지 늦게 도착할 수 있습니다.

> 알림이 오지 않으면 저장소 상단 `Watch → All Activity`(또는 `Custom → Issues`)로 바꿉니다.
>
> 기본 브랜치에 "Pull Request 필수" 같은 보호 규칙을 걸면 봇의 커밋이 막힙니다. 보호 규칙을 쓴다면 `github-actions`를 예외로 허용합니다.

### 2. 매일 사용하기

1. **Issue 확인.** 아침에 새 Issue 알림이 옵니다. 진행 방법과 명령어 안내는 본문 아래 "진행 방법 · 댓글 명령어 · 마무리"를 펼치면 보입니다.
2. **토론 전 생각 쓰기.** 첫 댓글에 찾아보기 전 지금 아는 것만으로 선택지 하나, 이유, 조건을 씁니다. 형식은 자유입니다.
3. **반론에 답하기.** AI가 반례 하나와 질문 하나로 답합니다. 반례는 주제의 결정에 영향을 주는 논점 안에서, 짧은 코드·설정·SQL이나 수치, 알려진 장애 사례로 듭니다. 반박하거나, 조사한 내용과 참고 자료를 댓글로 이어 씁니다. 모르겠으면 모르겠다고 씁니다.
4. **최종 입장 쓰기.** 기준을 채우면 AI가 반론 대신 "처음 고른 선택지와 지금 고르는 선택지는 (주제의 선택지) 중 무엇이고, 왜 달라졌는가"를 묻습니다. 이 질문은 AI가 쓰지 않고 코드가 주제의 '비교할 선택지'로 만들어 붙이므로, 토론이 곁가지로 흘렀어도 주제의 결정으로 돌아옵니다. 댓글로 답한 뒤 다른 댓글 없이 Close하거나(`/end`도 됨), 댓글창에 쓰고 `Close with comment`를 누르면 그 답이 그대로 결론 문장이 됩니다.
5. **Close로 마무리.** Issue를 Close하면 결론이 정리되어 댓글로 달립니다. 댓글 맨 앞에 `/end`(또는 `/end 내 결론`)를 써도 같습니다. 기준을 채우기 전이라도 언제든 마무리할 수 있습니다.
6. **기록 확인.** 1~2분 뒤 해당 주제 파일에 `## 결론`과 `## 토론 기록` 섹션이 커밋됩니다.

하루에 끝내지 않아도 됩니다. Issue를 열어 둔 채 며칠에 걸쳐 이어가도 됩니다. `Close as not planned`로 닫으면 결론 없이 토론 기록만 정리되고, 고민 완료·주 연속·내 댓글·평균 턴에 들어가지 않습니다(색인에는 `건너뜀`). 내 댓글이 하나도 없이 3일(`skip_after_days`)이 지난 주제는 예약 실행이 알아서 이렇게 닫습니다. 그 주제를 이어서 하려면 Reopen합니다. Reopen한 주제는 다시 자동으로 닫지 않습니다. 다시 열었다가 닫으면 기록이 최신 내용으로 다시 정리됩니다. 결론은 마지막 결론 뒤에 내 댓글이 새로 있을 때만 다시 정리합니다.

**토론 진행 방식.** 토론은 아래 단계로 흘러갑니다. 단계는 답글에 보이지 않고, 봇 답글에 숨긴 `<!-- phase: ... -->` 표시로 코드가 판단합니다.

| 단계 | 언제 | AI 답글 |
|---|---|---|
| 시작 | 첫 댓글 | 선택지 하나, 이유, 조건을 씀 (템플릿은 선택) |
| 반론 | 기본 | 반론 하나(평서문) + 질문 하나. 아직 채우지 못한 진행도 항목을 겨냥. 다른 항목이 남아 있으면 직전 답글과 같은 항목은 피함 |
| 수렴 | 기준(`wrap_up`)을 처음 채운 다음 댓글 | 반론과 질문 없이 되물음 풀이나 AI 관점, 남은 쟁점 한 문장 + 코드가 붙이는 고정 질문 "**입장 정리**: 처음 고른 선택지와 지금 고르는 선택지는 (선택지 이름) 중 무엇이고…" |
| 마무리 | 수렴 질문에 답한 댓글 | AI 호출 없이 "Close하면 방금 쓴 답을 결론 문장으로 정리합니다" 안내 |
| 이후 | 마무리 안내 뒤에 이어 쓴 댓글 | 다시 반론. 수렴 질문은 한 번만 함. 결론 문장은 AI가 마지막 입장으로 정리 |

- **논지**: 반론과 질문은 주제 제목의 결정(무엇을 고를까)에 영향을 주는 논점만 다룹니다. 댓글에 논점이 여러 개면 하나만 고릅니다. 곁가지(메시지 큐, 쿼리 튜닝처럼 선택지 밖의 해법)는 한 문장으로 짚고, 그 곁가지가 선택지 중 무엇을 고를지를 어떻게 바꾸는지 묻습니다. 곁가지 자체의 설계는 따지지 않습니다. 질문에는 선택지 이름을 하나 이상 씁니다. "이건 논의하지 말자"고 쓴 논점은 다시 꺼내지 않습니다.
- **선택지 고정**: 긴 토론에서도 AI가 결정을 놓치지 않도록, 코드가 Issue 본문의 '비교할 선택지'와 '실무 맥락' 수치를 매 답글 지시의 맨 끝에 다시 넣습니다.
- **반례**: 수치는 주제의 '실무 맥락' 제약을 먼저 씁니다. 이미 든 반례를 수치만 바꿔 반복하지 않습니다. 모든 선택지에 똑같이 걸리는 제약은 반례로 들지 않습니다.
- **사실 오류**: 내 댓글의 틀린 사실은 한 문장으로 바로잡고, 그래도 입장이 유지되는지 묻습니다.
- **대안**: 주제 선택지에 없어도 결정을 바꿀 수 있는 대안 기술은 AI가 먼저 꺼낼 수 있습니다 (한 답글에 하나, 추천 없이 비교 질문).
- **질문 하나**: 답글에 물음표가 2개 이상이면(코드 안의 `?`는 빼고) AI에게 한 번 다시 쓰게 합니다. 그래도 어기면 그대로 올립니다.
- **모를 때**: "모르겠다"고 쓰면 반론 대신 실마리 하나를 줍니다. 실마리 뒤에도 모르겠으면 그 논점은 결론의 "다음에 공부할 것"으로 넘기고 다른 항목으로 갑니다.
- **되물을 때**: "무슨 말이야?"처럼 AI 질문의 뜻을 되물으면 새 반론 대신 질문을 쉬운 말과 예로 풀어 다시 묻습니다.
- **AI의 생각**: 내 입장을 낸 뒤 "너라면?"처럼 AI의 생각을 물으면, 반론 대신 AI가 고를 선택지와 그 이유를 "하나의 관점"으로 두세 문장 밝히고 내 입장과 갈리는 지점을 묻습니다. 입장을 내기 전에 물으면 내 직관부터 묻습니다.
- **버전**: 스택의 버전은 정해 두지 않습니다. 버전마다 다른 기능은 "가상 스레드(Java 21+)"처럼 필요한 버전을 밝혀 다룹니다(주제 선택지, 답글, 결론 모두).
- **명령어 댓글**(`/hint` 등)은 단계를 바꾸지 않습니다.

이 흐름의 근거:

- [Kaner의 참여적 의사결정 다이아몬드](https://www.chriscorrigan.com/parkinglot/the-diamond-of-participation/): 넓게 펼친 뒤(반론) 좁혀서(수렴) 닫는다(마무리).
- [Google LearnLM 교수 원칙](https://services.google.com/fh/files/misc/googlespedagogicalframework.pdf): 인지 부하 관리(질문 하나), 메타인지 강화(처음과 지금의 입장 비교).
- [Paul–Elder 소크라테스식 질문](https://www.criticalthinking.org/TGS_files/SocraticQuestioning2006.pdf): 근거, 가정, 함의, 관점 질문. 진행도 항목마다 질문 유형을 정함.
- [스캐폴딩(Wood·Bruner·Ross) 리뷰](https://link.springer.com/article/10.1007%2Fs10648-010-9127-6): 막히면 지원을 늘리고, 할 수 있으면 줄임(실마리 후 넘김).
- [Exit ticket](https://structural-learning.com/post/exit-tickets): 끝에 스스로 정리하고 남은 것을 적음(최종 입장, 다음에 공부할 것).

**논증 진행도.** AI는 답글을 쓸 때마다 지금까지 내 댓글이 아래 5가지를 채웠는지 판단합니다. 판단 결과는 답글에 보이지 않고, 수렴 질문으로 넘어갈지와 다음 질문이 겨냥할 항목을 정하는 데 씁니다. 논증 이론(Toulmin 모델: 주장·근거·반박·한정)에 대안 비교와 입장 정리를 더한 기준입니다. 한 번 채운 항목은 다시 비지 않습니다.

| 항목 | 채워지는 때 |
|---|---|
| 주장·근거 | 내 입장과 근거를 하나 이상 밝혔다 |
| 반례 대응 | AI의 반론이나 반례에 직접 대응했다 (받아들이거나 반박하거나) |
| 조건·한계 | 내 입장이 맞는 조건과 틀리는 조건을 말했다 |
| 대안 비교 | 두 가지 이상 선택지를 트레이드오프로 비교했다 |
| 입장 정리 | 최종 입장을 정리했거나 처음과 달라진 점을 밝혔다 |

수렴 질문 기준은 **내 댓글 3개 이상 + 지난 답글까지 5개 중 4개 이상**이고(`/hint`처럼 명령어만 쓴 댓글은 세지 않음), `config.json`의 `wrap_up`에서 바꿉니다. 횟수만 세면 얕은 댓글도 통과하고, AI 판단만 쓰면 한 번의 오판에 좌우되므로 둘을 함께 씁니다. 판정은 AI가 하므로 참고용입니다. AI가 진행도 형식을 지키지 않으면 그 답글에서는 판정을 건너뜁니다.

**마무리와 결론.** 결론은 Issue 댓글로 달리고, 주제 파일의 `## 결론` 섹션과 [주제 색인](topics/README.md)의 `결론` 칸에 남습니다.

| 쓰는 법 | 결론 문장 | 나머지 |
|---|---|---|
| Close 또는 `/end` | AI가 내 댓글에서 주제의 결정에 대한 내 최종 입장을 1~2문장으로 정리 | 고른 선택지, 근거, 적용 조건과 한계, 처음과 달라진 점, 다음에 공부할 것 (모두 내 댓글에서만), AI 사실 확인(근거 바로 아래, 있을 때만), AI 보충: 놓친 관점과 남은 질문 |
| `Close with comment`(댓글: 나는 X라고 본다) 또는 `/end 나는 X라고 본다` | 내가 쓴 문장을 그대로 사용 | 위와 같음 |
| 수렴 질문에 댓글로 답한 뒤, 다른 댓글 없이 Close 또는 `/end` | 그 답을 그대로 사용 | 위와 같음 |

- 토론 중 답글은 결론을 주지 않습니다. AI 의견은 결론의 "AI 보충"에만 들어갑니다.
- **고른 선택지**: 결론 문장 바로 아래에 '비교할 선택지' 중 내가 마지막으로 고른 것을 한 줄로 남깁니다. 끝내 고르지 않았으면 "고르지 않음"으로 남아, 토론이 주제에서 벗어났는지 바로 보입니다. AI가 결론 문장을 정리할 때 곁가지에서 낸 입장은 결론 문장이 아니라 "적용 조건과 한계"로 보냅니다.
- **AI 사실 확인**: 토론 중 내 댓글에 나온 사실 오류를 "'내가 쓴 말' → 바른 사실"로 한 줄씩 남깁니다. 토론에서 이미 바로잡은 오류도 남겨 오답 노트로 씁니다. 근거는 틀린 사실이 섞여 있어도 내가 쓴 그대로 둡니다. 오류가 없으면 이 칸은 보이지 않습니다("없음"이라고 쓰면 AI가 모든 사실을 검증한 것처럼 보이기 때문입니다).
- 내 댓글에서 다루지 않은 항목은 "토론에서 다루지 않음"으로 남습니다.
- 결론이 마음에 들지 않으면 Issue를 Reopen하고 댓글을 더 단 뒤 다시 Close합니다(`/end`도 됨). 새 댓글 없이 다시 닫으면 결론은 그대로 둡니다.
- 소유자가 `Close as completed`로 닫을 때만 결론을 정리합니다. 결론 정리가 실패해도 기록은 저장되고, Issue에 실패 안내 댓글이 달립니다. 가장 최근 결론으로 기록이 다시 정리됩니다. 기록 저장이 실패해도(push 충돌 등) 안내 댓글이 달리고, Reopen 후 다시 Close하면 다시 시도합니다.

**댓글 명령어.** 댓글 맨 앞에 명령어를 쓰면 그 댓글에 대한 AI 답글만 방식이 바뀝니다. 명령어 뒤에 내 생각을 이어 써도 되고, 명령어만 써도 됩니다. 어느 명령어도 결론은 주지 않습니다. 마무리(Close, `/end`)는 위에서 설명했습니다.

| 명령어 | AI 답글 | 예시 |
|---|---|---|
| `/hint` | 반론 없이 생각을 이어갈 실마리 하나만 | `/hint 어디서부터 따져야 할지 모르겠어요` |
| `/deeper` | 지금 논점을 규모·장애·비용·운영 중 한 축으로 한 단계 더 깊게 | `/deeper 캐시를 앞에 두면 해결될 것 같습니다` |
| `/example` | 내 주장을 시험할 구체적인 상황을 수치와 함께 제시 | `/example` |
| `/interview` | 면접관처럼 짧은 꼬리 질문 하나 | `/interview 저는 비정규화를 택하겠습니다` |

- 명령어는 `prompts/commands/<이름>.md` 파일입니다. 파일을 추가하면 새 명령어가 생깁니다. 이름은 영어 소문자만 씁니다. 파일 첫 줄(`# ...`)은 Issue 본문의 접힌 안내 안 명령어 목록에 표시됩니다.
- 목록에 없는 `/단어`는 명령어가 아니라 일반 댓글로 처리됩니다. `end`는 마무리 명령어라 파일 이름으로 쓰지 않습니다.

> AI는 **저장소 소유자의 댓글에만** 답합니다. 다른 사람이 댓글을 달아도 실행되지 않고, 기록에도 포함되지 않습니다.
>
> 댓글은 공개되고 AI provider로 전송됩니다. 무료 등급은 입력을 서비스 개선에 쓸 수 있습니다. 회사 내부 정보나 개인정보는 쓰지 않습니다.

### 3. 원하는 주제 바로 받기

두 가지 방법이 있습니다. 둘 다 요일 설정이나 밀린 주제 제한과 상관없이 바로 주제를 만듭니다.

**Issue로 요청하기** (모바일 GitHub 앱에서도 가능)

1. `Issues → New issue → 주제 요청`을 고릅니다.
2. 분야, 난이도, 키워드를 고르거나 비워 두고 Issue를 만듭니다.
3. 본문이 잠시 로딩 애니메이션으로 바뀌고, 1~2분 뒤 **그 Issue의 제목과 본문이 생성된 주제로 바뀌고** `topic`·분야 라벨이 붙습니다. 바로 댓글로 토론을 시작합니다.

- 저장소 소유자가 연 `request` 라벨 Issue만 처리합니다. 다른 사람이 템플릿으로 Issue를 열어도 아무 일도 일어나지 않습니다.
- 실패하면 본문을 원래 요청으로 되돌리고, 봇이 그 Issue에 실행 로그 링크를 댓글로 남깁니다.
- `request` 라벨은 Daily Topic이 실행될 때 자동으로 만들어집니다. 이 기능을 추가한 뒤 아직 한 번도 실행되지 않았다면 Run workflow로 한 번 실행하거나 다음 날 예약 실행을 기다립니다.

**수동 실행하기**

`Actions → Daily Topic → Run workflow`에서 입력값을 채워 실행합니다. 모두 비워 두거나 기본값으로 둬도 됩니다.

| 입력 | 설명 | 예시 |
|---|---|---|
| `category` | `config.json`의 분야 이름 중 하나. 목록에 없으면 실패합니다 | `database` |
| `keyword` | 함께 고려할 자유 키워드. 목록에 없는 주제는 여기에 씁니다 | `낙관적 락` |
| `difficulty` | 이번 주제의 난이도. `config`는 `config.json`의 `difficulty`를 씁니다. [난이도 기준](#난이도-기준) 참고 | `고급` |

수동 실행과 Issue 요청은 같은 날 이미 주제가 있어도 새 주제를 만듭니다. 예약 실행은 다음 중 하나라도 해당하면 주제를 만들지 않고 카드만 갱신합니다. 이유는 Actions 실행 로그의 `Skipping scheduled topic:` 줄에 나옵니다.

- 그날 주제가 이미 있음
- 오늘이 `topic_days`에 없음
- 열린 topic Issue가 `max_open_topics`개 이상

### 4. 설정 바꾸기

| 바꿀 것 | 위치 | 방법 |
|---|---|---|
| 관심 분야 | `config.json` → `categories` | 영어 소문자 kebab-case로 추가·삭제. 예: `message-queue`. 이 이름이 그대로 Issue 라벨이 되고, 처음 쓰일 때 라벨이 자동 생성됩니다. **`.github/ISSUE_TEMPLATE/topic-request.yml`의 분야 목록도 같이 바꿉니다** (`scripts/test_journal.py`가 둘이 다르면 알려 줌) |
| 주제 받는 요일 | `config.json` → `topic_days` | `mon` `tue` `wed` `thu` `fri` `sat` `sun` 중 고름. 예: 평일만 `["mon", "tue", "wed", "thu", "fri"]`. 지우면 매일 |
| 밀린 주제 제한 | `config.json` → `max_open_topics` | 열린 topic Issue가 이 수 이상이면 예약 실행이 새 주제를 만들지 않음. 기본 `3`, `0`이면 제한 없음 |
| 방치 주제 건너뜀 | `config.json` → `skip_after_days` | 내 댓글이 하나도 없이 연 날부터 이 일수(KST 날짜 기준)가 지난 topic Issue를 예약 실행이 `not planned`로 닫고 기록함(색인 `건너뜀`). 새 주제를 만들기 전에 닫으므로 밀린 주제 제한에 덜 걸림. Reopen한 Issue는 닫지 않음. 기본 `3`, `0`이면 끔 |
| 답글 말투 | `config.json` → `reply_tone` | `존댓말`(기본) / `반말` / `평서체`. 토론 답글이 이 말투만 씁니다 |
| 수렴 질문 기준 | `config.json` → `wrap_up` | `min_comments`(내 댓글 수, 기본 `3`, 1 이상)와 `min_checks`(논증 진행 항목 수, 기본 `4`, 1~5)를 모두 채우면 AI가 최종 입장을 묻는 수렴 질문을 한 번 함. Close와 `/end`는 언제든 쓸 수 있음 |
| 난이도 | `config.json` → `difficulty` | `초급` / `중급` / `고급` 중 하나. 예약 실행의 기본값입니다. 아래 [난이도 기준](#난이도-기준) 참고 |
| 내 경력 | `config.json` → `experience_years` | 정수 연차. `0`은 학생·취업 준비. 주제, 답글, 결론의 설명 깊이와 용어를 여기에 맞춥니다. 난이도와는 별개입니다 |
| 내 스택 | `config.json` → `stack` | 예: `["Java", "Spring Boot", "JPA/Hibernate", "MySQL", "Redis", "Kafka"]`. 주제 소재와 답글의 코드·사례가 이 스택을 따릅니다. 버전은 적지 않아도 됩니다: 여러 버전을 두루 다루고, 버전마다 다른 기능은 "가상 스레드(Java 21+)"처럼 필요한 버전을 밝힙니다. 한 버전만 다루고 싶으면 `Java 21`처럼 적습니다 |
| AI 순서 | `config.json` → `provider_order` | 쓸 provider 이름을 우선순위대로 나열. 아래 "AI provider" 참고 |
| AI 실패 시 동작 | `config.json` → `provider_mode` | `fallback`(다음 provider로) / `single`(그대로 실패) |
| AI 모델 | `config.json` → `providers` | 각 항목의 `model` |
| 실행 시각 | `.github/workflows/daily-topic.yml` → `cron` | UTC 기준이라 KST에서 9시간을 뺍니다. 예: 07:00 KST는 `0 22 * * *` |
| 질문 스타일 | `prompts/topic-generator.md` | 프롬프트만 고치면 됩니다 |
| 토론 스타일 | `prompts/discussion.md` | 프롬프트만 고치면 됩니다. 맨 끝 `## 진행도` 섹션의 줄 형식은 코드가 읽으므로 바꾸지 않습니다 |
| 결론 정리 방식 | `prompts/conclusion.md` | JSON 필드 이름은 코드가 읽으므로 바꾸지 않습니다 |

분야를 목록에서 빼도 기존 라벨과 과거 Issue의 라벨은 남습니다. 필요하면 `Issues → Labels`에서 직접 지웁니다.

#### 난이도 기준

난이도는 **결정 범위**로 정합니다. 제약의 단위(행 수, 쿼리 수, TPS, 커넥션 풀 크기 등)는 AI가 주제에 맞게 고릅니다. 기준 문장은 `prompts/topic-generator.md`에 있고, 개수는 `scripts/journal.py`의 `DIFFICULTY_COUNTS`에 있습니다. 바꾸려면 두 곳을 고칩니다.

| 난이도 | 결정 범위 | 제약 / 선택지 / 관점 |
|---|---|---|
| `초급` | 코드 한 곳, 설정 값 하나. 개념 하나, 트레이드오프 하나. 원인 추적·여러 컴포넌트에 걸친 문제는 넣지 않음 | 2 / 2 / 2 |
| `중급` | 서비스 하나를 운영하며 여러 선택지를 비교. 정답이 하나로 정해지지 않음 | 2~3 / 2~3 / 3 |
| `고급` | 여러 서비스에 걸침. 잘못 고르면 비용이 크고 되돌리기 어려움 | 3 / 3~4 / 3~4 |

- AI가 개수보다 적게 쓰면 다시 요청하고, 많이 쓰면 앞에서부터 잘라 씁니다.
- 팀 규모, 조직, 일정은 제약이나 관점에 넣지 않습니다. 기술 판단만 묻습니다.

| 난이도 | 예시 질문 |
|---|---|
| `초급` | 목록 API에서 연관 엔티티를 fetch join으로 가져올지 @BatchSize로 가져올지 무엇으로 정할까? / Redis 캐시 TTL을 몇 분으로 잡을지 무엇을 기준으로 정할까? |
| `중급` | 재고 차감에 비관적 락, 낙관적 락, Redis 분산 락 중 무엇을 쓸까? / Kafka 컨슈머가 같은 메시지를 두 번 받을 때 멱등 처리를 어디에 둘까? |
| `고급` | 운영 중인 단일 MySQL을 샤딩으로 옮길 때 이중 쓰기 기간의 불일치를 어떻게 다룰까? |

- 매일 예약 실행은 `config.json`의 `difficulty`를 씁니다.
- 수동 실행에서 `difficulty`를 고르면 그 주제만 해당 난이도로 만듭니다.
- 주제 파일과 Issue에 적히는 난이도는 항상 요청한 값입니다. AI가 다르게 적어도 요청한 값으로 바꿉니다.

### 5. AI provider

`config.json`에서 provider 정의(`providers`)와 사용 순서(`provider_order`), 실패 시 동작(`provider_mode`)을 따로 정합니다.

```json
"provider_order": ["copilot", "gemini", "groq", "cloudflare"],
"provider_mode": "fallback",
```

**우선순위 바꾸기:** `provider_order`의 이름 순서만 바꿉니다.

- 예: Gemini를 먼저 쓰려면 `["gemini", "copilot", "groq", "cloudflare"]`.
- 목록에서 뺀 provider는 쓰지 않습니다. 예: `["copilot", "gemini"]`이면 Groq와 Cloudflare는 키가 있어도 호출하지 않습니다.
- `providers`에 없는 이름이나 중복된 이름을 쓰면 Workflow가 바로 실패합니다.
- `provider_order`를 지우면 `providers` 배열 순서를 씁니다.

**모드 고르기 (`provider_mode`)**

| 모드 | 동작 | 이럴 때 |
|---|---|---|
| `fallback` (기본) | 순서대로 시도. 키가 없으면 건너뛰고, 실패하면 다음 provider로 넘어감. 모두 실패하면 Workflow 실패 | 매일 빠짐없이 주제를 받고 싶을 때 |
| `single` | `provider_order`의 첫 번째만 사용. 키가 없거나 실패하면 다른 provider를 쓰지 않고 Workflow 실패 | 항상 같은 AI의 답만 받고 싶을 때, 특정 provider를 시험할 때 |

두 모드 모두 429(한도 초과), 5xx, 네트워크 오류는 같은 provider로 10초 뒤 한 번 더 시도합니다.

이 모드는 매일 주제 생성과 댓글 답글에 똑같이 적용됩니다.

**provider 정의 (`providers`)**

```json
{"name": "gemini", "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "key_env": "GEMINI_API_KEY", "model": "gemini-3.8-flash"}
```

| 키 | 의미 |
|---|---|
| `name` | 로그와 기록에 표시되는 이름 |
| `type` | 생략하면 `openai` (OpenAI 호환 `/chat/completions` API). Copilot만 `copilot-cli` |
| `url` | API 주소. `{CLOUDFLARE_ACCOUNT_ID}`처럼 `{대문자_이름}`을 쓰면 같은 이름의 환경 변수 값으로 채워짐 |
| `key_env` | API 키를 담은 환경 변수 이름 |
| `model` | 모델 ID. 모델이 폐기되어 `HTTP 404`가 나면 여기만 바꿉니다 |

**fallback 규칙 (자세히)**

- `key_env`의 값이 비어 있으면 건너뜁니다.
- 429(한도 초과), 5xx, 네트워크 오류는 10초 뒤 한 번 더 시도하고, 그래도 실패하면 다음 provider로 넘어갑니다.
- 그 밖의 오류(잘못된 키, 없는 모델 등)는 바로 다음 provider로 넘어갑니다.
- 모두 실패하면 provider별 원인을 출력하고 Workflow가 실패합니다.

**Copilot 참고**

- 기본 순서에서 Copilot이 첫 번째라 **매일 주제 생성과 모든 댓글 답글에 저장소 소유자의 Copilot 사용량이 쓰입니다.** 아끼려면 `provider_order`에서 Copilot을 뒤로 옮깁니다.
- Workflow의 기본 `GITHUB_TOKEN`으로 Copilot CLI를 실행합니다. 개인 저장소에서는 **저장소 소유자의 Copilot 사용량(AI Credits)이 차감**됩니다. IDE에서 쓰는 Copilot과 같은 한도를 나눠 씁니다.
- Copilot Free 플랜은 모델을 고를 수 없어 `"model": "auto"`만 동작합니다. 유료 플랜은 [Copilot CLI 문서](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference)의 지원 모델 ID를 지정할 수 있습니다.
- 실행할 때마다 CLI를 내려받아 실행하므로 Copilot의 답은 1~2분 늦어질 수 있습니다.
- CLI는 빈 임시 폴더에서 다른 AI 키 없이 실행되고, 도구 사용 권한을 주지 않습니다.

**다른 OpenAI 호환 provider 추가하기** (예: OpenRouter)

1. provider에서 API 키를 발급받아 Secret으로 등록합니다. 예: `OPENROUTER_API_KEY`.
2. `.github/workflows/daily-topic.yml`의 `Generate topic` 단계와 `.github/workflows/discussion.yml`의 `Reply with AI`, `Write conclusion`, `Conclude` 단계 `env:`에 한 줄씩 추가합니다.
   ```yaml
   OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}
   ```
3. `config.json`의 `providers`에 항목을 추가합니다.
   ```json
   {"name": "openrouter", "url": "https://openrouter.ai/api/v1/chat/completions", "key_env": "OPENROUTER_API_KEY", "model": "<모델 ID>"}
   ```
4. `provider_order`의 원하는 위치에 `"openrouter"`를 넣습니다. 넣지 않으면 정의만 있고 호출되지 않습니다.

URL과 모델 ID는 각 provider의 공식 문서에서 확인합니다.

### 6. GitHub 프로필에 카드 달기

Close해서 기록까지 정리된 주제를 모아 카드와 배지로 만듭니다. 프로필 README(`<사용자명>/<사용자명>` 저장소)에 넣으면 어떤 주제를 고민해 왔는지 보여줄 수 있습니다.

**모든 종류를 실제 모습으로 보고 코드를 복사하려면 [BADGES.md](BADGES.md)를 엽니다.**

#### 고를 수 있는 것

| 종류 | 내용 | 파일 |
|---|---|---|
| 전체 카드 | 숫자 4개(고민 완료·주 연속·내 댓글·평균 턴) + 분야 + 최근 고민 | `stats/card-<테마>.svg` |
| 컴팩트 카드 | 숫자 4개 + 분야 | `stats/card-compact-<테마>.svg` |
| 최근 고민 카드 | 최근 고민 목록 | `stats/card-recent-<테마>.svg` |
| shields.io 배지 | 고민 완료, 주 연속, 내 댓글, 평균 토론 턴, 분야별 개수 | `stats/badge-*.json` |

- 카드 테마: `dark`, `light`, `dimmed`(GitHub Dark Dimmed 톤), `nord`, `mono`(흑백). `<picture>`로 dark/light를 묶으면 보는 사람의 GitHub 테마에 맞춰 바뀝니다.
- 배지 스타일: `flat`, `flat-square`, `for-the-badge`, `plastic`. URL의 `style=` 값만 바꾸면 됩니다.
- 분야별 배지는 `config.json`의 모든 분야에 만들어집니다. 완료가 없는 분야는 0으로 보입니다. 분야 이름으로 `total`, `streak`, `comments`, `turns`는 쓸 수 없습니다 (같은 이름의 배지 파일과 겹침).

#### 숫자의 뜻

| 항목 | 기준 |
|---|---|
| 고민 완료 | `Close as completed`로 닫혀 주제 파일에 `## 토론 기록`이 붙은 주제 수. 열린 Issue와 `Close as not planned`로 건너뛴 주제(기록에 `> 건너뜀: YYYY-MM-DD`)는 세지 않습니다 |
| 완료일 | Issue를 Close한 날(KST). 기록에 `> 완료: YYYY-MM-DD` 줄로 남습니다. 이 줄이 없는 예전 기록은 주제 날짜를 씁니다 |
| 주 연속 | 완료일이 있는 주(월~일)가 끊기지 않고 이어진 수. 이번 주에 아직 완료가 없어도 주가 끝날 때까지는 지난주까지의 기록을 유지합니다 |
| 분야 | 주제의 첫 번째 분야(대표 라벨) 기준 개수. 카드에는 많은 순으로 상위 5개 |
| 최근 고민 | 완료일이 최근인 주제 5개 (완료일 · 분야 · 제목) |
| 내 댓글 | 완료한 주제의 토론 기록에 남은 내 댓글 수 합계. AI 답글, 열린 주제와 건너뛴 주제의 댓글, `/hint`처럼 명령어만 쓴 댓글은 세지 않습니다 |
| 평균 턴 | 내 댓글 ÷ 고민 완료, 소수점 한 자리. 주제 하나를 평균 몇 번 주고받으며 고민했는지 |

주 연속 예: 지난주와 그 전주에 하나씩 완료했다면, 이번 주 수요일에는 아직 완료가 없어도 `2`입니다. 이번 주가 완료 없이 끝나면 다음 주 월요일에 `0`이 됩니다.

#### 갱신 시점

`scripts/card.py`가 카드, 배지 데이터, `BADGES.md`, 주제 색인(`topics/README.md`), 웹 페이지 홈(`docs/index.md`)을 한꺼번에 다시 만듭니다. 실행되는 때:

- 매일 예약 실행 (주제를 만들지 않고 건너뛴 날에도 주 연속이 날짜에 맞게 바뀝니다)
- 수동 실행이나 Issue 요청으로 주제를 만들 때
- `topic` Issue를 Close할 때

`BADGES.md`, `stats/`, `topics/README.md`, `docs/index.md`는 자동 생성 파일이라 직접 고치면 다음 실행 때 덮어씌워집니다. 테마나 레이아웃을 바꾸려면 `scripts/card.py`를 고칩니다.

#### 붙여넣기 예시

전체 카드를 자동 테마로 넣는 코드입니다. `Duskafka/personal-engineering-journal`은 자기 저장소 경로로 바꿉니다. 다른 종류의 코드는 [BADGES.md](BADGES.md)에 있습니다.

```html
<a href="https://github.com/Duskafka/personal-engineering-journal">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-dark.svg">
    <img src="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-light.svg" alt="Engineering Journal: 완료한 고민, 주 연속 기록, 최근 고민">
  </picture>
</a>
```

#### 한계

- GitHub는 README 이미지를 캐시합니다. 갱신된 카드가 프로필에 보이기까지 몇 분 걸릴 수 있고, shields.io 배지는 최대 1시간 걸립니다.
- 카드는 이미지 한 장이라 어디를 눌러도 이 저장소로 이동합니다. 제목마다 다른 링크를 걸 수는 없습니다.
- 긴 제목과 분야 이름은 `…`로 잘립니다.
- 카드 글꼴은 보는 사람의 기기에 있는 글꼴(Segoe UI, Apple SD Gothic Neo, Noto Sans KR 순)을 씁니다.

#### 주제 색인

[`topics/README.md`](topics/README.md)에 지금까지 받은 모든 주제가 정리됩니다. GitHub에서 `topics/` 폴더를 열면 바로 보입니다.

- 맨 위 요약: 완료 · 진행 중 · 주 연속 · 내 댓글 · 평균 토론 턴
- 분야(대표 라벨)별 표, `config.json`의 분야 순서. 설정에서 뺀 분야의 주제는 맨 아래에 남습니다.
- 각 줄: 날짜 · 주제(파일 링크) · 난이도 · 상태(`완료 MM-DD`, `건너뜀 MM-DD` 또는 `진행 중`) · 내 댓글 수 (완료가 아니면 `-`) · 결론 첫 줄 (60자까지, 결론 없이 닫았으면 `-`)

#### 웹 페이지 (GitHub Pages)

색인을 웹 페이지 홈으로도 공개합니다. 주소는 `https://<사용자명>.github.io/<저장소 이름>/`입니다. 이 저장소는 https://duskafka.github.io/personal-engineering-journal/ 입니다.

처음 한 번 켭니다.

1. 저장소 `Settings → Pages`를 엽니다.
2. `Build and deployment`의 Source를 `Deploy from a branch`로 둡니다.
3. Branch를 `main`, 폴더를 `/docs`로 고르고 `Save`를 누릅니다.
4. 1~2분 뒤 위 주소에서 카드와 주제 색인이 보입니다.

- 홈 한 장만 만들고, 주제 제목을 누르면 GitHub의 주제 파일로 이동합니다. GitHub Pages의 기본 빌드(Jekyll)는 글 안의 `{% ... %}`, `{{ ... }}`를 템플릿 문법으로 처리해서, 토론에 그런 코드(Helm, GitHub Actions 등)가 들어가면 페이지가 깨지기 때문입니다.
- 테마는 GitHub Pages 기본 지원 테마 `minima`(라이트)입니다. 사이트 이름과 설명은 `docs/_config.yml`에서 바꿉니다.
- 커밋마다 GitHub가 자동으로 다시 빌드하므로 별도 Workflow가 없습니다.

### 7. 로컬에서 확인하기

Python 3.11 이상이면 설치할 것이 없습니다.

```bash
# 로직 self-check (네트워크 사용 안 함)
python scripts/test_journal.py
python scripts/test_card.py
python scripts/test_setup.py

# 현재 topics/ 기준으로 생성 → stats/, BADGES.md, topics/README.md, docs/index.md
python scripts/card.py
```

실제 AI 호출까지 확인하려면 키를 환경 변수로 주고 실행합니다. `topics/` 아래에 실제 파일이 생기므로 확인 후 지우거나 커밋합니다. Copilot은 Actions 전용이라 로컬에서는 건너뜁니다. `provider_mode`가 `single`이고 Copilot이 첫 번째면 로컬 실행은 항상 실패하니, 로컬에서 시험할 때는 키가 있는 provider를 `provider_order` 맨 앞에 둡니다.

```powershell
# PowerShell
$env:GEMINI_API_KEY = "<키>"
python scripts/journal.py topic
```

```bash
# bash
GEMINI_API_KEY="<키>" python scripts/journal.py topic
```

### 8. 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 아침에 Issue가 안 옴 | `Actions` 탭에서 실행 여부 확인. 실행됐다면 로그의 `Skipping scheduled topic:` 줄에 이유(요일, 밀린 주제 수, 이미 있음)가 나옵니다. GitHub 예약 실행은 지연될 수 있으니 급하면 수동 실행 |
| 주제 요청 Issue가 그대로임 | 저장소 소유자 계정으로 열었는지, `request` 라벨이 붙었는지 확인. 라벨이 없으면 Daily Topic을 한 번 실행해 라벨을 만든 뒤 다시 요청 |
| 명령어가 안 먹힘 | 댓글 **맨 앞**에 썼는지, `prompts/commands/`에 같은 이름의 파일이 있는지 확인 |
| 테스트가 `update topic-request.yml` 실패 | `config.json` 분야와 요청 템플릿의 분야 목록이 다름. 템플릿 목록을 맞춤 |
| `All providers failed` | 아래 줄에 provider별 원인이 나옵니다. `skipped`는 Secret 미등록, `HTTP 401/403`은 잘못된 키, `HTTP 429`는 한도 초과 |
| `All providers failed (provider_mode: single)` | single 모드라 첫 번째 provider만 시도했습니다. 그 provider를 고치거나 `provider_mode`를 `fallback`으로 바꿈 |
| `unknown provider in provider_order` | `provider_order`의 이름이 `providers`의 `name`과 다름. 철자 확인 |
| `difficulty ... must be one of` | `config.json`의 `difficulty`나 수동 입력이 `초급`/`중급`/`고급`이 아님 |
| `HTTP 404` | 모델 이름 폐기. `config.json`의 해당 provider `model`을 현재 모델로 변경 |
| `copilot: exit ...` | GitHub 계정의 Copilot 활성화 여부와 남은 사용량 확인 |
| `Unknown category` | 수동 입력한 `category`가 `config.json`에 없음 |
| 댓글에 답글이 안 옴 | 저장소 소유자 계정으로 댓글을 달았는지, Issue에 `topic` 라벨이 있는지, Issue가 열려 있는지 확인 |
| 수렴 질문이 안 옴 | 내 댓글이 `wrap_up.min_comments`개 미만이거나 진행도가 기준 미달. 명령어만 쓴 댓글은 세지 않고, 명령어 댓글에는 수렴 질문을 하지 않음. 진행도는 AI 답글에 숨은 `<!-- progress: 11010 -->`(댓글 `Edit` 화면에서 보임, 1이 채운 항목)로 확인. 기준과 상관없이 Close나 `/end`로 언제든 마무리할 수 있음 |
| Close했는데 결론이 안 달림 | 소유자 계정으로 `Close as completed`로 닫았는지, 마지막 결론 뒤에 내 댓글이 있는지 확인. `Actions` 탭의 `Discussion` 실행에서 `archive` 작업 로그 확인 |
| `/end`를 썼는데 안 닫힘 | 댓글 **맨 앞**에 썼는지 확인. `Actions` 탭의 `Discussion` 실행에서 `conclude` 작업 로그 확인. 실패하면 Issue에 실패 안내 댓글이 달립니다 |
| `No valid conclusion returned` | AI가 두 번 모두 결론 형식(JSON)을 지키지 않음. `/end`였으면 Issue가 열린 채로 남으므로 다시 `/end`를 쓰거나 Close. Close였으면 Reopen 후 다시 Close |
| `wrap_up needs ...` | `config.json`의 `wrap_up` 값 범위 확인 (`min_comments` 1 이상, `min_checks` 1~5) |
| `reply_tone must be one of` | `config.json`의 `reply_tone`이 `반말`/`존댓말`/`평서체`가 아님 |
| `skip_after_days must be ...` | `config.json`의 `skip_after_days`가 0 이상의 정수가 아님 (`"3"`처럼 따옴표를 붙이면 안 됨) |
| 주제가 저절로 닫힘 | 내 댓글 없이 `skip_after_days`일이 지나 예약 실행이 건너뜀으로 닫은 것. 이어서 하려면 Reopen(다시 자동으로 닫지 않음). 끄려면 `skip_after_days`를 `0`으로 |
| push 실패 | 브랜치 보호 규칙이 봇 커밋을 막는지 확인 |
| 프로필 카드가 안 바뀜 | 이미지 캐시 때문에 몇 분 기다림. `stats/` 커밋이 있는지 확인 |
| 웹 페이지가 404 | `Settings → Pages`가 켜져 있고 폴더가 `/docs`인지 확인 |
| 웹 페이지가 예전 내용 | Pages 빌드에 1~2분 걸림. `Actions` 탭의 `pages build and deployment` 실행 결과 확인 |
| `clashes with badge-...json` | 분야 이름이 `total`/`streak`/`comments`/`turns`임. `config.json`에서 다른 이름으로 바꿈 |
| Setup이 `템플릿으로 만든 복사본이 아니라서` 실패 | 정상입니다. Setup은 `Use this template`로 만든 저장소에서만 기록을 지웁니다 |
| Release가 안 만들어짐 | `CHANGELOG.md`에 태그와 같은 버전의 `## [x.y.z]` 섹션이 있는지, `Actions`의 `Release` 실행 결과 확인 |

## 내 저장소로 시작하기 (템플릿)

친구나 다른 사람이 같은 방식으로 자기 저널을 운영할 수 있습니다. 각자 자기 저장소에서 자기 Copilot·API 키로 동작합니다.

**저장소 주인이 한 번 할 일**

`Settings → General`에서 `Template repository`에 체크합니다. 저장소 첫 화면에 `Use this template` 버튼이 생깁니다.

**새로 시작하는 사람이 할 일**

1. 이 저장소의 `Use this template → Create a new repository`를 누릅니다. 공개(Public) 저장소로 만듭니다.
2. **가장 먼저** 새 저장소의 `Actions → Setup → Run workflow`에서 `confirm`에 `reset`을 입력하고 실행합니다. 템플릿에 들어 있던 원래 주인의 주제 기록이 지워지고, README 링크와 카드·배지·색인·웹 페이지가 새 저장소에 맞게 다시 만들어집니다.
3. AI를 준비합니다. 기본 순서는 Copilot이 먼저라, GitHub 계정에 Copilot이 켜져 있으면 키 없이 동작합니다. 다른 provider를 쓰려면 위 [1. 처음 설정](#1-처음-설정-한-번만)처럼 Secret을 등록합니다.
4. 필요하면 `config.json`에서 분야, 난이도, 요일을 바꿉니다. 분야를 바꾸면 `.github/ISSUE_TEMPLATE/topic-request.yml`의 목록도 바꿉니다.
5. [웹 페이지](#웹-페이지-github-pages)와 [프로필 카드](#6-github-프로필에-카드-달기)를 원하면 켭니다.

- Setup은 `topics/`의 주제 파일, `README.md`의 저장소 주소, 자동 생성 파일만 바꿉니다. `config.json`, `prompts/`, Workflow는 그대로 둡니다.
- Setup 전에 다음 날 예약 실행이 먼저 돌면 원래 주인의 기록과 섞입니다. 저장소를 만들자마자 Setup을 실행합니다.
- 템플릿으로 만든 복사본에서만 실행됩니다. 원본 저장소에서 실행하면 아무것도 지우지 않고 실패합니다. `reset`을 입력하지 않아도 실패합니다.

## 버전과 변경 기록

변경 사항은 [CHANGELOG.md](CHANGELOG.md)에 버전별로 적습니다. 새 버전을 낼 때:

1. `CHANGELOG.md` 맨 위에 `## [x.y.z] - YYYY-MM-DD` 섹션을 추가하고 커밋합니다.
2. `git tag vx.y.z` 후 `git push origin vx.y.z`로 태그를 push합니다.
3. `Release` Workflow가 그 섹션 내용으로 GitHub Release를 만듭니다.

## 구성

```text
.github/workflows/
├── daily-topic.yml     # 예약·수동·Issue 요청으로 주제 생성
├── discussion.yml      # 댓글 답글, /end·Close 시 결론과 기록 정리
├── setup.yml           # 템플릿 복사본 초기화 (한 번)
└── release.yml         # v* 태그 push 시 GitHub Release 생성
.github/ISSUE_TEMPLATE/
└── topic-request.yml   # 주제 요청 Issue 양식
scripts/
├── journal.py          # AI 호출(fallback)과 텍스트 처리 (Python 표준 라이브러리만 사용)
├── card.py             # 카드 SVG, 배지 데이터, BADGES.md, 주제 색인, 웹 페이지 홈 생성
├── setup.py            # 템플릿 복사본 초기화 (setup.yml이 실행)
├── release_notes.py    # CHANGELOG에서 Release 본문 추출 (release.yml이 실행)
├── loading_art.py      # 로딩 그림 생성기 (Python으로 그린 글자 프레임 → 애니메이션 SVG)
├── test_journal.py     # self-check
├── test_card.py        # self-check
└── test_setup.py       # self-check
assets/
└── loading/            # AI가 쓰는 동안 보이는 로딩 애니메이션 (글자 아트 SVG, 로딩마다 무작위로 하나)
    ├── coffee.svg      # 커피가 채워지는 머그잔
    ├── keyboard.svg    # 한 글자씩 눌리는 키보드
    ├── hourglass.svg   # 모래가 떨어지는 모래시계
    ├── bulb.svg        # 불이 켜지는 전구
    ├── notebook.svg    # 글씨가 써지는 노트
    ├── db.svg          # 데이터가 쌓이는 DB
    ├── kafka.svg       # Kafka 토픽을 지나가는 메시지
    └── terminal.svg    # 명령이 입력되는 터미널
prompts/
├── topic-generator.md  # 주제 생성 프롬프트
├── discussion.md       # 토론 상대 프롬프트 (논증 진행도 포함)
├── conclusion.md       # 마무리(Close, /end) 결론 정리 프롬프트
└── commands/           # 댓글 명령어 (/hint 등), 파일 하나가 명령어 하나
config.json             # 관심 분야(영어, Issue 라벨로 사용), 난이도, 경력·스택, 요일·밀린 주제 제한, AI provider 순서·모드
topics/                 # 생성된 주제와 토론 기록
topics/README.md        # 주제 색인 (자동 생성)
stats/                  # 프로필 카드와 배지 데이터 (자동 생성)
BADGES.md               # 카드·배지 갤러리 (자동 생성)
CHANGELOG.md            # 버전별 변경 기록
docs/
├── _config.yml         # GitHub Pages 설정 (minima 테마)
└── index.md            # 웹 페이지 홈 (자동 생성)
```

외부 Python 패키지가 없습니다. GitHub I/O는 Runner에 설치된 `gh` CLI가, AI 호출은 `urllib`(Copilot만 `npx @github/copilot`)가 담당합니다.

## 범위

한 사람이 자기 저장소에서 쓰는 도구입니다. 함께 쓰고 싶은 사람은 [템플릿](#내-저장소로-시작하기-템플릿)으로 각자 저장소를 만듭니다. 별도 서버, 데이터베이스, 로그인, 자체 UI는 만들지 않습니다. 한 달 사용 후 필요성이 확인된 기능만 추가합니다.
