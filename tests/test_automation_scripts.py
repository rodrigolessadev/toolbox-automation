"""
test_automation_scripts.py - Testes automatizados para os scripts operacionais multiplataforma.
Garante a integridade de caminhos dinâmicos, checkpoints e comandos CLI no Linux e Windows.
"""

import json
import os
import sys
from pathlib import Path

import pytest

# Adiciona o diretório scripts ao path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from common_utils import (
    Colors,
    detect_workspace_root,
    get_project_path,
)
import check_projects
import load_context
import resume_task
import start_task
import update_graph


def test_detect_workspace_root():
    """Valida se a detecção dinâmica de workspace encontra a raiz do monorepo."""
    root = detect_workspace_root()
    assert root.exists()
    assert (root / "toolbox-automation").is_dir()


def test_get_project_path():
    """Valida se a resolução de caminho absoluto dos projetos funciona."""
    auto_path = get_project_path("toolbox-automation")
    assert auto_path.is_dir()
    assert (auto_path / "scripts").is_dir()


def test_check_projects_mock(tmp_path):
    """Testa a lógica de verificação de projetos com mock em diretório temporário."""
    # Cria estrutura simulada
    auto_dir = tmp_path / "toolbox-automation"
    auto_dir.mkdir()
    (auto_dir / ".git").mkdir()

    toolbox_dir = tmp_path / "toolbox"
    toolbox_dir.mkdir()
    (toolbox_dir / ".git").mkdir()

    plugins_dir = tmp_path / "toolbox-plugins"
    plugins_dir.mkdir()
    (plugins_dir / ".git").mkdir()

    report = check_projects.check_projects(tmp_path)
    assert report["success"] is True
    assert len(report["projects"]) == 4

    # Remove um obrigatório
    (plugins_dir / ".git").rmdir()
    report_fail = check_projects.check_projects(tmp_path)
    assert report_fail["success"] is False


def test_start_and_resume_task(tmp_path):
    """Testa o ciclo de vida de criação e retomada de checkpoint de tarefa."""
    checkpoints_dir = tmp_path / "checkpoints"
    task_id = "TASK-TEST-001"
    desc = "Implementação de teste unitário"

    # Criação
    cp_path = start_task.create_task_checkpoint(
        task_id=task_id,
        description=desc,
        checkpoints_dir=checkpoints_dir,
        metadata={"branch": "feat/test", "custom_key": "val123"},
    )
    assert cp_path.is_file()

    # Leitura
    data = resume_task.read_task_checkpoint(task_id, checkpoints_dir)
    assert data["task_id"] == task_id
    assert data["description"] == desc
    assert data["status"] == "in_progress"
    assert data["custom_key"] == "val123"
    assert data["blocked"] is False


def test_load_context(tmp_path):
    """Testa a validação de arquivos de contexto persistente."""
    agent_dir = tmp_path / ".agent"
    agent_dir.mkdir()

    # Cenário com arquivos ausentes
    res_missing = load_context.validate_context(agent_dir)
    assert res_missing["success"] is False
    assert res_missing["missing_count"] == len(load_context.REQUIRED_CONTEXT_FILES)

    # Cria todos os arquivos mandatórios
    for fname in load_context.REQUIRED_CONTEXT_FILES:
        (agent_dir / fname).write_text(f"# {fname}", encoding="utf-8")

    res_ok = load_context.validate_context(agent_dir)
    assert res_ok["success"] is True
    assert res_ok["missing_count"] == 0


@pytest.mark.parametrize(
    "path_str,expected",
    [
        (".env", True),
        (".env.local", True),
        (".env.example", False),
        ("config/secrets/api.key", True),
        ("certs/client.pem", True),
        ("config.json", True),
        ("local-projects.yaml", True),
        ("release.config.json", True),
        (".mcp.json", True),
        ("scripts/common_utils.py", False),
        ("scripts/env_helper.py", False),
        ("ui/keyboard.js", False),
    ],
)
def test_update_graph_security(path_str, expected):
    """Valida as regras de segurança e proteção de caminhos sem falsos positivos."""
    assert update_graph.is_protected_path(path_str) is expected


