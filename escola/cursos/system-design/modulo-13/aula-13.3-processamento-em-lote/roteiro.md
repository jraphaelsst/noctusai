# Aula 13.3 — Processamento em lote

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~4,8 min de narração (≈ 842 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando processar depois, em volume: reconhece um job de lote (entrada limitada e imutável, saída derivada nova e inteira, vazão acima de latência, pode rodar de novo), entende a ideia de mapear, agrupar por chave e reduzir, distingue o lote do trabalho assíncrono por pedido (fila) e evita as três armadilhas clássicas: saída que só acrescenta (rodar de novo duplica), chave quente e o fuso do corte. |
| Pré-requisito | Aulas 6.8 (trabalho assíncrono), 8.4 (OLTP vs análise), 13.1 e 13.2 |
| Fontes (internas, não narradas) | **Lacuna do especialista (aula vazia no material dele, ver `../../MAPA-DE-NECESSIDADES.md` §1).** Núcleo: DDIA cap. 10 (lote; entradas imutáveis e saída substituída; tolerância a erro humano; MapReduce, ordenação e agrupamento por chave; fluxos de dados além do MapReduce) · Dean e Ghemawat, *MapReduce: Simplified Data Processing on Large Clusters* (OSDI, 2004) · documentação do Apache Spark (execução em memória entre etapas) · o que é público sobre a retrospectiva anual de um app de música (comunicados do próprio app; nenhuma afirmação sobre a tecnologia interna) · gancho de contraste: E1, vídeo `E1:V32` [32:15–33:45] (relatório pesado tirado da requisição para uma fila e um worker: trabalho assíncrono por pedido, que a aula separa do lote) · DDIA cap. 10 (desbalanceamento de chaves, *skew*, e saídas idempotentes) · "Da prática" desta aula é **experiência nossa**, marcada como tal |
| Aplicação de referência | retrospectiva anual de um app de música (Spotify Wrapped), real · fechamento mensal de vendas de uma loja pequena, simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (14 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 14 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (o fechamento em SQL com troca de nome, o fuso no código e no agendador, tempo do lote e chave quente, dividir a chave quente, medir antes de trocar de ferramenta), que ensina o "como fazer" pedido no exercício; ponteiros no teste; narração inalterada |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um celular genérico, em dezembro, mostra cartões "suas músicas do ano" (sem marca, sem capa real). Atrás dele, um calendário de doze meses se enche de pontos de dado, cada ponto uma escuta. Uma etiqueta: "centenas de milhões de pessoas, mesmo dia".

**NARRAÇÃO:**
Todo fim de ano, um app de música mostra a cada pessoa a retrospectiva dela: as músicas mais ouvidas, os artistas, os minutos. E isso aparece no mesmo dia para centenas de milhões de pessoas.
Ninguém faz essa conta na hora em que você abre o app. Ela foi feita antes, para todo mundo, de uma vez. Isso é **processamento em lote**.

### 2. O conceito: entrada limitada, saída nova (≈ 1 min 20 s)

**TELA:** a peça Processamento em lote (o caminhão) no centro. À esquerda, a entrada: um bloco "escutas do período", em tinta, com um cadeado "não muda durante o job". À direita, a saída: um bloco tracejado "retrospectiva de cada pessoa". Um relógio sobre o caminhão: "rodou às 02:00 · levou 3 h" (valores de exemplo). Depois, um ✗ aparece na saída, "erro no cálculo"; a saída inteira é jogada fora, o caminhão passa de novo e uma saída nova, correta, aparece. Por fim, uma variante com marca de falha: o caminhão passa duas vezes sobre uma saída que só "acrescenta linhas", e o total "R$ 84.000" vira "R$ 168.000" (valores de exemplo), com ✗ "contado em dobro".

**NARRAÇÃO:**
Um job de lote tem três marcas.
A entrada é **limitada**: um conjunto com começo e fim, como as escutas de um período. E ela não muda enquanto o job lê. As vendas de novembro, por exemplo, já não mudam em dezembro.
A saída é um **dado derivado novo**, inteiro: a retrospectiva de cada pessoa, o relatório do mês, um índice de busca refeito do zero.
E o que importa é a **vazão**, não a latência. Tanto faz se o job leva vinte minutos ou três horas, desde que termine antes de alguém precisar do resultado.
Daí vem a propriedade mais valiosa do lote: como a entrada não muda e a saída é substituída inteira, **dá para rodar de novo**. Achou um erro na conta? Corrige o código, roda outra vez, e a saída errada vai para o lixo. Ninguém precisa consertar linha por linha. Um erro humano no código vira um custo de máquina, não um desastre.
Mas isso só vale se a saída for **substituída**. Um job que apenas acrescenta linhas, rodado duas vezes, conta tudo em dobro. Rodar de novo com segurança é a idempotência, no lote.

### 3. Como um volume enorme cabe: mapear, agrupar, reduzir (≈ 1 min 15 s)

**TELA:** três colunas animadas. Coluna 1, "mapear": vários workers (a peça Servidor (API) com a engrenagem) leem pedaços do arquivo de escutas e emitem pares "(pessoa, música)". Coluna 2, "agrupar por chave": os pares se reorganizam e todas as escutas de uma mesma pessoa vão para o mesmo worker. Coluna 3, "reduzir": cada worker conta e escreve o "top 5" de cada pessoa na saída tracejada. Depois, a mesma cena agrupada por artista: um worker recebe uma pilha enorme, "artista mais ouvido do país", e ganha o halo de gargalo enquanto os outros já terminaram; etiqueta "chave quente".

**NARRAÇÃO:**
Quando a entrada não cabe numa máquina, o truque clássico tem três passos. Ele ficou famoso num artigo do Google de dois mil e quatro, com o nome MapReduce.
Primeiro, **mapear**: muitas máquinas leem pedaços da entrada ao mesmo tempo e transformam cada registro num par com uma chave. Aqui, a chave é a pessoa.
Depois, **agrupar por chave**: o sistema leva todos os pares da mesma pessoa para a mesma máquina.
Por fim, **reduzir**: cada máquina soma o que recebeu e escreve o resultado.
Ferramentas mais novas, como o Spark, fazem isso guardando mais coisa em memória entre os passos, em vez de gravar tudo em disco a cada etapa. Mas a ideia continua a mesma.
Um cuidado nesse passo de agrupar: a **chave quente**. Se você agrupa por artista, o artista mais ouvido do país manda uma pilha gigante para uma máquina só. As outras terminam em minutos, e o job inteiro espera aquela uma por horas. A saída é escolher outra chave ou dividir a chave quente em pedaços.

### 4. O que você abre mão: lote não é fila (≈ 50 s)

**TELA:** lado a lado de estados. À esquerda, "fila": um usuário pede "gerar relatório"; o pedido vira uma mensagem na peça Fila; um worker gera e avisa "pronto". À direita, "lote": às 02:00, o caminhão passa por **todos** os dados do mês e gera o fechamento de todas as lojas. Depois, sobre o lote, uma etiqueta: "a venda de hoje só aparece amanhã".

**NARRAÇÃO:**
Cuidado para não confundir lote com trabalho assíncrono. Se um usuário pede um relatório pesado, tirar o trabalho da requisição e mandar para uma fila é o certo. Mas é um trabalho por pedido, com alguém esperando a resposta.
Lote é outra coisa: um job agendado que passa por **todos** os dados de um período, sem ninguém esperando na frente.
O preço do lote é o atraso. O resultado só reflete o que existia quando ele rodou. A venda de hoje só entra no relatório de amanhã. E ele refaz trabalho: a cada rodada, lê tudo de novo, mesmo o que não mudou desde a última vez. Se a resposta perde valor com esse atraso, lote é a ferramenta errada. E isso é assunto da próxima aula.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** o fechamento mensal de uma loja pequena (simulada). Uma consulta agendada lê a variante réplica da peça Banco de dados (cilindro tracejado), e não o banco principal. Ela grava numa tabela nova "vendas_2026_11_nova". Só no fim, num único passo, a tabela troca de nome para "vendas_2026_11" e a versão antiga sai. Um botão "rodar de novo o mês 11" refaz só aquele mês. Por fim, um relógio duplo sobre uma venda de "31/10 · 22:30 em São Paulo"; ao lado, "01/11 · 01:30 em UTC"; a venda pula do cartão "outubro" para "novembro", com o halo de alerta.

**NARRAÇÃO:**
Um conselho da nossa prática: o primeiro job de lote de quase todo sistema é um relatório, e ele não precisa de cluster nenhum. Começa como uma consulta agendada no próprio banco, de madrugada, gravando numa tabela de resumo.
Três cuidados fazem diferença. Rode contra uma réplica, ou fora do horário de pico, para não disputar recursos com quem está comprando. Grave numa tabela nova e troque o nome no final, em vez de atualizar a tabela antiga linha por linha: assim, um job que cai no meio não deixa meio relatório. E divida por período, para poder refazer só um mês.
E defina o fuso do corte. Uma venda às dez e meia da noite de trinta e um de outubro, em São Paulo, já é primeiro de novembro no horário universal, o UTC, em que muitos bancos guardam as datas. Agrupe pela data em UTC, e três horas de vendas mudam de mês.
Cluster e ferramenta de lote entram quando o volume, medido, não cabe mais numa máquina.

### 6. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com o pedido: "escreva o fechamento mensal: lê a réplica, grava numa tabela nova, troca o nome no fim". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "só acrescenta linhas, sem apagar o mês antes? ✗" e "agrupa pela data em UTC? ✗".

**NARRAÇÃO:**
Com a IA, peça o job de fechamento com as três regras da prática: ler a réplica, gravar numa tabela nova, trocar o nome no fim. E confira duas coisas.
Primeiro, se rodar duas vezes dá o mesmo resultado. É comum a IA escrever uma inserção simples, que duplica o mês a cada nova execução.
Segundo, o fuso. Pergunte em que fuso a data foi agrupada. A resposta certa é o fuso do negócio, dito em voz alta no código.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com o caminhão passando sob ela.

**NARRAÇÃO:**
Resumindo: lote é processar depois, em volume. Entrada limitada, saída derivada nova, e sempre dá para rodar de novo. Use quando o volume é grande e o atraso é aceitável.
Na próxima aula: o oposto, processar na hora em que acontece.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O job que calcula a comissão dos vendedores caiu no meio e alguém o rodou de novo. Agora as comissões de outubro estão dobradas. O que faltou no desenho do job? (→ §2, A1)
2. A retrospectiva anual agrupa as escutas por artista, e o job, que levava uma hora, agora leva seis: quase todas as máquinas ficam paradas esperando uma. Qual é a causa provável e o que você muda? (→ §3, A4)
3. Um usuário clica em "gerar meu relatório anual". Isso é lote ou trabalho assíncrono por fila? E o fechamento de todas as lojas à meia-noite? (→ §4)

<details><summary>Respostas</summary>

1. A saída não era substituída: o job acrescentava linhas, então rodar duas vezes contou em dobro. O desenho certo grava o mês numa tabela nova (ou apaga o mês antes) e troca no fim; aí rodar de novo dá o mesmo resultado (§2; o SQL está em A1).
2. Uma chave quente: o artista mais ouvido manda uma pilha enorme para uma máquina só, e o job inteiro espera por ela. Escolha outra chave ou divida a chave quente em pedaços, somando os pedaços no fim (§3; a técnica está em A4).
3. O clique é trabalho assíncrono por pedido (vai para uma fila, um worker gera, alguém espera). O fechamento de todas as lojas é lote: agendado, passa por todos os dados do período, ninguém esperando na frente (§4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use uma loja pequena (a sua, a do seu projeto do curso ou uma inventada).

1. Escreva, em português, o fechamento mensal: o que entra (quais dados, de que período e em que fuso), o que sai (que tabela de resumo) e a que horas roda.
2. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para escrever a consulta SQL desse fechamento, gravando numa tabela nova e trocando o nome no fim. Antes de rodar, explique com as suas palavras cada parte da consulta (o modelo comentado está em A1 do "Para aprofundar"; o fuso, em A2).
3. Responda: se você descobrir um erro no cálculo de outubro, o que precisa fazer? Quanto tempo de máquina custa? Rode a consulta duas vezes seguidas e confira se o total de outubro ficou igual.
4. Bônus: desenhe as três colunas (mapear, agrupar, reduzir) para "quantos pedidos cada cliente fez no ano". Qual é a chave?

## Frase-resumo

> **Lote é processar depois, em volume: entrada limitada, saída derivada nova, e sempre dá para rodar de novo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Processamento em lote | job que processa de uma vez um conjunto limitado de dados e produz uma saída nova |
| Entrada limitada | conjunto de dados com começo e fim, que não muda enquanto o job lê |
| Vazão | quanto trabalho o sistema conclui por unidade de tempo |
| MapReduce | modelo em três passos: mapear em pares com chave, agrupar por chave, reduzir cada grupo |
| Chave (no lote) | o campo que decide quais registros são processados juntos |
| Rodar de novo | refazer o job com o código corrigido e descartar a saída antiga |
| Trabalho assíncrono por pedido | tarefa pesada de um usuário tirada da requisição e feita por um worker (aula 6.8) |
| Saída substituída | o job grava o resultado do período inteiro de novo, no lugar do antigo; rodar duas vezes dá o mesmo resultado |
| Chave quente | uma chave com muito mais registros que as outras, que sobrecarrega a máquina que a recebe |
| UTC | o horário universal de referência, em que muitos bancos guardam as datas; São Paulo fica três horas atrás |
| Dividir a chave quente (*salting*) | emitir a chave quente em vários pedaços ("artista 7 #0" … "#9") e somar os pedaços num passo final (A4) |
| `timestamptz` | tipo do PostgreSQL que guarda o instante (em UTC) e converte para o fuso pedido na leitura (A2) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura para depois do vídeo. Cada item ensina algo que o teste, o exercício e o banco de perguntas podem cobrar.

**A1 · O fechamento em SQL: tabela nova e troca de nome.** No PostgreSQL, mudar a estrutura (criar, renomear, apagar tabela) também entra numa transação. Então o "grava numa tabela nova e troca no fim" da §5 fica assim:
```sql
BEGIN;
CREATE TABLE vendas_2026_11_nova AS
  SELECT loja_id, sum(total) AS faturamento, count(*) AS pedidos
  FROM pedidos
  WHERE criado_em >= TIMESTAMPTZ '2026-11-01 00:00 America/Sao_Paulo'
    AND criado_em <  TIMESTAMPTZ '2026-12-01 00:00 America/Sao_Paulo'
  GROUP BY loja_id;
DROP TABLE IF EXISTS vendas_2026_11;
ALTER TABLE vendas_2026_11_nova RENAME TO vendas_2026_11;
COMMIT;
```
Leia por partes: o `CREATE TABLE … AS SELECT` calcula o mês inteiro numa tabela nova; o `DROP` e o `RENAME` trocam a velha pela nova; o `COMMIT` faz a troca valer de uma vez. Se o job cai antes do `COMMIT`, nada muda: a tabela antiga continua lá, inteira. Rodar duas vezes dá o mesmo resultado, porque cada rodada recalcula o mês todo e substitui.
Uma alternativa com o mesmo efeito, quando todos os meses ficam numa tabela só: `DELETE` das linhas do mês e `INSERT` do mês recalculado, **na mesma transação**. O que nunca pode acontecer é o `INSERT` sozinho.
Para conferir: rode duas vezes seguidas e compare `SELECT sum(faturamento) FROM vendas_2026_11;` depois de cada rodada. Os dois números têm de ser iguais.

**A2 · O fuso, escrito no código.** Repare no filtro acima: o começo e o fim do mês estão escritos **com o fuso do negócio** (`America/Sao_Paulo`). O banco guarda o instante (em UTC, no tipo `timestamptz`) e o filtro converte o corte para esse instante. Se, em vez disso, o código agrupar por `date(criado_em)` numa sessão em UTC, a venda das 22:30 de 31/10 em São Paulo (01:30 de 01/11 em UTC) cai em novembro.
Para agrupar por dia no fuso do negócio: `date(criado_em AT TIME ZONE 'America/Sao_Paulo')`. Use o nome da região, e não "−3": o nome carrega as regras do lugar. O Brasil teve horário de verão até 2019, quando ele foi extinto (Decreto 9.772/2019); quem refizer um relatório de 2018 com "−3 fixo" erra uma hora nos meses de verão.
O agendador também tem fuso: "rodar às 02:00" no relógio de um servidor em nuvem costuma querer dizer 02:00 UTC, que são 23:00 do dia anterior em São Paulo. Confira em que fuso o horário do agendamento foi escrito.

**A3 · Quanto tempo o lote leva, e por que a chave quente manda no tempo.** A conta de partida: `tempo ≈ volume ÷ (vazão de uma máquina × número de máquinas)`. Exemplo: 2 bilhões de escutas, cada máquina processa 50 mil por segundo, 40 máquinas: 2.000.000.000 ÷ (50.000 × 40) = 1.000 s, uns 17 minutos.
Só que a conta supõe que o trabalho se divide por igual. No passo de agrupar, cada máquina recebe as chaves que lhe cabem, e o job só termina quando **a última** máquina termina. Se uma chave tem 30% de todos os registros, a máquina dela processa 600 milhões sozinha: 600.000.000 ÷ 50.000 = 12.000 s, mais de 3 horas, enquanto as outras 39 acabam em poucos minutos. O tempo do job é o tempo da máquina mais carregada.

**A4 · Como dividir a chave quente.** A técnica tem nome em inglês, *salting* (salgar a chave). No mapear, em vez da chave "artista 7", emita "artista 7 #0", "artista 7 #1" … "artista 7 #9", escolhendo o número por um critério que espalhe (por exemplo, o resto do id da escuta por 10). Agora são dez chaves, em até dez máquinas. No fim, um segundo passo, pequeno, soma os dez pedaços de volta em "artista 7". Funciona para contas que se somam em partes (contagem, soma, máximo). Para "mediana do artista" não funciona direto, porque a mediana dos pedaços não é a mediana do todo.

**A5 · Medir antes de trocar de ferramenta.** "Cluster quando o volume, medido, não cabe numa máquina" (§5) pede três números: quanto tempo a consulta agendada leva hoje, quanto a entrada cresce por mês e qual é a janela disponível (por exemplo, das 02:00 às 06:00). Se o job leva 40 minutos e a entrada cresce 5% ao mês, ele ainda cabe na janela de 4 horas por bastante tempo. No PostgreSQL, `EXPLAIN ANALYZE` na consulta do fechamento mostra onde o tempo vai (a aula 3.4 ensinou a ler o plano); muitas vezes um índice ou uma tabela de resumo diária resolve antes de qualquer cluster.
