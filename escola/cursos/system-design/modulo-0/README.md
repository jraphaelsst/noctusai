# Módulo 0 — Como pensar em sistemas

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno olha para qualquer sistema como um arquiteto: sabe o que é system design, segue o dado, julga pelo comportamento, justifica escolhas pelo trade-off e projeta para o problema real. |
| Pré-requisito | nenhum (é o primeiro módulo do núcleo) |
| Aulas | 5 |
| Duração total de narração | ≈ 20,6 min de roteiro (soma das fichas); produzidas: 0.1 v3 com 4:20 e 0.2 v2.1 com 3:00 |
| Aplicações de referência | iFood (exemplo recorrente) · Instagram · WhatsApp · Twitter/X · Pix · agenda de clínica pequena (simulada) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1 (S1) · vídeo do Renato (S2) · Mapa do Arquiteto (S3: L04, L05 e insights) · Martin Fowler, "Yagni" (0.5) |
| Fontes do Renato | YouTube `9g7twJrXqoY` (0.3) · `sspJOwT9_Mo`, `yZRd_EWUs1g`, `vFBUWtrzz48`, `Y4Tu8Sl0iK0`, `VW2mywTTz80` (0.4) · `wjtfJ9c4KdM`, `yZRd_EWUs1g`, `oDXDYjksMds`, `qMPfjCH3qQU`, `JXeJUfBCg4U` (0.5) · pendentes para a re-produção: `oDXDYjksMds` (0.1), `jzMghF8n26E` (0.2). Crédito só aqui e nas fichas, sem citação |
| Fio condutor | o app de delivery (aulas 0.1 e 0.3) e as cinco peças (banco, cache, busca, fila, lote) |
| Projeto-espinha | o exercício da 0.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **a primeira "arquitetura atual"** (P1), com as cinco peças acesas ou apagadas e um corte de YAGNI escrito como "não entrou, e por quê"; fecha com uma frase de decisão e o número de peças mantidas. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 1 · Como o computador e a rede funcionam |
| Status | 0.1 e 0.2 em v0 (produzidas); 0.3–0.5 em v1, adaptadas ao material do Renato (2026-12-04); revisão do dono em andamento |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [0.1](aula-0.1-o-que-e-system-design/roteiro.md) | O que é system design (e o que não é) | as 5 peças e as 3 perguntas (falha, cresce, muda) | ~5,5 min | v0 | v3, 4:20 (aguardando o dono) |
| [0.2](aula-0.2-toda-aplicacao-e-um-sistema-de-dados/roteiro.md) | Toda aplicação é um sistema de dados | o ciclo do dado; dado original × derivado | ~3,7 min | v0 | v2.1 aprovada, 3:00 |
| [0.3](aula-0.3-arquitetura-e-comportamento/roteiro.md) | Arquitetura é comportamento | as 4 situações: cresce, falha, pressão, evolui; cada passo move o gargalo | ~3,7 min | v1 | não produzida |
| [0.4](aula-0.4-nao-existe-solucao-perfeita/roteiro.md) | Não existe solução perfeita, existe trade-off | o que se ganha e o que se paga; o feed do Twitter; triângulo de ferro | ~4,1 min | v1 | não produzida |
| [0.5](aula-0.5-kiss-e-yagni/roteiro.md) | Não construa o que você não precisa (KISS e YAGNI) | projetar para a carga real medida; YAGNI na versão do Fowler; registrar atalhos | ~3,6 min | v1 | não produzida |

## Termos que o módulo introduz

banco de dados · cache · índice de busca · fila · processamento em lote · confiabilidade ·
escalabilidade · manutenibilidade · dado original (fonte da verdade) · dado derivado ·
defeito × falha · pico · gargalo · balanceador · trade-off · fan-out · triângulo de ferro ·
KISS · YAGNI · capacidade especulativa · over-engineering × under-engineering · fator de pico · monólito modular ·
microsserviços · registro de decisão. A definição de cada um está no glossário da aula
que o apresenta.

## Decisões do módulo

- 2026-12-04: o teste de cada aula fica no final, é opcional e nunca bloqueia (decisão do dono).
- 2026-12-04: a aula 0.1 é a aula-piloto de produção (narração sintética + animação); as regras de edição vindas dela valem para as próximas.
- 2026-12-04: passo 6, adaptação ao material do Renato Augusto (mapa de necessidades v2, §5). 0.3 ganha "cada passo move o gargalo" (padrões P1 e P2, com o Balanceador); 0.4 troca o "Da prática" pelo triângulo de ferro e pela pergunta "melhores para quê?", e ganha as trocas pequenas (dinheiro exato, hash lento, padrões com desvantagens); 0.5 ganha os 8 meios de pagamento, a régua excesso × falta, a regra "IO que não controlamos + 2 implementações hoje" e a conta de carga com pico. Nenhuma citação; crédito só nas fichas.
- 2026-12-04: versões precisas ensinadas (METODOLOGIA §4): YAGNI vale para capacidade especulativa, não para adiar refatoração (Fowler); a sigla "SINE" e a frase atribuída a Da Vinci ficam de fora; o "3 milhões de envios por dia ≈ 35 gravações/s" entra com fator de pico.
- 2026-12-04: 0.1 e 0.2 já produzidas: nenhuma flag de precisão exigia mudar a narração, então os roteiros não mudaram e nada precisa ser re-produzido agora. Os acréscimos do §5 para elas (crise do software na 0.1; extrato na 0.2) estão anotados na ficha de cada uma, na linha "Pendente para a próxima re-produção".
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura, B1): a 0.5 ganha o bloco "Exercício: fechamento do módulo no projeto-espinha" (30 a 60 min, fecha com uma frase de decisão e um número). É só exercício: a narração não mudou. A escada completa está em `../APLICACOES-DE-REFERENCIA.md`.
