"""Lazy, reusable AWS clients; no credentials in code or environment files."""

from functools import lru_cache
import os
import re

import boto3
from botocore.config import Config

try:
    from .rag import RagService, Settings, load_manifest
except ImportError:  # Lambda loads this directory as the deployment root.
    from rag import RagService, Settings, load_manifest


@lru_cache(maxsize=1)
def get_service() -> RagService:
    kb_id = os.environ.get("KNOWLEDGE_BASE_ID", "")
    model_id = os.environ.get("ANSWER_MODEL_ID", "")
    if not re.fullmatch(r"[A-Za-z0-9]{10}", kb_id) or not model_id:
        raise RuntimeError("RAG configuration is missing")
    score = float(os.environ.get("MIN_RELEVANCE_SCORE", "0.4"))
    if not 0 <= score <= 1:
        raise RuntimeError("Invalid retrieval configuration")
    session = boto3.Session(region_name="ap-northeast-2")
    # One attempt keeps both operations within the synchronous HTTP API budget.
    common = {"connect_timeout": 2, "retries": {"mode": "adaptive", "total_max_attempts": 1}}
    retriever = session.client("bedrock-agent-runtime", config=Config(read_timeout=5, **common))
    generator = session.client("bedrock-runtime", config=Config(read_timeout=18, **common))
    return RagService(retriever, generator, Settings(kb_id, model_id, min_score=score), load_manifest())
