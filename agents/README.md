# Agentes da Toolbox Automation Platform

## Objetivo

Os agentes especializados dividem as responsabilidades de análise, planejamento, implementação, validação, revisão e preparação de entrega dos projetos Toolbox.

## Agentes

| Agente | Arquivo | Responsabilidade |
|---|---|---|
| Orquestrador | `orchestrator.md` | Coordenar o fluxo completo e consolidar resultados |
| Analista | `analyst.md` | Analisar arquitetura, impacto e riscos (somente leitura) |
| Implementador | `implementer.md` | Implementar alterações aprovadas na branch dedicada |
| Testador | `tester.md` | Executar testes, lints, build e checagens de segurança |
| Revisor visual | `visual-reviewer.md` | Revisar interface, temas e acessibilidade |
| Revisor de segurança | `security-reviewer.md` | Identificar riscos de segurança, segredos e permissões |
| Gerente de release | `release-manager.md` | Consolidar entrega, PR, SemVer e Release Notes |

## Fluxo padrão

```mermaid
flowchart TD
    A["0. Analista + Orquestrador (Diagnóstico & implementation_plan.md)"] -->|Aprovação explícita| B["1-2. Card Em andamento + Branch feat/fix/issue-<num>-<slug>"]
    B --> C["3. Implementador (código & testes dentro do escopo)"]
    C --> D["3b. Testador (pytest, cargo test, npm build, linters)"]
    D --> E{"Revisão especializada?"}
    E -->|UI| F["Revisor Visual"]
    E -->|Segurança| G["Revisor de Segurança"]
    E -->|Não| H["3c. graphify update . (pré-commit)"]
    F --> H
    G --> H
    H --> I["4-6. Gerente de Release (commit, push, gh pr create, card Em revisão, SemVer + Release Notes)"]
    I --> J["7. Usuário (merge, git pull, tag/release)"]
```

## Regras

- Um agente não deve assumir a responsabilidade de outro.
- O implementador só atua após aprovação explícita do `implementation_plan.md`.
- Padrão único de branch: `feat/issue-<num>-<slug>` ou `fix/issue-<num>-<slug>`.
- Após aprovação do plano e validação verde, commit, `git push`, `gh pr create` e movimentação do card para `👀 Em revisão` são executados automaticamente.
- `merge`, `tag`, publicação de `release` e `deploy` exigem aprovação humana separada.
- O `graphify` é o único grafo oficial, atualizado apenas no pré-commit (fim da Etapa 3).
