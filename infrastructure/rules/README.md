# 정책 검사 범위

cfn-guard 3.4.0과 AWS의 [공식 규칙 저장소](https://github.com/aws-cloudformation/aws-guard-rules-registry)를 사용한다. 선택한 5개 S3 규칙의 Git 객체 ID와 SHA-256을 `aws_s3_selection.json`에 고정한다. 전체 규칙 원본은 Git에 복사하지 않고 `.tools`에 내려받는다.

```sh
python scripts/fetch_guard_rules.py
.tools/bin/cfn-guard validate --rules .tools/cfn-guard/rules --data infrastructure/template.yaml --output-format json --show-summary none --structured
```

S3 퍼블릭 읽기·쓰기 차단, 기본 암호화, HTTPS 강제, 버전 관리를 확인한다. 이 결과는 선택한 S3 규칙의 검사이며 IAM·Bedrock·Amplify 등 모든 서비스의 보안 검증을 대체하지 않는다. 도구가 없는 새 환경에서는 설치 승인을 받아 공식 배포본을 먼저 준비한다.
