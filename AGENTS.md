# Antigravity Rules — Toolbox Automation

Este arquivo orienta o assistente de IA na interpretação e execução das instruções de trabalho do ecossistema Toolbox.

---

## ⚡ Gatilhos Rápidos de Disparo de Issues

Interprete mensagens nos formatos abaixo como instrução formal de implementação de issue:

1. **`toolbox #N`**: `toolbox` (`${WORKSPACE_ROOT}/toolbox`, `rodrigolessadev/toolbox`).
2. **`plugins #N`** ou **`toolbox-plugins #N`**: `toolbox-plugins` (`${WORKSPACE_ROOT}/toolbox-plugins`, `rodrigolessadev/toolbox-plugins`).
3. **`release #N`** ou **`toolbox-release #N`**: `toolbox-release` (`${WORKSPACE_ROOT}/toolbox-release`, `rodrigolessadev/toolbox-release`).
4. **`automation #N`** ou **`toolbox-automation #N`**: `toolbox-automation` (`${WORKSPACE_ROOT}/toolbox-automation`, `rodrigolessadev/toolbox-automation`).

---

## 🔄 Fluxo Obrigatório de Execução

1. **Diagnóstico & Planejamento Prévio (Card em 🎯 A Fazer)**:
   - Inspecionar a issue via `gh issue view N -R rodrigolessadev/<repo>`.
   - Analisar a arquitetura sem alterar código nem criar branch antecipadamente.
   - Gerar `implementation_plan.md` e **aguardar aprovação explícita do usuário**.

2. **Movimentação no Quadro & Criação de Branch**:
   - Após aprovação do plano, mover a issue no GitHub Projects para **🛠 Em andamento**.
   - **NUNCA** editar ou commitar diretamente na `main`.
   - Criar branch dedicada no padrão oficial:
     `git checkout -b feat/issue-<num>-<slug>` ou `git checkout -b fix/issue-<num>-<slug>`.

3. **Implementação & Qualidade de Código**:
   - Seguir os tokens de design do Toolbox, contraste rigoroso e contratos do projeto.
   - **Skills recomendadas**:
     - `toolbox` (Frontend React + TS + Tauri): `toolbox-react-tauri` (evitar waterfalls, tipagem estrita, IPC seguro, sem regras de Next.js) e `typescript-expert` quando necessário.
     - Python (`toolbox-plugins`, `toolbox-release`, `toolbox-automation`): `pytest-skill` (fixtures, parametrização, isolamento em `tmp_path`).

4. **Validação Automatizada**:
   - `toolbox`: `cargo test`, `npm run build` (`tsc` + `vite build`), e lint/testes frontend quando configurados.
   - `toolbox-plugins`: `pytest` (focado no plugin + `test_all_plugins_integrity.py`) e auditoria de conformidade.
   - `toolbox-release`: `pytest`.
   - `toolbox-automation`: `pytest tests/ -v` (e `evals/run-all-tests.ps1` no Windows).

5. **Entrega Automática Pós-Aprovação (Commit, Push, PR & Card)**:
   - Com a aprovação prévia do plano, o agente executa automaticamente após validação verde:
     - Commit semântico com referência `(Closes #N)`.
     - `git push -u origin <branch>`.
     - `gh pr create` com resumo, mudanças e validação.
     - Mover o card no GitHub Projects para **👀 Em revisão**.
   - **Aprovação humana obrigatória separada:** `merge`, criação de `tag`, publicação de `release`, `deploy` e ações destrutivas.
   - **Regra para `toolbox-release`**: atualizar `"version"` no `plugin.json` na branch antes do commit/PR.

6. **Dados Obrigatórios de Encerramento**:
   - Entregar sempre: **Nova versão SemVer** (justificada), **mensagem de commit**, **Release Notes** em Markdown, **link da Pull Request** e **próximos passos** objetivos para o usuário (merge, `git pull` e publicação).

---

## 🛠️ Utilitários de Automação Multiplataforma (`scripts/`)

Utilize a CLI unificada (`python3 scripts/tb_auto.py` ou via `uv run`):

- **Projetos locais:** `python3 scripts/tb_auto.py check`
- **Issues abertas:** `python3 scripts/tb_auto.py issues [--project <repo>]`
- **Iniciar tarefa:** `python3 scripts/tb_auto.py init-task --repo <repo> --issue <num>`
- **Scaffold de plugin:** `python3 scripts/tb_auto.py scaffold <nome> --type plugin-pywebview`
- **Graphify seguro:** `python3 scripts/tb_auto.py graph [--repo <path>] [--impact-analysis --target-file <path>]`
- **Auditoria / UI:** `python3 scripts/tb_auto.py audit-plugins [--strict]`, `sync-ui [--check]`, `lint-ui`
- **Busca / Contexto:** `python3 scripts/tb_auto.py search`, `python3 scripts/tb_auto.py pack --dir <path>`

---

## 🏷️ Taxonomia Oficial de Issues

- 🚀 **Feature** (`tipo: feature`): novas funcionalidades, plugins ou ferramentas.
- 🐛 **Bug** (`tipo: bug`): correções de erros ou comportamentos inesperados.
- ♻️ **Refactor** (`tipo: refactor`): melhorias estruturais, refatorações visuais ou arquiteturais.
- ⚙️ **Infra** (`tipo: infra`): CI/CD, automações de build/release, segurança e docs internas.

---

## 🌐 Frontend & Design System (`pywebview`)

- **Autossuficiência de Assets Web:** cada `ui/` deve conter seus arquivos locais (`toolbox-theme.css`, `style.css`, `icons.js`, `app.js`, `index.html`). Proibido usar caminhos relativos externos (`../../shared/...`).
- **Tokens e Contraste:** consulte sob demanda [`docs/design-system-tokens.md`](docs/design-system-tokens.md).

---

## 🔍 Governança Sob Demanda do Graphify (Pré-Commit)

- **`graphify` é o único grafo oficial do ecossistema.**
- A sincronização (`graphify update .` ou `python3 scripts/tb_auto.py graph --build-graph`) deve ser executada **exclusivamente no encerramento da Etapa 3 (pré-commit)** — nunca a cada edição intermediária.
- Consulte [`policies/graphify-policy.md`](policies/graphify-policy.md).

---

## 🗄️ Persistência de Dados: SQLite Central (Abordagem B)

- **Banco único central:** `%APPDATA%\com.toolbox.desktop\toolbox.db` (Windows) ou `~/.toolbox/toolbox.db` (Linux/macOS).
- Proibido criar `.db`/`.sqlite` isolados por plugin. Use `from shared.db_utils import get_central_db_path` e prefixe tabelas com `<plugin_id>_<tabela>`.
