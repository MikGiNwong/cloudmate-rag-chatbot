# CloudMate RAG MVP 배포·개발 재개

2026년 11월 25일 이전 실습 환경을 삭제한 뒤, 11월 29일 승인받은 RAG MVP를 새로 배포했다. 현재 [CloudMate 웹 서비스](https://main.dq1ukiuxh8psz.amplifyapp.com/)가 운영 중이며 다시 만들 필요는 없다. 아래 절차는 코드 변경을 배포하거나 나중에 환경을 복원할 때 사용한다. 새 변경·비용 작업은 기존 승인 범위를 확인한다.

## 1. 로컬 검증

프로젝트 루트에서 실행한다. 새 컴퓨터에서는 Python 3.13, Node.js 24 LTS, AWS CLI·SAM CLI를 먼저 준비한다. `.venv`·`.tools`는 Git에 포함되지 않는다.

```sh
source .venv/bin/activate
export PATH="$PWD/.tools/node/bin:$PWD/.tools/bin:$PATH"
export SAM_CLI_TELEMETRY=0
python scripts/prepare_corpus.py
python -m unittest discover -s backend/tests -v
sam validate --lint --template-file infrastructure/template.yaml --region ap-northeast-2
sam build --template-file infrastructure/template.yaml
```

웹은 frontend에서 `npm ci`, `npm run build`, `npm test`로 확인한다. 배포용 API 주소는 웹 게시 스크립트가 지정한다.

## 2. 인증·모델 확인

로컬 CLI와 AWS MCP의 인증은 별개다. 로컬 cloudmate 프로파일이 만료됐으면 승인된 CLI 로그인 흐름으로 단기 인증을 갱신한다. 액세스 키나 비밀번호를 코드·환경 파일·채팅에 넣지 않는다.

```sh
export AWS_PROFILE=cloudmate
```

답변 모델은 `global.anthropic.claude-sonnet-4-6`, 임베딩은 서울의 `amazon.titan-embed-text-v2:0`이다. Sonnet 5의 실제 이용 제한을 확인하고 추가 승인을 받아 Sonnet 4.6 글로벌로 변경했다. 글로벌 추론은 질문·검색 근거를 서울 외 AWS 리전에서 처리할 수 있다. 모델 사용 동의와 최초 소수 호출을 확인했으며 재개 시 계정·모델 접근 상태를 다시 확인한다.

## 3. 배포

[배포 검토서](deployment_review.md)와 SAM 변경 내용을 확인한 뒤 실행한다. 기존 리소스의 예기치 않은 변경이 없는지 변경 세트를 검토하고 서버 측 사전 검증과 스택 완료 상태를 확인한다.

```sh
sam deploy
```

ApiBaseUrl·ChatApiUrl·HealthApiUrl·KnowledgeBaseId·KnowledgeDataSourceId·WebAppId·WebsiteUrl 출력을 사용한다. 이전 주소는 재사용하지 않는다. 전체 출력에는 계정 ID가 포함된 버킷 이름이 있으므로 그대로 공개하지 않는다.

## 4. 문서 수집·웹 게시

개인정보를 제외한 학습 요약 8개와 메타데이터 8개만 지정 접두사에 업로드한다. SHA-256과 수집 COMPLETE·처리 통계를 확인한 뒤 검색한다.

```sh
python scripts/sync_corpus.py --apply --output docs/evidence/mvp_ingestion.json
python scripts/publish_web.py --apply --output docs/evidence/mvp_web_deployment.json
```

두 스크립트는 `--apply`가 없으면 AWS를 호출하지 않는다. 웹 스크립트는 실제 API 주소로 빌드하고 Amplify에 게시한다. 서명된 업로드 URL은 출력·저장하지 않는다.

## 5. 실제 실행 확인

CLOUDMATE_API_BASE에 새 ApiBaseUrl을 지정한다. macOS Python의 인증서 오류에는 신뢰할 수 있는 CA 번들을 사용하며 TLS 검증은 끄지 않는다.

```sh
export SSL_CERT_FILE="$(python -m certifi)"
python scripts/verify_api.py "$CLOUDMATE_API_BASE" --output docs/evidence/mvp_health_http.json
python scripts/verify_chat.py "$CLOUDMATE_API_BASE" --output docs/evidence/mvp_live_api.json
```

대표 질문 6개를 수동으로도 확인한다. 웹에서 질문·답변·출처·근거 부족 안내를 촬영하고 CORS·네트워크·스크립트 오류를 확인한다. 로컬 모의 캡처와 실제 운영 캡처를 구분한다. 결과와 새 주소를 보고서·README에 반영한 뒤 검토한 자료만 GitHub에 올린다.

S3·벡터 저장/요청, 임베딩·생성 토큰, API·Lambda·로그, Amplify 저장·전송, SAM 패키지·암호화 요청에 사용료가 발생할 수 있다. 무료를 보장하지 않는다. 공개 API의 외부 요청도 과금될 수 있으며 스로틀링은 지출 상한이 아니다.

원본·벡터·KB 설정·로그는 Retain 정책으로 스택 삭제 후에도 남을 수 있다. 서비스 종료와 완전 정리는 별도 승인 후 수행한다.
