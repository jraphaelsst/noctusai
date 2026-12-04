# Aula 5.6 — Leitura vs escrita (o caso Twitter)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~3,6 min de narração (≈ 622 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno decide se o trabalho é feito na leitura ou na escrita, a partir da proporção entre leituras e escritas e da distribuição (os casos extremos). |
| Pré-requisito | Aulas 5.3 a 5.5; a aula 0.4 apresentou o caso como trade-off |
| Fontes (internas, não narradas) | DDIA cap. 1, "Describing load" (Twitter, nov. 2012: ~4,6 mil tweets/s em média, mais de 12 mil no pico; ~300 mil leituras de timeline/s; ~75 seguidores em média → ~345 mil entregas/s; contas com mais de 30 milhões de seguidores; meta de entrega em 5 s; solução híbrida) · S2 K3 · Renato Augusto, YouTube `8Z8JAtEEan0` [03:00–07:31] (assimetria de leitura e escrita; ⚠ abre dizendo que a maioria dos sistemas reais tem mais escrita, e no mesmo trecho mostra o contrário; a aula ensina "a maioria dos sistemas para usuário é de leitura pesada: meça") · Renato Augusto, YouTube `m_anIoKW7Jg` [09:32–10:30] (10 leituras para 1 escrita) · Renato Augusto, YouTube `3XSijmIZxXU` [04:31–05:30] (100 para 1) |
| Aplicação de referência | Twitter/X (o caso clássico do fan-out, real) · encurtador de URL (10:1) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a balança da aula 0.4 volta, com os dois pratos "trabalhar na leitura" e "trabalhar na escrita". Agora, em vez de equilibrar sozinha, ela espera: sobre ela, o rótulo "qual lado? → faça a conta".

**NARRAÇÃO:**
No módulo zero, o feed do Twitter apareceu como exemplo de troca: montar o feed na hora da leitura ou na hora da escrita.
Agora você já sabe estimar. Então dá para fazer a pergunta certa: qual dos dois lados, e **com que números** se decide?

### 2. O conceito: carteiro ou correio (≈ 1 min 10 s)

**TELA:** duas cenas lado a lado.
- "trabalhar na leitura": cada pessoa vai até o correio e procura, entre todas as cartas, as de quem ela segue. O cartão "escrita" é baixo; o cartão "leitura" é alto.
- "trabalhar na escrita": o carteiro passa e deixa uma cópia da carta na caixa de cada pessoa. O cartão "escrita" fica alto; o cartão "leitura" fica baixo.
(Padrão: altura do cartão = custo, sem números.)

**NARRAÇÃO:**
Pense em cartas.
Num jeito, cada pessoa vai até o correio e procura, no meio de todas as cartas, as que são para ela. Escrever é barato: a carta só é deixada no correio. Ler é caro: cada leitura é uma busca. Isso é **trabalhar na leitura**.
No outro jeito, o carteiro leva uma cópia da carta até a caixa de cada pessoa. Escrever fica caro, porque uma carta vira muitas entregas. Ler fica barato: é só abrir a própria caixa. Isso é **trabalhar na escrita**, ou pré-calcular.
Quando uma escrita vira muitas entregas, chamamos de **fan-out**.
A regra de decisão começa pela proporção. Se as leituras são muito mais frequentes que as escritas, vale pagar na escrita e deixar a leitura barata. Se as escritas dominam, mantenha a escrita barata. E se as duas são parecidas, comece pelo jeito mais simples, trabalhar na leitura, e meça.
Repare também que a caixa de cada pessoa é um **dado derivado**, como no módulo zero: se ela se perder, dá para refazê-la a partir das postagens originais.

### 3. Exemplo real: as contas do Twitter (≈ 1 min 25 s)

**TELA:** um guardanapo com os números publicados pelo Twitter em 2012:
- "postagens: ~4.600/s (mais de 12.000/s no pico)";
- "leituras da linha do tempo: ~300.000/s";
- "seguidores por pessoa, em média: ~75";
- "4.600 × 75 ≈ 345.000 entregas/s";
- "meta: entregar em até 5 s".
Depois, um tile genérico de "usuário-estrela" (sem rosto, sem nome) com "30.000.000 de seguidores": uma única carta explode em uma nuvem de entregas. Por fim, o desenho híbrido: setas de entrega para a maioria e, para a estrela, uma seta tracejada que só é seguida na hora da leitura.

