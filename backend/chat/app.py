"""HTTP API v2 handler for one independent, evidence-based question."""

import base64
import binascii
import json
import logging
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError, ReadTimeoutError, ConnectTimeoutError

try:
    from .provider import get_service
    from .rag import GroundingError
except ImportError:
    from provider import get_service
    from rag import GroundingError

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)


def response(status: int, payload: dict[str, Any]) -> dict[str, Any]:
    return {"statusCode": status, "headers": {
        "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
    }, "isBase64Encoded": False, "body": json.dumps(payload, ensure_ascii=False)}


def error(status: int, code: str, message: str) -> dict[str, Any]:
    return response(status, {"status": "error", "code": code, "message": message})


def parse_question(event: dict[str, Any]) -> str:
    headers = {str(key).lower(): value for key, value in (event.get("headers") or {}).items()}
    if headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise ValueError("Content-Type must be application/json")
    body = event.get("body")
    if not isinstance(body, str) or len(body) > 8000:
        raise ValueError("Invalid body")
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body, validate=True).decode("utf-8")
    if len(body.encode("utf-8")) > 6000:
        raise ValueError("Body too large")
    payload = json.loads(body)
    if not isinstance(payload, dict) or set(payload) != {"question"}:
        raise ValueError("Invalid request fields")
    question = payload["question"]
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        raise ValueError("Question must contain 1 to 1000 characters")
    return question.strip()


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    try:
        if not isinstance(event, dict):
            return error(400, "INVALID_REQUEST", "요청 형식을 확인해 주세요.")
        request_context = event.get("requestContext")
        if not isinstance(request_context, dict):
            return error(400, "INVALID_REQUEST", "요청 형식을 확인해 주세요.")
        http = request_context.get("http")
        if not isinstance(http, dict):
            return error(400, "INVALID_REQUEST", "요청 형식을 확인해 주세요.")
        if event.get("rawPath") != "/chat":
            return error(404, "NOT_FOUND", "요청한 경로를 찾을 수 없습니다.")
        if http.get("method") != "POST":
            result = error(405, "METHOD_NOT_ALLOWED", "POST 요청을 사용해 주세요.")
            result["headers"]["Allow"] = "POST"
            return result
        try:
            question = parse_question(event)
        except (ValueError, TypeError, AttributeError, binascii.Error, UnicodeError):
            return error(400, "INVALID_QUESTION", "질문을 1~1,000자로 입력하고 JSON 형식으로 보내 주세요.")
        result = get_service().answer(question)
        LOGGER.info("chat status=%s sources=%d", result["status"], len(result["sources"]))
        return response(200, result)
    except GroundingError as exc:
        LOGGER.warning("chat status=invalid_grounding category=%s", exc.category)
        return error(502, "INVALID_GROUNDING", "답변의 근거를 확인하지 못했습니다. 질문을 구체적으로 바꿔 다시 시도해 주세요.")
    except (ReadTimeoutError, ConnectTimeoutError):
        LOGGER.warning("chat status=upstream_timeout")
        return error(504, "UPSTREAM_TIMEOUT", "답변 준비가 지연되고 있습니다. 잠시 후 다시 시도해 주세요.")
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in {"ThrottlingException", "TooManyRequestsException", "ServiceQuotaExceededException"}:
            LOGGER.warning("chat status=rate_limited")
            result = error(429, "RATE_LIMITED", "요청이 많습니다. 잠시 후 다시 시도해 주세요.")
            result["headers"]["Retry-After"] = "10"
            return result
        category = {"AccessDeniedException": "access_denied", "ResourceNotFoundException": "resource_not_found",
                    "ValidationException": "invalid_configuration"}.get(code, "unavailable")
        LOGGER.error("chat status=upstream_unavailable category=%s", category)
        return error(503, "SERVICE_UNAVAILABLE", "문서 검색·답변 서비스를 사용할 수 없습니다. 잠시 후 다시 시도해 주세요.")
    except BotoCoreError:
        LOGGER.error("chat status=upstream_connection_error")
        return error(503, "SERVICE_UNAVAILABLE", "답변 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.")
    except Exception:
        LOGGER.error("chat status=internal_error")
        return error(500, "INTERNAL_ERROR", "요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.")
