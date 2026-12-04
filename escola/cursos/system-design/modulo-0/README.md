# Módulo 0 — Como pensar em sistemas

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno olha para qualquer sistema como um arquiteto: sabe o que é system design, segue o dado, julga pelo comportamento, justifica escolhas pelo trade-off e projeta para o problema real. |
| Pré-requisito | nenhum (é o primeiro módulo do núcleo) |
| Aulas | 5 |
| Duração total de narração | ≈ 19 min de roteiro (soma das fichas); a aula 0.1 produzida ficou com 5:59 depois das pausas de edição |
| Aplicações de referência | iFood (exemplo recorrente) · Instagram · WhatsApp · Twitter/X · Pix · agenda de clínica pequena (simulada) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1 (S1) · vídeo do Renato (S2) · Mapa do Arquiteto (S3: L04, L05 e insights) |
| Fio condutor | o app de delivery (aulas 0.1 e 0.3) e as cinco peças (banco, cache, busca, fila, lote) |
| Próximo módulo | 1 · Como o computador e a rede funcionam |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); revisão do dono em andamento |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [0.1](aula-0.1-o-que-e-system-design/roteiro.md) | O que é system design (e o que não é) | as 5 peças e as 3 perguntas (falha, cresce, muda) | ~5,5 min | v0 | v3, 4:20 (aguardando o dono) |
| [0.2](aula-0.2-toda-aplicacao-e-um-sistema-de-dados/roteiro.md) | Toda aplicação é um sistema de dados | o ciclo do dado; dado original × derivado | ~3,7 min | v0 | v2.1 aprovada, 3:00 |
| [0.3](aula-0.3-arquitetura-e-comportamento/roteiro.md) | Arquitetura é comportamento | as 4 situações: cresce, falha, pressão, evolui | ~3,2 min | v0 | não produzida |
| [0.4](aula-0.4-nao-existe-solucao-perfeita/roteiro.md) | Não existe solução perfeita, existe trade-off | o que se ganha e o que se paga; o feed do Twitter | ~3,5 min | v0 | não produzida |
| [0.5](aula-0.5-kiss-e-yagni/roteiro.md) | Não construa o que você não precisa (KISS e YAGNI) | projetar para a carga real; registrar atalhos | ~3,5 min | v0 | não produzida |

## Termos que o módulo introduz

banco de dados · cache · índice de busca · fila · processamento em lote · confiabilidade ·
escalabilidade · manutenibilidade · dado original (fonte da verdade) · dado derivado ·
defeito × falha · pico · trade-off · fan-out · KISS · YAGNI · monólito modular ·
microsserviços · registro de decisão. A definição de cada um está no glossário da aula
que o apresenta.

## Decisões do módulo

- 2026-12-04: o teste de cada aula fica no final, é opcional e nunca bloqueia (decisão do dono).
- 2026-12-04: a aula 0.1 é a aula-piloto de produção (narração sintética + animação); as regras de edição vindas dela valem para as próximas.
