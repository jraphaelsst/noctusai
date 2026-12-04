# Aula 8.4 — OLTP vs análise

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~3,5 min de narração (≈ 609 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o banco que opera (OLTP: muitas consultas pequenas) do banco que responde relatórios (análise: poucas consultas que varrem muito), sobe a escada de separação (réplica de leitura → armazém colunar alimentado em lote ou por CDC) e sabe que relatório lê cópia e decisão lê a fonte. |
| Pré-requisito | Aula 8.2 (wide-column ≠ colunar) · Aula 8.3 (log e CDC) |
| Fontes (internas, não narradas) | DDIA cap. 3 (OLTP × OLAP; data warehouse; ETL; esquema estrela; armazenamento orientado a colunas e compressão) · documentação do PostgreSQL (réplica de leitura / hot standby) · Renato Augusto, YouTube `8Z8JAtEEan0` [12:01–13:30] (o painel de BI que trava o banco do e-commerce; réplica de leitura não é CQRS) |
| Aplicação de referência | iFood: o pedido (operação) × o relatório do restaurante e o painel da diretoria (análise), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o painel que parou os pedidos (≈ 30 s)

**TELA:** sexta, 20h. A peça **Banco de dados** do app de delivery recebe pedidos em fila contínua. Uma janela de painel se abre no canto: "faturamento por cidade e categoria · últimos 90 dias · por semana · comparado ao ano anterior". Um cronômetro começa a contar sobre o banco: 5 s, 30 s, 2 min (valores de exemplo). A fila de pedidos para; os pontos de dado se amontoam.

**NARRAÇÃO:**
Sexta-feira, oito da noite, pico do delivery. Alguém da diretoria abre um painel: faturamento por cidade e por categoria, nos últimos noventa dias, semana a semana, comparado ao ano anterior.
A consulta é enorme. Ela ocupa o banco por minutos. E, enquanto isso, os pedidos que chegam ficam esperando.
Ninguém fez nada errado de propósito. O problema é que **duas cargas muito diferentes estão no mesmo banco**.

### 2. O conceito: duas cargas (≈ 1 min)

**TELA:** dois cartões de altura diferente (P10). Cartão "operação (OLTP)": muitas setas finas, cada uma buscando uma linha pela chave: "pedido 81234", "cliente 552"; rótulos "milhares por segundo", "poucas linhas", "milissegundos". Cartão "análise": uma seta grossa varrendo milhões de linhas, mas acendendo só duas colunas ("cidade", "valor"); rótulos "poucas consultas", "milhões de linhas", "segundos ou minutos".

**NARRAÇÃO:**
A carga de **operação** tem um nome técnico: **OLTP**, processamento de transações online. São milhares de consultas pequenas por segundo: crie este pedido, mostre este cliente, atualize este status. Cada uma toca poucas linhas, pela chave, e precisa responder em milissegundos.
A carga de **análise** é o oposto. São poucas consultas, mas cada uma varre milhões de linhas para somar, agrupar e comparar. E, de cada linha, ela quase sempre usa poucas colunas: a cidade, a data, o valor.
No delivery, as duas aparecem lado a lado. O cliente que faz o pedido e acompanha a entrega gera operação. O restaurante que abre o relatório "quanto vendi de cada prato, semana a semana" gera análise. E a diretoria, com o painel da abertura, também.
Um banco feito para a primeira carga sofre com a segunda. E, quando as duas dividem a mesma máquina, quem perde é o cliente esperando o pedido.

### 3. A escada da separação (≈ 1 min 30 s)

**TELA:** padrão de escada (P19). Degrau 1: ao lado da peça **Banco de dados**, uma **réplica** (contorno tracejado) recebe as consultas do painel; o primário fica livre. Degrau 2: os dados saem do banco pela peça **Processamento em lote** ("toda noite") ou por uma linha de CDC, e chegam a uma peça **Banco de dados** com o rótulo "armazém analítico". Dentro dele, a mesma tabela aparece guardada em colunas: a coluna "cidade" inteira junta, a coluna "valor" inteira junta, e só essas duas acendem na consulta. Um rótulo: "colunar: lê só as colunas que usa; comprime muito".

**NARRAÇÃO:**
A solução é separar, e existe uma escada para isso.
**Primeiro degrau: uma réplica de leitura** só para relatórios. O banco principal copia tudo para outra máquina, e o painel consulta a cópia. É barato e resolve muita coisa. Mas a réplica guarda o dado do mesmo jeito que o banco de operação, linha por linha. A consulta grande continua lenta, só que agora não atrapalha os pedidos.
**Segundo degrau: um armazém analítico**, o *data warehouse*. Os dados saem do banco de operação, de hora em hora ou toda noite, num processo chamado **ETL**: extrair, transformar e carregar. Ou chegam quase em tempo real, por CDC, lendo o log do banco.
E o armazém guarda tudo de outro jeito: **por coluna**. Todos os valores da coluna "cidade" ficam juntos, todos os valores de "valor" ficam juntos. A consulta lê só as colunas que usa, e valores parecidos lado a lado se comprimem muito bem. É isso que faz uma soma sobre um bilhão de linhas responder em segundos.
Lembra do cuidado da aula oito ponto dois? Esse aqui é o **colunar** de verdade: BigQuery, Redshift, ClickHouse, Snowflake. O Cassandra, que é wide-column, não é colunar.

### 4. O que você abre mão (≈ 40 s)

**TELA:** o painel da diretoria ganha um relógio pequeno: "dados até ontem, 23h59" (valor de exemplo). Ao lado, uma regra em destaque: "relatório lê a cópia · decisão lê a fonte".

**NARRAÇÃO:**
A troca é o atraso. O relatório passa a mostrar o dado de ontem, ou de alguns minutos atrás. Para a diretoria, quase sempre serve.
Para uma decisão do sistema, não serve. Liberar um pagamento, conferir um estoque, aceitar um pedido: isso lê a fonte da verdade, no banco de operação. **Relatório lê a cópia; decisão lê a fonte.**
E cada degrau é mais uma peça para operar: a réplica, o ETL, o armazém.

### 5. Da prática (≈ 45 s)

**TELA:** o painel da diretoria da abertura, agora ligado à réplica. O banco principal volta a receber pedidos sem fila. Um cartão pequeno: "réplica ≠ CQRS".

**NARRAÇÃO:**
Quem trabalha com isso já viu esse filme: o pessoal de negócio pede um painel, a consulta monstruosa roda no banco da aplicação, e a aplicação inteira trava.
O primeiro passo costuma ser o mais barato: uma réplica só para leitura e relatórios. O armazém entra quando o volume e a quantidade de relatórios pedirem.
E um detalhe de nome: separar leitura em réplica **não** é o padrão chamado CQRS. O CQRS separa os modelos de leitura e de escrita, e tem uma aula própria mais adiante no curso.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: operação faz muitas consultas pequenas; análise faz poucas consultas que varrem muito. Separe as duas, e lembre: relatório lê a cópia, decisão lê a fonte.
Na próxima aula: como escolher um banco.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Classifique como operação (OLTP) ou análise: (a) mostrar o pedido 81234; (b) faturamento por cidade nos últimos 90 dias; (c) marcar o pedido como entregue.
2. Por que um banco colunar responde a "soma de todos os valores por cidade" mais rápido do que um banco que guarda por linha?
3. O sistema precisa decidir se ainda há estoque antes de aceitar uma compra. Ele pode ler essa informação do armazém analítico? Por quê?

<details><summary>Respostas</summary>

1. (a) operação; (b) análise; (c) operação.
2. Porque ele lê só as colunas usadas (cidade e valor), em vez de linhas inteiras, e valores parecidos guardados juntos se comprimem muito, então há bem menos dado para ler.
3. Não. O armazém é uma cópia atrasada. Decisão lê a fonte da verdade, no banco de operação.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. No seu projeto (ou num app que você conhece), liste três consultas de operação e duas de análise.
2. Para cada consulta de análise, diga onde ela deveria rodar hoje: no banco principal, numa réplica ou num armazém. Justifique com um número de exemplo (linhas varridas, frequência).
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever uma consulta de relatório para o seu projeto e para explicar o plano dela com `EXPLAIN`. Antes de aceitar, responda: quantas linhas ela varre, e ela leria a fonte da verdade para tomar alguma decisão? Se sim, o desenho está errado.

## Frase-resumo

> **Operação faz muitas consultas pequenas; análise faz poucas consultas que varrem muito. Separe as duas: relatório lê a cópia, decisão lê a fonte.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| OLTP | processamento de transações online (*online transaction processing*): muitas consultas pequenas, pela chave, em milissegundos |
| Análise (OLAP) | poucas consultas que varrem e agregam muitas linhas para relatórios |
| Réplica de leitura | cópia do banco principal numa outra máquina, usada só para leituras |
| Armazém analítico (*data warehouse*) | banco separado, organizado para relatórios e análises |
| ETL | extrair, transformar e carregar: o processo que leva dados da operação para o armazém |
| Banco colunar | guarda cada coluna junta, para ler só as colunas usadas e comprimir bem (ex.: BigQuery, ClickHouse) |
| Fonte da verdade | o lugar onde mora o dado original, que as decisões consultam |
