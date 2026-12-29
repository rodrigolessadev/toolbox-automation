#!/usr/bin/env python3
"""
Automação de Geração e Sincronização Segura de Documentação de Plugins para o Site Astro.
Site: https://toolbox-nine-phi.vercel.app/ (<workspace>/toolbox/site)
Origem: <workspace>/toolbox-plugins
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common_utils import get_project_path

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


REPO_PLUGINS_DIR = get_project_path("toolbox-plugins")
SITE_CONTENT_DIR = get_project_path("toolbox") / "site" / "src" / "content" / "plugins"
STATE_CACHE_FILE = Path(__file__).resolve().parent.parent / ".plugin_docs_sync.json"

FRONTMATTER_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
SYNC_UPDATE_FIELDS = ("version", "description", "icon", "command", "tags", "download_url", "updated_at")
MINOR_MAJOR_BUMPS = {"new", "minor", "major"}


def calculate_plugin_hash(plugin_dir: Path) -> str:
    """Calcula o hash SHA256 combinado de todos os arquivos relevantes do plugin."""
    if not plugin_dir.exists() or not plugin_dir.is_dir():
        return ""
    hasher = hashlib.sha256()
    ignored = ("__pycache__", ".pytest_cache", "temp_cache", ".git", ".zip", ".pyc")
    for file_path in sorted(plugin_dir.rglob("*")):
        if file_path.is_file() and not any(ign in str(file_path) for ign in ignored):
            try:
                hasher.update(file_path.name.encode("utf-8"))
                hasher.update(file_path.read_bytes())
            except Exception:
                pass
    return hasher.hexdigest()


def _parse_semver(version: str) -> tuple[int, int, int] | None:
    clean = str(version or "").strip()
    if clean.startswith("v") and len(clean) > 1 and clean[1].isdigit():
        clean = clean[1:]
    match = SEMVER_RE.match(clean)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def classify_semver_bump(previous_version: str, current_version: str) -> str:
    """Classifica mudança entre versões SemVer: new, major, minor, patch, same, downgrade ou unknown."""
    prev_clean = str(previous_version or "").strip()
    cur_clean = str(current_version or "").strip()
    if not prev_clean:
        return "new"
    prev = _parse_semver(prev_clean)
    cur = _parse_semver(cur_clean)
    if prev is None or cur is None:
        return "unknown"
    if cur == prev:
        return "same"
    if cur < prev:
        return "downgrade"
    if cur[0] > prev[0]:
        return "major"
    if cur[1] > prev[1]:
        return "minor"
    return "patch"


def _format_yaml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        clean_items = [str(item).strip() for item in value if str(item).strip()]
        return json.dumps(clean_items, ensure_ascii=False)
    text = str(value).replace("\r\n", " ").replace("\r", " ").replace("\n", " ").strip()
    return json.dumps(text, ensure_ascii=False)


def parse_frontmatter(text: str) -> tuple[list[str] | None, str]:
    """Separa as linhas do frontmatter YAML e o corpo Markdown."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.startswith("---\n"):
        return None, normalized
    lines = normalized.split("\n")
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return lines[1:idx], "\n".join(lines[idx + 1 :])
    return None, normalized


def _group_frontmatter_entries(fm_lines: list[str]) -> list[tuple[str | None, list[str]]]:
    entries: list[tuple[str | None, list[str]]] = []
    i = 0
    total = len(fm_lines)
    while i < total:
        line = fm_lines[i]
        match = FRONTMATTER_KEY_RE.match(line)
        if not match:
            entries.append((None, [line]))
            i += 1
            continue
        key = match.group(1)
        block = [line]
        i += 1
        while i < total:
            nxt = fm_lines[i]
            if nxt.startswith((" ", "\t")) or nxt.lstrip().startswith("- "):
                block.append(nxt)
                i += 1
            else:
                break
        entries.append((key, block))
    return entries


def _build_frontmatter_updates(plugin_info: dict[str, Any]) -> dict[str, Any]:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    p_id = str(plugin_info.get("id") or "").strip()
    updates: dict[str, Any] = {}
    for field in SYNC_UPDATE_FIELDS:
        if field == "updated_at":
            raw_updated = str(plugin_info.get("updated_at") or "").strip()
            updates[field] = raw_updated or today
        elif field == "tags":
            raw_tags = plugin_info.get("tags")
            if isinstance(raw_tags, list):
                updates[field] = raw_tags
        elif field == "command":
            raw_cmd = str(plugin_info.get("command") or p_id).strip()
            if raw_cmd:
                updates[field] = raw_cmd
        else:
            raw_val = plugin_info.get(field)
            if raw_val is not None and str(raw_val).strip():
                updates[field] = str(raw_val).strip()
    return updates


