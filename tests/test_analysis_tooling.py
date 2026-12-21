"""
test_analysis_tooling.py - Testes automatizados para ferramentas de análise e configuração MCP.
Valida o template do GitHub MCP Server, a busca estrutural com AST e o empacotamento cirúrgico de contexto.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import code_search
import pack_context


def test_mcp_config_example_validity():
    """Valida se config/mcp_config.example.json usa imagem oficial pinada sem token literal."""
    cfg_file = ROOT_DIR / "config" / "mcp_config.example.json"
    assert cfg_file.exists(), "config/mcp_config.example.json deve existir"

    raw_text = cfg_file.read_text(encoding="utf-8")
    assert "ghp_" not in raw_text, "Não deve conter placeholder de token literal ghp_ em JSON"
    assert "@modelcontextprotocol/server-github" not in raw_text, "Pacote legado não deve ser referenciado"

    data = json.loads(raw_text)
    assert "mcpServers" in data
    assert "github" in data["mcpServers"]

    gh_server = data["mcpServers"]["github"]
    assert gh_server["command"] == "docker"
    assert any(arg.startswith("ghcr.io/github/github-mcp-server:v") for arg in gh_server["args"])
    assert gh_server.get("env", {}).get("GITHUB_PERSONAL_ACCESS_TOKEN") == "${env:GITHUB_PERSONAL_ACCESS_TOKEN}"
    assert len(gh_server.get("authorized_repositories", [])) >= 4


def test_code_search_finds_classes_and_functions():
    """Valida se a busca estrutural por AST localiza classes e funções sem regex."""
    common_utils_file = SCRIPTS_DIR / "common_utils.py"
    assert common_utils_file.exists()

    # Busca por classe Colors
    matches_class = code_search.search_python_ast(common_utils_file, "Colors", sym_type="class")
    assert len(matches_class) >= 1
    assert matches_class[0]["name"] == "Colors"
    assert matches_class[0]["kind"] == "class"

    # Busca por função detect_workspace_root
    matches_func = code_search.search_python_ast(common_utils_file, "detect_workspace_root", sym_type="func")
    assert len(matches_func) >= 1
    assert matches_func[0]["name"] == "detect_workspace_root"
    assert matches_func[0]["kind"] == "function"


def test_code_search_search_symbols(tmp_path):
    """Valida busca estrutural em árvore de diretórios simulada."""
    py_file = tmp_path / "sample_plugin.py"
    py_file.write_text(
        "class SamplePluginApi:\n"
        "    def execute_task(self, param1):\n"
        "        return True\n",
        encoding="utf-8",
    )

    results = code_search.search_symbols(tmp_path, "SamplePluginApi", sym_type="class")
    assert len(results) == 1
    assert results[0]["name"] == "SamplePluginApi"

    func_results = code_search.search_symbols(tmp_path, "execute_task", sym_type="func")
    assert len(func_results) == 1
    assert func_results[0]["name"] == "execute_task"


def test_estimate_tokens():
    """Valida a precisão da estimativa heurística de tokens."""
    assert pack_context.estimate_tokens("1234") == 1
    assert pack_context.estimate_tokens("12345678") == 2
    assert pack_context.estimate_tokens("") == 1


def test_pack_context_directory(tmp_path):
    """Valida o empacotamento cirúrgico de um diretório com árvore e métricas."""
    # Cria estrutura de arquivos mock
    (tmp_path / "plugin.json").write_text('{"name": "test"}', encoding="utf-8")
    (tmp_path / "main.py").write_text('print("hello")', encoding="utf-8")
    (tmp_path / "README.md").write_text("# Doc", encoding="utf-8")

    # Arquivos e pastas que DEVEM ser ignorados
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "config").write_text("dummy", encoding="utf-8")

    pycache_dir = tmp_path / "__pycache__"
    pycache_dir.mkdir()
    (pycache_dir / "sample.pyc").write_text("bytecode", encoding="utf-8")

    bin_file = tmp_path / "archive.zip"
    bin_file.write_bytes(b"PK000")

    markdown_pack, meta = pack_context.pack_directory(tmp_path)

    # Asserções de conteúdo
    assert "Context Pack:" in markdown_pack
    assert "File: `plugin.json`" in markdown_pack
    assert "File: `main.py`" in markdown_pack
    assert "File: `README.md`" in markdown_pack
    assert "archive.zip" not in markdown_pack
    assert "__pycache__" not in markdown_pack

    # Asserções de metadados
    assert meta["total_files"] == 3
    assert meta["estimated_tokens"] > 0
    assert meta["total_bytes"] > 0


def test_pack_context_blocks_protected_files_and_uppercase_ext(tmp_path):
    """Garante que pack_context nunca inclua segredos, configs privadas ou binários em maiúsculo."""
    (tmp_path / "main.py").write_text("print('ok')", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=12345", encoding="utf-8")
    (tmp_path / ".env.local").write_text("TOKEN=abc", encoding="utf-8")
    (tmp_path / ".env.example").write_text("TOKEN=placeholder", encoding="utf-8")
    (tmp_path / "private.key").write_text("KEYDATA", encoding="utf-8")
    (tmp_path / "cert.pem").write_text("PEMDATA", encoding="utf-8")
    (tmp_path / "config.json").write_text('{"secret": true}', encoding="utf-8")
    (tmp_path / "local-projects.yaml").write_text("projects: {}", encoding="utf-8")
    (tmp_path / "release.config.json").write_text('{"gh": "x"}', encoding="utf-8")
    (tmp_path / ".mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
    (tmp_path / "ARCHIVE.ZIP").write_bytes(b"PK000")

    secrets_dir = tmp_path / "secrets"
    secrets_dir.mkdir()
    (secrets_dir / "prod.txt").write_text("TOP_SECRET", encoding="utf-8")

    markdown_pack, meta = pack_context.pack_directory(tmp_path)

    assert "File: `main.py`" in markdown_pack
    assert "File: `.env.example`" in markdown_pack
    for forbidden in (
        "SECRET=12345",
        "TOKEN=abc",
        "KEYDATA",
        "PEMDATA",
        "TOP_SECRET",
        "config.json",
        "local-projects.yaml",
        "release.config.json",
        ".mcp.json",
        "ARCHIVE.ZIP",
    ):
        assert forbidden not in markdown_pack, f"Item proibido vazou no context pack: {forbidden}"

    assert meta["total_files"] == 2
    assert len(meta["skipped_protected"]) >= 8


def test_pack_context_rejects_protected_target_dir(tmp_path):
    """Rejeita empacotar diretamente um diretório protegido como secrets/."""
    secrets_dir = tmp_path / "secrets"
    secrets_dir.mkdir()
    with pytest.raises(ValueError, match="protegido"):
        pack_context.pack_directory(secrets_dir)


def test_tb_auto_pack_json_cli(tmp_path, capsys):
    """Garante que tb_auto.py pack aceita --json sem AttributeError."""
    import tb_auto

    (tmp_path / "app.py").write_text("x = 1", encoding="utf-8")
    old_argv = sys.argv
    try:
        sys.argv = ["tb_auto.py", "pack", "--dir", str(tmp_path), "--json"]
        code = tb_auto.main()
    finally:
        sys.argv = old_argv

    assert code == 0
    captured = capsys.readouterr()
    meta = json.loads(captured.out)
    assert meta["total_files"] == 1


def test_code_search_skips_protected_and_ai_dirs(tmp_path):
    """Garante que code_search ignora diretórios de IA e caminhos protegidos."""
    (tmp_path / "safe.py").write_text("def valid_fn():\n    pass\n", encoding="utf-8")
    agents_dir = tmp_path / ".agents"
    agents_dir.mkdir()
    (agents_dir / "dup.py").write_text("def hidden_ai():\n    pass\n", encoding="utf-8")
    secrets_dir = tmp_path / "secrets"
    secrets_dir.mkdir()
    (secrets_dir / "secret.py").write_text("def hidden_secret():\n    pass\n", encoding="utf-8")

    names = [m["name"] for m in code_search.search_symbols(tmp_path, "*", sym_type="func")]
    assert "valid_fn" in names
    assert "hidden_ai" not in names
    assert "hidden_secret" not in names
