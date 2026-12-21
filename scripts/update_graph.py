#!/usr/bin/env python3
"""
update_graph.py - Governança segura e análise de impacto integrada ao Graphify.
Substitui o script legado update-graph.ps1 de forma multiplataforma.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from common_utils import (
    Colors,
    detect_workspace_root,
    is_protected_path as _common_is_protected_path,
    load_protected_patterns,
    print_color,
    run_command,
)


def is_protected_path(path_to_check: str | Path) -> bool:
    """Verifica se o caminho corresponde a um arquivo ou diretório protegido/confidencial."""
    return _common_is_protected_path(path_to_check)


def is_within_repo(target_path: Path, repo_root: Path) -> bool:
    """Verifica se o caminho alvo está estritamente dentro da árvore do repositório."""
    try:
        target_resolved = target_path.resolve()
        root_resolved = repo_root.resolve()
        return root_resolved in target_resolved.parents or target_resolved == root_resolved
    except Exception:
        return False


def run_impact_analysis(target_file: Path, repo_root: Path) -> Dict[str, Any]:
    """Executa análise estática de referências ao arquivo alvo em modo somente leitura."""
    target_basename = target_file.name
    referencing_files: List[str] = []

    ignored_parts = {
        ".git",
        "graphify-out",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        "dist",
        "build",
        "target",
        ".agents",
        ".claude",
        ".codebuddy",
        ".cursor",
        ".gemini",
        ".kiro",
        ".qoder",
    }
    protected_patterns = load_protected_patterns()

    for root, dirs, files in os.walk(repo_root):
        root_path = Path(root)
        dirs[:] = [
            d for d in dirs
            if d not in ignored_parts
            and not _common_is_protected_path((root_path / d).relative_to(repo_root), protected_patterns)
        ]
        for f in files:
            file_path = root_path / f
            if file_path.resolve() == target_file.resolve():
                continue
            rel_path = file_path.relative_to(repo_root)
            if _common_is_protected_path(rel_path, protected_patterns):
                continue
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                if target_basename in content:
                    referencing_files.append(str(rel_path))
            except Exception as exc:
                print(f"[AVISO] Falha ao ler {rel_path}: {exc}", file=sys.stderr)
                continue

    graph_json = repo_root / "graphify-out" / "graph.json"
    return {
        "target_file": str(target_file),
        "target_basename": target_basename,
        "total_references": len(referencing_files),
        "referencing_files": referencing_files,
        "graph_json_exists": graph_json.is_file(),
    }


def find_graphify_executable() -> Optional[str]:
    """Localiza o executável graphify no PATH ou em ~/.local/bin."""
    gh_bin = shutil.which("graphify")
    if gh_bin:
        return gh_bin
    local_bin = Path.home() / ".local" / "bin" / "graphify"
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Governança segura e análise de impacto do Graphify.")
    parser.add_argument("--repo", type=str, default=None, help="Repositório alvo (default: toolbox-automation)")
    parser.add_argument("--build-graph", action="store_true", help="Executa 'graphify update' de forma segura preservando o manifesto real")
    parser.add_argument("--dry-run", action="store_true", help="Simula a operação sem alterar arquivos")
    parser.add_argument("--impact-analysis", action="store_true", help="Executa análise de impacto em modo somente leitura")
    parser.add_argument("--target-file", type=str, default=None, help="Arquivo alvo para análise de impacto")
    parser.add_argument("--json", action="store_true", help="Retorna o resultado em formato JSON")
    args = parser.parse_args()

    default_root = Path(__file__).resolve().parent.parent
    repo_root = Path(args.repo).resolve() if args.repo else default_root
    if not repo_root.exists() or not repo_root.is_dir():
        print_color(f"[ERRO] Diretório de repositório inválido: {repo_root}", Colors.RED)
        return 1

    output_dir = repo_root / "graphify-out"
    manifest_file = output_dir / "manifest.json"

    print_color("=== Validação de Governança do Graphify ===", Colors.CYAN)

    # 1. Validação de Arquivo Alvo (se informado)
    target_resolved: Path | None = None
    if args.target_file:
        target_path = Path(args.target_file)
        target_resolved = target_path if target_path.is_absolute() else repo_root / target_path

        if not is_within_repo(target_resolved, repo_root):
            print_color("[REJEIÇÃO] O caminho alvo está fora dos limites do repositório: [CAMINHO_EXTERNO_MASCARADO]", Colors.RED)
            return 2

        if is_protected_path(str(target_resolved)):
            print_color("[REJEIÇÃO] O arquivo alvo pertence a um caminho protegido ou confidencial.", Colors.RED)
            return 2

        if not target_resolved.exists():
            print_color(f"[ERRO] Arquivo alvo não encontrado: {args.target_file}", Colors.RED)
            return 1

    # 2. Operação: Análise de Impacto (Somente Leitura)
    if args.impact_analysis:
        if not target_resolved:
            print_color("[ERRO] É necessário especificar --target-file para análise de impacto.", Colors.RED)
            return 1

        print_color(f"Executando Análise de Impacto (Somente Leitura) para: {args.target_file}", Colors.YELLOW)
        result = run_impact_analysis(target_resolved, repo_root)

        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0

        print_color("\n--- Resultado da Análise de Impacto ---", Colors.GREEN)
        print(f"Arquivo Alvo: {args.target_file}")
        print(f"Total de arquivos com referências diretas: {result['total_references']}")
        for ref in result["referencing_files"]:
            print_color(f"  -> {ref}", Colors.GRAY)

        if result["graph_json_exists"]:
            print_color("\n[INFO] Grafo derivado pré-existente disponível em: graphify-out/graph.json", Colors.CYAN)

        print_color("\nAnálise concluída em modo somente leitura (nenhum arquivo foi alterado).", Colors.GREEN)
        return 0

    # 3. Operação: Atualização segura do grafo (sem jamais sobrescrever manifest.json com stub)
    if not args.build_graph:
        print_color("[MODO SOMENTE LEITURA] A atualização do grafo exige a flag explícita --build-graph.", Colors.YELLOW)
        print_color("Para executar uma análise de impacto segura, utilize:", Colors.GRAY)
        print_color("  python3 scripts/update_graph.py --impact-analysis --target-file <caminho>", Colors.GRAY)
        return 0

    graphify_bin = find_graphify_executable()
    cmd = [graphify_bin or "graphify", "update", str(repo_root)]

    if args.dry_run:
        payload = {"success": True, "dry_run": True, "command": cmd, "manifest": str(manifest_file)}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print_color(f"[DRY-RUN] Executaria: {' '.join(cmd)}", Colors.YELLOW)
        return 0

    if not graphify_bin:
        msg = "Executável 'graphify' não encontrado no PATH. Instalação automática é proibida pela política."
        if args.json:
            print(json.dumps({"success": False, "error": msg}, ensure_ascii=False))
        else:
            print_color(f"[ERRO] {msg}", Colors.RED)
        return 1

    res = run_command(cmd, cwd=repo_root)
    if res.returncode != 0:
        err = res.stderr.strip() or res.stdout.strip()
        if args.json:
            print(json.dumps({"success": False, "error": err}, ensure_ascii=False))
        else:
            print_color(f"[ERRO] Falha ao executar graphify update: {err}", Colors.RED)
        return res.returncode

    if args.json:
        print(json.dumps({"success": True, "repo": str(repo_root), "manifest": str(manifest_file)}, ensure_ascii=False))
        return 0

    print_color("Atualização do grafo concluída com sucesso (manifesto real preservado).", Colors.GREEN)
    return 0


if __name__ == "__main__":
    sys.exit(main())
