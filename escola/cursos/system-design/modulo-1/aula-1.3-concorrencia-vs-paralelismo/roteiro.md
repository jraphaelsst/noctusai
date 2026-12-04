# Aula 1.3 — Concorrência vs paralelismo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~3,6 min de narração (≈ 627 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno diferencia concorrência de paralelismo e reconhece onde cada um aparece num servidor: concorrência para esperar muitas coisas, paralelismo para calcular mais rápido. |
| Pré-requisito | Aula 1.2 |
| Fontes (internas, não narradas) | S3 L04 (tópico 8c; lacuna G5) · S3 insight I1-22 · conhecimento consolidado de sistemas operacionais e programação concorrente (núcleos, laço de eventos, condição de corrida, lei de Amdahl) · documentação do Node.js (laço de eventos) · relato público da equipe do WhatsApp (2012: mais de 2 milhões de conexões TCP simultâneas num servidor, com Erlang) |
| Aplicação de referência | WhatsApp (milhões de conexões abertas), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma cozinha desenhada em formas simples. Primeiro, um cozinheiro com quatro panelas no fogo, indo de uma para outra. Depois, quatro cozinheiros, cada um com a sua panela.

**NARRAÇÃO:**
Um cozinheiro sozinho prepara quatro pratos: põe a água para ferver, corta a cebola enquanto espera, mexe o molho, volta para a massa.
Quatro cozinheiros preparam quatro pratos, cada um no seu.
Nos dois casos, os pratos ficam prontos "ao mesmo tempo". Mas são duas coisas diferentes, e cada uma tem nome.

### 2. O conceito (≈ 40 s)

**TELA:** duas linhas do tempo. Em cima, "concorrência": uma única faixa ("1 núcleo") com blocos coloridos A, B e C se alternando. Embaixo, "paralelismo": quatro faixas ("4 núcleos"), cada uma com o seu bloco, todas ao mesmo tempo. Por fim, as duas ideias se juntam: quatro faixas, cada uma alternando vários blocos.

**NARRAÇÃO:**
**Concorrência** é lidar com várias tarefas no mesmo período, alternando entre elas. Todas estão em andamento, mas, a cada instante, só uma está sendo executada de fato. É o cozinheiro sozinho.
**Paralelismo** é executar várias tarefas no mesmo instante, de verdade. Para isso, é preciso mais de um executor: no computador, mais de um **núcleo** de processador. São os quatro cozinheiros.
Concorrência é sobre como você **organiza** o trabalho. Paralelismo é sobre como você o **executa**.
Dá para ter concorrência sem paralelismo: um processador de um núcleo só, alternando entre tarefas tão rápido que parece tudo junto. E as duas coisas se combinam. Hoje, quase todo servidor é concorrente e paralelo ao mesmo tempo.

### 3. Onde isso aparece num servidor (≈ 55 s)

**TELA:** uma requisição vira uma barra fatiada: "processador: 2 ms", "esperando o banco: 40 ms", "esperando outro serviço: 30 ms". Quase toda a barra fica cinza, com o rótulo "esperando". Depois, duas montagens: "várias threads" (o escalonador alterna entre elas) e "laço de eventos" (uma única thread que dispara as esperas e segue atendendo). Por fim, uma imagem sendo dividida em quatro pedaços, um por núcleo. Nota: "valores de exemplo".

**NARRAÇÃO:**
Olhe para uma requisição num servidor típico. Ela usa o processador por poucos milissegundos. No resto do tempo, ela está **esperando**: a resposta do banco de dados, de outro serviço, da rede.
Esperar não ocupa o processador. Então, enquanto uma requisição espera, o servidor pode avançar outra. Isso é concorrência, e é ela que deixa um servidor atender milhares de pessoas com poucos núcleos.
Há dois jeitos comuns de fazer isso. Um é ter várias threads e deixar o sistema operacional alternar entre elas. O outro é o **laço de eventos**, usado pelo Node.js, por exemplo: uma única thread executa o seu código e nunca fica parada esperando. Ela dispara a espera, atende outra requisição e volta quando a resposta chega.
Já o paralelismo ajuda quando o trabalho é conta pesada: redimensionar uma imagem, comprimir um vídeo, calcular um relatório. Aí não há espera para aproveitar. O que acelera é dividir o trabalho entre os núcleos.

### 4. Exemplo real: o WhatsApp (≈ 40 s)

**TELA:** um servidor com milhares de pontinhos ao redor, cada um uma conexão aberta. Quase todos ficam apagados, esperando; de vez em quando um acende, quando chega uma mensagem. Texto: "mais de 2 milhões de conexões num servidor (relato da equipe, 2012)". Depois, os pontinhos são distribuídos entre os núcleos da máquina.

