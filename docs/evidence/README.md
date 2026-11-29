# CloudMate 구현·실행 증거

## RAG MVP 개발 기록

2026년 11월 29일 새 MVP 배포·문서 수집·실제 RAG API·웹 검증을 완료했다. 서비스는 https://main.dq1ukiuxh8psz.amplifyapp.com/ 이다. `mvp_*` 파일은 이번 구현 결과이며 아래의 과거 AWS 기록과 구분한다.

| 파일 | 확인 내용 |
|---|---|
| [mvp_final_verification.json](mvp_final_verification.json) | 최종 UPDATE_COMPLETE·함수 Active, 검증 요약·패키지 일치·실제 로그 확인 |
| [mvp_live_api.json](mvp_live_api.json) | 수정 후 실제 대표 질문 6개 통과, 답변·출처·응답 시간 |
| [mvp_live_browser.json](mvp_live_browser.json) | 실제 웹 질문 2개, API 가로채기 없음, 출처 링크·모바일·오류 확인 |
| [mvp_ingestion.json](mvp_ingestion.json) | 문서 8개 COMPLETE·실패 0개, 객체 16개 SHA-256 일치 |
| [mvp_health_http.json](mvp_health_http.json) | 새 GET /health의 실제 HTTP 200·응답 계약 |
| [mvp_web_deployment.json](mvp_web_deployment.json) | Amplify SUCCEED·서비스 주소·게시 번들 해시 |
| [mvp_security_verification.json](mvp_security_verification.json) | 실제 S3·IAM·CORS·스로틀링·동시 실행·로그 설정 |
| [mvp_verification_budget.json](mvp_verification_budget.json) | 승인 한도 20회 대비 보수적 생성 시도 상한 18회, 청구 사용량과 구분 |
| [mvp_screenshot_manifest.json](mvp_screenshot_manifest.json) | 검토한 공개 앱 캡처 3개, 원본 연결·해시·크기·메타데이터 검사 |
| [mvp_publication_review.json](mvp_publication_review.json) | 공개 대상 텍스트 패턴 검사·검토 이미지 해시 확인, 합성 테스트 예외 구분 |
| [mvp_model_probe.json](mvp_model_probe.json) · [mvp_global_model_selection.json](mvp_global_model_selection.json) | Sonnet 5 계정 제한과 승인받은 Sonnet 4.6 글로벌의 실제 응답 |
| [mvp_live_api_initial.json](mvp_live_api_initial.json) · [mvp_grounding_diagnostic.json](mvp_grounding_diagnostic.json) | 최초 4/6 통과·502 오류, 문서 밖 ARN 생성 재현의 안전한 진단 |
| [mvp_retrieval_probe.json](mvp_retrieval_probe.json) | IAM 질문의 실제 검색 결과, 생성 전 검색만 수행 |
| [mvp_local_verification.json](mvp_local_verification.json) | 첫 배포 전의 로컬 테스트·빌드·도구 기록. 당시 미배포 표시는 시점 기록 |
| [mvp_preflight.json](mvp_preflight.json) | 첫 배포 전 리소스·모델 사전 조회. 실제 모델 성공 증거와 구분 |
| [mvp_guard.json](mvp_guard.json) · [mvp_source_links.json](mvp_source_links.json) | 선택한 S3 규칙 5개 통과·공식 출처 8개 최종 주소·제목 |
| [mvp_changeset_review.json](mvp_changeset_review.json) · [mvp_sam_changeset.txt](mvp_sam_changeset.txt) | 최초 배포 변경 세트 19개 Add 범위·SAM 출력 |
| [mvp_stack_creation.json](mvp_stack_creation.json) | 최초 CREATE_COMPLETE 시점. 이후 모델·프롬프트 수정 전 기록 |
| [mvp_model_update_review.json](mvp_model_update_review.json) · [mvp_sam_model_update.txt](mvp_sam_model_update.txt) | 글로벌 모델·권한의 인플레이스 변경 검토·SAM 출력 |
| [mvp_grounding_fix_review.json](mvp_grounding_fix_review.json) · [mvp_sam_grounding_fix.txt](mvp_sam_grounding_fix.txt) | 생성 지시 수정 코드의 인플레이스 변경 검토·SAM 출력 |