def update_frontmatter(text: str, updates: dict[str, Any]) -> str:
    """Atualiza apenas as chaves informadas no frontmatter, preservando extras e corpo manual."""
    fm_lines, body = parse_frontmatter(text)
    if fm_lines is None:
        fm_out = [f"{key}: {_format_yaml_value(val)}" for key, val in updates.items()]
        clean_body = body.lstrip("\n")
        return "---\n" + "\n".join(fm_out) + "\n---\n\n" + clean_body

    entries = _group_frontmatter_entries(fm_lines)
    seen_keys: set[str] = set()
    new_lines: list[str] = []

    for key, block in entries:
        if key is None:
            new_lines.extend(block)
            continue
        seen_keys.add(key)
        if key in updates:
            new_lines.append(f"{key}: {_format_yaml_value(updates[key])}")
        else:
            new_lines.extend(block)

    for key, val in updates.items():
        if key not in seen_keys:
            new_lines.append(f"{key}: {_format_yaml_value(val)}")

    return "---\n" + "\n".join(new_lines) + "\n---\n" + body


def _build_full_frontmatter(plugin_info: dict[str, Any]) -> str:
    p_id = str(plugin_info.get("id") or "").strip()
    p_name = str(plugin_info.get("name") or p_id).strip()
    p_desc = str(plugin_info.get("description") or "").strip()
    p_ver = str(plugin_info.get("version") or "1.0.0").strip()
    p_author = str(plugin_info.get("author") or "Rodrigo Lessa").strip()
    p_lang = str(plugin_info.get("language") or "python").strip()
    p_cmd = str(plugin_info.get("command") or p_id).strip()
    p_icon = str(plugin_info.get("icon") or "").strip()
    p_tags = plugin_info.get("tags") if isinstance(plugin_info.get("tags"), list) else []
    p_dl = str(plugin_info.get("download_url") or "").strip()
    p_updated = str(plugin_info.get("updated_at") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()

    pairs: list[tuple[str, Any]] = [
        ("id", p_id),
        ("name", p_name),
        ("description", p_desc),
        ("version", p_ver),
        ("author", p_author),
        ("language", p_lang),
        ("command", p_cmd),
    ]
    if p_icon:
        pairs.append(("icon", p_icon))
    pairs.extend([
        ("tags", p_tags),
        ("download_url", p_dl),
        ("updated_at", p_updated),
    ])
    if plugin_info.get("has_standalone_windows") is True:
        pairs.append(("has_standalone_windows", True))

    return "---\n" + "\n".join(f"{k}: {_format_yaml_value(v)}" for k, v in pairs) + "\n---\n"


def _build_ipc_template_body(plugin_info: dict[str, Any], readme_content: str = "") -> str:
    p_id = str(plugin_info.get("id") or "").strip()
    p_name = str(plugin_info.get("name") or p_id).strip()
    p_desc = str(plugin_info.get("description") or "").strip()
    p_lang = str(plugin_info.get("language") or "python").strip()
    p_cmd = str(plugin_info.get("command") or p_id).strip()

    body = f"""## 📌 Visão Geral

O plugin **{p_name}** é uma extensão oficial para o **Toolbox Desktop** desenvolvida em **{p_lang.capitalize()}**.
{p_desc}

---

## 🚀 Como Instalar e Ativar

1. Abra o **Toolbox Desktop**.
2. Acesse a aba **Marketplace**.
3. Localize o card **{p_name}** e clique em **Instalar** (ou **Atualizar**).
4. O plugin será instalado automaticamente no diretório local de plugins e estará pronto para uso.

---

## 💻 Modos de Uso

### 1. Interface Gráfica (Desktop)
Você pode abrir a janela interativa do plugin diretamente pelo launcher do Toolbox digitando `{p_cmd}` ou selecionando-o na lista de ferramentas.

### 2. Protocolo Headless (IPC v1.0)
Para integrações via linha de comando ou automações externas, o plugin suporta o **Protocolo Toolbox IPC v1.0** via `STDIN`/`STDOUT` no formato JSON:

#### Exemplo de Entrada (STDIN):
```json
{{
  "protocol_version": "1.0",
  "request_id": "req_001",
  "action": "run",
  "input": {{
    "sample_field": "valor_de_exemplo"
  }},
  "options": {{}}
}}
```

#### Exemplo de Saída (STDOUT):
```json
{{
  "protocol_version": "1.0",
  "request_id": "req_001",
  "status": "success",
  "result": {{
    "output": "Operação realizada com sucesso."
  }},
  "error": null,
  "warnings": []
}}
```

---

## 🔒 Segurança e Privacidade
- **Processamento 100% Local**: O plugin executa exclusivamente no ambiente do usuário, sem chamadas para APIs de terceiros ou serviços externos.
- **Determinismo**: Todas as saídas são geradas por algoritmos e regras determinísticas.
- **Não Destrutivo**: O plugin nunca sobrescreve arquivos originais sem autorização explícita.
"""
    if readme_content.strip():
        _, stripped_readme = parse_frontmatter(readme_content)
        clean_readme = "\n".join(
            line for line in stripped_readme.splitlines()
            if not line.startswith("# ") and "license" not in line.lower()
        ).strip()
        if clean_readme:
            body += f"\n\n---\n\n## 📖 Documentação Detalhada\n\n{clean_readme}\n"
    return body.strip() + "\n"


def generate_doc_markdown(
    plugin_info: dict[str, Any],
    readme_content: str = "",
    force_template: bool = False,
) -> str:
    """Gera conteúdo Markdown compatível com o schema Astro para novas páginas (ou --force-template)."""
    frontmatter = _build_full_frontmatter(plugin_info)
    if force_template:
        return frontmatter + "\n" + _build_ipc_template_body(plugin_info, readme_content)

    p_id = str(plugin_info.get("id") or "").strip()
    p_name = str(plugin_info.get("name") or p_id).strip()
    p_desc = str(plugin_info.get("description") or "").strip()
    p_cmd = str(plugin_info.get("command") or p_id).strip()

    if readme_content.strip():
        _, stripped_readme = parse_frontmatter(readme_content)
        readme_body = stripped_readme.strip()
        if not readme_body.startswith("#"):
            readme_body = f"# {p_name}\n\n{readme_body}"
        if f"`{p_cmd}`" not in readme_body and "## 🚀 Como Abrir" not in readme_body:
            readme_body = (
                f"{readme_body}\n\n---\n\n"
                f"## 🚀 Como Abrir o Plugin\n\n"
                f"1. Abra o **Toolbox** (`Ctrl + Space`).\n"
                f"2. Digite `{p_cmd}` e pressione `Enter`."
            )
        return frontmatter + "\n" + readme_body + "\n"

    fallback_body = f"""# {p_name}

{p_desc}

---

## 🚀 Como Instalar e Ativar

1. Abra o **Toolbox Desktop** e acesse a aba **Marketplace**.
2. Localize **{p_name}** e clique em **Instalar**.
3. Para abrir, pressione `Ctrl + Space`, digite `{p_cmd}` e tecle `Enter`.
"""
    return frontmatter + "\n" + fallback_body.strip() + "\n"


def sync_all_plugin_docs(
    force: bool = False,
    check_only: bool = False,
    force_template: bool = False,
    only_minor_major: bool = False,
) -> dict[str, Any]:
    """Sincroniza o catálogo e os plugins com as páginas de documentação do site de forma segura."""
    if not check_only:
        SITE_CONTENT_DIR.mkdir(parents=True, exist_ok=True)
    catalog_path = REPO_PLUGINS_DIR / "catalog.json"
    if not catalog_path.exists():
        raise FileNotFoundError(f"Catálogo não encontrado em {catalog_path}")

    catalog_data = json.loads(catalog_path.read_text(encoding="utf-8"))
    plugins_list: list[dict[str, Any]] = catalog_data.get("plugins", [])

    state_cache: dict[str, dict[str, Any]] = {}
    if STATE_CACHE_FILE.exists() and not force:
        try:
            loaded = json.loads(STATE_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                state_cache = loaded
        except Exception:
            state_cache = {}

    stats: dict[str, Any] = {
        "total_plugins": len(plugins_list),
        "created": [],
        "updated": [],
        "unchanged": [],
        "skipped_patch": [],
        "removed_from_cache": [],
    }

    catalog_ids: set[str] = set()
    new_state_cache: dict[str, dict[str, str]] = {}

    for plugin in plugins_list:
        p_id = str(plugin.get("id") or plugin.get("name", "").lower().replace(" ", "-")).strip()
        if not p_id:
            continue
        catalog_ids.add(p_id)
        plugin_dir = REPO_PLUGINS_DIR / "plugins" / p_id
        p_ver = str(plugin.get("version") or "").strip()

        readme_text = ""
        readme_path = plugin_dir / "README.md"
        if readme_path.exists():
            try:
                readme_text = readme_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass

        current_hash = calculate_plugin_hash(plugin_dir)
        cached_entry = state_cache.get(p_id, {})
        cached_hash = str(cached_entry.get("hash") or "")
        cached_ver = str(cached_entry.get("version") or "")
        bump_type = classify_semver_bump(cached_ver, p_ver)

        target_md = SITE_CONTENT_DIR / f"{p_id}.md"
        exists = target_md.exists()

        if not exists:
            if not check_only:
                doc_content = generate_doc_markdown(plugin, readme_text, force_template=force_template)
                target_md.write_text(doc_content, encoding="utf-8")
            stats["created"].append(p_id)
            prefix = "[PENDENTE-CRIAR]" if check_only else "[CRIADO]"
            print(f"{prefix} Nova subpágina: {p_id}.md")
        elif force_template:
            if not check_only:
                doc_content = generate_doc_markdown(plugin, readme_text, force_template=True)
                target_md.write_text(doc_content, encoding="utf-8")
            stats["updated"].append(p_id)
            prefix = "[PENDENTE-TEMPLATE]" if check_only else "[TEMPLATE]"
            print(f"{prefix} Subpágina recriada com template: {p_id}.md (v{p_ver})")
        elif only_minor_major and not force:
            if bump_type in MINOR_MAJOR_BUMPS:
                if not check_only:
                    updated_md = update_frontmatter(
                        target_md.read_text(encoding="utf-8"),
                        _build_frontmatter_updates(plugin),
                    )
                    target_md.write_text(updated_md, encoding="utf-8")
                stats["updated"].append(p_id)
                prefix = "[PENDENTE-ATUALIZAR]" if check_only else "[ATUALIZADO]"
                print(f"{prefix} Frontmatter ({bump_type}): {p_id}.md ({cached_ver or 'none'} -> {p_ver})")
            elif bump_type == "patch":
                stats["skipped_patch"].append(p_id)
                print(f"[IGNORADO-PATCH] {p_id}.md ({cached_ver} -> {p_ver})")
            else:
                stats["unchanged"].append(p_id)
        elif force or current_hash != cached_hash or p_ver != cached_ver:
            if not check_only:
                updated_md = update_frontmatter(
                    target_md.read_text(encoding="utf-8"),
                    _build_frontmatter_updates(plugin),
                )
                target_md.write_text(updated_md, encoding="utf-8")
            stats["updated"].append(p_id)
            prefix = "[PENDENTE-ATUALIZAR]" if check_only else "[ATUALIZADO]"
            print(f"{prefix} Frontmatter: {p_id}.md (v{p_ver})")
        else:
            stats["unchanged"].append(p_id)

        new_state_cache[p_id] = {
            "hash": current_hash,
            "version": p_ver,
            "updated_at": str(plugin.get("updated_at") or ""),
        }

    stats["removed_from_cache"] = sorted(set(state_cache.keys()) - catalog_ids)

    if not check_only:
        STATE_CACHE_FILE.write_text(
            json.dumps(new_state_cache, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronizador Seguro de Documentação de Plugins para o Site Astro.")
    parser.add_argument("--force", action="store_true", help="Força atualização do frontmatter de todas as páginas.")
    parser.add_argument(
        "--force-template",
        action="store_true",
        help="Recria arquivos .md completos usando o template genérico (inclui exemplo IPC v1.0).",
    )
    parser.add_argument(
        "--only-minor-major",
        action="store_true",
        help="Ignora alterações apenas de patch ao comparar cache × catálogo.",
    )
    parser.add_argument("--check", action="store_true", help="Apenas verifica se há alterações sem gravar.")
    args = parser.parse_args()

    print("🚀 Sincronizando documentação dos plugins...")
    res = sync_all_plugin_docs(
        force=args.force,
        check_only=args.check,
        force_template=args.force_template,
        only_minor_major=args.only_minor_major,
    )
    print("\n--- Relatório de Sincronização ---")
    print(f"Total de Plugins: {res['total_plugins']}")
    print(f"Subpáginas Criadas: {len(res['created'])} -> {', '.join(res['created']) if res['created'] else 'Nenhuma'}")
    print(f"Subpáginas Atualizadas: {len(res['updated'])} -> {', '.join(res['updated']) if res['updated'] else 'Nenhuma'}")
    print(f"Ignoradas (patch): {len(res['skipped_patch'])}")
    print(f"Subpáginas Inalteradas: {len(res['unchanged'])}")
    if res["removed_from_cache"]:
        print(f"Removidas do cache: {len(res['removed_from_cache'])} -> {', '.join(res['removed_from_cache'])}")
    if args.check and (res["created"] or res["updated"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
