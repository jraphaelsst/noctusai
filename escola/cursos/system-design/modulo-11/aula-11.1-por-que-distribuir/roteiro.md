# Aula 11.1 — Por que distribuir: quando uma máquina não basta

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~4,6 min de narração (≈ 800 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o momento em que uma máquina não basta: sobe a escada antes de distribuir (máquina maior → índices e consultas → cache → réplicas → partição), reconhece os três sinais que pedem distribuir (escrita, tamanho, disponibilidade e distância) e sabe qual degrau responde a qual sinal. |
| Pré-requisito | Aulas 3.4 (índices), 3.5 (N+1), 6.4 (escalar na vertical primeiro), 6.6 (cache) e 7.2 (redundância) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `xJllDyCIyws` [04:02–07:01] (a escada antes de fatiar o banco) e [05:01] (réplica escala leitura) · DDIA cap. 5 (motivos para replicar: distância, disponibilidade, vazão de leitura) e cap. 6 (motivos para particionar: volume e vazão de escrita) · S3 insights I2-48 (o banco é o primeiro a quebrar depois de escalar a aplicação) e I2-51 (sharding é um salto de complexidade) · blog público de engenharia do Instagram, "Sharding & IDs at Instagram" (2012): PostgreSQL, milhares de shards lógicos mapeados em poucas máquinas físicas · catálogos públicos de instâncias dos provedores de nuvem (centenas de núcleos e terabytes de memória numa máquina só) |
| Aplicação de referência | Instagram passando de um banco só para vários, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só o que o blog público deles conta; números com "valores de exemplo" onde não vêm de lá. |
| Precisão (METODOLOGIA §4) | A escada vem da prática (vertical → índices e consultas → cache → réplicas → partição; a mesma ordem na TELA, na narração e nas respostas), mas sem números na fonte: a aula completa com os três sinais do livro e diz que réplica escala **leitura** na horizontal, não escrita nem armazenamento. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** o quadro "arquitetura atual" (padrão P1): Cliente → Balanceador → três Servidores (API) → um único Banco de dados. Pontos de dado correm pela Rede. Os três servidores ficam calmos; o Banco de dados ganha o halo de alerta (padrão P2). Rótulo pequeno embaixo do banco: "todos apontam para mim".

**NARRAÇÃO:**
No módulo seis, você escalou a aplicação: um balanceador na frente e vários servidores atrás. Funcionou. Só que todos esses servidores conversam com o mesmo banco de dados.
Você não tirou a carga do sistema. Você empurrou a carga uma camada para baixo. **Depois de escalar a aplicação, o banco é quase sempre a próxima peça a sofrer.**
Esta aula responde uma pergunta só: quando uma máquina de banco deixa de bastar, e o que fazer antes de chegar lá.

### 2. O conceito: a escada antes de distribuir (≈ 1 min 30 s)

**TELA:** padrão P19, a escada. Cinco degraus, de baixo para cima: "máquina maior" · "índices e consultas" · "cache" · "réplicas de leitura" · "partição". O último degrau fica aceso no topo, com o rótulo "a solução de entrevista". A cada degrau narrado, o quadro "arquitetura atual" do lado ganha uma peça (o chip do Cache; depois duas réplicas, cilindros do banco com contorno tracejado) e o halo do banco diminui um pouco. No degrau "partição", o cilindro se divide em P0 e P1, e um cadeado com o rótulo "complexidade" aparece ao lado.

**NARRAÇÃO:**
Quem já passou por isso sobe uma escada, um degrau por vez, e só sobe quando o degrau de baixo acabou.
**Primeiro degrau: máquina maior.** Mais processador, mais memória, disco mais rápido. É a escala vertical que você viu no módulo seis. Hoje uma máquina só chega a centenas de núcleos e terabytes de memória, e você não muda uma linha de código.
**Segundo degrau: índices e consultas.** Muito banco "lento" está só fazendo varredura completa ou sofrendo de N mais um. Medir o plano de execução e corrigir as piores consultas costuma devolver mais fôlego do que qualquer máquina nova.
**Terceiro degrau: cache.** O que é lido mil vezes e muda pouco não precisa ir ao banco mil vezes.
**Quarto degrau: réplicas de leitura.** Cópias do banco que respondem às leituras. Elas aliviam a leitura, e só a leitura. Toda escrita continua indo para um banco só.
**Último degrau: partição.** Agora você corta os dados em pedaços, e cada pedaço mora numa máquina diferente. É o único degrau que divide também a escrita e o tamanho. E é, de longe, o mais caro de manter.
Repare na ordem: **dos degraus baratos e reversíveis para o caro e difícil de desfazer.**

### 3. Os três sinais de que uma máquina não basta (≈ 1 min)

**TELA:** três cartões ao lado do Banco de dados, cada um acendendo quando narrado. "Escrita": um medidor de escritas por segundo encostando no limite, mesmo com duas réplicas ao lado (valores de exemplo). "Tamanho": o cilindro enchendo, com um relógio de "restaurar cópia de segurança: 2 dias" (valores de exemplo). "Disponibilidade e distância": um único banco num mapa genérico, com um ✗ sobre ele e um usuário muito longe. Embaixo de cada cartão, a resposta: "partição" · "partição" · "réplicas".

**NARRAÇÃO:**
Como saber que você chegou no topo da escada? Três sinais, e cada um pede uma ferramenta.
**Primeiro sinal: a escrita.** A máquina maior que existe já está no limite de escritas por segundo, e as consultas já foram ajustadas. Réplica não ajuda aqui, porque cada réplica precisa aplicar todas as escritas também. Esse sinal pede partição.
**Segundo sinal: o tamanho.** Os dados não cabem mais com folga numa máquina, ou as operações de rotina ficaram longas demais: restaurar uma cópia de segurança leva dias, criar um índice leva horas. Esse sinal também pede partição.
**Terceiro sinal: disponibilidade e distância.** Uma máquina só é um ponto único de falha, e ela fica longe de parte dos usuários. Esse sinal pede réplicas: cópias em outro lugar, prontas para assumir e para responder perto de quem lê.
**Replicar é copiar o mesmo dado em várias máquinas. Particionar é dividir o dado entre várias máquinas.** Os dois aparecem juntos nos sistemas grandes, mas resolvem problemas diferentes.

### 4. Exemplo real: o Instagram saindo de um banco só (≈ 50 s)

**TELA:** o quadro "arquitetura atual" volta. O único Banco de dados se divide em muitos quadradinhos numerados, os "shards lógicos" (4.000, valores de exemplo), agrupados em poucas máquinas, partições com rótulos P0, P1, P2, P3. Um quadradinho é arrastado de uma máquina para outra, com o rótulo "mover = levar um pedaço inteiro".

**NARRAÇÃO:**
O Instagram contou essa história no blog de engenharia deles. O app começou com um time pequeno e um banco relacional, o PostgreSQL, e foi subindo a escada conforme crescia.
Quando chegou a hora de dividir os dados, eles fizeram um movimento esperto: em vez de cortar o banco em poucos pedaços grandes, cortaram em **milhares de pedaços lógicos**, e colocaram vários desses pedaços em cada máquina física.
Por que isso importa? Porque, quando uma máquina enche, eles não precisam recalcular onde mora cada linha. Basta mudar um pedaço inteiro de lugar. Você vai ver essa ideia de novo na aula onze ponto seis, quando falarmos de rebalancear.

### 5. O que você abre mão (≈ 35 s)

**TELA:** dois cartões no estilo P10, a altura como custo. "Réplicas" é baixo, com a etiqueta "dado atrasado (11.2)". "Partição" é alto, com três etiquetas: "consulta entre partições", "transação entre máquinas (módulo 12)", "rebalancear (11.6)".

**NARRAÇÃO:**
Cada degrau acima cobra um preço novo.
Réplicas trazem o dado atrasado: a cópia pode estar alguns instantes atrás do original. É o assunto da próxima aula.
Partição cobra muito mais. Uma consulta que olha todos os pedaços fica lenta, uma transação que atravessa duas máquinas deixa de ser simples, e mudar o número de pedaços dá trabalho de verdade.
Por isso **distribuir é a última ferramenta, não a primeira.**

### 6. Da prática (≈ 50 s)

**TELA:** um painel de métricas genérico, sem marca: "CPU 85%", "escritas/s", "tamanho", "atraso das réplicas" (valores de exemplo). Cada métrica aponta, com uma seta, para um degrau da escada. Ao lado, uma janela de conversa genérica com a pergunta "qual destes números já pede o próximo degrau?".

**NARRAÇÃO:**
Um conselho de quem já passou por isso: o crescimento sempre volta a apertar o banco, e o caminho é subir a escada nessa ordem. Máquina maior, índices e consultas melhores, cache, réplicas. Só quando tudo isso acabou é que se fatia o banco.
Um ajuste de precisão no que se ouve por aí: dizem que réplica "não é escalar na horizontal". Ela é, só que para a leitura. Ela não divide a escrita nem o espaço, e é por isso que a partição existe.
E decida com números. Antes de propor partição, olhe a taxa de escrita, o tamanho, o tempo de restaurar uma cópia e o uso da máquina. Se quiser, cole essas métricas na IA que você usa e peça para ela apontar o próximo degrau. Depois confira o raciocínio com o que você viu nesta aula.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: suba a escada antes de distribuir. Réplicas resolvem leitura, disponibilidade e distância. Partição resolve escrita e tamanho, e é o degrau mais caro.
Na próxima aula: as réplicas de leitura e o dado velho que elas trazem.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O seu banco está no limite de **escritas** por segundo. Adicionar réplicas de leitura resolve? Por quê?
2. Cite, em ordem, os degraus da escada antes de particionar.
3. Qual a diferença entre replicar e particionar?

<details><summary>Respostas</summary>

1. Não. Toda escrita continua indo para um banco só, e cada réplica precisa aplicar todas as escritas também. Limite de escrita pede partição (depois de ajustar as consultas e usar a maior máquina razoável).
2. Máquina maior (vertical) → índices e consultas → cache → réplicas de leitura → partição.
3. Replicar é guardar cópias do mesmo dado em várias máquinas (ajuda leitura, disponibilidade e distância). Particionar é dividir o dado entre máquinas, cada uma com um pedaço (ajuda escrita e tamanho).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Um app de pedidos tem estes números (valores de exemplo): 3.000 leituras por segundo e 150 escritas por segundo no pico, 400 GB de dados crescendo 20 GB por mês, CPU do banco em 85% no pico, nenhum cache, e o tempo médio da consulta "meus pedidos" é de 900 ms porque não há índice na coluna do cliente.

1. Em qual degrau da escada esse app está? Qual é o **próximo** passo, e por quê?
2. Algum dos três sinais (escrita, tamanho, disponibilidade e distância) já está aceso? Qual número mostra isso?
3. Diga o que precisaria acontecer com esses números para a partição entrar na conversa.
4. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para fazer a mesma análise. Compare as respostas e explique, com suas palavras, cada ponto em que vocês discordaram.

## Frase-resumo

> **Suba a escada antes de distribuir: máquina maior, índices, cache, réplicas e só então partição. Réplica resolve leitura; partição resolve escrita e tamanho.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escala vertical | deixar uma máquina mais forte (processador, memória, disco) |
| Escala horizontal | adicionar mais máquinas e dividir o trabalho entre elas |
| Replicação | guardar cópias do mesmo dado em várias máquinas |
| Réplica de leitura | cópia do banco que responde a leituras e recebe as escritas do banco principal |
| Particionamento (*sharding*) | dividir os dados entre máquinas, cada uma guardando só um pedaço |
| Shard lógico | pedaço pequeno dos dados que pode morar junto com outros numa máquina e ser movido inteiro |
| Ponto único de falha | peça que, se cair, derruba o sistema inteiro |
