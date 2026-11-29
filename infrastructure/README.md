# CloudMate RAG 인프라

`template.yaml`은 기존 상태 API를 유지하면서 RAG와 웹 호스팅을 추가한다. 리전은 `ap-northeast-2`, 기본 스택은 `cloudmate`다. 이름과 태그에 주차 번호를 넣지 않는다. 2026년 11월 29일 승인받은 배포와 문서 수집을 완료했다. 실제 대표 질문 6개와 웹·출처·모바일 검증을 통과했다.

| 리소스 | 목적 |
|---|---|
| DocumentsBucket·DocumentsBucketPolicy | 비공개 원본 문서, 버전 관리·암호화·HTTPS 강제 |
| VectorBucket·VectorIndex | 1,024차원 float32·cosine 벡터 검색 |
| KnowledgeBaseRole | 지정 문서 읽기·Titan 임베딩·지정 벡터 인덱스 접근 |
| KnowledgeBase·KnowledgeDataSource | S3 Vectors 검색, 지정 접두사 수집·분할 |
| HealthLogGroup·HealthFunctionRole·HealthFunction | 기존 GET /health, 로그만 접근 |
| ChatLogGroup·ChatFunctionRole·ChatFunction | POST /chat, 지정 KB 검색·답변 모델 호출 |
| HealthHttpApi | health·chat 라우트, CORS·스로틀링 |
| WebApp·WebBranch | Amplify 정적 React 호스팅·main 브랜치 |

원본 템플릿의 리소스는 16개다. SAM은 기본 스테이지·Lambda 호출 허용을 추가하고 별도 관리 스택에 코드 패키지용 S3 버킷·정책을 준비할 수 있다. 웹은 로컬 빌드 후 수동 배포하므로 GitHub 토큰을 AWS에 전달하지 않는다.

## 권한과 보안

상태 확인 역할은 해당 로그 그룹의 스트림 생성·이벤트 쓰기만 허용한다. 채팅 역할은 자신의 로그, 지정 KB의 Retrieve, 지정 글로벌 추론 프로파일의 InvokeModel만 허용한다. 기저 모델의 리전 와일드카드는 글로벌 라우팅에 필요하며, 모델 버전 하나와 `bedrock:InferenceProfileArn` 조건으로 제한한다. S3·벡터 쓰기·임베딩 권한은 없다.

Knowledge Base 역할은 지정 접두사 객체 읽기, 버킷 목록 조회, 지정 Titan 모델 호출 및 지정 벡터 인덱스의 수집·조회 작업을 허용한다. 신뢰 정책은 소스 계정과 동일 계정·리전의 Knowledge Base ARN 패턴으로 제한한다. 생성 시 순환 참조를 피하기 위해 신뢰 조건에 개별 KB ID 대신 해당 패턴을 사용한다.

원본 S3에는 퍼블릭 액세스 전체 차단, SSE-S3 AES256, BucketOwnerEnforced, 버전 관리 및 비 HTTPS 명시적 거부를 적용한다. 벡터 버킷도 SSE-S3를 사용한다. 개인정보를 제외한 공개 학습 요약이 대상이며 고객 관리 KMS 키는 만들지 않는다.

## 제한 설정

- chat: 초당 0.1건·버스트 2건, 예약 동시 실행 2개.
- health 기본 설정: 초당 2건·버스트 5건.
- 질문 1,000자, 검색 결과 최대 4개, 문서당 최대 3,500자, 생성 최대 700토큰.
- 채팅 Lambda 28초, HTTP 통합 29초, 브라우저 대기 32초.
- 채팅 SDK의 각 요청은 한 번만 시도하여 동기 HTTP 시간 제한을 고려한다.

공개 채팅 API의 외부 호출에도 비용이 발생할 수 있다. CORS는 인증 기능이 아니며 요청 제한도 지출 상한이 아니다. 실제 대표 질문의 결과와 응답 시간은 [API 검증 기록](../docs/evidence/mvp_live_api.json)에 보관한다.

## 검증과 보존

```sh
sam validate --lint --template-file infrastructure/template.yaml --region ap-northeast-2
sam build --template-file infrastructure/template.yaml
```

SAM lint·빌드와 선택한 cfn-guard S3 정책 규칙 5개를 통과했다. 변경 세트의 리소스 범위·교체 여부를 확인하고 실행했으며 최종 스택은 UPDATE_COMPLETE다. 서버 측 이벤트에는 개별 규칙 검사 결과가 없어 상세 사전 검증 통과로 해석하지 않는다. 실제 보안 설정 조회는 [검증 기록](../docs/evidence/mvp_security_verification.json)에 보관한다.

원본 버킷, 벡터 버킷·인덱스, Knowledge Base·데이터 소스와 로그 그룹은 삭제·교체 시 Retain이다. 수집 데이터 삭제 정책도 RETAIN이다. 로그 이벤트는 7일 보존한다. 스택 삭제 후에도 저장 비용이 남을 수 있다.

완전 정리에는 S3 객체의 모든 버전·삭제 마커, 벡터 인덱스·버킷, KB·데이터 소스, 로그와 SAM 저장소를 별도로 확인해야 한다. 기존 자료와 리소스를 보존하고 별도 삭제 승인 없이 정리하지 않는다. 배포 전 같은 이름의 기존·보존 리소스를 확인하며, 충돌 시 임의 삭제하지 않는다.