**NARRAÇÃO:**
Agora os números que o Twitter publicou em dois mil e doze.
Postagens: umas quatro mil e seiscentas por segundo em média. Leituras da linha do tempo: umas **trezentas mil por segundo**. Leitura ganha por umas sessenta e cinco vezes.
Trabalhar na leitura significava trezentas mil buscas caras por segundo, cada uma juntando as postagens de dezenas de contas. O sistema não aguentou.
Trabalhar na escrita: cada pessoa tinha, em média, uns setenta e cinco seguidores. Quatro mil e seiscentas postagens vezes setenta e cinco dão umas **trezentas e quarenta e cinco mil entregas por segundo**. Parece muito, mas cada entrega é barata: acrescentar um item numa lista pronta. E a leitura vira abrir a própria caixa.
Só que a média esconde o extremo. Uma conta com trinta milhões de seguidores transforma uma única postagem em trinta milhões de entregas, e a meta era entregar em poucos segundos.
A saída foi **híbrida**: entrega na escrita para quase todo mundo; as contas gigantes ficam de fora e são juntadas na hora da leitura.
A proporção escolheu o lado. **A distribuição** criou a exceção.

### 4. O que você abre mão (≈ 35 s)

**TELA:** do lado "trabalhar na escrita", aparecem três etiquetas em cor de alerta: "cópias ocupam espaço", "a entrega leva alguns segundos", "duas rotas para manter". Do lado "trabalhar na leitura", uma só: "cada leitura é lenta".

**NARRAÇÃO:**
Trabalhar na escrita custa espaço, porque a mesma postagem existe em milhões de caixas. Custa tempo de entrega: o seguidor pode ver a postagem alguns segundos depois. E a saída híbrida custa complexidade, com duas rotas para manter.
Trabalhar na leitura é mais simples, mas cada leitura fica cara. Não existe o lado grátis.

### 5. Da prática: meça a proporção (≈ 55 s)

**TELA:** três cartões de proporção: "encurtador de URL: 10 leituras : 1 escrita", "venda de ingressos: 100 : 1", "posição dos motoristas: muita escrita" (o exemplo da aula 5.1). Depois, uma janela de conversa genérica: "Escreva uma consulta que conte leituras e escritas por tabela no meu banco, na última semana."

**NARRAÇÃO:**
Um conselho de quem projeta esses sistemas: **não presuma a proporção, meça**.
A maioria dos sistemas usados por pessoas lê muito mais do que escreve. Num encurtador, são umas dez leituras para cada link criado. Num site de ingressos, umas cem: as pessoas olham tudo e compram pouco. Ainda assim, até gente experiente às vezes diz o contrário, de memória.
E existem os sistemas que escrevem mais: sensores, registros de eventos, a posição dos motoristas da aula cinco ponto um.
O seu banco provavelmente já guarda estatísticas de leitura e escrita por tabela. Peça à IA que você usa para escrever a consulta, e confira se o número faz sentido.
Essa ideia de pré-calcular para a leitura vira uma escada inteira no módulo treze, com o nome de CQRS.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a proporção entre leitura e escrita diz de que lado colocar o trabalho; a distribuição diz onde estão as exceções.
Na próxima aula: o requisito que quase sempre fica de fora da lista. O custo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que é fan-out?
2. Com 300 mil leituras por segundo contra 4.600 postagens, por que o Twitter passou a trabalhar na escrita?
3. Por que as contas com dezenas de milhões de seguidores ficaram fora da entrega na escrita?

<details><summary>Respostas</summary>

1. Quando uma escrita vira muitas operações: uma postagem copiada para a caixa de cada seguidor.
2. Porque as leituras eram muito mais frequentes (umas 65 vezes); pagar na escrita, com entregas baratas, deixou cada leitura barata.
3. Por causa da distribuição: uma única postagem dessas contas viraria dezenas de milhões de entregas, longe da meta de poucos segundos. Elas são juntadas na hora da leitura (solução híbrida).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para cada sistema, diga se ele lê mais ou escreve mais, e estime a proporção: a vitrine de uma loja online; o registro de batimentos de um relógio inteligente; o placar ao vivo de um jogo de futebol; o app que você escolheu na aula 5.1.
2. Escolha o que lê mais. Qual dado você pré-calcularia na escrita para deixar a leitura barata? Qual seria o "usuário-estrela" (o caso extremo) desse sistema?
3. Se você tem um banco com dados reais, peça à IA que você usa uma consulta às estatísticas do banco que mostre leituras e escritas por tabela. Antes de rodar, explique o que a consulta faz. A proporção bateu com o seu palpite?

## Frase-resumo

> **A proporção diz de que lado colocar o trabalho; a distribuição diz onde estão as exceções. Meça a proporção, não presuma.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trabalhar na leitura | calcular o resultado na hora em que alguém pede |
| Trabalhar na escrita (pré-calcular) | deixar o resultado pronto no momento em que o dado chega |
| Fan-out | uma escrita que vira muitas operações (uma postagem → uma entrega por seguidor) |
| Proporção leitura : escrita | quantas leituras acontecem para cada escrita (10:1, 100:1) |
| Distribuição | como a carga se espalha entre os casos; os extremos (a conta gigante) podem dominar |
| Solução híbrida | usar um jeito para a maioria dos casos e outro para as exceções |