**NARRAÇÃO:**
O WhatsApp é um exemplo clássico. Cada celular com o app aberto mantém uma conexão ligada com os servidores, para receber a mensagem na hora em que ela chega.
Quase todas essas conexões passam a maior parte do tempo paradas, esperando. Em dois mil e doze, a equipe contou ter passado de dois milhões de conexões abertas num único servidor.
Isso só funciona com muita concorrência e pouco custo por conexão. Eles usavam a linguagem Erlang, que tem os próprios "processos", muito mais leves que os do sistema operacional, e que cria milhões deles. E a máquina virtual do Erlang espalha esses processos leves por todos os núcleos.
Concorrência para as milhões de esperas, paralelismo para usar a máquina inteira.

### 5. O que você abre mão (≈ 25 s)

**TELA:** duas tarefas leem a mesma caixa "estoque: 1" ao mesmo tempo. As duas veem "1", as duas vendem, as duas gravam "0". Resultado: dois itens vendidos, um em estoque. Rótulo: "condição de corrida". Depois, uma barra de trabalho com um trecho que não se divide: mais núcleos não encurtam esse trecho.

**NARRAÇÃO:**
O preço da concorrência: quando duas tarefas mexem no mesmo dado em momentos que se misturam, o resultado pode sair errado. Dois compradores leem o mesmo estoque, de um item só, e os dois conseguem comprar. Isso se chama **condição de corrida**, e vai voltar várias vezes neste curso.
E o paralelismo tem teto. A parte do trabalho que não dá para dividir continua em sequência, e núcleo a mais não acelera essa parte.

### 6. Da prática (≈ 20 s)

**TELA:** uma pergunta no centro: "o servidor está esperando ou calculando?". Duas setas: "esperando → concorrência" e "calculando → paralelismo".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: concorrência parece difícil para quem pulou a base. Para quem já entende processo, thread e processador, ela fica quase óbvia.
E antes de sair adicionando threads, faça uma pergunta: o meu servidor está esperando ou está calculando? Se está esperando, a resposta é concorrência. Se está calculando, é paralelismo.
Errar essa leitura gasta máquina sem ganhar velocidade.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: concorrência é organizar várias tarefas no mesmo período; paralelismo é executá-las no mesmo instante. Servidores passam a maior parte do tempo esperando, por isso vivem de concorrência.
Na próxima aula: o caminho completo de um clique, do celular até o banco de dados e de volta.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um processador com um único núcleo pode ter concorrência? E paralelismo?
2. Um servidor passa 90% do tempo de cada requisição esperando o banco de dados. O que ajuda mais a atender mais gente: mais núcleos ou mais concorrência?
3. O que é uma condição de corrida? Dê um exemplo.

<details><summary>Respostas</summary>

1. Concorrência, sim: ele alterna entre as tarefas. Paralelismo, não: para executar duas coisas no mesmo instante é preciso mais de um núcleo.
2. Mais concorrência: enquanto uma requisição espera o banco, o servidor avança outra. Mais núcleos ajudariam se o gargalo fosse cálculo.
3. É quando duas tarefas mexem no mesmo dado em momentos que se misturam e o resultado sai errado. Exemplo: dois compradores leem o estoque de um item só e os dois conseguem comprar.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Classifique cada tarefa como "mais espera" ou "mais cálculo", e diga se ela pede concorrência ou paralelismo:
   - um chat mantendo 10 mil pessoas conectadas;
   - converter mil fotos para um tamanho menor;
   - uma API que, a cada pedido, consulta o banco e um serviço de frete;
   - gerar o relatório de vendas do ano.
2. Com a IA que você usa (no piloto, o Claude Code), peça dois scripts: um que baixa 20 páginas da internet uma de cada vez, e outro que baixa as mesmas 20 de forma concorrente. Meça o tempo dos dois e explique a diferença **com as suas palavras**.
3. Peça à IA para revisar a sua classificação do item 1. Onde vocês discordarem, decida você, com uma justificativa de uma linha.

## Frase-resumo

> **Concorrência é organizar várias tarefas; paralelismo é executá-las ao mesmo tempo. Servidor que espera pede concorrência; servidor que calcula pede paralelismo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência | lidar com várias tarefas no mesmo período, alternando entre elas |
| Paralelismo | executar várias tarefas no mesmo instante, em executores diferentes |
| Núcleo | uma unidade do processador capaz de executar instruções por conta própria |
| Laço de eventos | modelo em que uma thread dispara as esperas e segue atendendo, sem ficar parada |
| Condição de corrida | erro em que o resultado depende da ordem em que tarefas concorrentes mexem no mesmo dado |
| Erlang | linguagem com processos próprios, muito leves, feita para muitas conexões ao mesmo tempo |
