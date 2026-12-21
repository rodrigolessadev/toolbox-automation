# Toolbox Automation

Ferramentas, agentes, workflows, políticas e documentação para apoiar o desenvolvimento e a manutenção dos projetos:

- [toolbox](https://github.com/rodrigolessadev/toolbox)
- [toolbox-plugins](https://github.com/rodrigolessadev/toolbox-plugins)
- [toolbox-release](https://github.com/rodrigolessadev/toolbox-release)
- [toolbox-automation](https://github.com/rodrigolessadev/toolbox-automation)

Consulte o [**Tutorial de Uso Passo a Passo**](docs/tutorial-uso.md) para começar a utilizar a plataforma.

## ⚡ Disparo Rápido de Issues

- **Toolbox:** `toolbox #N`
- **Toolbox Plugins:** `plugins #N` ou `toolbox-plugins #N`
- **Toolbox Release:** `release #N` ou `toolbox-release #N`
- **Toolbox Automation:** `automation #N` ou `toolbox-automation #N`

### Comandos da CLI Unificada (`python3` / `uv`):
```bash
# Ambiente isolado
uv venv && uv pip install -e ".[dev]"

# Issues abertas e verificação local
python3 scripts/tb_auto.py issues
python3 scripts/tb_auto.py check

# Busca estrutural e empacotamento seguro (exclui caminhos protegidos)
python3 scripts/tb_auto.py search --symbol PluginApi
python3 scripts/tb_auto.py pack --dir ../toolbox-plugins/plugins/tarefas --output scratch/tarefas_pack.md

# Auditoria e UI de plugins
python3 scripts/tb_auto.py audit-plugins --strict
python3 scripts/tb_auto.py sync-ui --check
python3 scripts/tb_auto.py lint-ui --dir .
```

Consulte [`prompts/00-dispatch-issue.md`](prompts/00-dispatch-issue.md).

## Diretórios

| Diretório | Finalidade |
|---|---|
| `.agent` | Memória persistente e inventário |
| `agents` | Especificações dos agentes especializados |
| `config` | Configurações locais e exemplos |
| `docs` | Documentação operacional e design tokens |
| `evals` | Avaliações PowerShell (executadas no Windows CI) |
| `linters` | Regras compartilhadas de ESLint e Stylelint |
| `mcp` | Guias e integrações de MCP |
| `policies` | Políticas de segurança, aprovação e Graphify |
| `prompts` | Prompts operacionais por etapa |
| `schemas` | Contratos JSON Schema |
| `scripts` | CLI e utilitários Python multiplataforma |
| `skills` | Skills próprias do ecossistema (ex.: `toolbox-react-tauri`) |
| `templates` | Templates oficiais de projeto/plugin |
| `tests` | Suíte `pytest` |
| `workflows` | Fluxos operacionais padronizados |

## Skills do Ecossistema

- **Frontend React + Tauri (`toolbox`):** utilize [`skills/toolbox-react-tauri/SKILL.md`](skills/toolbox-react-tauri/SKILL.md) (substitui `react-best-practices` com foco enxuto em Vite + React 18 + Tauri v2).
- **Python (`plugins`, `release`, `automation`):** utilize `pytest-skill` (pendente revisão editorial da `description` truncada e metadado `risk: unknown` no catálogo global).
- **TypeScript (`toolbox`):** use `typescript-expert` apenas quando necessário (revisar metadado `risk: critical` no catálogo global).

## Integração com Graphify

O **`graphify`** é o único grafo oficial do ecossistema, atualizado **sob demanda exclusivamente no pré-commit (fim da Etapa 3)**:
- **Análise de impacto (somente leitura):** `python3 scripts/tb_auto.py graph --impact-analysis --target-file <caminho>`
- **Atualização explícita:** `python3 scripts/tb_auto.py graph --build-graph` (ou `graphify update .`)
- **Governança:** [`policies/graphify-policy.md`](policies/graphify-policy.md).
