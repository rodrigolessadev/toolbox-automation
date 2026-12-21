# Política de Integração com o Graphify

## 1. Finalidade

O **Graphify** é o **único grafo de conhecimento oficial** do ecossistema Toolbox (substituindo integralmente ferramentas concorrentes como `code-review-graph`). É utilizado localmente e em modo somente leitura para análise estrutural de dependências, mapeamento de impacto e redução de consumo de tokens.

---

## 2. Princípios Obrigatórios de Governança

1. **Grafo Único e Local:** Não manter grafos concorrentes nem enviar trechos de código ou grafos para APIs externas sem autorização explícita.
2. **Operação Somente Leitura nas Consultas:** Consultas (`graphify query`, `path`, `explain`) são informativas e nunca alteram código de produto.
3. **Proibição de Instalação Automática:** Nenhum script ou agente deve instalar ou atualizar pacotes Python (`pip`, `uv`, `graphifyy`) automaticamente em tempo de execução.
4. **Atualização Sob Demanda (Pré-Commit / Etapa 3):** A sincronização do grafo estrutural (`graphify update .` ou `python3 scripts/tb_auto.py graph --build-graph`) deve ser executada **exclusivamente no fechamento da implementação (Etapa 3)**, momentos antes do commit e da abertura do Pull Request (Etapa 4). É expressamente vedado disparar reconstruções ou hooks de atualização (`PostToolUse`) a cada salvamento ou micro-edição intermediária.
5. **Hooks Leves e Compatíveis:** Caso hooks de orientação (`PreToolUse` / `BeforeTool`) sejam configurados pelo usuário, devem permanecer estritamente em modo leitura/aviso e nunca disparar reindexação contínua.
6. **Geração Explícita (`--build-graph`):** Scripts de automação exigem a flag explícita `--build-graph` para acionar `graphify update`, preservando sempre o `graphify-out/manifest.json` real (proibido sobrescrever com stubs).
7. **Isolamento de Dados Sensíveis e Ruído:** Todo repositório deve manter `.graphifyignore` excluindo `.env*`, segredos, chaves (`*.pem`, `*.key`, `*.p12`, `*.pfx`), `config.json`, `local-projects.yaml`, `release.config.json`, `.mcp.json`, `.issues/`, `.toolbox_backup/`, `*.zip`, caches, builds e diretórios de IA (`.agents/`, `.claude/`, `.codebuddy/`, `.cursor/`, `.gemini/`, `.kiro/`, `.qoder/`).

---

## 3. Tratamento de Falhas e Resiliência

Se o executável `graphify` não estiver presente ou `graphify-out/graph.json` estiver desatualizado:
- Emitir diagnóstico claro sem travar o fluxo de trabalho.
- Recorrer à busca estrutural local (`python3 scripts/tb_auto.py search`) ou leitura pontual de arquivos.
- Nunca tratar o grafo como fonte única de verdade arquitetural.

---

## 4. Auditoria e Rastreabilidade

Cada atualização preserva o `manifest.json` gerado pelo próprio Graphify, além de manter apenas snapshots recentes (evitando acúmulo de backups antigos `YYYY-MM-DD/` em `graphify-out/`).
