# Módulo 16 — Projeto final

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto (último módulo) |
| Objetivo do módulo | Ao final, o aluno registra decisões em ADRs com premissa, gatilho de revisão e o resumo de três linhas para quem decide (custo por mês, risco evitado com evidência, o que destrava), decide passando as opções pelas perguntas fixas do arquiteto, e redesenha o seu projeto-espinha de ponta a ponta com o roteiro da 15.1, justificando cada peça com um número e conferindo os fios do curso. |
| Pré-requisito | Módulos 0 a 15; em especial 0.4 (trade-off), 0.5 (YAGNI), 9.3 (dívida técnica) e 15.1 (roteiro da entrevista) |
| Aulas | 2 |
| Duração total de narração | ≈ 26,9 min de roteiro (soma das fichas: 2.471 + 2.232 = 4.703 palavras a ~175 palavras/min, sem teto de tempo por aula), mais as pausas de interação; antes da seção narrada "Aprofundando" (2026-12-15), ≈ 10,7 min (antes da revisão de conteúdo de 2026-12-05, ≈ 8,1 min); o exercício da 16.2 é o projeto final (6 a 10 horas fora do vídeo); antes da demonstração "Com a IA" (2026-12-15), ≈ 25,2 min |
| Aplicações de referência | o projeto-espinha do aluno; na tela, a agenda de uma rede de clínicas como exemplo trabalhado (simulado) · Ariane 5, voo 501 (real, por fontes públicas) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | canal do especialista (E1) (ver "Fontes do especialista (E1)") · Michael Nygard, "Documenting Architecture Decisions" (2011) · relatório público da comissão de investigação do voo 501 do Ariane 5 (1996) · S3 insights I1-72, I2-03, I2-71, I2-74, I2-76 · mapa de necessidades v2 (G8, G14, regras §6) |
| Fio condutor | o projeto-espinha que nasceu na 00.1: a 16.1 escreve os ADRs dele; a 16.2 o redesenha inteiro. O exemplo da tela é a mesma agenda de clínicas nas duas aulas (o ADR-007 da 16.1 reaparece na 16.2) |
| Próximo módulo | Prova do Nível 3 (entrevista de system design simulada, com a rubrica do Módulo 15); fim do curso |
| Status | roteiros v0 das 2 aulas prontos (2026-12-04), com revisão de conteúdo e enriquecimento (2026-12-05); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [16.1](aula-16.1-registro-de-decisao-adr/roteiro.md) | Registro de decisão (ADR) | contexto com números, opções, decisão, o que se abre mão, dívida, **premissa** e **gatilho de revisão**; o caso do Ariane 5 (premissa não registrada; reserva com o mesmo programa); perguntas fixas do arquiteto; efeito Lindy só como desempate; resumo de três linhas para quem decide | ~14,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [16.2](aula-16.2-projeto-final/roteiro.md) | Projeto final | redesenho do projeto-espinha pelo roteiro da 15.1; desenho ingênuo → problemas → correções; checklist dos fios (com fonte e idade das cópias, evento por mudança de estado, custo por mês); "não entrou, e por quê"; pré-mortem | ~12,8 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

