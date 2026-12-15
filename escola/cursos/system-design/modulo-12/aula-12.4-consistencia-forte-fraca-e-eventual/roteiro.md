# Aula 12.4 — Consistência forte, fraca e eventual

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~4,9 min de narração (≈ 860 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe a consistência **por tipo de dado** (a vitrine pode atrasar, o saldo não), separando a leitura que decide (lê a fonte da verdade) da leitura que exibe (pode ler uma cópia). |
| Pré-requisito | Aula 11.2 (réplicas e atraso) · Aula 6.6 (cache) · Aula 12.3 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V03` [24:30–26:00] (o Pix gasto duas vezes; a decisão lê a fonte da verdade) · E1, vídeo `E1:V28` [09:31–12:00] (saldo velho numa réplica), [18:30–21:00] (curtidas podem atrasar), [40:01–41:00] (consistência escolhida por operação) · E1, vídeo `E1:V04` [27:31–28:30] (produto novo aparece segundos depois) · E1, vídeo `E1:V33` [28:30–29:30] (saldo não vai para o cache) · DDIA cap. 5 (ler o que escreveu, leituras monotônicas; rastrear o momento da escrita, como a posição no WAL/LSN, e ler de réplica que já alcançou) e cap. 9 (linearizabilidade) · caixa de ferramentas do estudo privado, item "decisão lê a fonte; perder cópia piora a UX, nunca o invariante" (síntese nossa) |
| Precisão ensinada (⚠) | "consistência" aqui é a das cópias (linearizabilidade e suas versões fracas), não o "C" do ACID; eventual é uma consistência fraca **com** promessa de convergência, sem prazo; entre forte e eventual existem garantias do meio (ler o que eu escrevi, leituras monotônicas) |
| Aplicação de referência | vitrine de e-commerce (pode atrasar) × saldo de conta (não pode) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a decisão como escrita condicional na fonte; o teste "se a cópia sumir agora" (perder cópia piora a experiência, nunca quebra a regra); bloco novo "Com a IA"; teste 1 vira cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (conta taxa × janela, pela pior janela), A2 (medir o atraso no Postgres e ler o que eu escrevi pela posição no log), A3 (leitura forte por operação: Postgres, DynamoDB, Cassandra), A4 (escrita condicional em SQL); glossário + 2 termos; ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o Pix que podia ser gasto duas vezes (≈ 40 s)

**TELA:** a peça **Banco de dados** principal com "saldo R$ 1.000" e uma réplica tracejada ao lado, ainda com "R$ 1.000", ligadas por uma linha de **Rede** com um cronômetro de atraso. Um Pix de R$ 1.000 é gravado na principal (vira "R$ 0"). Antes de a cópia chegar à réplica, um segundo Pix de R$ 1.000 consulta a réplica, vê "R$ 1.000" e é aprovado. Alerta.

**NARRAÇÃO:**
Uma pessoa tem mil reais na conta e faz um Pix de mil reais. A conta principal registra: saldo zero.
Mas o saldo também é copiado para outros lugares: uma réplica do banco, um cache, uma tabela de leitura. A cópia leva alguns milissegundos para chegar.
Se o segundo Pix for aprovado olhando para uma dessas cópias, ele vê mil reais e passa. **O mesmo dinheiro foi gasto duas vezes.**
O problema não é existir cópia. É **uma decisão ler a cópia**.

### 2. Forte, fraca e eventual (≈ 1 min 15 s)

**TELA:** três cartões lado a lado (padrão P7).
- "Forte": uma linha do tempo em que, logo depois do ✓ da escrita, todas as leituras mostram o valor novo.
- "Fraca": leituras que às vezes mostram o novo, às vezes o velho, sem promessa.
- "Eventual": leituras velhas por um tempo e, depois, todas iguais; um rótulo "converge, sem prazo".
Embaixo, um quarto cartão menor: "do meio: ler o que eu escrevi · nunca voltar no tempo".

**NARRAÇÃO:**
Quando um dado tem cópias, existe uma pergunta: **quem lê depois de uma escrita vê o valor novo?**
**Consistência forte** responde sim, sempre. Depois que a escrita foi confirmada, qualquer leitura, de qualquer pessoa, vê o valor novo. É como se existisse uma cópia só. O nome técnico é linearizabilidade.
**Consistência fraca** é o contrário: nenhuma promessa de que você vê a última escrita.
**Consistência eventual** é a fraca mais comum, com uma promessa a mais: se as escritas pararem, as cópias **acabam ficando iguais**. Só não diz quando. Normalmente são milissegundos. Às vezes, numa falha, são minutos.
E existem garantias do meio, que você já viu na aula de réplicas. **Ler o que eu escrevi**: quem editou o próprio perfil vê a edição, mesmo que os outros ainda vejam a versão velha. E **nunca voltar no tempo**: quem viu o comentário novo não deixa de vê-lo ao recarregar.
Atenção: essa consistência é a das cópias. Não é o "C" do ACID, que é a regra da aplicação.

### 3. Escolher por tipo de dado (≈ 1 min 30 s)

**TELA:** uma loja virtual dividida ao meio (padrão P7). À esquerda, "vitrine": produto novo, número de avaliações, "mais vendidos", cada um com a etiqueta "pode atrasar". À direita, "decisão": estoque no checkout, saldo, preço cobrado, cada um com a etiqueta "lê a fonte da verdade". No meio, uma linha: "telas leem cópias; decisões leem a fonte". Depois, o cartão "saldo" da direita se abre em dois jeitos de decidir: "lê a fonte → confere no código → debita", com a janela da aula 12.1 acesa em alerta; e "debite R$ 1.000 **se** o saldo for ≥ R$ 1.000", um comando só na fonte, com ✓.

**NARRAÇÃO:**
A escolha não é feita para o sistema inteiro. É feita **por tipo de dado e por tipo de leitura**.
Numa loja virtual, o vendedor cadastra um produto e ele aparece na vitrine dois segundos depois. Ninguém perde nada. O número de avaliações pode estar um pouco atrás. A lista de mais vendidos pode ser de cinco minutos atrás. Tudo isso é **leitura de exibição**: pode vir de uma cópia, de um cache, de uma réplica.
Agora o estoque na hora de fechar o pedido, o saldo antes de aprovar um Pix, o preço que vai ser cobrado. Isso é **leitura de decisão**: o sistema vai agir com base nela. Ela lê a **fonte da verdade**, o lugar onde a escrita é confirmada.
A regra cabe numa linha: **telas leem cópias, decisões leem a fonte.** O mesmo dado, o saldo, pode aparecer numa tela vindo de uma cópia e ser conferido na fonte na hora do Pix.
E ler a fonte ainda não fecha tudo. Se o Pix lê o saldo na fonte, confere no código e só depois debita, você voltou à corrida da aula um. A decisão mais segura nem é uma leitura: é uma **escrita condicional** na fonte. "Debite mil reais, se o saldo for pelo menos mil." A fonte confere e muda de uma vez.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a balança. Prato "forte": "mais espera, mais carga na fonte, para de responder se a fonte não está acessível". Prato "eventual": "rápido e sempre de pé, mas pode mostrar o passado".

**NARRAÇÃO:**
A troca: consistência forte custa espera e concentra carga na fonte da verdade. E, se a fonte ficar inacessível, a leitura forte prefere não responder a responder errado.
A eventual é rápida e continua de pé, mas pode mostrar o passado. Para uma vitrine, é um ótimo negócio. Para um saldo na hora de pagar, não é.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** a peça **Cache** com três critérios marcados: "muito lido ✓", "muda pouco ✓", "pode atrasar ✓". Um cartão "saldo" tenta entrar no Cache e é barrado. Depois, uma consulta de banco genérica com um interruptor "leitura forte: sim / não" por operação. Por fim, a Ana edita o perfil e, por "alguns segundos" (anel de contagem regressiva, padrão P21), as leituras dela vão à fonte; as dos outros seguem na réplica tracejada. No último quadro, a peça Cache se apaga e dois rótulos aparecem: "a tela ficou mais lenta ✓ aceitável" e "vendeu sem estoque ✗ o cache estava decidindo".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: antes de colocar um dado em cache ou numa réplica, faça três perguntas. Ele é muito lido? Muda pouco? **Pode estar atrasado?** Se a terceira resposta for não, como no saldo, ele não vai para a cópia que decide.
Outro conselho: vários bancos deixam escolher a consistência **por operação**. A mesma tabela pode ter a leitura do saldo forte e a leitura do histórico eventual. Saber pedir isso é uma das ferramentas mais baratas que você tem.
E um truque simples para a garantia do meio: depois que alguém edita o próprio perfil, durante alguns segundos as leituras **dessa pessoa** vão para a fonte. Os outros continuam lendo a cópia. Ela vê a própria edição, e a fonte quase não sente. A versão mais precisa do truque: guarde o ponto do registro em que a escrita entrou e leia de uma réplica que já chegou até ele.
Por fim, um teste rápido para qualquer cópia do seu sistema: **se ela sumir agora, o que acontece?** Se a resposta é "a tela fica mais lenta", está certo. Se é "o sistema vende sem estoque" ou "aprova sem saldo", aquela cópia está decidindo. Perder uma cópia pode piorar a experiência, nunca quebrar uma regra do negócio.

### 6. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "ache as leituras de cache, réplica ou tabela de leitura usadas antes de um `if` que cobra, libera ou aprova". Ao lado, um cartão "confira", com dois itens: "saldo ou estoque em cache com prazo, conferido antes de cobrar? ✗" e "todas as leituras mandadas para a réplica por uma configuração geral, inclusive a do checkout? ✗".

**NARRAÇÃO:**
Com a IA, peça para ela achar as leituras de cópia que acontecem antes de uma decisão. E confira dois erros comuns quando o pedido é "deixe isto mais rápido".
Primeiro, pôr o saldo ou o estoque num cache com prazo e conferir o cache antes de cobrar. Fica rápido e vende o que não existe.
Segundo, uma configuração que manda **todas** as leituras para a réplica, de uma vez. Ela é útil, mas leva junto a leitura de decisão do checkout. A separação precisa ser por leitura, não por sistema.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha a consistência por tipo de dado e por tipo de leitura. Telas leem cópias; decisões leem a fonte da verdade.
Na próxima aula: o teorema CAP, contado do jeito certo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Para acelerar o checkout, alguém pôs o estoque num cache de 30 segundos, e o checkout confere o cache antes de vender. O que pode acontecer, e como reorganizar? *(→ §3, §5, A1, A4)*
2. Classifique como "exibição" ou "decisão": (a) o estoque mostrado na página do produto; (b) o estoque conferido ao fechar o pedido; (c) o saldo no topo do app; (d) o saldo antes de aprovar um Pix. *(→ §3)*
3. Uma pessoa edita o nome no perfil, recarrega e vê o nome antigo. Que garantia do meio resolveria isso? *(→ §2, §5, A2)*

<details><summary>Respostas</summary>

1. Durante a janela do cache, o checkout pode vender itens que já acabaram: o cache está decidindo. A página do produto pode continuar lendo o cache (exibição); o checkout decide na fonte, de preferência com uma escrita condicional ("baixe 1 se houver pelo menos 1"). Se o cache sumir, a tela fica mais lenta, mas a regra continua de pé (§3, §5; com 30 s de cache, a conta do estrago está em A1; o comando, em A4).
2. (a) exibição; (b) decisão; (c) exibição; (d) decisão (§3: telas leem cópias, decisões leem a fonte).
3. "Ler o que eu escrevi" (*read-your-writes*): quem escreveu passa a ler da fonte, ou de uma cópia que já recebeu a sua escrita (§2, §5; como conferir pela posição no log, A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Liste dez dados do projeto-espinha (ou da loja do aluno). Para cada um, escreva: **quanto tempo ele pode atrasar** sem prejuízo (zero, segundos, minutos, horas).
2. Para os que têm "zero", ache no código **onde a decisão lê esse dado**. Ela lê a fonte da verdade ou uma cópia (cache, réplica, tabela de leitura)?
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para procurar no seu código leituras de cache ou de réplica usadas antes de um `if` que decide algo (cobrar, liberar, aprovar). Confira cada resultado à mão.

## Frase-resumo

> **Escolha a consistência por tipo de dado e por tipo de leitura: telas leem cópias, decisões leem a fonte da verdade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Consistência forte (linearizabilidade) | depois de uma escrita confirmada, toda leitura vê o valor novo, como se houvesse uma cópia só |
| Consistência fraca | nenhuma promessa de que a leitura vê a última escrita |
| Consistência eventual | fraca, com a promessa de que as cópias ficam iguais se as escritas pararem, sem prazo |
| Ler o que eu escrevi (*read-your-writes*) | quem escreveu sempre vê a própria escrita |
| Leituras monotônicas | quem já viu um valor novo não volta a ver um mais velho |
| Fonte da verdade | o lugar onde a escrita é confirmada; as outras cópias derivam dele |
| Leitura de decisão × leitura de exibição | a que o sistema usa para agir × a que só mostra algo na tela |
| Escrita condicional | um comando só que confere e muda na fonte ("debite se o saldo for pelo menos X"); a forma mais segura de uma decisão |
| Posição no log (LSN) | número que o Postgres dá a cada ponto do registro de escritas; serve para saber se uma réplica já recebeu uma escrita |
| Leitura forte por operação | pedir, numa consulta específica, a leitura que vê a última escrita, deixando as outras eventuais |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional. Não entra no vídeo, mas é conteúdo da aula: o banco de perguntas pode apontar para estes itens.

**A1 · Quanto custa uma decisão que lê uma cópia: taxa × janela.**
O estrago de uma decisão tomada sobre uma cópia velha tem uma conta simples: **quantas decisões por segundo** leem aquela cópia, vezes **quantos segundos** ela pode ficar atrasada.
- O estoque está num cache com prazo de 30 segundos, e o checkout confere o cache. O produto esgota. Até o cache expirar, o checkout continua vendo "tem estoque". Se chegam 3 tentativas de compra por segundo, no pior caso são 3 × 30 = **90 vendas de um produto que já acabou**.
- Uma réplica costuma estar 50 milissegundos atrás. Num dia de falha, o atraso sobe para 2 minutos (120 segundos). Se 10 decisões por segundo leem essa réplica, são até 10 × 120 = **1.200 decisões** tomadas com dado velho naquele intervalo.

A lição: a conta usa a **pior** janela, não a média. "Normalmente são milissegundos" não protege nada no dia em que são minutos. É por isso que a decisão lê a fonte.

**A2 · Como medir o atraso de uma réplica e ler o que eu escrevi (Postgres).**
A aula 11.2 mostrou a ideia; aqui está onde olhar.
- **Na principal**: `SELECT application_name, replay_lag FROM pg_stat_replication;` Cada linha é uma réplica, e `replay_lag` é quanto tempo ela está atrás para **mostrar** o dado (por exemplo, `00:00:00.04` = 40 ms).
- **Na réplica**: `SELECT now() - pg_last_xact_replay_timestamp() AS atraso;` Cuidado: se a principal ficar sem escritas, esse número cresce mesmo com a réplica em dia, porque mede o tempo desde a última transação aplicada.
- **Ler o que eu escrevi pela posição no log.** Logo depois de escrever, o app pergunta à principal `SELECT pg_current_wal_lsn();` e guarda o resultado (algo como `0/3A0F128`) junto da sessão do usuário. Antes de ler numa réplica, pergunta a ela `SELECT pg_last_wal_replay_lsn() >= '0/3A0F128';` Se vier `true`, a réplica já tem a escrita e pode responder. Se vier `false`, a leitura vai para outra réplica ou para a principal.

O atraso precisa de alarme (aula 11.2 §5): uma réplica muito atrás sai do rodízio de leitura.

**A3 · Como pedir leitura forte numa operação só.**
"Vários bancos deixam escolher a consistência por operação" (§5). Três formas comuns:
- **Postgres com réplicas**: a escolha é a conexão. A leitura de decisão usa a conexão da principal; as telas usam a de leitura (aula 11.2 §7).
- **DynamoDB (AWS)**: a leitura é eventual por padrão; `ConsistentRead: true` na consulta pede a leitura forte, e ela consome o dobro da capacidade de leitura da eventual.
- **Cassandra**: o nível de consistência é escolhido por consulta, de `ONE` a `QUORUM` e `ALL` (aula 11.4 §4).

Por isso o saldo e o histórico podem morar na mesma tabela com leituras diferentes: o saldo antes do Pix pede a leitura forte; o extrato do mês aceita a eventual e sai mais barato.

**A4 · A decisão como escrita condicional, em SQL.**
"Debite mil reais, se o saldo for pelo menos mil" (§3) fica assim: `UPDATE contas SET saldo = saldo - 1000 WHERE id = 7 AND saldo >= 1000;`. A resposta `UPDATE 1` aprova; `UPDATE 0` recusa por saldo insuficiente, como o estoque da aula 12.1 (§4 e A2 de lá). Um `CHECK (saldo >= 0)` fica como segunda barreira. Repare que este comando nem precisa de uma leitura antes: a fonte confere e muda de uma vez, e nenhuma cópia participa da decisão.
