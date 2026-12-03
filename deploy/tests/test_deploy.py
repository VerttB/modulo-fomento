import os
from pathlib import Path
import subprocess
import sys
import tarfile

import pytest


pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Scripts de deploy executam em Linux")
DEPLOY = Path(__file__).resolve().parents[1]
SHA = "b" * 40


@pytest.mark.parametrize("schema_pendente, falha_up", [(True, False), (False, True), (False, False)])
def test_gate_rollback_e_promocao_da_release(tmp_path, schema_pendente, falha_up):
    root = tmp_path / "vps"
    root.mkdir()
    (root / ".env").write_text("# ambiente fictício\n")
    (root / ".incoming").mkdir()
    previous = root / "releases/anterior"
    (previous / "deploy/scripts").mkdir(parents=True)
    (previous / ".release-sha").write_text("a" * 40)
    (previous / "deploy/scripts/compose.sh").write_text((DEPLOY / "scripts/compose.sh").read_text())
    (root / "current").symlink_to(previous)
    with tarfile.open(root / f".incoming/{SHA}.tar.gz", "w:gz") as archive:
        archive.add(DEPLOY / "scripts", arcname="deploy/scripts")
    binaries = tmp_path / "bin"
    binaries.mkdir()
    docker = binaries / "docker"
    docker.write_text("""#!/usr/bin/env bash
set -eu
echo "${RELEASE_SHA:-none}|$*" >> "$TRACE"
if [[ "$*" == *"ps --status running -q db"* ]]; then echo existing-db; fi
if [[ "$*" == *verificar_migrations* && "$SCHEMA_PENDENTE" == 1 ]]; then exit 1; fi
if [[ "$*" == *"up -d"* && "${RELEASE_SHA:-}" == b* && "$FALHA_UP" == 1 ]]; then exit 1; fi
""")
    docker.chmod(0o700)
    trace = tmp_path / "trace"
    env = dict(os.environ, PATH=f"{binaries}:{os.environ['PATH']}", TRACE=str(trace),
               SCHEMA_PENDENTE=str(int(schema_pendente)), FALHA_UP=str(int(falha_up)))
    result = subprocess.run(["bash", str(DEPLOY / "scripts/deploy.sh"), str(root), SHA, "test"],
                            env=env, capture_output=True, text=True, timeout=20)
    calls = trace.read_text()
    if schema_pendente:
        assert result.returncode != 0
        assert "up -d" not in calls
        assert (root / "current").resolve() == previous
    elif falha_up:
        assert result.returncode != 0
        assert f"{'a' * 40}|" in calls
        assert (root / "current").resolve() == previous
    else:
        assert result.returncode == 0, result.stderr
        assert (root / "current").resolve() != previous
        assert (root / "current/.release-sha").read_text().strip() == SHA
    assert "alembic upgrade" not in calls
    assert "down" not in calls
