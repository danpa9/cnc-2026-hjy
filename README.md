# 나의 포트폴리오 (C&C 오픈세션 실습)

GDGoC 대전대학교 Collect & Create(C&C) 2026 오픈세션 실습 저장소입니다.

- **1차 실습**: 템플릿 하나를 골라 `docs` 폴더에 포트폴리오 웹사이트를 만들고, GitHub Pages로 배포합니다.
- **2차 실습**: 웹에서 정보를 모아 Discord로 알림을 보내는 프로그램과 GitHub Actions 워크플로를 추가합니다.

실습 방법은 운영진이 공유한 실습 자료를 따라 주세요.

## 포트폴리오 템플릿

1차 실습 2단계에서 아래 네 가지 중 하나를 고릅니다. 내용 칸은 모두 같고, 배치와 분위기가 다릅니다.

| terminal | sticker |
| --- | --- |
| ![terminal](.agents/skills/portfolio/templates/terminal/preview.png) | ![sticker](.agents/skills/portfolio/templates/sticker/preview.png) |
| 터미널 세션처럼 명령과 출력이 이어지는 배치 | 크기가 다른 타일과 스티커 카드 |

| magazine | sidebar |
| --- | --- |
| ![magazine](.agents/skills/portfolio/templates/magazine/preview.png) | ![sidebar](.agents/skills/portfolio/templates/sidebar/preview.png) |
| 신문 1면처럼 제호와 여러 단 기사 | 왼쪽 프로필 고정, 오른쪽 내용 스크롤 |

## 폴더 구조

```text
.
├── docs/                      # GitHub Pages로 공개되는 사이트
├── .github/workflows/notify.yml # 수동 Discord 알림 워크플로
├── .agents/skills/
│   ├── portfolio/             # 템플릿 4종과 채우는 방법 (AI 에이전트용)
│   └── deploy-pages/          # "페이지 배포해줘" 순서 (AI 에이전트용)
├── AGENTS.md                  # AI 에이전트가 먼저 읽는 공통 규칙
├── collector.py               # 1단계에서 사용한 Atom 피드 수집기
├── collected.json             # 실제 수집한 글 5건
└── discord_bot.py              # Discord 알림 미리보기와 전송
```

## 라이선스

[LICENSE](LICENSE)(MIT)는 템플릿 코드에 적용돼요. 내가 쓴 소개·프로젝트 내용의 권리는 나에게 있고, 원하면 LICENSE의 이름을 내 이름으로 바꿔도 돼요.

템플릿 색 일부는 Hallmark 테마를 참고했습니다. 자세한 내용은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 보세요.

## Discord 알림 실습

[Go 공식 블로그의 Atom 피드](https://go.dev/blog/feed.atom)에서 최신 글 5건의 제목, 원문 링크, 게시 시각(KST)을 수집했습니다. Discord 프로그램은 저장된 `collected.json`을 읽어 한 Embed의 세로 필드 5개로 표시합니다. 하단에는 출처, 데이터 가공 표기, CC BY 4.0 라이선스가 표시됩니다. [수집 출처와 이용 조건](DATA_LICENSE.md)

### 로컬 실행

프로젝트 폴더에서 Python 3.12로 아래 PowerShell 명령을 실행합니다.

```powershell
python -m pip install --no-input -r requirements.txt
python -X utf8 .\discord_bot.py
```

기본 명령은 실제 데이터 5건의 미리보기를 출력합니다. 전송 승인을 받은 뒤에는 `python -X utf8 .\discord_bot.py --send`를 실행합니다. 저장소 루트의 `.env`에 `DISCORD_WEBHOOK_URL`을 설정해 둡니다.

### GitHub Actions에서 수동 실행

1. 워크플로, Python 파일, `requirements.txt`, `collected.json`, 실습 문서를 커밋하고 기본 브랜치 `main`에 푸시합니다. `.env`는 Git에서 제외됩니다.
2. 저장소의 **Settings → Secrets and variables → Actions → Secrets → New repository secret**으로 이동합니다. 이름에 `DISCORD_WEBHOOK_URL`을 적고, 웹후크 주소는 **Secret** 칸에 입력한 다음 **Add secret**을 누릅니다. [GitHub Secrets 등록 안내](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#creating-secrets-for-a-repository)
3. 저장소의 **Actions → Discord 알림 보내기 → Run workflow**에서 브랜치 `main`을 선택한 뒤 **Run workflow**를 누릅니다. 이 버튼으로 저장된 `collected.json`을 Discord로 전송합니다. [GitHub 수동 실행 안내](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
4. 실행 목록에서 이번 실행의 **Discord 알림 전송** 단계 로그를 열어 결과를 확인합니다. Discord 채널에서도 글 5건과 출처·라이선스가 표시되는지 확인합니다.

### 자주 나는 오류

| 증상 | 확인 방법 |
| --- | --- |
| **Run workflow** 버튼이 보이지 않음 | 워크플로가 기본 브랜치에 올라갔는지, 저장소에 쓰기 권한이 있는지 확인합니다. |
| Secret 등록 오류 | Repository Secrets에 `DISCORD_WEBHOOK_URL`이 정확한 이름으로 저장됐는지 확인합니다. |
| `collected.json` 읽기 오류 | 실행할 브랜치에 `collected.json`이 포함돼 있는지 확인합니다. |
| HTTP 401 또는 404 | Discord에서 새 웹후크를 만든 뒤 Repository Secret 또는 로컬 `.env`를 갱신합니다. |
| HTTP 403 | 로그의 상태 코드를 확인합니다. 로컬에서 발생한 403은 Discord 공식 형식의 User-Agent를 적용한 뒤 해결됐습니다. |
| HTTP 429 또는 전송 결과 불확실 | 429에서는 로그에 표시된 시간만큼 기다립니다. 결과가 불확실하면 다시 실행하기 전에 채널에 메시지가 있는지 확인합니다. |

단계별 검증 결과는 [TEST_REPORT.md](TEST_REPORT.md)에서 확인할 수 있습니다.

다음 과제: 예약 실행으로 매일 자동 알림 받기 (수집처 이용 조건 확인 후)
