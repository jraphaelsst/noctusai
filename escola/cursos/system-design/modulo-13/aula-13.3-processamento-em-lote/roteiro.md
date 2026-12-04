# Aula 13.3 — Processamento em lote

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~3,6 min de narração (≈ 622 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando processar depois, em volume: reconhece um job de lote (entrada limitada e imutável, saída derivada nova e inteira, vazão acima de latência, pode rodar de novo), entende a ideia de mapear, agrupar por chave e reduzir, e distingue o lote do trabalho assíncrono por pedido (fila). |
| Pré-requisito | Aulas 6.8 (trabalho assíncrono), 8.4 (OLTP vs análise), 13.1 e 13.2 |
| Fontes (internas, não narradas) | **Lacuna do Renato (aula vazia no material dele, ver `../../MAPA-DE-NECESSIDADES.md` §1).** Núcleo: DDIA cap. 10 (lote; entradas imutáveis e saída substituída; tolerância a erro humano; MapReduce, ordenação e agrupamento por chave; fluxos de dados além do MapReduce) · Dean e Ghemawat, *MapReduce: Simplified Data Processing on Large Clusters* (OSDI, 2004) · documentação do Apache Spark (execução em memória entre etapas) · o que é público sobre a retrospectiva anual de um app de música (comunicados do próprio app; nenhuma afirmação sobre a tecnologia interna) · gancho de contraste: Renato Augusto, YouTube `9g7twJrXqoY` [32:15–33:45] (relatório pesado tirado da requisição para uma fila e um worker: trabalho assíncrono por pedido, que a aula separa do lote) · "Da prática" desta aula é **experiência nossa**, marcada como tal |
| Aplicação de referência | retrospectiva anual de um app de música (Spotify Wrapped), real · fechamento mensal de vendas de uma loja pequena, simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um celular genérico, em dezembro, mostra cartões "suas músicas do ano" (sem marca, sem capa real). Atrás dele, um calendário de doze meses se enche de pontos de dado, cada ponto uma escuta. Uma etiqueta: "centenas de milhões de pessoas, mesmo dia".

**NARRAÇÃO:**
Todo fim de ano, um app de música mostra a cada pessoa a retrospectiva dela: as músicas mais ouvidas, os artistas, os minutos. E isso aparece no mesmo dia para centenas de milhões de pessoas.
Ninguém faz essa conta na hora em que você abre o app. Ela foi feita antes, para todo mundo, de uma vez. Isso é **processamento em lote**.

### 2. O conceito: entrada limitada, saída nova (≈ 1 min 10 s)

**TELA:** a peça Processamento em lote (o caminhão) no centro. À esquerda, a entrada: um bloco "escutas do período", em tinta, com um cadeado "não muda durante o job". À direita, a saída: um bloco tracejado "retrospectiva de cada pessoa". Um relógio sobre o caminhão: "rodou às 02:00 · levou 3 h" (valores de exemplo). Depois, um ✗ aparece na saída, "erro no cálculo"; a saída inteira é jogada fora, o caminhão passa de novo e uma saída nova, correta, aparece.

**NARRAÇÃO:**
Um job de lote tem três marcas.
A entrada é **limitada**: um conjunto com começo e fim, como as escutas de um período. E ela não muda enquanto o job lê. As vendas de novembro, por exemplo, já não mudam em dezembro.
A saída é um **dado derivado novo**, inteiro: a retrospectiva de cada pessoa, o relatório do mês, um índice de busca refeito do zero.
E o que importa é a **vazão**, não a latência. Tanto faz se o job leva vinte minutos ou três horas, desde que termine antes de alguém precisar do resultado.
Daí vem a propriedade mais valiosa do lote: como a entrada não muda e a saída é substituída inteira, **dá para rodar de novo**. Achou um erro na conta? Corrige o código, roda outra vez, e a saída errada vai para o lixo. Ninguém precisa consertar linha por linha. Um erro humano no código vira um custo de máquina, não um desastre.

### 3. Como um volume enorme cabe: mapear, agrupar, reduzir (≈ 1 min)

**TELA:** três colunas animadas. Coluna 1, "mapear": vários workers (a peça Servidor (API) com a engrenagem) leem pedaços do arquivo de escutas e emitem pares "(pessoa, música)". Coluna 2, "agrupar por chave": os pares se reorganizam e todas as escutas de uma mesma pessoa vão para o mesmo worker. Coluna 3, "reduzir": cada worker conta e escreve o "top 5" de cada pessoa na saída tracejada.

**NARRAÇÃO:**
Quando a entrada não cabe numa máquina, o truque clássico tem três passos. Ele ficou famoso num artigo do Google de dois mil e quatro, com o nome MapReduce.
Primeiro, **mapear**: muitas máquinas leem pedaços da entrada ao mesmo tempo e transformam cada registro num par com uma chave. Aqui, a chave é a pessoa.
Depois, **agrupar por chave**: o sistema leva todos os pares da mesma pessoa para a mesma máquina.
Por fim, **reduzir**: cada máquina soma o que recebeu e escreve o resultado.
Ferramentas mais novas, como o Spark, fazem isso guardando mais coisa em memória entre os passos, em vez de gravar tudo em disco a cada etapa. Mas a ideia continua a mesma.

### 4. O que você abre mão: lote não é fila (≈ 50 s)

**TELA:** lado a lado de estados. À esquerda, "fila": um usuário pede "gerar relatório"; o pedido vira uma mensagem na peça Fila; um worker gera e avisa "pronto". À direita, "lote": às 02:00, o caminhão passa por **todos** os dados do mês e gera o fechamento de todas as lojas. Depois, sobre o lote, uma etiqueta: "a venda de hoje só aparece amanhã".

**NARRAÇÃO:**
Cuidado para não confundir lote com trabalho assíncrono. Se um usuário pede um relatório pesado, tirar o trabalho da requisição e mandar para uma fila é o certo. Mas é um trabalho por pedido, com alguém esperando a resposta.
Lote é outra coisa: um job agendado que passa por **todos** os dados de um período, sem ninguém esperando na frente.
O preço do lote é o atraso. O resultado só reflete o que existia quando ele rodou. A venda de hoje só entra no relatório de amanhã. E ele refaz trabalho: a cada rodada, lê tudo de novo, mesmo o que não mudou desde a última vez. Se a resposta perde valor com esse atraso, lote é a ferramenta errada. E isso é assunto da próxima aula.

### 5. Da prática (≈ 50 s)

**TELA:** o fechamento mensal de uma loja pequena (simulada). Uma consulta agendada lê a variante réplica da peça Banco de dados (cilindro tracejado), e não o banco principal. Ela grava numa tabela nova "vendas_2026_11_nova". Só no fim, num único passo, a tabela troca de nome para "vendas_2026_11" e a versão antiga sai. Um botão "rodar de novo o mês 11" refaz só aquele mês.

**NARRAÇÃO:**
Um conselho da nossa prática: o primeiro job de lote de quase todo sistema é um relatório, e ele não precisa de cluster nenhum. Começa como uma consulta agendada no próprio banco, de madrugada, gravando numa tabela de resumo.
Três cuidados fazem diferença. Rode contra uma réplica, ou fora do horário de pico, para não disputar recursos com quem está comprando. Grave numa tabela nova e troque o nome no final, em vez de atualizar a tabela antiga linha por linha: assim, um job que cai no meio não deixa meio relatório. E divida por período, para poder refazer só um mês.
Cluster e ferramenta de lote entram quando o volume, medido, não cabe mais numa máquina.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com o caminhão passando sob ela.

**NARRAÇÃO:**
Resumindo: lote é processar depois, em volume. Entrada limitada, saída derivada nova, e sempre dá para rodar de novo. Use quando o volume é grande e o atraso é aceitável.
Na próxima aula: o oposto, processar na hora em que acontece.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Quais são as três marcas de um job de lote?
2. Por que, num job de lote, um erro no cálculo é corrigido rodando de novo, e não consertando linha por linha?
3. Um usuário clica em "gerar meu relatório anual". Isso é lote ou trabalho assíncrono por fila? E o fechamento de todas as lojas à meia-noite?

<details><summary>Respostas</summary>

1. Entrada limitada (e que não muda durante o job), saída derivada nova e inteira, e foco em vazão, não em latência.
2. Porque a entrada não mudou e a saída é substituída inteira: basta corrigir o código e rodar outra vez; a saída errada é descartada.
3. O clique é trabalho assíncrono por pedido (vai para uma fila, um worker gera, alguém espera). O fechamento de todas as lojas é lote: agendado, passa por todos os dados do período, ninguém esperando na frente.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use uma loja pequena (a sua, a do seu projeto do curso ou uma inventada).

1. Escreva, em português, o fechamento mensal: o que entra (quais dados, de que período), o que sai (que tabela de resumo) e a que horas roda.
2. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para escrever a consulta SQL desse fechamento, gravando numa tabela nova e trocando o nome no fim. Antes de rodar, explique com as suas palavras cada parte da consulta.
3. Responda: se você descobrir um erro no cálculo de outubro, o que precisa fazer? Quanto tempo de máquina custa?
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
