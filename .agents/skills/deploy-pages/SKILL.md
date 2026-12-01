---
name: deploy-pages
description: 1차 실습에서 "커밋, 푸시해줘", "페이지 배포해줘", "사이트 올려줘"처럼 docs 폴더의 포트폴리오를 GitHub Pages에 올리거나 고친 내용을 다시 반영할 때 사용. 2차 실습(수집기·Discord·Actions 파일)의 커밋에는 쓰지 않는다.
---

# GitHub Pages 배포

## 순서

1. `git status`로 바뀐 파일을 한 줄씩 보여 준다. `.env`나 비밀 값이 든 파일이 있으면 멈추고 알린다.
2. `docs` 폴더의 변경만 커밋한다. 메시지는 짧게 쓴다. 예: `포트폴리오 사이트 업데이트`
3. `git push`를 실행한다.
   - 로그인 창이 뜨면 참가자가 `Sign in with your browser`로 직접 로그인한다.
   - 403이나 다른 아이디가 보이면 저장된 GitHub 로그인을 지우는 방법을 안내한다. Windows는 자격 증명 관리자에서 `git:https://github.com`, Mac은 키체인 접근에서 `github.com`을 지운다.
   - `rejected`가 나오면 `git pull --rebase` 뒤 다시 push한다.
4. `git remote get-url origin`에서 아이디와 저장소 이름을 읽어 사이트 주소를 정한다. 저장소 이름이 `아이디.github.io`면 `https://아이디.github.io/`, 아니면 `https://아이디.github.io/저장소이름/`이다.
5. 사이트 주소의 HTTP 상태를 1분 간격으로 최대 3번 확인한다. Pages는 참가자가 저장소를 만들 때 켜 두므로 따로 묻지 않는다. 200이면 주소를 알려 주고 끝낸다.
6. 3번 모두 안 되면 두 가지를 안내하고 끝낸다.
   - 저장소 **Settings → Pages**가 **Deploy from a branch, Branch `main`, 폴더 `/docs`**로 저장돼 있는지
   - 저장소 Actions 탭의 `pages build and deployment`가 끝났는지

## 하지 않을 것

- 로그인 정보(토큰·비밀번호)를 출력하는 명령
- `docs` 밖 파일 커밋, 강제 push(`--force`)
- 사이트의 CSS·JS·이미지를 하나씩 확인하는 긴 점검