def test_update_graph_impact_analysis_skips_protected(tmp_path):
    """Garante que a análise de impacto nunca lê arquivos protegidos."""
    target = tmp_path / "target_mod.py"
    target.write_text("# target", encoding="utf-8")
    ref_file = tmp_path / "consumer.py"
    ref_file.write_text("import target_mod.py", encoding="utf-8")
    env_file = tmp_path / ".env"
    env_file.write_text("REF=target_mod.py", encoding="utf-8")

    result = update_graph.run_impact_analysis(target, tmp_path)
    assert "consumer.py" in result["referencing_files"]
    assert ".env" not in result["referencing_files"]


def test_update_graph_build_preserves_manifest_in_dry_run(tmp_path, monkeypatch):
    """Garante que --build-graph nunca sobrescreve graphify-out/manifest.json com stub."""
    graph_dir = tmp_path / "graphify-out"
    graph_dir.mkdir()
    manifest = graph_dir / "manifest.json"
    original = '{"real_hash": "abc123"}'
    manifest.write_text(original, encoding="utf-8")

    monkeypatch.setattr(update_graph, "find_graphify_executable", lambda: "/usr/bin/graphify")
    old_argv = sys.argv
    try:
        sys.argv = ["update_graph.py", "--repo", str(tmp_path), "--build-graph", "--dry-run", "--json"]
        code = update_graph.main()
    finally:
        sys.argv = old_argv

    assert code == 0
    assert manifest.read_text(encoding="utf-8") == original


def test_common_utils_run_command_uses_os_pathsep(monkeypatch):
    """Garante que run_command usa os.pathsep ao prependar ~/.local/bin no PATH."""
    import common_utils

    captured = {}

    def fake_run(cmd, **kwargs):
        captured["env"] = kwargs.get("env", {})
        class Dummy:
            returncode = 0
            stdout = ""
            stderr = ""
        return Dummy()

    monkeypatch.setattr(common_utils.subprocess, "run", fake_run)
    monkeypatch.setenv("PATH", "/usr/bin")
    common_utils.run_command(["echo", "ok"])
    expected_prefix = f"{Path.home() / '.local' / 'bin'}{os.pathsep}/usr/bin"
    assert captured["env"]["PATH"] == expected_prefix


def test_init_task_anchors_agent_paths_to_automation_root(tmp_path, monkeypatch):
    """Garante que init_task grava requests e checkpoints em toolbox-automation/.agent mesmo fora do CWD."""
    import init_task

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        init_task,
        "fetch_issue_data",
        lambda repo, issue_number, owner="rodrigolessadev": {
            "number": issue_number,
            "title": "Test anchor",
            "body": "Body",
            "labels": [],
        },
    )

    automation_root = Path(init_task.__file__).resolve().parent.parent
    req_file = automation_root / ".agent" / "requests" / "TASK-toolbox-99999.json"
    cp_file = automation_root / ".agent" / "checkpoints" / "TASK-toolbox-99999.json"

    old_argv = sys.argv
    try:
        sys.argv = ["init_task.py", "--repo", "toolbox", "--issue", "99999", "--no-branch", "--json"]
        code = init_task.main()
        assert code == 0
        assert not (tmp_path / ".agent").exists()
        assert req_file.is_file()
        assert cp_file.is_file()
    finally:
        sys.argv = old_argv
        req_file.unlink(missing_ok=True)
        cp_file.unlink(missing_ok=True)


def test_update_graph_within_repo(tmp_path):
    """Valida se caminhos fora do repositório são corretamente detectados e rejeitados."""
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    inside_file = repo_root / "src" / "index.js"
    inside_file.parent.mkdir()
    inside_file.touch()

    outside_file = tmp_path / "outside.txt"
    outside_file.touch()

    assert update_graph.is_within_repo(inside_file, repo_root) is True
    assert update_graph.is_within_repo(outside_file, repo_root) is False
