# CloudMate 웹 화면

React와 Vite로 구현한 AWS 학습 질문 화면이다. 질문 입력·전송, 대기 표시, 답변 인용 번호와 공식 출처 링크, 근거 부족 및 오류 안내를 제공한다. 390px 모바일 화면과 데스크톱을 검증한다.

운영 주소: https://main.dq1ukiuxh8psz.amplifyapp.com/ — 2026년 11월 29일 실제 API 질문·출처·모바일 검증을 완료했다. [실제 실행 기록](../docs/evidence/mvp_live_browser.json)을 참고한다.

```sh
export PATH="$PWD/../.tools/node/bin:$PATH"
npm ci
npm run dev
```

기본 로컬 주소는 `http://127.0.0.1:5173`이다. 개발 서버의 `/api` 경로는 `http://127.0.0.1:8000`의 로컬 백엔드에 연결한다. 별도 터미널에서 `python scripts/serve_local.py`를 실행한다. 로컬 백엔드의 채팅은 실제 AWS 호출이므로 배포·모델 사용 승인 후 실행한다.

운영 빌드에는 `VITE_API_BASE_URL`로 공개 API 기본 주소를 설정한다. 이 값은 공개 설정이며 자격증명을 포함해서는 안 된다. 운영 빌드에 설정이 없으면 연결 오류를 안내한다.

```sh
npm run build
export PLAYWRIGHT_BROWSERS_PATH="$PWD/../.tools/playwright-browsers"
npm test
```

Playwright 테스트는 모의 API 응답으로 입력·출처·오류·모바일·HTML 삽입 방지를 검사한다. 캡처는 무시되는 `docs/evidence/screenshots/local-ui/`에 저장한다. 답변 화면 파일명에는 `fixture`를 표시하며 실제 AWS 답변 캡처와 구분한다. 실제 서비스는 프로젝트 루트의 `scripts/capture_live.mjs`로 별도 검증했다. 이 스크립트의 `--live` 실행은 실제 채팅 요청과 사용료를 발생시킬 수 있다.

이전 대화를 모델에 전달하지 않으므로 각 질문은 독립적으로 작성한다. 세션 기반 대화와 아키텍처 시각화는 후속 개발 범위다.
