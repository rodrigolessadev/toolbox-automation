#!/usr/bin/env python3
"""
common_utils.py - Utilitários compartilhados de automação para o ecossistema Toolbox.
Fornece resolução dinâmica de caminhos, execução de comandos do sistema e formatação.
"""

from __future__ import annotations

import fnmatch
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union


DEFAULT_PROTECTED_PATTERNS: Tuple[str, ...] = (
    "**/.env",
    "**/.env.*",
    "**/*.key",
    "**/*.pem",
    "**/*.p12",
    "**/*.pfx",
    "**/secrets/**",
    "**/credentials/**",
    "**/config.json",
    "**/local-projects.yaml",
    "**/local-projects.local.yaml",
    "**/release.config.json",
    "**/.mcp.json",
)

ALLOWED_ENV_TEMPLATES: Tuple[str, ...] = (
    ".env.example",
    ".env.sample",
    ".env.template",
)


class Colors:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    GRAY = "\033[90m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def print_color(message: str, color: str = Colors.RESET, end: str = "\n", flush: bool = False) -> None:
    """Imprime mensagem colorida no terminal se stdout for TTY ou suportar ANSI."""
    if sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1":
        print(f"{color}{message}{Colors.RESET}", end=end, flush=flush)
    else:
        print(message, end=end, flush=flush)


def detect_workspace_root() -> Path:
    """
    Detecta a raiz do monorepo/ecossistema 'toolbox-ecosystem'.
    Procura por variável de ambiente TOOLBOX_WORKSPACE_ROOT ou
    sobe a hierarquia de diretórios a partir do script atual.
    """
    env_root = os.environ.get("TOOLBOX_WORKSPACE_ROOT")
    if env_root:
        candidate = Path(env_root).resolve()
        if candidate.exists() and candidate.is_dir():
            return candidate

    # Inicia a busca a partir deste arquivo (toolbox-automation/scripts/common_utils.py)
    current = Path(__file__).resolve().parent
    for parent in [current] + list(current.parents):
        # Se contiver a pasta toolbox-automation e toolbox ou toolbox-plugins, achamos a raiz
        if (parent / "toolbox-automation").is_dir() and (
            (parent / "toolbox-plugins").is_dir() or (parent / "toolbox").is_dir()
        ):
            return parent
        if parent.name == "toolbox-ecosystem":
            return parent

    # Fallback: diretório pai de toolbox-automation
    for parent in current.parents:
        if parent.name == "toolbox-automation":
            return parent.parent

    return current.parent.parent


def get_project_path(project_name: str) -> Path:
    """Retorna o caminho absoluto para um projeto do ecossistema."""
    root = detect_workspace_root()
    return (root / project_name).resolve()


def _pattern_to_regex(pattern: str) -> re.Pattern[str]:
    """Converte um padrão glob POSIX (suportando **) em regex segura."""
    norm = pattern.replace("\\", "/").strip()
    if norm.startswith("./"):
        norm = norm[2:]

    regex_parts: List[str] = ["^"]
    i = 0
    length = len(norm)
    while i < length:
        if norm[i : i + 3] == "**/":
            regex_parts.append("(?:.*/)?")
            i += 3
        elif norm[i : i + 2] == "**":
            regex_parts.append(".*")
            i += 2
        elif norm[i] == "*":
            regex_parts.append("[^/]*")
            i += 1
        elif norm[i] == "?":
            regex_parts.append("[^/]")
            i += 1
        else:
            regex_parts.append(re.escape(norm[i]))
            i += 1
    regex_parts.append("$")
    return re.compile("".join(regex_parts), re.IGNORECASE)


def load_protected_patterns(config_path: Optional[Path] = None) -> List[str]:
    """Carrega padrões protegidos de config/protected-paths.yaml combinados aos padrões padrão."""
    patterns: List[str] = list(DEFAULT_PROTECTED_PATTERNS)
    if config_path is None:
        config_path = Path(__file__).resolve().parent.parent / "config" / "protected-paths.yaml"

    if config_path.is_file():
        try:
            import yaml

            data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            yaml_patterns = data.get("protected_patterns", [])
            if isinstance(yaml_patterns, list):
                for item in yaml_patterns:
                    if isinstance(item, str) and item.strip() and item not in patterns:
                        patterns.append(item.strip())
        except Exception as exc:
            print(f"[AVISO] Falha ao ler {config_path}: {exc}", file=sys.stderr)

    return patterns


def is_protected_path(
    path_to_check: Union[str, Path],
    patterns: Optional[List[str]] = None,
) -> bool:
    """Verifica se um caminho corresponde a um arquivo ou diretório protegido/sensível."""
    raw = str(path_to_check).replace("\\", "/").strip()
    if not raw:
        return False

    # Remove prefixo ./ repetido e barra final para checagem consistente
    while raw.startswith("./"):
        raw = raw[2:]
    normalized = raw.rstrip("/")
    basename = normalized.rsplit("/", 1)[-1].lower()
    parts = [p.lower() for p in normalized.split("/") if p]

    # Templates públicos de exemplo são permitidos
    if basename in ALLOWED_ENV_TEMPLATES:
        return False

    # Diretórios de segredos propriamente ditos (ex.: "secrets", "app/credentials")
    if basename in ("secrets", "credentials"):
        return True

    active_patterns = patterns if patterns is not None else load_protected_patterns()
    for pattern in active_patterns:
        regex = _pattern_to_regex(pattern)
        if regex.match(normalized):
            return True
        if pattern.startswith("**/") and fnmatch.fnmatch(basename, pattern[3:].lower()):
            return True

    # Garante bloqueio se qualquer segmento for 'secrets' ou 'credentials'
    return "secrets" in parts or "credentials" in parts


def get_gh_executable() -> str:
    """Localiza o executável gh no PATH do sistema ou no diretório padrão local."""
    gh_path = shutil.which("gh")
    if gh_path:
        return gh_path

    # Fallback comum para Linux (~/.local/bin/gh)
    local_bin = Path.home() / ".local" / "bin" / "gh"
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)

    return "gh"


def run_command(
    cmd: List[str],
    cwd: Optional[Path] = None,
    check: bool = False,
    capture_output: bool = True,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Executa um comando de forma agnóstica a SO, garantindo PATH correto."""
    merged_env = os.environ.copy()
    local_bin = str(Path.home() / ".local" / "bin")
    current_path = merged_env.get("PATH", "")
    path_entries = current_path.split(os.pathsep) if current_path else []
    if local_bin not in path_entries:
        merged_env["PATH"] = f"{local_bin}{os.pathsep}{current_path}" if current_path else local_bin

    if env:
        merged_env.update(env)

    # Se o comando iniciar com 'gh', resolver caminho completo se necessário
    if cmd and cmd[0] == "gh":
        cmd = [get_gh_executable()] + cmd[1:]

    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        check=check,
        capture_output=capture_output,
        text=True,
        env=merged_env,
    )
