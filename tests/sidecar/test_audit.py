import json
from pathlib import Path

from simai_sidecar.observability.audit import AuditLogger


def test_audit_logger_writes_jsonl(tmp_path: Path):
    p = tmp_path / "audit.jsonl"
    a = AuditLogger(path=p, enabled=True)
    a.log(
        request_id="r1",
        scope=("p", "s", "1"),
        autonomy="suggest",
        tool="get_needs",
        args={},
        result={"Hunger": 30},
    )
    lines = p.read_text().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["tool"] == "get_needs"
    assert entry["autonomy"] == "suggest"
    assert entry["scope"]["sim_id"] == "1"


def test_audit_logger_disabled_writes_nothing(tmp_path: Path):
    p = tmp_path / "audit.jsonl"
    a = AuditLogger(path=p, enabled=False)
    a.log(
        request_id="r1",
        scope=("p", "s", "1"),
        autonomy="suggest",
        tool="get_needs",
        args={},
        result={},
    )
    assert not p.exists()
