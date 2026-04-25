import logging
from pathlib import Path

from simai_sidecar.config import LoggingConfig
from simai_sidecar.observability.logging import configure_logging


def test_configure_logging_writes_to_file(tmp_simai_home: Path):
    log_path = tmp_simai_home / "sidecar.log"
    cfg = LoggingConfig(level="INFO", file=str(log_path), rotation_mb=1, keep_files=2)
    configure_logging(cfg)
    logging.getLogger("simai_sidecar.test").info("hello world")
    for h in logging.getLogger().handlers:
        h.flush()
    assert log_path.exists()
    assert "hello world" in log_path.read_text()
