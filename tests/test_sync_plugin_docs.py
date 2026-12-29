"""Testes unitários para scripts/sync_plugin_docs.py (Issue #44)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sync_plugin_docs as spd  # noqa: E402


def _setup_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, catalog_plugins: list[dict]) -> tuple[Path, Path, Path]:
    repo_plugins = tmp_path / "toolbox-plugins"
    site_content = tmp_path / "toolbox" / "site" / "src" / "content" / "plugins"
    cache_file = tmp_path / ".plugin_docs_sync.json"

    repo_plugins.mkdir(parents=True, exist_ok=True)
    site_content.mkdir(parents=True, exist_ok=True)
    (repo_plugins / "catalog.json").write_text(
        json.dumps({"plugins": catalog_plugins}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    monkeypatch.setattr(spd, "REPO_PLUGINS_DIR", repo_plugins)
    monkeypatch.setattr(spd, "SITE_CONTENT_DIR", site_content)
    monkeypatch.setattr(spd, "STATE_CACHE_FILE", cache_file)
    return repo_plugins, site_content, cache_file


def test_update_existing_preserves_custom_frontmatter_and_manual_body(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    plugin_info = {
        "id": "logon-aws",
        "name": "Logon AWS & Port Forwarding",
        "description": "Nova descrição: \"com aspas\" e acentuação.",
        "version": "1.8.0",
        "icon": "cloud-cog",
        "command": "logon-aws",
        "tags": ["aws", "ssm", "rds"],
        "download_url": "https://github.com/rodrigolessadev/toolbox-plugins/releases/download/logon-aws-1.8.0/logon-aws.zip",
        "updated_at": "2026-12-29",
    }
    repo_plugins, site_content, _ = _setup_workspace(tmp_path, monkeypatch, [plugin_info])
    (repo_plugins / "plugins" / "logon-aws").mkdir(parents=True)
    (repo_plugins / "plugins" / "logon-aws" / "main.py").write_text("# code", encoding="utf-8")

    curated_md = """---
id: "logon-aws"
name: "Logon AWS & Port Forwarding"
description: "Descrição antiga"
version: "1.7.0"
author: "Rodrigo Lessa"
language: "python"
command: "logon-aws"
icon: "cloud-cog"
tags: ["aws", "ssm"]
download_url: "https://example.com/old.zip"
updated_at: "2026-12-17"
has_standalone_windows: true
---

# ☁️ Guia Manual Curado

