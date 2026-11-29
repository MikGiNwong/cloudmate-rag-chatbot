# CloudMate — AWS 학습 지원 RAG 챗봇

CloudMate는 클라우드 아키텍처 수업의 텀프로젝트입니다. 준비한 AWS 학습 문서를 검색하고, 검색한 내용을 근거로 한국어 답변과 공식 참고 문서 링크를 제공합니다. 문서로 확인할 수 없는 질문에는 근거 부족을 안내합니다.

| 항목 | 현재 상태 |
|---|---|
| GitHub | [MikGiNwong/cloudmate-rag-chatbot](https://github.com/MikGiNwong/cloudmate-rag-chatbot) · 공개 저장소 |
| MVP 구현 | 문서 검색 → AI 답변 → 인용·공식 출처 확인 |
| 로컬 검증 | 백엔드 26개·브라우저 9개 통과, 웹·SAM 빌드 성공 |
| AWS 검증 | 문서 8개 수집 완료, 대표 질문 6개 통과, 실제 웹·출처·모바일 확인 |
| 서비스 접속 주소 | [CloudMate 웹 서비스](https://main.dq1ukiuxh8psz.amplifyapp.com/) |
| 상태 확인 | [GET /health](https://i3ijanw77d.execute-api.ap-northeast-2.amazonaws.com/health) |
| 리전 | 서울 `ap-northeast-2` |
| 개발 기준일 | 2026년 11월 29일 |

2026년 11월 29일 새 MVP를 배포했습니다. 11월 25일 정리한 이전 환경의 API 주소는 종료됐으며, 과거 기록은 [환경 구성 보고서](docs/environment_report.md)에 보존합니다.

![실제 배포 서비스의 IAM 질문·답변·공식 출처](docs/images/mvp-answer-desktop.png)

위 화면은 공개 Amplify 서비스에서 실제 AWS API로 질문한 결과입니다. [MVP 보고서](docs/mvp_report.md)에 대표 질문 결과와 모바일·근거 부족 화면을 정리했습니다.

## 제공 기능

- AWS 관련 질문 입력과 한국어 답변 확인
- Knowledge Bases 검색 결과를 이용한 답변 생성
- 본문 인용 번호와 공식 문서 출처 링크 표시
- 근거 부족, 잘못된 입력, 요청 제한과 서비스 오류 안내
- 모바일·데스크톱 대응 화면
- 기존 `GET /health` 응답 계약 유지

대화 목록은 화면에 표시하지만 각 질문은 독립적으로 처리합니다. 대화 이력을 이용한 추론과 AWS 아이콘 기반 아키텍처 시각화는 이후 개발 범위입니다.

## 시스템 구성

```mermaid
flowchart LR
    D[검토한 학습 요약 8개] --> S[S3 비공개 원본 문서]
    S --> K[Bedrock Knowledge Bases]
    K --> E[Titan Text Embeddings V2]
    E --> V[S3 Vectors]
    U[React · Amplify Hosting] --> A[API Gateway HTTP API]
    A --> L[채팅 Lambda · Python 3.13]
    L -->|관련 자료 검색| K
    K -->|검색 근거| L
    L -->|근거 기반 생성| M[Bedrock 답변 모델]
    L --> C[CloudWatch Logs]
```

답변 모델은 Claude Sonnet 4.6의 글로벌 추론 프로파일입니다. 서울 리전의 API를 통해 호출하며 질문과 검색 근거는 서울 외 AWS 리전에서 처리될 수 있습니다. IAM은 지정 프로파일과 그 프로파일을 통해서만 사용하는 특정 모델로 제한합니다.

## 문서와 출처

[data/documents](data/documents)의 문서 8개는 AWS 공식 자료를 참고하여 직접 작성한 한국어 학습 요약입니다. 공식 문서 전체를 수집한 지식 베이스는 아닙니다. IAM, S3, Lambda 및 API Gateway의 기초 개념과 권한 설정을 다룹니다.

[문서 목록](data/corpus_manifest.json)에 문서 ID·제목·공식 URL을 관리합니다. 검색 결과의 문서 ID를 이 목록과 대조하고, 모델이 반환한 인용 번호가 실제 검색 근거에 대응하는지 확인합니다. URL은 모델이 생성한 값을 사용하지 않습니다. 이 검사는 모든 답변의 사실 정확성을 보장하지 않으므로 원문 확인과 대표 질문 평가를 병행합니다.

```sh
source .venv/bin/activate
python scripts/prepare_corpus.py
```

## 로컬 개발과 검증

Python 3.13, Node.js 24 LTS, AWS CLI v2 및 SAM CLI를 사용합니다. 기존 로컬 도구는 `.tools`, Python 도구는 `.venv`에 설치되어 있으며 Git에서 제외합니다.

```sh
source .venv/bin/activate
export PATH="$PWD/.tools/node/bin:$PWD/.tools/bin:$PATH"
export SAM_CLI_TELEMETRY=0
python -m pip install -r requirements-dev.txt
python -m unittest discover -s backend/tests -v
sam validate --lint --template-file infrastructure/template.yaml --region ap-northeast-2
sam build --template-file infrastructure/template.yaml

cd frontend
npm ci
npm run build
export PLAYWRIGHT_BROWSERS_PATH="$PWD/../.tools/playwright-browsers"
npm test
```

브라우저 테스트는 명시적인 모의 API 응답으로 화면 동작을 검증합니다. 이 테스트나 로컬 캡처를 실제 AWS RAG 실행 증거로 제출하지 않습니다. 배포용 웹 빌드에는 실제 `VITE_API_BASE_URL`을 지정해야 합니다. `scripts/publish_web.py`가 CloudFormation 출력에서 주소를 읽어 빌드합니다.

AWS 환경을 배포한 후 로컬 화면에서 실제 API를 호출하려면 두 터미널에서 다음을 실행합니다. `/chat`은 실제 Bedrock 검색·생성 사용료가 발생할 수 있습니다.

```sh
# 터미널 1: 실제 Knowledge Base ID와 모델 ID를 설정한 뒤 실행
export AWS_PROFILE=cloudmate
export KNOWLEDGE_BASE_ID='<배포 출력의 KnowledgeBaseId>'
export ANSWER_MODEL_ID=global.anthropic.claude-sonnet-4-6
python scripts/serve_local.py

# 터미널 2: frontend 디렉터리
npm run dev
```

## 배포와 실행 검증

[재배포 안내](docs/redeployment.md)의 사전 확인·비용·승인 절차를 따릅니다. `sam deploy`는 S3, Knowledge Bases, S3 Vectors, Lambda, HTTP API, IAM, 로그와 Amplify 리소스를 생성합니다. 웹은 검토한 로컬 빌드를 Amplify에 수동 배포하며 GitHub 토큰을 AWS에 전달하지 않습니다.

```sh
python scripts/sync_corpus.py --apply
python scripts/publish_web.py --apply
python scripts/verify_api.py "$CLOUDMATE_API_BASE"
python scripts/verify_chat.py "$CLOUDMATE_API_BASE" --output docs/evidence/mvp_live_api.json
```

`sync_corpus.py`와 `publish_web.py`는 `--apply` 없이 실행하면 AWS를 호출하지 않습니다. `verify_chat.py`는 실제 질문을 보내므로 별도 사용료가 발생할 수 있습니다. HTTP 응답·출처 계약을 자동 검사하고, 답변의 정확성과 원문 일치는 사람이 검토합니다.

2026년 11월 29일 검증에서 IAM·S3·Lambda·HTTP API 질문 4개는 답변과 출처를, 날씨·계정 청구액 질문 2개는 근거 부족 안내를 반환했습니다. 최초 검증의 502 오류와 수정 후 결과는 [디버깅 이력서](docs/mvp_debugging.md)에 기록했습니다. 소수의 대표 질문 통과가 전체 질문의 정확도를 의미하지는 않습니다.

## 보안과 비용

원본 S3는 퍼블릭 액세스 전체 차단·암호화·ACL 비활성화·버전 관리를 유지합니다. 상태 확인 역할, 채팅 역할, 문서 수집 역할의 권한을 분리합니다. 질문 본문·검색 문서·자격증명·내부 예외는 애플리케이션 로그에 기록하지 않습니다.

채팅에는 초당 0.1건·버스트 2건 제한, Lambda 예약 동시 실행 2개, 질문 1,000자·생성 700토큰 제한을 적용합니다. 공개 API이므로 외부 호출에도 비용이 발생할 수 있으며, CORS나 스로틀링은 인증이나 지출 상한을 보장하지 않습니다.

원본 문서·벡터 데이터·Knowledge Base 설정·로그는 `Retain` 정책으로 스택 삭제 후에도 남습니다. 별도 승인 없이 삭제하지 않으며, 보존된 저장소와 로그에는 저장 비용이 남을 수 있습니다. 세부 사항은 [인프라 설명](infrastructure/README.md)을 참고합니다.

## 제출 자료

- [MVP 구현·검증 보고서](docs/mvp_report.md)
- [디버깅 이력서](docs/mvp_debugging.md)
- [제출 및 캡처 안내](docs/submission_guide.md)
- [검증 증거 목록](docs/evidence/README.md)
- [1주차 설계 요약](docs/week1/design_summary.md)

계정 ID, 사용자 ARN, 이름·학번·이메일, 로컬 절대 경로, 원본 DOCX와 인증 정보는 공개 자료에서 제외합니다.
