from pathlib import Path

import pytest

from agents.orchestrator import select_agents
from agents.llm_client import LLMClient
from src.core.config import Settings
from src.ingestion.service import classify
from src.network.service import parse_targets


def test_network_parser():
    assert parse_targets("example.com, 10.0.0.1\nexample.com", 5) == ["example.com", "10.0.0.1"]
    with pytest.raises(ValueError): parse_targets("a,b,c", 2)
    with pytest.raises(ValueError): parse_targets("bad host!", 2)


def test_artifact_classification():
    assert classify("server.log") == "log"
    assert classify("heap.hprof") == "heap"
    assert classify("threads.tdump") == "thread"
    assert classify("source.zip") == "codebase"


def test_agents_and_fallback():
    assert [agent.name for agent in select_agents("heap")] == ["heap", "advisor"]
    assert LLMClient().analyze("test").fallback is True


def test_config_directories(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = Settings(); config.upload_dir = Path("raw"); config.processed_dir = Path("processed"); config.quarantine_dir = Path("quarantine"); config.archive_dir = Path("archive")
    config.ensure_directories()
    assert config.upload_dir.is_dir() and Path("reports/generated").is_dir()

