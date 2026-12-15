# Módulo 0 — Como pensar em sistemas

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno olha para qualquer sistema como um arquiteto: sabe o que é system design, segue o dado, julga pelo comportamento, justifica escolhas pelo trade-off e projeta para o problema real. |
| Pré-requisito | nenhum (é o primeiro módulo do núcleo) |
| Aulas | 5 |
| Duração total de narração | ≈ 24,1 min de roteiro (soma das fichas: 1.033 + 732 + 808 + 876 + 776 = 4.225 palavras a ~175 palavras/min); as produções 0.1 v3 (4:20) e 0.2 v2.1 (3:00) ficaram fora do roteiro em 2026-12-05 e precisam de nova produção |
| Aplicações de referência | iFood (exemplo recorrente) · Instagram · WhatsApp · Twitter/X · Pix · agenda de clínica pequena (simulada) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1 (S1) · vídeo do especialista (S2) · S3 (S3: L04, L05 e insights) · Martin Fowler, "Yagni" (0.5) |
| Fontes do especialista (E1) | YouTube `E1:V32` (0.3) · `E1:V34`, `E1:V58`, `E1:V35`, `E1:V05`, `E1:V19` (0.4) · `E1:V47`, `E1:V58`, `E1:V36`, `E1:V15`, `E1:V44` (0.5) · pendentes para a re-produção: `E1:V36` (0.1), `E1:V03` (0.2). Crédito só aqui e nas fichas, sem citação |
| Fio condutor | o app de delivery (aulas 0.1 e 0.3) e as cinco peças (banco, cache, busca, fila, lote) |
| Projeto-espinha | o exercício da 0.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **a primeira "arquitetura atual"** (P1), com as cinco peças acesas ou apagadas e um corte de YAGNI escrito como "não entrou, e por quê"; fecha com uma frase de decisão e o número de peças mantidas. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 1 · Como o computador e a rede funcionam |
| Status | 0.1 e 0.2 em v0 (roteiros mudaram em 2026-12-05; os vídeos produzidos ficaram fora do roteiro); 0.3–0.5 em v1, adaptadas ao material do especialista (2026-12-04); as 5 revisadas e enriquecidas em 2026-12-05 (aplicada por recomendação, dono avalia); revisão do dono em andamento |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [0.1](aula-0.1-o-que-e-system-design/roteiro.md) | O que é system design (e o que não é) | a crise do software; as 5 peças e as 3 perguntas (falha, cresce, muda); mostrar pode atrasar, cobrar não; validade e apagar na mudança | ~5,9 min | v0 | v3, 4:20, **fora do roteiro: re-produzir com nova narração** |
| [0.2](aula-0.2-toda-aplicacao-e-um-sistema-de-dados/roteiro.md) | Toda aplicação é um sistema de dados | o ciclo do dado; dado original × derivado; o extrato e o teste "se apagar, dá para reconstruir?"; a ordem segura de gravar em dois lugares | ~4,2 min | v0 | v2.1 aprovada, 3:00, **fora do roteiro: re-produzir com nova narração** |
| [0.3](aula-0.3-arquitetura-e-comportamento/roteiro.md) | Arquitetura é comportamento | as 4 situações: cresce, falha, pressão, evolui; degradação graciosa e timeout; cada passo move o gargalo | ~4,6 min | v1 | não produzida |
| [0.4](aula-0.4-nao-existe-solucao-perfeita/roteiro.md) | Não existe solução perfeita, existe trade-off | o que se ganha e o que se paga; o feed do Twitter; decisão reversível × difícil de desfazer; dinheiro nunca em ponto flutuante; triângulo de ferro | ~5,0 min | v1 | não produzida |
| [0.5](aula-0.5-kiss-e-yagni/roteiro.md) | Não construa o que você não precisa (KISS e YAGNI) | projetar para a carga real medida (gravações e bytes); YAGNI na versão do Fowler; registrar atalhos | ~4,4 min | v1 | não produzida |

## Termos que o módulo introduz

banco de dados · cache · índice de busca · fila · processamento em lote · confiabilidade ·
escalabilidade · manutenibilidade · dado original (fonte da verdade) · dado derivado ·
defeito × falha · pico · gargalo · balanceador · trade-off · fan-out · triângulo de ferro ·
KISS · YAGNI · capacidade especulativa · over-engineering × under-engineering · fator de pico · monólito modular ·
microsserviços · registro de decisão · crise do software · teste do derivado · degradação graciosa · timeout ·
cópia de leitura (réplica) · ponto flutuante · decisão reversível. A definição de cada um está no glossário da aula
que o apresenta.

## Decisões do módulo

