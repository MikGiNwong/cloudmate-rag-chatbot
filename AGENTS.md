# CloudMate 작업 지침

## 프로젝트 목적

AWS 학습자에게 공식 문서에 근거한 답변과 출처, 실습 절차, AWS 아이콘 기반 아키텍처를 제공하는 RAG 챗봇이다. `docs/week1/design_summary.md`를 설계 기준으로 삼는다. 사용자가 승인한 현재 개발 범위는 문서 검색·AI 답변·출처를 제공하는 RAG MVP와 React 웹 화면이다. 기존 `GET /health` 계약을 유지한다. AWS 리소스는 텀프로젝트 전체에서 사용하는 이름을 쓰고 주차 번호를 이름·태그·상태 응답에 넣지 않는다.

## 코드 작성

- Python 3.13과 표준 라이브러리를 우선 사용한다. Lambda 런타임 의존성과 개발 도구 의존성을 분리한다.
- 함수는 작게 작성하고 응답 생성 로직을 핸들러에서 분리한다. 오류 응답에는 내부 예외나 식별 정보를 넣지 않는다.
- `infrastructure/template.yaml`로 리소스를 관리한다. 기존 사용자 파일과 AWS 리소스를 보존한다.
- React 화면과 `POST /chat`, Knowledge Bases·Titan 임베딩·S3 Vectors·Bedrock 답변 생성을 구현한다. 아키텍처 시각화와 대화 이력 기반 추론은 후속 개발 범위다. 빈 구현이나 가짜 성공 결과를 만들지 않는다.
- 문서와 보고서는 한국어로 쓰고, 수행 내용·목적·실제 결과를 구분한다.

## 테스트

- `python -m unittest discover -s backend/tests -v`를 실행한다.
- 응답 계약, 잘못된 경로·메서드, 예외 처리, 로그의 민감 정보 누락을 검증한다.
- 인프라 변경 시 `sam validate --lint --template-file infrastructure/template.yaml --region ap-northeast-2`와 `sam build --template-file infrastructure/template.yaml`을 실행한다.
- AWS 호출과 로컬 모의 실행을 구분한다. 실제 엔드포인트 검증은 `scripts/verify_api.py`로 수행한다.
- 실행하지 않았거나 승인 대기인 항목은 미검증으로 기록한다.

## AWS 보안과 승인

- 리전은 `ap-northeast-2`다. AWS 리소스 생성·비용 발생 작업과 GitHub 원격 생성·푸시는 변경 및 비용 설명 후 사용자 승인을 받는다.
- 도구 설치도 사용자 승인 후 수행한다. 기존 승인 범위를 반복해서 묻지 않는다.
- S3 퍼블릭 액세스를 전부 차단하고 기본 암호화와 BucketOwnerEnforced를 유지한다.
- 상태 확인 Lambda 역할은 지정 로그 그룹의 CreateLogStream·PutLogEvents만 허용한다. 별도 채팅 Lambda에는 지정 Knowledge Base 검색과 지정 답변 모델 호출만 허용한다. Knowledge Base 역할에는 지정 문서 접두사·임베딩 모델·벡터 인덱스만 허용한다.
- 액세스 키나 비밀번호를 생성·출력·커밋하지 않는다. 단기 로그인과 기존 연결을 우선 사용한다.
- 계정 ID, 사용자 ARN, 학번·이름·이메일·로컬 절대 경로와 원본 DOCX를 공개 자료에서 제외한다.
- S3와 로그의 보존 정책을 설명하고, 생성한 리소스도 별도 삭제 승인 없이 정리하지 않는다.
- NAT Gateway, EC2, RDS, OpenSearch는 사용하지 않는다. Knowledge Bases·S3 Vectors·임베딩 및 생성 모델의 실제 사용은 리소스·비용을 설명하고 승인받은 뒤 진행한다.
