# Política de aprovação

## Objetivo

Definir quando a automação deve solicitar aprovação humana explícita e quais ações fazem parte do fluxo autorizado após a aprovação do plano de implementação.

## Aprovação obrigatória antes da implementação (Gate da Etapa 0)

A automação deve apresentar `implementation_plan.md` e aguardar aprovação explícita antes de alterar código ou criar branch, especialmente quando a tarefa:

- alterar mais de um repositório;
- modificar um contrato compartilhado;
- adicionar ou atualizar dependências;
- modificar autenticação, autorização ou permissões;
- modificar executor de plugins, instalador ou comandos shell;
- alterar workflows de CI ou empacotamento;
- remover arquivos ou compatibilidade legada;
- alterar arquivos protegidos ou fora do escopo;
- exigir migração de dados ou envolver risco alto/crítico.

## Ações autorizadas automaticamente após aprovação do plano

Conforme decisão oficial do ecossistema, uma vez que o usuário aprove explicitamente o plano (`implementation_plan.md`), o agente está autorizado a executar na branch dedicada (`feat/issue-<num>-<slug>` ou `fix/issue-<num>-<slug>`):

- edição de código e testes estritamente dentro do escopo aprovado;
- commit semântico com `(Closes #N)`;
- `git push -u origin <branch>`;
- abertura de Pull Request via `gh pr create`;
- movimentação do card no GitHub Projects (`🛠 Em andamento` → `👀 Em revisão`).

## Aprovação obrigatória separada para ações críticas/finais

Continuam exigindo **aprovação humana explícita e separada**:

- `merge` de Pull Request na `main`;
- criação de `tag` de release;
- publicação de `release` ou pacote no Marketplace;
- `deploy` em produção;
- exclusão destrutiva de dados ou histórico Git (`push --force`, `reset --hard`);
- alteração de arquivos protegidos ou segredos;
- envio de mensagens ou operações externas não previstas no plano aprovado.

## Conteúdo mínimo da solicitação de aprovação

Toda solicitação de aprovação deve informar:

- **Tarefa e repositório:** identificador (`repo #N`) e branch planejada;
- **Escopo exato:** arquivos que serão criados, alterados ou removidos;
- **Impacto e riscos:** efeitos colaterais, mudanças de contrato ou segurança;
- **Plano de validação:** comandos de teste, lint e build que serão executados;
- **Estratégia de rollback:** como reverter a mudança em caso de falha;
- **Ação solicitada:** o que exatamente será liberado após a aprovação.

## Exemplo de solicitação

```markdown
Solicito aprovação para iniciar `toolbox-automation #32` na branch `fix/issue-32-seguranca-pack-context-e-bugs-scripts`.

- Escopo: `scripts/common_utils.py`, `scripts/pack_context.py`, `scripts/tb_auto.py`, `scripts/update_graph.py` e testes correspondentes.
- Risco: médio (altera regras de exclusão de caminhos protegidos).
- Validação: `pytest tests/ -v` + `graphify update .` no pré-commit.
- Rollback: reverter branch/PR sem alterar `main`.
- Pós-aprovação: implementar, validar, commit, `git push`, `gh pr create` e mover card para `👀 Em revisão`. Merge, tag e release continuam manuais.

Responda `aprovo` para autorizar.
```

## Respostas válidas

A automação deve interpretar apenas respostas explícitas como aprovação:

- `aprovo`;
- `aprovado`;
- `autorizo`;
- `pode executar`;
- `pode publicar`;
- `pode fazer push`.

Respostas ambíguas (`ok`, `parece bom`, `continue`, `pode ser`, `faça o necessário`) não devem ser tratadas como aprovação para ações externas críticas ou destrutivas.

## Expiração da aprovação

A aprovação é invalidada quando:

- o escopo ou os arquivos afetados mudarem substancialmente;
- o risco aumentar ou surgirem bloqueios de segurança;
- o repositório alvo mudar;
- a tarefa for retomada após alteração externa relevante.

## Registro da aprovação

Registrar no checkpoint ou PR/comentário: data, responsável, tarefa, ação aprovada, escopo aprovado, observações e limitações. Nunca registrar tokens, senhas ou credenciais.