- 2026-12-04: o teste de cada aula fica no final, é opcional e nunca bloqueia (decisão do dono).
- 2026-12-04: a aula 0.1 é a aula-piloto de produção (narração sintética + animação); as regras de edição vindas dela valem para as próximas.
- 2026-12-04: passo 6, adaptação ao material do especialista (E1) (mapa de necessidades v2, §5). 0.3 ganha "cada passo move o gargalo" (padrões P1 e P2, com o Balanceador); 0.4 troca o "Da prática" pelo triângulo de ferro e pela pergunta "melhores para quê?", e ganha as trocas pequenas (dinheiro exato, hash lento, padrões com desvantagens); 0.5 ganha os 8 meios de pagamento, a régua excesso × falta, a regra "IO que não controlamos + 2 implementações hoje" e a conta de carga com pico. Nenhuma citação; crédito só nas fichas.
- 2026-12-04: versões precisas ensinadas (METODOLOGIA §4): YAGNI vale para capacidade especulativa, não para adiar refatoração (Fowler); a sigla "SINE" e a frase atribuída a Da Vinci ficam de fora; o "3 milhões de envios por dia ≈ 35 gravações/s" entra com fator de pico.
- 2026-12-04: 0.1 e 0.2 já produzidas: nenhuma flag de precisão exigia mudar a narração, então os roteiros não mudaram e nada precisa ser re-produzido agora. Os acréscimos do §5 para elas (crise do software na 0.1; extrato na 0.2) estão anotados na ficha de cada uma, na linha "Pendente para a próxima re-produção".
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura, B1): a 0.5 ganha o bloco "Exercício: fechamento do módulo no projeto-espinha" (30 a 60 min, fecha com uma frase de decisão e um número). É só exercício: a narração não mudou. A escada completa está em `../APLICACOES-DE-REFERENCIA.md`.
- 2026-12-05: **revisão de conteúdo e enriquecimento** (aplicada por recomendação, dono avalia), nas 5 aulas. Bloco **"Com a IA"** (≈ 25–30 s, entre o Da prática e o Fechamento): o que pedir à IA sobre o assunto e os 1–2 erros que ela costuma cometer nele (0.1, todas as peças sem o problema de cada uma e cache sem plano de ficar certo; 0.2, decidir em cima de uma cópia e gravar em dois lugares sem dizer quem vence; 0.3, esquecer o "fica lenta" e propor a solução grande sem medir o gargalo; 0.4, só vantagens e `float` para preço; 0.5, camadas "para escalar no futuro"). Acréscimos: crise do software (0.1) e extrato com o teste do derivado (0.2), que estavam pendentes para a re-produção; "mostrar pode atrasar, cobrar não" (0.1); degradação graciosa, timeout e o limite das cópias de leitura (0.3); decisão reversível e os dois caminhos para dinheiro, decimal exato ou centavos inteiros (0.4); a conta de bytes ao lado da de gravações (0.5). Precisões: a ficha da 0.1 e da 0.2 contava a 140 palavras/min (agora 175, como as demais); a 0.4 dizia que o tipo exato só custa velocidade (o problema do ponto flutuante é representar centavos); a 0.1 tinha "logos genéricos" na TELA (lista "evitar" da linha de design) e a ordem Da prática → três perguntas (agora três perguntas → Da prática, como na METODOLOGIA §3). Testes reescritos em cenários; exercícios ganham um passo com a IA e uma checagem. **Isso substitui a decisão de 2026-12-04 de não re-produzir a 0.1 e a 0.2:** as duas mudaram de narração e precisam de nova produção com TTS (o re-render cosmético da 0.2 na linha v1.4 deixa de ser necessário). Narração do módulo: ≈ 3.290 → 4.183 palavras.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`; METODOLOGIA §2 e §3, item 11). Cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com gabarito e erro típico, conferência nos dois sentidos): 0.1 com 13 perguntas, 0.2 com 13, 0.3 com 13, 0.4 com 14, 0.5 com 14. Cada roteiro ganhou "Para aprofundar (leitura, fora do vídeo)": 0.1 A1–A2 (reconhecer as cinco peças de fora; validade e apagar na mudança, com a conta do atraso), 0.2 A1–A3 (gravar em dois lugares; o original depende do que se guarda e reconstruir custa tempo; achar o original), 0.3 A1–A4 (a conta do lento e o timeout; os três planos B; onde olhar para achar o gargalo; o caso do S3 em 2017), 0.4 A1–A4 (proporção e fan-out do Twitter; ver o ponto flutuante errar e as parcelas em centavos; o cartão de uma escolha; portas de mão dupla e única), 0.5 A1–A4 (fator de pico; a conta completa com unidades; o registro de decisão (ADR); os quatro custos de Fowler e como achar capacidade especulativa). Dois exercícios pediam um "como fazer" não ensinado e agora o têm: 0.3 passo 5 (plano B: degradar, esperar ou parar) e 0.5 exercício 1 (achar uma peça "para o futuro"). Narração: 0.1 ganha uma frase com os dois jeitos de manter o cache certo (1.005 → 1.033) e 0.2 a ordem segura de gravar em dois lugares (718 → 732); as duas já estavam pendentes de re-produção e devem usar o texto novo. Testes mantidos, com ponteiros. Objetivos das aulas na GRADE sem mudança.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): glossário da 0.3: réplica de leitura aponta para os módulos 6 e 11 (não 7 e 11); o timeout segue no módulo 7.
