# Aula 12.4 — Consistência forte, fraca e eventual

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~9,7 min de narração (≈ 1691 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe a consistência **por tipo de dado** (a vitrine pode atrasar, o saldo não), separando a leitura que decide (lê a fonte da verdade) da leitura que exibe (pode ler uma cópia). |
| Pré-requisito | Aula 11.2 (réplicas e atraso) · Aula 6.6 (cache) · Aula 12.3 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V03` [24:30–26:00] (o Pix gasto duas vezes; a decisão lê a fonte da verdade) · E1, vídeo `E1:V28` [09:31–12:00] (saldo velho numa réplica), [18:30–21:00] (curtidas podem atrasar), [40:01–41:00] (consistência escolhida por operação) · E1, vídeo `E1:V04` [27:31–28:30] (produto novo aparece segundos depois) · E1, vídeo `E1:V33` [28:30–29:30] (saldo não vai para o cache) · DDIA cap. 5 (ler o que escreveu, leituras monotônicas; rastrear o momento da escrita, como a posição no WAL/LSN, e ler de réplica que já alcançou) e cap. 9 (linearizabilidade) · caixa de ferramentas do estudo privado, item "decisão lê a fonte; perder cópia piora a UX, nunca o invariante" (síntese nossa) · **Checagem de fatos 2026-12-15:** DynamoDB: leitura forte de até 4 KB = 1 unidade de leitura; eventual = meia unidade (o dobro confirmado); eventual é o padrão: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html (lido 2026-12-15) |
| Precisão ensinada (⚠) | "consistência" aqui é a das cópias (linearizabilidade e suas versões fracas), não o "C" do ACID; eventual é uma consistência fraca **com** promessa de convergência, sem prazo; entre forte e eventual existem garantias do meio (ler o que eu escrevi, leituras monotônicas) |
| Aplicação de referência | vitrine de e-commerce (pode atrasar) × saldo de conta (não pode) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a decisão como escrita condicional na fonte; o teste "se a cópia sumir agora" (perder cópia piora a experiência, nunca quebra a regra); bloco novo "Com a IA"; teste 1 vira cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (conta taxa × janela, pela pior janela), A2 (medir o atraso no Postgres e ler o que eu escrevi pela posição no log), A3 (leitura forte por operação: Postgres, DynamoDB, Cassandra), A4 (escrita condicional em SQL); glossário + 2 termos; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 6. Aprofundando (≈ 3 min 20 s)

**TELA:** o título "Aprofundando" e os quatro rótulos que vêm a seguir: A1 taxa × janela · A2 medir o atraso da réplica · A3 leitura forte numa operação só · A4 a decisão como escrita condicional.

**NARRAÇÃO:**
Até aqui, o básico. Agora, quatro coisas para o dia a dia: a conta do estrago de ler uma cópia velha, como medir o atraso de uma réplica, como pedir leitura forte numa operação só e como escrever a decisão direto na fonte.

#### A1 — Quanto custa uma decisão que lê uma cópia: taxa × janela

**TELA:** a fórmula "estrago ≈ decisões por segundo que leem a cópia × segundos de atraso (no pior caso)". Dois cartões:
1. "estoque num cache de 30 s": o produto esgota, o cache segue dizendo "tem estoque"; "3 compras/s × 30 s = **90 vendas** de um produto que acabou", em alerta.
2. "réplica": "normal: 50 ms atrás" (barra curta) · "dia de falha: 2 min = 120 s" (barra longa); "10 decisões/s × 120 s = **1.200 decisões** com dado velho".
Embaixo: "a conta usa a **pior** janela, não a média" → "a decisão lê a fonte".

**NARRAÇÃO:**
O estrago de uma decisão tomada sobre uma cópia velha tem uma conta simples: quantas decisões por segundo leem aquela cópia, vezes quantos segundos ela pode ficar atrasada.
Primeiro exemplo. O estoque está num cache com prazo de trinta segundos, e o checkout confere o cache. O produto esgota. Até o cache expirar, o checkout continua vendo "tem estoque". Se chegam três tentativas de compra por segundo, no pior caso são três vezes trinta: noventa vendas de um produto que já acabou.
Segundo exemplo. Uma réplica costuma estar cinquenta milissegundos atrás. Num dia de falha, o atraso sobe para dois minutos, cento e vinte segundos. Se dez decisões por segundo leem essa réplica, são até mil e duzentas decisões tomadas com dado velho naquele intervalo.
A lição: a conta usa a **pior** janela, não a média. "Normalmente são milissegundos" não protege nada no dia em que são minutos. É por isso que a decisão lê a fonte.

#### A2 — Como medir o atraso de uma réplica e ler o que eu escrevi (Postgres)

**TELA:** dois terminais, "principal" e "réplica".
- Principal: `SELECT application_name, replay_lag FROM pg_stat_replication;` → uma linha por réplica; `replay_lag = 00:00:00.04` (40 ms).
- Réplica: `SELECT now() - pg_last_xact_replay_timestamp() AS atraso;` com uma etiqueta de cuidado: "principal sem escritas → o número cresce mesmo com a réplica em dia".
Depois, "ler o que eu escrevi pela posição no log", em três passos ligados por setas: (1) após a escrita, na principal: `SELECT pg_current_wal_lsn();` → `0/3A0F128`, guardado na sessão do usuário; (2) antes de ler, na réplica: `SELECT pg_last_wal_replay_lsn() >= '0/3A0F128';`; (3) `true` → a réplica responde · `false` → outra réplica ou a principal.
No canto: "atraso com alarme (aula 11.2 §5): réplica muito atrás sai do rodízio".

**NARRAÇÃO:**
A aula onze ponto dois mostrou a ideia. Aqui está onde olhar, no Postgres.
Na principal, uma consulta lista as réplicas, e a coluna de atraso diz quanto tempo cada uma está atrás para **mostrar** o dado. Quarenta milissegundos, por exemplo.
Na réplica, outra consulta mede o tempo desde a última transação que ela aplicou. Cuidado com esse número: se a principal ficar sem escritas, ele cresce mesmo com a réplica em dia, porque não chegou nada novo para aplicar.
E para ler o que o próprio usuário acabou de escrever, use a **posição no log**. Logo depois de escrever, o app pergunta à principal em que posição do log ela está, e guarda essa posição junto da sessão do usuário. Antes de ler numa réplica, pergunta a ela: você já aplicou até essa posição? Se a resposta for sim, a réplica já tem a escrita e pode responder. Se for não, a leitura vai para outra réplica ou para a principal.
E o atraso precisa de alarme: uma réplica muito atrás sai do rodízio de leitura.

#### A3 — Como pedir leitura forte numa operação só

**TELA:** três cartões, um por banco:
1. "Postgres com réplicas": duas tomadas, "conexão da principal → decisão" e "conexão de leitura → telas" (aula 11.2 §7).
2. "DynamoDB (AWS)": "eventual por padrão" · `ConsistentRead: true` → leitura forte · "custa o dobro da capacidade de leitura".
3. "Cassandra": um seletor por consulta: `ONE` → `QUORUM` → `ALL` (aula 11.4 §4).
Embaixo, uma única tabela "conta" com duas setas: "saldo antes do Pix → leitura forte" e "extrato do mês → eventual, mais barato".

**NARRAÇÃO:**
Vários bancos deixam escolher a consistência por operação. Três formas comuns.
No Postgres com réplicas, a escolha é a conexão. A leitura de decisão usa a conexão da principal, e as telas usam a de leitura.
No DynamoDB, da AWS, a leitura é eventual por padrão. Uma opção na consulta pede a leitura forte, e ela custa o dobro da capacidade de leitura da eventual.
No Cassandra, você escolhe o nível de consistência em cada consulta: de uma réplica só até a maioria, ou todas.
Por isso o saldo e o histórico podem morar na mesma tabela com leituras diferentes. O saldo antes do Pix pede a leitura forte. O extrato do mês aceita a eventual, e sai mais barato.

#### A4 — A decisão como escrita condicional, em SQL

**TELA:** o comando `UPDATE contas SET saldo = saldo - 1000 WHERE id = 7 AND saldo >= 1000;` com duas respostas: `UPDATE 1` → "aprovado" (verde) · `UPDATE 0` → "saldo insuficiente". Embaixo, `CHECK (saldo >= 0)` com o rótulo "segunda barreira" (como o estoque da aula 12.1). Por último, as réplicas desenhadas em cinza, fora da seta: "nenhuma cópia participa da decisão".

**NARRAÇÃO:**
Por último, a decisão escrita direto na fonte. "Debite mil reais, se o saldo for pelo menos mil" vira um comando só: diminua o saldo em mil, **onde** o saldo ainda for maior ou igual a mil.
"UPDATE um" aprova. "UPDATE zero" recusa por saldo insuficiente, igual ao estoque da aula doze ponto um. E uma restrição "saldo nunca negativo" fica como segunda barreira.
Repare: esse comando nem precisa de uma leitura antes. A fonte confere e muda de uma vez, e nenhuma cópia participa da decisão.

### 7. Com a IA (≈ 1 min 55 s)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Neste checkout, quais leituras podem vir de um cache ou de uma réplica, e quais precisam ler a fonte?" Embaixo, uma resposta plausível em tabela: "vitrine do produto → cache" · "número de avaliações → réplica" · "estoque ao fechar o pedido → fonte" · "saldo antes do Pix → fonte". Ao lado, o cartão "confira": "telas leem cópias, decisões leem a fonte? ✓" · "'leia o saldo na fonte e depois debite'? (se aparecer, ✗: a corrida da aula 12.1)".

**NARRAÇÃO:**
Primeiro o básico. Mostre à IA o código do checkout e peça para ela separar as leituras: quais podem vir de um cache ou de uma réplica, e quais precisam ler a fonte.
Uma resposta boa separa a vitrine e o número de avaliações, que podem atrasar, do estoque e do saldo na hora de decidir, que leem a fonte.
Confira com a regra da aula: telas leem cópias, decisões leem a fonte. E confira mais um passo. Se ela disser "leia o saldo na fonte e depois debite", ainda é a corrida da aula um. A decisão mais segura é a escrita condicional, na fonte.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Deixe este checkout mais rápido. E escreva o débito do Pix em SQL." O código devolvido, com três trechos em alerta: "estoque e saldo em cache com prazo de 60 s, conferidos antes de cobrar" · "configuração: todas as leituras → réplica" · `SELECT saldo …;` → `if saldo >= 1000:` → `UPDATE contas SET saldo = saldo - 1000 WHERE id = 7;`. Três cartões "pegue na revisão": "decisão lendo cache? ✗ conta do A1: 3/s × 60 s = **180** vendas no pior caso" · "todas as leituras na réplica? ✗ separar por leitura (A3)" · "ler, conferir e debitar? ✗ `… AND saldo >= 1000`, `UPDATE 0` = saldo insuficiente (A4)". No canto, uma pergunta extra: "e o 'ler o que eu escrevi' do perfil? posição no log (A2)".

**NARRAÇÃO:**
Agora o aprofundando. Peça à IA para deixar o checkout mais rápido, e para escrever o débito do Pix em SQL.
Pedidos de "mais rápido" costumam trazer três erros típicos.
Um: pôr o saldo ou o estoque num cache com prazo e conferir o cache antes de cobrar. Faça a conta da parte A1: três compras por segundo, vezes sessenta segundos de cache, dá, no pior caso, cento e oitenta vendas de um produto que acabou. Fica rápido e vende o que não existe.
Dois: uma configuração que manda **todas** as leituras para a réplica, de uma vez. Ela é útil, mas leva junto a leitura de decisão do checkout. A separação precisa ser por leitura, como na parte A3, não por sistema.
Três: o débito escrito como ler o saldo, conferir no código e depois debitar. Peça a escrita condicional da parte A4: debite mil onde o saldo ainda for pelo menos mil, e trate o "UPDATE zero" como saldo insuficiente.
E, se ela sugerir réplicas para o perfil do usuário, pergunte como fica o "ler o que eu escrevi". A resposta boa fala da posição no log, da parte A2.

### 8. Fechamento (≈ 15 s)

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