ADR (registro de decisão de arquitetura) · status do ADR (proposta, aceita, substituída) ·
premissa · gatilho de revisão · dívida técnica registrada · apodrecimento do código ·
triângulo de ferro · documento de design · "o que o problema testa" · desenho ingênuo ·
pivô (revisto) · chave de idempotência (revista) · tabela de leitura (revista) · gatilho
de entrada de uma peça · perguntas fixas do arquiteto · efeito Lindy · resumo para quem decide ·
pré-mortem. A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: a numeração segue a `GRADE.md` (16.1 ADR, 16.2 Projeto final); nenhuma mudança G1–G15 mexe neste módulo. G14 muda o objetivo da 16.2: o sistema redesenhado é o **projeto-espinha** do aluno (ou, se ele não fez, um app do catálogo ou o sistema em que trabalha).
- 2026-12-04: o ADR do curso tem os campos de Nygard (título, status, contexto, decisão, consequências) mais **opções**, **dívida assumida**, **premissa** e **gatilho de revisão**. Os dois últimos vêm da lição do Ariane 5 e ligam o ADR à regra "decidir com números": o gatilho é sempre um número que um painel consegue vigiar.
- 2026-12-04: **flag de precisão (16.1):** o especialista conta as três variáveis sem proteção do Ariane 5 como decisão "por motivo desconhecido". A versão precisa, do relatório público: houve análise, e a justificativa era que no Ariane 4 aqueles valores ficavam fisicamente limitados ou com margem grande, somada a uma meta de carga do processador; o que faltava era essa justificativa **junto do código**, de modo que ninguém revisou a premissa quando o contexto mudou (trajetória do Ariane 5, com velocidade horizontal bem maior). A aula ensina essa versão porque é ela que justifica o campo "premissa".
- 2026-12-04: **solução dele × alternativa (16.1, Da prática):** para convencer a liderança, ele recomenda comunicação e persuasão; a aula mantém o conselho e acrescenta, marcado como opinião nossa, que o que sobrevive a uma reunião difícil é o número: ADR com resumo de três linhas (problema, custo de não fazer medido, pedido). Regra: retórica para quem já concorda, número medido para quem não concorda.
- 2026-12-05: **resumo de três linhas reescrito** (aplicada por recomendação, dono avalia): o topo do ADR passa de "problema, custo de não fazer, pedido" para **custo por mês, risco evitado com a evidência medida, o que a decisão destrava**, cada número com a sua fonte (fatura, painel, registro de incidentes); sem medida, o resumo diz isso e o primeiro pedido é medir. O problema continua no título e no contexto. A 16.2 abre o documento de design com o mesmo resumo.
- 2026-12-05: **perguntas fixas do arquiteto e efeito Lindy** (16.1, aplicada por recomendação, dono avalia): toda opção passa por "melhor para quê? medido como? o que acontece quando falha? como desfaço? quanto custa por mês?" (a primeira retoma a 00.1). Em empate, desempate pela tecnologia há mais tempo em produção no mundo, marcado na narração como **opinião nossa** e como desempate, nunca primeiro critério.
- 2026-12-05: **precisão a mais no Ariane 5 (16.1)**: a função de alinhamento que falhou só servia antes da decolagem (continuava rodando por herança do Ariane 4), e a unidade reserva, com o mesmo programa, falhou uma fração de segundo antes da principal; a aula tira a lição "redundância com o mesmo código repete a mesma premissa".
- 2026-12-05: **16.2 ganha o pré-mortem** (Klein, 2007) como item do projeto final e dois fios novos no checklist, vindos do Módulo 13 (fonte e idade de cada cópia; evento com nome de intenção por mudança de estado), mais o custo por mês de cada peça (Módulo 14). A pergunta 3 do teste vira cenário (a IA propõe broker e sharding para vinte pedidos por hora).
- 2026-12-05: **bloco "Com a IA"** (≈ 30 s, entre "Da prática" e "Fechamento") nas duas aulas (aplicada por recomendação, dono avalia): 16.1, número sem fonte e gatilho vago; 16.2, superdimensionamento (broker, microsserviços, sharding para poucos pedidos por segundo) e unidades trocadas (por dia × por segundo).
- 2026-12-04: dívida técnica em duas formas (decisão #38 do mapa v2): **registrada** (escolhida, com motivo, dono e gatilho) × **apodrecimento** (não registrada). Reescrever do zero é tratada como a decisão que mais pede ADR (reescrever sem plano troca um problema por outro).
- 2026-12-04: a 16.2 aplica o objetivo novo da 15.1 (G8): o que o problema testa → perguntas → estimativa do que pode machucar → entidades (metadado × arquivo) → API → um fluxo por requisito → desenho ingênuo, problemas e correções → trade-offs. O banco é escolhido depois do padrão de acesso (decisão #6).
- 2026-12-04: os **fios do curso** viram o checklist da 16.2: número por peça; "todo padrão assíncrono termina com quem consome é idempotente"; o degrau de cada escada (busca, tempo real, CQRS, escala, saga) e o número que faz subir (a da saga: transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8)); consistência por tipo de dado; o sistema mede o que faz. E uma seção obrigatória **"não entrou, e por quê"**, com o gatilho de cada peça ausente.
- 2026-12-04: o exemplo trabalhado (agenda de uma rede de clínicas) foi escolhido porque a estimativa mostra **volume pequeno** e o que dói é a **disputa** pelo mesmo horário e as chamadas externas: ensina a regra §6.1 (nomear a escala antes de importar a solução) e a §6.4 (a correção mora no invariante, no banco; fila, busca e tabela de leitura são experiência).
- 2026-12-04: **O1, a clínica fica no Módulo 16 como contraste de propósito** (aplicada por recomendação (dono avalia)): a 00.1 passou a mostrar a loja do aluno como exemplo de projeto-espinha, e a agenda de clínicas deixou de ser o exemplo do curso. Aqui ela continua, de propósito: o aluno redesenha a loja dele, e a tela mostra **outro** sistema, com outro problema (disputa de horário, volume pequeno), para que o exemplo trabalhado não vire gabarito do exercício.
- 2026-12-04: posição nossa (mapa v2 §2.6: clones publicados com ADR, números de carga e trade-offs): o aluno publica o **raciocínio** (documento, números, ADRs, o que ficou de fora), não só o repositório; marcada como posição nossa na narração.

- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com gabarito, erro típico e ponteiro): 16.1 com 15 perguntas e A1–A5 (voo 501 pelo relatório, onde o ADR mora e como substituir, da premissa ao gatilho, perguntas fixas no ADR-007, resumo de três linhas com fonte); 16.2 com 16 perguntas que cobram o curso inteiro, cada uma apontando a aula de origem (5.x, 6.x, 7.x, 12.x, 13.x, 15.1), e A1–A5 (conta da clínica, origem de cada fio, "não entrou, e por quê", pré-mortem, seis perguntas por fluxo). Precisão: o voo 501 se desfaz cerca de 40 s após a decolagem (37 s é o início do desvio), corrigido na narração da 16.1 (987 → 985 palavras). Objetivos das aulas sem mudança.
- 2026-12-15 (decisão do dono): o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada **"Aprofundando"** em cada aula (partes A1, A2… com TELA e NARRAÇÃO, antes de "Da prática"); não existe mais teto de 6 min por aula; nada de produção de mídia nesta fase (só esqueleto e conteúdo). Durações novas na tabela e na ficha.
- 2026-12-15: **checagem de fatos com fonte**: a pesquisa de 1989 citada por Klein (+30% na capacidade de apontar as causas) conferida no texto do artigo e acrescentada à narração do A4 da 16.2, atribuída a Klein. URL na ficha.
- 2026-12-15: **ordem da aula: Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3). Em cada aula, a seção "Com a IA" passou a duas partes com TELA + NARRAÇÃO: **IA1, o básico com a IA** (o pedido na tela, a resposta da IA e o que conferir contra a aula) e **IA2, aprofundando com a IA** (partes do Aprofundando aplicadas com a IA, com os erros típicos de antes mantidos e um novo por aula). Exemplo de assistente: Claude Code; a IA executa, o aluno julga. Nenhuma parte A usava algo que só o Com a IA antigo apresentava. Cada banco ganhou uma pergunta de interpretar a saída da IA (→ §n, IA2). Narração total 4.405 → 4.703 palavras (≈ 25,2 → ≈ 26,9 min).

