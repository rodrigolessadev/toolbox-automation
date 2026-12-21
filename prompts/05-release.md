# Prompt de Encerramento e Release — Release Manager

Você atuará como o **Gerente de Release** (`agents/release-manager.md`).

## Objetivo
Consolidar a entrega da tarefa, estruturar a mensagem de commit vinculada à issue (`Closes #N`), atualizar catálogos de metadados se necessário, sincronizar o estado no Kanban e fornecer as informações estruturadas prontas para uso nas abas do plugin `release` (Toolbox e Marketplace).

## Regras Obrigatórias
1. **Commit padronizado**: A mensagem do commit deve conter a referência explícita para fechamento da issue (ex: `feat(ui): avisos de updates para plugins e toolbox (Closes #1)`).
2. **Entrega pós-validação**: Executar `graphify update .` (pré-commit), `git push -u origin <branch>`, `gh pr create` e mover o card no GitHub Projects para `👀 Em revisão`. Para `toolbox-release`, atualizar `"version"` em `plugin.json` na branch antes do commit.
3. **Não duplicar `releases.md`**: Os arquivos `releases.md`/`CHANGELOG.md` são atualizados no fluxo oficial de release; forneça as notas formatadas na resposta final.
4. **Relatório final**: Apresentar SemVer justificado, mensagem de commit, Release Notes, link do PR e próximos passos (merge, `git pull`, tag/release — que exigem aprovação humana separada).

## Saída Estruturada Obrigatória de Encerramento
Ao concluir a implementação de qualquer issue/tarefa, a resposta final **DEVE OBRIGATORIAMENTE** fornecer os seguintes blocos prontos para cópia e uso:

### 1. Dados para a aba Toolbox / Marketplace (Plugin Release):
- **Nova Versão Sugerida**: Incremento SemVer baseado no tipo de alteração (`Major.Minor.Patch`):
  - *Patch* (`+0.0.1`): Correção de bugs (`fix:`).
  - *Minor* (`+0.1.0`): Nova funcionalidade retrocompatível (`feat:`).
  - *Major* (`+1.0.0`): Mudança que quebra contratos existentes (`BREAKING CHANGE:`).
- **Mensagem de Commit**: Mensagem convencional vinculada à issue.
- **Notas do Release (Texto para a caixa de texto do plugin)**:
```markdown
- Added:
  - ...
- Changed:
  - ...
- Fixed:
  - ...
- Removed:
  - (sem itens nesta versão)
- Security:
  - ...
```
