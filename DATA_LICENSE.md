# Go 공식 블로그 수집 출처와 이용 조건

- 출처 이름은 The Go Blog입니다. [공식 블로그](https://go.dev/blog/)가 [공개 Atom 피드](https://go.dev/blog/feed.atom)를 제공합니다.
- 2026-12-01에 확인한 [robots.txt](https://go.dev/robots.txt)는 `User-agent: *`에 `Allow: /`를 지정합니다. 수집기는 블로그가 공개한 Atom 피드를 사용합니다.
- [공식 저작권 안내](https://go.dev/copyright)에 따르면 별도 표시가 있는 경우를 제외하고 사이트 콘텐츠는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)입니다. 저장 항목은 제목, 원문 링크, 게시 시각입니다.
- 요청은 한 번에 하나씩 보내며 지정된 User-Agent를 사용합니다. HTTP 403이면 종료합니다. HTTP 429이면 유효한 `Retry-After`에 지정된 시간만큼 기다린 후 한 번 재시도합니다.
- 성공한 결과는 `.cache/go_blog.json`에 보관합니다. 캐시가 있는 동안 재실행하면 처음 수집한 시각과 항목을 그대로 사용합니다.

## PowerShell 실행

프로젝트 폴더에서 Python 3.11 이상으로 실행하면 `collected.json`이 저장되고 터미널에 결과가 출력됩니다.

```powershell
python -X utf8 .\collector.py
```
