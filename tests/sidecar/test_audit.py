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


def test_audit_logger_rotates_when_size_exceeded(tmp_path: Path):
    p = tmp_path / "audit.jsonl"
    # Tiny rotation threshold so we trigger a rollover with a few writes
    a = AuditLogger(path=p, enabled=True, max_bytes=200, keep_files=2)
    big_args = {"x": "A" * 80}
    for i in range(10):
        a.log(
            request_id=f"r{i}",
            scope=("p", "s", "1"),
            autonomy="full",
            tool="get_needs",
            args=big_args,
            result={},
        )
    # At least one rotated file exists
    rotated = list(tmp_path.glob("audit.jsonl.*"))
    assert rotated, f"expected rotation, got files: {list(tmp_path.iterdir())}"
    assert p.exists()