실제 서비스 캡처 원본은 Git에서 제외한 `screenshots/live/`에 보관한다. 개인정보와 PNG 메타데이터를 확인한 앱 화면 3개만 [docs/images](../images)에 공개했다. 보고서에서 정상 답변·출처, 근거 부족, 모바일 화면을 볼 수 있다. AWS 공식 문서를 연 원본 화면은 로컬에 보관하고 최종 URL·제목은 웹 검증 JSON에 기록했다.

로컬 브라우저 캡처 `screenshots/local-ui/answer-fixture-*`는 모의 응답이므로 실제 RAG 결과로 제출하지 않는다. 변경 세트 생성·실행 성공을 개별 서버 측 검증 규칙 통과로 해석하지 않는다. 원시 모델 출력·인증 URL·계정 식별 정보는 공개 증거에서 제외한다.

## 과거 환경 구성·정리 기록

2026-11-25 과제 제출 후 당시 CloudMate AWS 환경을 삭제했습니다. 아래 파일은 그때의 기록이며 해당 과거 API는 종료됐습니다. 현재 MVP는 위 11월 29일 기록을 사용합니다.

이 폴더는 텀프로젝트용 `cloudmate` 스택으로 이름을 정리한 이후의 검증 결과를 보관합니다. `docs/week2/evidence/`는 최초 구성 당시의 기록이므로 현재 환경과 구분합니다.

| 파일 | 실제 확인 내용 |
|---|---|
| environment_versions.txt | 개발 도구·OS·CPU 구성 |
| unit_tests.txt | 상태 API와 HTTP 검증기 단위 테스트 10개 성공 |
| syntax_check.txt | Python 문법 검사 성공 |
| sam_validation.txt | 현재 SAM 템플릿과 cfn-lint 검증 성공 |
| sam_build.txt | Python 3.13/arm64 빌드 성공 |
| migration_template_validation.txt | 리소스 보존용 템플릿 검증 성공 |
| stack_import_review.json | 기존 리소스 7개를 가져오는 변경 세트 확인 |
| sam_update_review.json | 실제 이름·태그·코드 변경 범위와 최소 권한 확인 |
| resource_migration.json | 기존 스택 삭제, 물리 ID·API 주소·문서 버전 보존, 주차 이름 제거 |
| retained_resource_cleanup.json | 이전 IAM 역할과 Lambda 호출 권한 삭제 |
| api_http.json | 이전 후 실제 HTTP 200·JSON 응답 검증 |
| s3_document_verification.json | FAQ 실제 다운로드와 원본 바이트·SHA-256 일치 |
| aws_resource_verification.json | 현재 리소스 상태·보안·IAM·API·로그 설정 조회 |
| lambda_code_verification.json | 실제 배포 ZIP 및 app.py 원본 일치 |
| cloudwatch_logs.txt | 이전 후 실제 함수 호출 로그 |
| sam_changeset.txt | 프로젝트 스택의 SAM 배포 출력 |
| cleanup_before.json | 삭제 직전 리소스와 S3 객체 버전 목록 |
| cloudwatch_logs_before_cleanup.txt | 삭제 직전 실제 로그 백업 |
| storage_cleanup.json | 모든 S3 객체 버전·문서 버킷·로그 정리 결과 |
| resource_cleanup.json | CloudMate 삭제 완료 시점의 스택·잔여 리소스 확인 |
| additional_lab_cleanup.json | 추가 승인된 기존 ECS 실습 스택 삭제와 미연결 Elastic IP 반환 |
| final_cleanup_verification.json | CloudMate 및 추가 실습 정리 후 최종 잔여 자원 확인 |

계정 번호·사용자 ARN의 식별 부분·개인 경로·인증 URL과 토큰은 공개 증거에서 제외합니다. 원본 출력과 캡처의 `raw/`, `screenshots/`는 Git에서 제외합니다. 이전 환경의 콘솔 화면 촬영 절차는 [제출 안내](../submission_guide.md)의 과거 기록 절에 보관합니다.