Este conteúdo manual NUNCA deve ser sobrescrito pelo sync automático.
"""
    target_md = site_content / "logon-aws.md"
    target_md.write_text(curated_md, encoding="utf-8")

    stats = spd.sync_all_plugin_docs()
    assert stats["updated"] == ["logon-aws"]

    result = target_md.read_text(encoding="utf-8")
    assert 'version: "1.8.0"' in result
    assert 'updated_at: "2026-12-29"' in result
    assert 'tags: ["aws", "ssm", "rds"]' in result
    assert 'description: "Nova descrição: \\"com aspas\\" e acentuação."' in result
    assert "has_standalone_windows: true" in result
    assert 'author: "Rodrigo Lessa"' in result
    assert "Este conteúdo manual NUNCA deve ser sobrescrito pelo sync automático." in result
    assert "Protocolo Headless (IPC v1.0)" not in result


def test_force_template_recreates_full_ipc_boilerplate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    plugin_info = {
        "id": "demo",
        "name": "Demo",
        "description": "Plugin demo.",
        "version": "1.0.0",
        "icon": "code",
        "command": "demo",
        "tags": ["demo"],
        "download_url": "https://example.com/demo.zip",
        "updated_at": "2026-12-29",
    }
    repo_plugins, site_content, _ = _setup_workspace(tmp_path, monkeypatch, [plugin_info])
    (repo_plugins / "plugins" / "demo").mkdir(parents=True)
    target_md = site_content / "demo.md"
    target_md.write_text('---\nid: "demo"\nversion: "0.9.0"\n---\n\nAntigo\n', encoding="utf-8")

    stats = spd.sync_all_plugin_docs(force_template=True)
    assert stats["updated"] == ["demo"]
    content = target_md.read_text(encoding="utf-8")
    assert "Protocolo Headless (IPC v1.0)" in content


def test_create_new_plugin_with_and_without_readme(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with_readme = {
        "id": "office-viewer",
        "name": "Office Viewer",
        "description": "Visualizador offline.",
        "version": "1.0.0",
        "icon": "file-spreadsheet",
        "command": "office-viewer",
        "tags": ["office"],
        "download_url": "https://example.com/office-viewer.zip",
        "updated_at": "2026-12-29",
    }
    without_readme = {
        "id": "quick-chat",
        "name": "Quick Chat",
        "description": "Comandos rápidos.",
        "version": "1.0.1",
        "icon": "message-square-code",
        "command": "quick-chat",
        "tags": ["chat"],
        "download_url": "https://example.com/quick-chat.zip",
        "updated_at": "2026-12-29",
    }
    repo_plugins, site_content, _ = _setup_workspace(tmp_path, monkeypatch, [with_readme, without_readme])
    ov_dir = repo_plugins / "plugins" / "office-viewer"
    ov_dir.mkdir(parents=True)
    (ov_dir / "README.md").write_text("---\ntitle: Ignorar\n---\n\n# Office Viewer\n\nSuporta XLSX e DOCX.", encoding="utf-8")
    (repo_plugins / "plugins" / "quick-chat").mkdir(parents=True)

    stats = spd.sync_all_plugin_docs()
    assert set(stats["created"]) == {"office-viewer", "quick-chat"}

    ov_md = (site_content / "office-viewer.md").read_text(encoding="utf-8")
    assert 'id: "office-viewer"' in ov_md
    assert 'icon: "file-spreadsheet"' in ov_md
    assert "title: Ignorar" not in ov_md
    assert "Suporta XLSX e DOCX." in ov_md
    assert "Protocolo Headless (IPC v1.0)" not in ov_md

    qc_md = (site_content / "quick-chat.md").read_text(encoding="utf-8")
    assert 'id: "quick-chat"' in qc_md
    assert "Comandos rápidos." in qc_md
    assert "Protocolo Headless (IPC v1.0)" not in qc_md


def test_only_minor_major_ignores_patch_and_detects_minor_major(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    plugins = [
        {"id": "p-patch", "name": "Patch", "description": "d", "version": "1.0.1", "command": "p-patch", "tags": []},
        {"id": "p-minor", "name": "Minor", "description": "d", "version": "1.1.0", "command": "p-minor", "tags": []},
        {"id": "p-major", "name": "Major", "description": "d", "version": "2.0.0", "command": "p-major", "tags": []},
    ]
    repo_plugins, site_content, cache_file = _setup_workspace(tmp_path, monkeypatch, plugins)
    for p in plugins:
        pid = p["id"]
        (repo_plugins / "plugins" / pid).mkdir(parents=True)
        (repo_plugins / "plugins" / pid / "main.py").write_text("# changed", encoding="utf-8")
        (site_content / f"{pid}.md").write_text(f'---\nid: "{pid}"\nversion: "1.0.0"\n---\n\nCorpo {pid}\n', encoding="utf-8")

    cache_file.write_text(
        json.dumps({
            "p-patch": {"hash": "old", "version": "1.0.0", "updated_at": ""},
            "p-minor": {"hash": "old", "version": "1.0.0", "updated_at": ""},
            "p-major": {"hash": "old", "version": "1.2.0", "updated_at": ""},
        }),
        encoding="utf-8",
    )

    stats = spd.sync_all_plugin_docs(only_minor_major=True, check_only=True)
    assert stats["skipped_patch"] == ["p-patch"]
    assert set(stats["updated"]) == {"p-minor", "p-major"}


def test_cache_purges_removed_legacy_plugins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    plugin_info = {
        "id": "stract-json",
        "name": "Stract JSON",
        "description": "Editor JSON.",
        "version": "2.0.0",
        "command": "stract-json",
        "tags": ["json"],
        "updated_at": "2026-12-29",
    }
    repo_plugins, site_content, cache_file = _setup_workspace(tmp_path, monkeypatch, [plugin_info])
    (repo_plugins / "plugins" / "stract-json").mkdir(parents=True)
    (site_content / "stract-json.md").write_text('---\nid: "stract-json"\nversion: "2.0.0"\n---\n\nCorpo\n', encoding="utf-8")
    cache_file.write_text(
        json.dumps({
            "har-kibana-planner": {"hash": "aaa", "version": "1.0.0", "updated_at": "2026-08-14"},
            "gerador-afd": {"hash": "bbb", "version": "1.0.0", "updated_at": "2026-08-14"},
        }),
        encoding="utf-8",
    )

    stats = spd.sync_all_plugin_docs()
    assert sorted(stats["removed_from_cache"]) == ["gerador-afd", "har-kibana-planner"]
    saved_cache = json.loads(cache_file.read_text(encoding="utf-8"))
    assert list(saved_cache.keys()) == ["stract-json"]


def test_repo_cache_contains_only_current_plugins():
    cache_path = ROOT / ".plugin_docs_sync.json"
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    legacy_ids = {
        "har-kibana-planner",
        "gerador-afd",
        "calc-jornadas",
        "gerador-marcacoes",
        "cpf",
        "gerador-json",
        "stract-log",
        "analysis-orchestrator",
    }
    current_ids = {
        "converter-data",
        "stract-json",
        "logon-aws",
        "markdown-viewer",
        "tarefas",
        "temp-secret",
        "quick-chat",
        "office-viewer",
    }
    assert set(data.keys()).isdisjoint(legacy_ids)
    assert set(data.keys()) == current_ids
