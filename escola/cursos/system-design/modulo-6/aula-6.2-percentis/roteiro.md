# Aula 6.2 — Por que a média mente: percentis (p50, p95, p99)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~5,0 min de narração (≈ 883 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lê a latência em percentis (p50, p95, p99), mede do lado do cliente, entende por que a cauda se multiplica quando uma tela depende de muitos serviços e nunca tira média de percentis; desconfia do gerador de carga que espera cada resposta (omissão coordenada) e escreve a meta como contagem de pedidos bons, que se soma entre servidores. |
| Pré-requisito | Aula 6.1 (throughput e latência) |
| Fontes (internas, não narradas) | O especialista não cobre o tema: aula com fonte substituta (mapa §1). DDIA cap. 1 ("Describing performance": percentis, cauda, amplificação da cauda, médias de percentis) · Google SRE book (cap. 6, monitoramento: percentis e histogramas) · Dean e Barroso, "The Tail at Scale" (CACM, 2013) · S2 K5. O "Da prática" é experiência nossa, marcado assim na narração. · Gil Tene, "How NOT to Measure Latency" (omissão coordenada; geradores de ritmo fixo, como wrk2) · Google SRE workbook, cap. 2 (SLI como razão de eventos bons ÷ válidos) |
| Aplicação de referência | o tempo de abertura do app do iFood, real; o aluno mede o p95 no clone (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; correspondem a P1, P8 e P6 do banco `banco-de-perguntas.md` (15 perguntas com gabarito e ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1 (percentil com a mão: lista e histograma), A2 (ritmo fixo no k6/wrk2), A3 (a conta 1 − (1 − p)ⁿ), A4 (meta como contagem, passo a passo); glossário +1 (modelo fechado); TELA do §4 corrigida ("três cartões" → "quatro"); exercício aponta para A1 e A2; narração sem mudança (883 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** à esquerda, um cartão de painel: "tempo médio de abertura do app: 300 ms ✓" (valores de exemplo). À direita, a peça **Cliente** (um celular genérico com o rótulo "app de delivery") e balões de reclamação entrando um a um: "demora para abrir", "travou na abertura".

**NARRAÇÃO:**
O painel diz que o app de delivery abre, em média, em trezentos milissegundos. Ótimo.
Mas o suporte está cheio de gente dizendo que o app demora a abrir.
Os dois estão certos. A média está escondendo essas pessoas.

### 2. Por que a média mente (≈ 45 s)

**TELA:** um histograma se monta barra por barra: o eixo horizontal é "tempo de resposta", o vertical é "quantas aberturas". As barras altas ficam à esquerda; à direita, uma **cauda** comprida e baixa, na cor de alerta. Um marcador "média" cai num ponto onde quase não há barra.

**NARRAÇÃO:**
Tempo de resposta não é um número só. Pedidos iguais demoram tempos diferentes: uma pausa para limpar a memória, um pacote perdido na rede, uma consulta que caiu num dado fora do cache.
Se você desenha todos os tempos num gráfico, o formato quase sempre é este: a maioria rápida à esquerda e uma **cauda** comprida à direita.
A média mistura tudo num número que quase ninguém viveu. Ela não diz quantas pessoas esperaram muito, nem quanto.

### 3. Percentis (≈ 1 min 10 s)

**TELA:** os pedidos viram uma fileira de cem pontos ordenados do mais rápido ao mais lento. Três marcadores descem sobre a fileira: no 50º ponto, "p50 = 200 ms"; no 95º, "p95 = 900 ms"; no 99º, "p99 = 2 s" (valores de exemplo). Depois, um contador: "1% de 1.000.000 aberturas por dia = 10.000 pessoas" (valores de exemplo).

**NARRAÇÃO:**
O jeito certo é usar **percentis**. Coloque todos os tempos em ordem, do mais rápido ao mais lento.
O do meio é o **pê cinquenta**, a mediana: metade dos pedidos foi mais rápida que ele, metade mais lenta.
O **pê noventa e cinco** é o tempo abaixo do qual ficam noventa e cinco por cento dos pedidos. Os cinco por cento restantes demoraram mais que isso.
O **pê noventa e nove** faz o mesmo com noventa e nove por cento.
Com valores de exemplo: pê cinquenta de duzentos milissegundos, pê noventa e cinco de novecentos, pê noventa e nove de dois segundos. Agora dá para ver: uma em cada cem aberturas leva mais de dois segundos.
Um por cento parece pouco até a conta. Num app com um milhão de aberturas por dia, são dez mil esperas longas por dia.
Os percentis altos medem a **latência de cauda**. E quem cai na cauda, muitas vezes, é o cliente com mais dados: mais pedidos no histórico, mais endereços, mais itens no carrinho. Às vezes, justamente os mais valiosos.

### 4. Quatro regras para medir (≈ 2 min)

**TELA:** quatro cartões entram, um por vez.
- Cartão 1, "meça do lado de quem espera": a linha do tempo de um pedido, com um trecho "fila de entrada + rede" antes do trecho "servidor". O cronômetro do servidor só cobre o segundo trecho; o cronômetro do Cliente cobre os dois.
- Cartão 2, "a cauda se multiplica": um pedido da tela inicial se abre em cem setas para cem peças **Servidor (API)** pequenas. Uma delas acende na cor de alerta. Um contador mostra "1 − 0,99¹⁰⁰ ≈ 63%".
- Cartão 3, "nunca tire média de percentis": dois cartões "p99 = 1 s" e "p99 = 3 s" com um "= 2 s?" riscado; ao lado, dois histogramas que se somam num só.
- Cartão 4, "o gerador de carga também mente": linhas de vida (P13) de um gerador e do **Servidor (API)**. O Servidor trava por "3 s" (valores de exemplo). No modo "espera a resposta", o gerador para de mandar durante a trava e o relatório registra um único ponto lento. No modo "ritmo fixo", os pedidos continuam saindo a cada "10 ms" e se empilham na trava: o relatório mostra trezentos pontos lentos, em cor de alerta.

**NARRAÇÃO:**
Primeira regra: **meça do lado de quem espera**. O servidor só começa a contar quando o pedido chega até ele. A espera na fila de entrada e o caminho pela rede ficam de fora. O número que importa é o que o cliente sente.
Segunda regra: **a cauda se multiplica**. Imagine que abrir a tela inicial dispara pedidos para cem serviços em paralelo, e que cada um é lento em só um por cento das vezes. A tela só fica pronta quando o último responde. A chance de pelo menos um ser lento é de quase sessenta e três por cento. A cauda de cada serviço virou o caso comum da tela.
Terceira regra: **nunca tire média de percentis**. Se um servidor tem pê noventa e nove de um segundo e outro tem de três, o pê noventa e nove dos dois juntos não é dois. Pode ser qualquer valor entre um e três, dependendo de quantos pedidos cada um atendeu. Para juntar, some os dados brutos ou os histogramas e calcule o percentil de novo.
Quarta regra: **o gerador de carga também mente**. Muitos testes de carga mandam o próximo pedido só depois que o anterior volta. Se o servidor trava por três segundos, o gerador também para de mandar, e o relatório registra um pedido lento. Na vida real, os usuários não esperam a sua vez para chegar: nesses três segundos, centenas de pedidos teriam se acumulado. Esse erro tem nome, **omissão coordenada**, e deixa a cauda bonita demais. Para medir latência, use um gerador de ritmo fixo, que manda pedidos no relógio, responda o servidor ou não.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato: "guardar todo tempo de resposta: exato, caro". No outro: "histograma: aproximado, barato". Embaixo, uma escada de percentis, p50 → p95 → p99 → p99,9, com cada degrau mais alto e mais caro.

**NARRAÇÃO:**
Guardar cada tempo de resposta custa armazenamento. Por isso as ferramentas guardam histogramas, que aproximam os percentis com um erro pequeno.
E cada percentil mais alto custa mais esforço para melhorar, porque o extremo da cauda depende de coisas fora do seu controle, como a rede do celular. Escolha o percentil de que o seu produto precisa, não o mais impressionante.

### 6. Da prática (≈ 55 s)

**TELA:** um cartão de meta se escreve sozinho: "p95 da abertura < 1 s · medido no app · janela de 28 dias" (valores de exemplo). Ao lado, um painel que só mostra "média" ganha um balão: "e o histograma?". Depois, o cartão se reescreve como contagem: "aberturas em menos de 1 s ÷ todas as aberturas ≥ 95%", e dois servidores com "9.600 de 10.000" e "28.500 de 30.000" se somam em "38.100 de 40.000 = 95,25%" (valores de exemplo).

**NARRAÇÃO:**
Este conselho vem da nossa experiência. Escreva a meta de desempenho com três coisas: o percentil, o lugar onde se mede e a janela de tempo.
"O app abre rápido" não é meta. "Noventa e cinco por cento das aberturas em menos de um segundo, medido no celular, nos últimos vinte e oito dias" é.
E, quando um painel mostrar só a média, desconfie. Peça o histograma.
Um detalhe que facilita a vida: escreva a meta como contagem. Em vez de "o pê noventa e cinco fica abaixo de um segundo", conte quantos pedidos terminaram em menos de um segundo e divida pelo total. Contagens se somam entre servidores e entre dias, coisa que percentil não faz. É o formato que a aula de metas de confiabilidade vai usar.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "calcule p50, p95 e p99 a partir deste histograma" e "monte o painel de latência desta rota". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "média dos p99 de cada servidor? ✗" e "gerador que espera a resposta para mandar o próximo? ✗".

**NARRAÇÃO:**
Com a IA, peça os percentis a partir dos histogramas e a consulta do painel de latência. Ela faz isso bem e rápido. Mas confira duas coisas.
Primeiro, a consulta do painel. É comum a IA calcular o pê noventa e nove de cada servidor e depois tirar a média entre eles. É a terceira regra quebrada. O certo é somar os histogramas e calcular uma vez.
Segundo, o script do teste de carga. Se ele espera cada resposta para mandar o próximo pedido, a cauda vai sair bonita demais. Peça ritmo fixo.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a média esconde quem espera. Leia a latência em percentis, meça do lado do cliente, nunca faça média de percentis e desconfie do gerador de carga.
Na próxima aula: como achar o recurso que trava primeiro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O p95 de uma rota é 800 ms. O que essa frase diz, em palavras? (→ §3)
2. Seu teste de carga usa 50 usuários virtuais, e cada um só manda o próximo pedido quando o anterior volta. Durante o teste, o servidor trava por 3 segundos, e o p99 do relatório continua ótimo. Por que esse número não é confiável, e o que você muda no teste? (→ §4, A2)
3. Dois servidores têm p99 de 1 s e de 3 s. Por que você não pode dizer que o p99 do conjunto é 2 s? (→ §4, A1)

<details><summary>Respostas</summary>

1. Que 95% dos pedidos dessa rota terminaram em até 800 ms e 5% demoraram mais. (ver §3)
2. Porque, durante a trava, o gerador também parou de mandar pedidos: registrou 50 pedidos lentos em vez das centenas que usuários reais teriam mandado nesses 3 segundos (omissão coordenada). Para medir latência, use um gerador de ritmo fixo, que manda pedidos no relógio, responda o servidor ou não (ver §4 e A2).
3. Porque percentil não se soma nem se divide: o p99 do conjunto depende de quantos pedidos cada servidor atendeu. É preciso juntar os dados brutos ou os histogramas e calcular de novo. (ver §4 e A1)
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Rode de novo o teste de carga da aula 6.1 no clone, agora num **ritmo fixo** (pedidos por segundo, não usuários que esperam a resposta; como configurar: A2), abaixo do ponto em que a latência dispara.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para calcular p50, p95, p99 e a média a partir dos tempos que o teste gravou, e para desenhar o histograma. Confira um dos percentis você mesmo, ordenando os tempos (método da posição: A1).
3. Responda: a média ficou perto de qual percentil? Quantas vezes o p99 é maior que o p50?
4. Escreva a meta de desempenho dessa rota no formato da aula: percentil, lugar de medida e janela. Depois, reescreva a mesma meta como contagem (pedidos abaixo do limite ÷ total).

## Frase-resumo

> **A média esconde quem espera. Leia a latência em percentis, meça do lado do cliente, nunca tire média de percentis e desconfie do gerador de carga.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Percentil | o valor abaixo do qual fica uma certa fração das medidas, com os tempos em ordem |
| p50 (mediana) | metade dos pedidos foi mais rápida que este tempo, metade mais lenta |
| p95 / p99 | 95% / 99% dos pedidos terminaram em até este tempo |
| Cauda (latência de cauda) | os pedidos mais lentos, à direita do histograma, medidos pelos percentis altos |
| Histograma | contagem das medidas por faixa de valor; permite calcular percentis e juntar dados de vários servidores |
| Amplificação da cauda | quando uma tela depende de muitos serviços, a lentidão rara de cada um vira lentidão comum da tela |
| Meta de desempenho (SLO, aqui) | percentil + lugar de medida + janela de tempo; melhor escrita como contagem (pedidos abaixo do limite ÷ total); aprofundada na aula 7.3 |
| Omissão coordenada (*coordinated omission*) | o gerador de carga que espera a resposta para mandar o próximo pedido deixa de medir justamente a espera durante uma trava; a cauda sai bonita demais |
| Gerador de ritmo fixo (modelo aberto) | manda pedidos num ritmo marcado pelo relógio, sem esperar as respostas; é o que mede a latência como o usuário a sente |
| Modelo fechado (aqui) | gerador de carga com um número fixo de usuários virtuais, cada um esperando a resposta antes de mandar o próximo pedido; é o modo que sofre de omissão coordenada |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Calcular um percentil com a mão: lista e histograma**

*Com a lista de tempos.* Ponha os tempos em ordem crescente. Para o percentil *p* de *n* medidas, a posição é *p* % de *n*, arredondada para cima. Com 20 tempos, o p95 é o 19º (95% de 20 = 19); o p50 é o 10º. Esse é o **método da posição** (em inglês, *nearest rank*). Planilhas e bibliotecas costumam **interpolar** entre duas posições vizinhas, então o número delas pode sair um pouco diferente do seu; com muitas medidas, a diferença some. Com poucas medidas, o p99 quase não tem significado: com 50 tempos, o p99 é simplesmente o mais lento.

*Com um histograma.* As ferramentas de monitoramento não guardam cada tempo: guardam quantos pedidos caíram em cada faixa. Para achar o p95, some as contagens da esquerda para a direita até passar de 95% do total; o p95 está dentro da faixa em que isso aconteceu. Exemplo (valores de exemplo): 1.000 pedidos; até 100 ms, 700; até 250 ms, 900; até 500 ms, 960; até 1 s, 995; acima, 5. O p95 (o 950º pedido) está entre 250 e 500 ms. A ferramenta estima um valor dentro da faixa (costuma supor que os pedidos se espalham por igual dentro dela), por isso o percentil de um histograma é **aproximado**, e o erro depende da largura das faixas. Por isso juntar servidores é fácil: soma-se a contagem de cada faixa e calcula-se de novo.

**A2 · Rodar o teste em ritmo fixo**

No modo comum, o gerador tem um número fixo de usuários virtuais, e cada um espera a resposta para mandar o próximo pedido (**modelo fechado**). No **ritmo fixo** (**modelo aberto**), você diz quantos pedidos por segundo quer, e o gerador manda nesse ritmo, responda o servidor ou não. No k6, isso é o executor `constant-arrival-rate` (você dá a taxa, a unidade de tempo e um estoque de usuários virtuais para ele usar); no wrk2, é a opção `-R` (pedidos por segundo). Um sinal de que o teste não aguentou o ritmo: o k6 avisa quando faltam usuários virtuais para manter a taxa (pedidos que não saíram). Se isso aparecer, o servidor já estava saturado, ou o estoque de usuários virtuais estava pequeno.

**A3 · A conta da cauda que se multiplica**

Se cada serviço é lento numa fração *p* das vezes e a tela espera *n* serviços independentes, a chance de a tela ser lenta é **1 − (1 − p)ⁿ**. Com p = 1% e n = 100: 1 − 0,99¹⁰⁰ ≈ 63%. Com n = 10: 1 − 0,99¹⁰ ≈ 9,6%. Com n = 3: ≈ 3%. Por isso, quanto mais serviços uma tela chama em paralelo, mais importa o p99 de **cada** um, e não a média deles. A conta supõe que as lentidões são independentes; quando várias vêm da mesma causa (o mesmo banco lento), elas andam juntas e a conta muda.

**A4 · Meta como contagem, passo a passo**

A meta "p95 abaixo de 1 s" vira: **pedidos que terminaram em menos de 1 s ÷ todos os pedidos válidos ≥ 95%**. Para juntar dois servidores ou dois dias, some os numeradores e some os denominadores, e só então divida. Exemplo (valores de exemplo): segunda, 47.000 bons de 50.000; terça, 18.600 de 20.000. Juntos: 65.600 ÷ 70.000 = 93,7%, abaixo da meta, embora a terça sozinha (93%) e a segunda sozinha (94%) pareçam "quase lá". Média das porcentagens daria 93,5%, um número que não corresponde a nada. "Válido" exclui o que não deve contar contra você (por exemplo, pedidos malformados), e essa regra tem de estar escrita. A aula 7.3 aprofunda esse formato.