## Peças novas propostas

Nenhuma nova. A 16.2 usa as peças registradas (**Cliente**, **Servidor (API)**, **Banco de
dados**, **Busca**, **Fila**), a peça nova **Balanceador** e a variante **worker** (Servidor
com engrenagem). Elementos de cena que não são peças: a ficha do ADR (papel claro, tinta;
os campos "premissa" e "revisar quando" com contorno de acento), o triângulo de ferro, o
trilho de etapas (P15), a lista de problemas riscados (P16), a linha com o ponto de não
retorno (P11), a escada de busca (P19), a tabela de leitura tracejada no cinza "derivado"
e a restrição de unicidade desenhada dentro do cilindro do banco.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 16.1 | Ariane 5, voo 501 (1996) | real | a decisão que tinha motivo, mas não tinha premissa registrada perto do código |
| 16.1 | ADR-007 da agenda de clínicas: busca de profissionais com a busca de texto do banco | simulado | um ADR completo, com números, opções em escada, dívida, premissa e gatilho |
| 16.2 | agenda de uma rede de clínicas (2 mil clínicas, 100 mil agendamentos/dia, valores de exemplo) | simulado | o redesenho completo pelo roteiro da 15.1, com seis problemas corrigidos e três peças que ficaram de fora |
| 16.2 | o projeto-espinha do aluno | real (do aluno) | o exercício: documento de design, desenho em camadas, checklist dos fios, ADRs, apresentação de 10 min |

## Fontes do especialista (E1)

Vídeos usados (créditos com timestamp na ficha de cada aula): `E1:V30` ·
`E1:V34` · `E1:V46` · `E1:V48` · `E1:V08` · `E1:V02` ·
`E1:V20` · `E1:V15` (os dois últimos indiretamente, pelo roteiro da 15.1).
