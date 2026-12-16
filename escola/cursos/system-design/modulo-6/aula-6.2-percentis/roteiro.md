# Aula 6.2 — Por que a média mente: percentis (p50, p95, p99)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,4 min de narração (≈ 1.826 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 790 · Aprofundando 730 · Com a IA 306 |
| Objetivo | Ao final, o aluno lê a latência em percentis (p50, p95, p99), mede do lado do cliente, entende por que a cauda se multiplica quando uma tela depende de muitos serviços e nunca tira média de percentis; desconfia do gerador de carga que espera cada resposta (omissão coordenada) e escreve a meta como contagem de pedidos bons, que se soma entre servidores. |
| Pré-requisito | Aula 6.1 (throughput e latência) |
| Fontes (internas, não narradas) | O especialista não cobre o tema: aula com fonte substituta (mapa §1). DDIA cap. 1 ("Describing performance": percentis, cauda, amplificação da cauda, médias de percentis) · Google SRE book (cap. 6, monitoramento: percentis e histogramas) · Dean e Barroso, "The Tail at Scale" (CACM, 2013) · S2 K5. O "Da prática" é experiência nossa, marcado assim na narração. · Gil Tene, "How NOT to Measure Latency" (omissão coordenada; geradores de ritmo fixo, como wrk2) · Google SRE workbook, cap. 2 (SLI como razão de eventos bons ÷ válidos) · **Checagem de fatos 2026-12-15:** k6, executor `constant-arrival-rate` (`rate`, `timeUnit`, `preAllocatedVUs`): https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/constant-arrival-rate/ (lido 2026-12-15); iterações não enviadas contadas em `dropped_iterations`: https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/dropped-iterations/ (lido 2026-12-15) |
| Aplicação de referência | o tempo de abertura do app do iFood, real; o aluno mede o p95 no clone (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; correspondem a P1, P8 e P6 do banco `banco-de-perguntas.md` (15 perguntas com gabarito e ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1 (percentil com a mão: lista e histograma), A2 (ritmo fixo no k6/wrk2), A3 (a conta 1 − (1 − p)ⁿ), A4 (meta como contagem, passo a passo); glossário +1 (modelo fechado); TELA do §4 corrigida ("três cartões" → "quatro"); exercício aponta para A1 e A2; narração sem mudança (883 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 4 min 10 s)

**TELA:** o título "Aprofundando" entra, com quatro cartões numerados: "A1 · percentil com a mão", "A2 · teste em ritmo fixo", "A3 · a conta da cauda", "A4 · meta como contagem".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o como fazer por trás das quatro regras.
Como calcular um percentil com a mão. Como rodar um teste em ritmo fixo. De onde vem o sessenta e três por cento. E como escrever a meta como contagem.

#### A1 — Calcular um percentil com a mão: lista e histograma

**TELA:** vinte tempos de resposta, em ordem crescente, numa fileira numerada de 1 a 20 (valores de exemplo). A conta "95% de 20 = 19" aponta para o 19º; "50% de 20 = 10" aponta para o 10º. Um rótulo: "método da posição (*nearest rank*): p% de n, arredondado para cima". Depois, uma fileira de 50 tempos com o p99 caindo no último: "com 50 tempos, o p99 é o mais lento".

**NARRAÇÃO:**
Primeiro, com a lista de tempos. Ponha os tempos em ordem crescente.
Para achar o percentil, calcule a posição: a porcentagem vezes o número de medidas, arredondando para cima.
Com vinte tempos, o pê noventa e cinco é o décimo nono, porque noventa e cinco por cento de vinte dá dezenove. O pê cinquenta é o décimo.
Esse é o **método da posição**. Em inglês, *nearest rank*.
Planilhas e bibliotecas costumam **interpolar**, ou seja, calcular um valor entre duas posições vizinhas. Por isso, o número delas pode sair um pouco diferente do seu. Com muitas medidas, a diferença some.
E com poucas medidas, o pê noventa e nove quase não tem significado. Com cinquenta tempos, ele é simplesmente o mais lento.

**TELA:** um histograma com cinco faixas e um contador que soma da esquerda para a direita (valores de exemplo, 1.000 pedidos): "até 100 ms: 700" → "até 250 ms: 900" → "até 500 ms: 960" → "até 1 s: 995" → "acima: 5". Uma linha marca "950º pedido" e cai dentro da faixa "250–500 ms", que se acende. Embaixo: "o valor exato dentro da faixa é estimado → aproximado".

**NARRAÇÃO:**
Agora, com um histograma. As ferramentas de monitoramento não guardam cada tempo. Elas guardam quantos pedidos caíram em cada faixa.
Para achar o pê noventa e cinco, some as contagens da esquerda para a direita até passar de noventa e cinco por cento do total.
No exemplo da tela, são mil pedidos. Até cem milissegundos, setecentos. Até duzentos e cinquenta, novecentos. Até quinhentos, novecentos e sessenta.
O pedido número novecentos e cinquenta está nessa faixa. Então o pê noventa e cinco fica entre duzentos e cinquenta e quinhentos milissegundos.
A ferramenta estima um valor dentro da faixa. Ela costuma supor que os pedidos se espalham por igual lá dentro. Por isso, o percentil de um histograma é **aproximado**, e o erro depende da largura das faixas.
E é por isso que juntar servidores é fácil: soma-se a contagem de cada faixa e calcula-se de novo.

#### A2 — Rodar o teste em ritmo fixo

**TELA:** dois geradores lado a lado. À esquerda, "modelo fechado": um número fixo de usuários virtuais, cada um esperando a resposta antes de mandar o próximo. À direita, "modelo aberto (ritmo fixo)": pedidos saindo a cada tique de um relógio, responda o servidor ou não. Embaixo, dois trechos:

```
k6:   executor: 'constant-arrival-rate', rate: 100, timeUnit: '1s', preAllocatedVUs: 50
wrk2: wrk2 -R 100 ...
```

(valores de exemplo; o formato exato muda de versão). Por fim, um aviso de terminal na cor de alerta: "faltaram usuários virtuais para manter a taxa".

**NARRAÇÃO:**
No modo comum, o gerador tem um número fixo de usuários virtuais. Cada um espera a resposta para mandar o próximo pedido. Isso se chama **modelo fechado**.
No **ritmo fixo**, também chamado de **modelo aberto**, você diz quantos pedidos por segundo quer. O gerador manda nesse ritmo, responda o servidor ou não.
No k6, isso é o executor `constant-arrival-rate`. Você dá a taxa, a unidade de tempo e um estoque de usuários virtuais para ele usar. No wrk2, é a opção `-R`, de pedidos por segundo.
Fique de olho num sinal. Quando faltam usuários virtuais livres para manter a taxa, o k6 conta os pedidos que nem saíram, na métrica `dropped_iterations`.
Se esse aviso aparecer, ou o servidor já estava saturado, ou o estoque de usuários virtuais era pequeno demais.

#### A3 — A conta da cauda que se multiplica

**TELA:** a fórmula "chance de a tela ser lenta = 1 − (1 − p)ⁿ". Abaixo, três linhas que se preenchem com p = 1%: "n = 3 → ≈ 3%", "n = 10 → 1 − 0,99¹⁰ ≈ 9,6%", "n = 100 → 1 − 0,99¹⁰⁰ ≈ 63%". Depois, três serviços ligados ao mesmo **Banco de dados** lento acendem juntos, com o rótulo "mesma causa → não são independentes".

**NARRAÇÃO:**
De onde veio o sessenta e três por cento?
Se cada serviço é lento numa fração das vezes, e a tela espera vários serviços independentes, a chance de a tela ser lenta é: um menos a chance de todos serem rápidos.
Com um por cento de lentidão e cem serviços: um menos zero vírgula noventa e nove elevado a cem. Dá cerca de sessenta e três por cento.
Com dez serviços, cai para perto de dez por cento. Com três, uns três por cento.
Por isso, quanto mais serviços uma tela chama em paralelo, mais importa o pê noventa e nove de **cada** um, e não a média deles.
Um cuidado: a conta supõe que as lentidões são independentes. Quando várias vêm da mesma causa, como o mesmo banco lento, elas andam juntas, e a conta muda.

#### A4 — Meta como contagem, passo a passo

**TELA:** a meta "p95 < 1 s" se reescreve: "pedidos em menos de 1 s ÷ todos os pedidos válidos ≥ 95%". Uma tabela (valores de exemplo): "segunda: 47.000 de 50.000 (94%)", "terça: 18.600 de 20.000 (93%)". Uma linha soma: "65.600 ÷ 70.000 = 93,7%" com ✓ de método certo. Ao lado, riscado na cor de alerta: "média das porcentagens = 93,5%". Embaixo, um cartão: "válido = regra escrita (ex.: pedido malformado não conta)".

**NARRAÇÃO:**
A meta "pê noventa e cinco abaixo de um segundo" vira uma conta: pedidos que terminaram em menos de um segundo, divididos por todos os pedidos válidos. Tem de dar pelo menos noventa e cinco por cento.
Para juntar dois servidores ou dois dias, some os de cima, some os de baixo, e só então divida.
No exemplo: segunda, quarenta e sete mil bons de cinquenta mil. Terça, dezoito mil e seiscentos de vinte mil.
Juntos: sessenta e cinco mil e seiscentos de setenta mil. Noventa e três vírgula sete por cento. Abaixo da meta, embora cada dia sozinho pareça quase lá.
A média das duas porcentagens daria noventa e três e meio, um número que não corresponde a nada.
E "válido" exclui o que não deve contar contra você, como pedidos malformados. Essa regra tem de estar escrita.
A aula de metas de confiabilidade, no próximo módulo, aprofunda esse formato.

### 8. Com a IA (≈ 1 min 45 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> O tempo médio de abertura do meu app é 300 ms. Explique p50, p95 e p99,
> por que a média engana, e onde eu devo medir.
```

A resposta entra (exemplo plausível, resumido):

```
A média esconde os pedidos lentos: a maioria é rápida e poucos demoram muito.
p50 é a mediana: metade dos pedidos foi mais rápida, metade mais lenta.
p95 de 900 ms quer dizer que 95% dos pedidos levaram mais de 900 ms.
Meça no servidor, pelo log de acesso: é o número mais preciso.
```

O cartão "confira" marca linha a linha: as duas primeiras com ✓; a terceira com ✗ na cor de alerta, "invertido: 95% levaram **menos** (§3)"; a quarta com ✗, "meça do lado de quem espera (§4, regra 1)".

**NARRAÇÃO:**
Comece pelo básico. Diga à IA a média do seu app e peça os percentis, por que a média engana e onde medir.
As duas primeiras linhas batem com a aula: a cauda que a média esconde, e a mediana.
A terceira está invertida, e esse tropeço é comum. Pê noventa e cinco de novecentos milissegundos quer dizer que noventa e cinco por cento levaram **menos** que isso. Os cinco por cento restantes é que demoraram mais.
E a última contraria a primeira regra. O servidor não vê a fila de entrada nem a rede. Meça do lado de quem espera.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido, com um histograma colado (valores de exemplo, 2.000 pedidos): "até 100 ms: 1.500 · até 250 ms: 1.820 · até 500 ms: 1.930 · até 1 s: 1.990 · acima: 10". "> Qual é o p95? E escreva a consulta do painel com o p99 desta rota, para os três servidores juntos." A resposta (trecho):

```
p95: o pedido nº 1.900 cai na faixa 250–500 ms; estimativa ≈ 430 ms.

avg(
  histogram_quantile(0.99, rate(http_duracao_segundos_bucket[5m]))
)
```

O cartão "confira" marca: a primeira linha com ✓ ("faixa certa; valor estimado, A1"); a consulta com ✗ na cor de alerta, "média dos p99 de cada servidor (§4, regra 3)". Embaixo, a correção entra no lugar: `histogram_quantile(0.99, sum by (le) (rate(http_duracao_segundos_bucket[5m])))`, com o rótulo "soma os histogramas, calcula uma vez".

**NARRAÇÃO:**
Agora, o Aprofundando. Cole um histograma e peça o pê noventa e cinco. Ela acerta a faixa: o pedido número mil e novecentos fica entre duzentos e cinquenta e quinhentos milissegundos. E o valor dentro da faixa é uma estimativa, como você viu.
Peça também a consulta do painel, com os três servidores juntos. Aqui está o erro mais comum dela: calcular o pê noventa e nove de cada servidor e tirar a média. É a terceira regra quebrada.
O certo é somar os histogramas de todos, faixa por faixa, e calcular o percentil uma vez. Na consulta, é o `sum by (le)` antes do cálculo.

**TELA:** um terceiro pedido: "> Escreva um teste de carga no k6 para medir a latência da abertura." A resposta (trecho):

```
export const options = { vus: 50, duration: '10m' };
```

O cartão "confira" acende: "cada usuário virtual espera a resposta para mandar o próximo? ✗ → modelo fechado, cauda bonita demais (§4, regra 4)". A correção entra: `executor: 'constant-arrival-rate'` e um item "olhe `dropped_iterations` (A2)".

**NARRAÇÃO:**
Por fim, o script do teste de carga. Cinquenta usuários virtuais, cada um esperando a resposta para mandar o próximo. É o modelo fechado, e a cauda vai sair bonita demais.
Peça ritmo fixo, com o executor `constant-arrival-rate`. E, depois de rodar, confira se apareceram pedidos que nem saíram.
A IA fez as contas e o código em segundos. Saber que estavam erradas foi trabalho seu.

### 9. Fechamento (≈ 15 s)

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
