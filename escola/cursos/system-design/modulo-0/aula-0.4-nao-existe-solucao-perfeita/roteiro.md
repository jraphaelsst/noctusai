# Aula 0.4 — Não existe solução perfeita, existe trade-off

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~5,0 min de narração (≈ 876 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica qualquer escolha técnica dizendo o que ganha, o que perde e por quê, em vez de procurar "a melhor tecnologia". |
| Pré-requisito | Aulas 0.1 a 0.3 |
| Fontes (internas, não narradas) | DDIA cap. 1 (Twitter, pp. 9–11) · IEEE 754 (ponto flutuante binário) · Amazon, carta aos acionistas de 2015 (decisões de "porta de mão dupla") · S2 K6, K7 · S3 insights I2-47, I2-58 · E1, vídeo `E1:V34` [17:01–19:00] (triângulo de ferro; qualidade no centro, sacrificada quando os três vértices travam) · `E1:V58` [03:30–05:01] (todo padrão de projeto tem desvantagens) · `E1:V35` [11:01–11:40] (precisão exata × velocidade) · `E1:V05` [11:00–12:30] ("melhores para quê?") · `E1:V19` (hash lento de propósito, detalhado na 4.3). Não usado, por precisão: "trava pessimista ou otimista destrói a vazão" (otimista quase não custa com pouca contenção) |
| Aplicação de referência | Twitter/X (feed pré-calculado vs na hora), real · dinheiro em tipo exato e hash de senha lento, como trocas pequenas (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo triângulo de ferro e pela pergunta "melhores para quê?"; nova seção com trocas pequenas (dinheiro exato, hash lento, padrões com desvantagens) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão no dinheiro (o problema do ponto flutuante é representar centavos, não só a velocidade; ensina os dois caminhos, decimal exato e centavos inteiros); o pico do Twitter (acima de 12 mil/s) ao lado da média; decisão reversível × difícil de desfazer; nova seção 7 "Com a IA" (só vantagens; `float` para preço); teste reescrito em cenários (mural interno, `preco: float`); exercício ganha a comparação com a IA; glossário ganha ponto flutuante e decisão reversível; marcadores de tempo recontados |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** uma busca na internet: "qual o melhor banco de dados?". Os resultados se contradizem: "use X", "nunca use X", "Y é o melhor".

**NARRAÇÃO:**
Qual é o melhor banco de dados? Monólito ou microsserviços? Qual a melhor arquitetura?
Se você já pesquisou isso, achou respostas que se contradizem. E não é porque metade das pessoas está errada.
É porque a pergunta está errada.

### 2. O conceito: trade-off (≈ 45 s)

**TELA:** uma balança. Num prato, "o que eu ganho". No outro, "o que eu pago". Exemplos entram e equilibram a balança.

**NARRAÇÃO:**
Em arquitetura, toda escolha é uma troca. Em inglês: um **trade-off**.
Você ganha uma coisa e paga com outra.
Quer os dados sempre perfeitamente iguais em todos os lugares? Talvez o sistema fique mais lento, ou fora do ar quando a rede falhar.
Quer respostas mais rápidas? Talvez aceite mostrar um dado alguns segundos desatualizado.
Quer atender o mundo inteiro com velocidade? Vai pagar com mais complexidade para operar.
Por isso, o trabalho do arquiteto não é achar a solução perfeita. Ela não existe.
O trabalho é **escolher quais dores você aceita** em troca do que você precisa.
E a pergunta certa muda: não é "qual é a melhor tecnologia?". É: **qual problema eu estou resolvendo, e do que eu aceito abrir mão para resolver?**

### 3. Exemplo real: o feed do Twitter (≈ 1 min 5 s)

**TELA:** dois caminhos animados para o mesmo feed. Caminho 1: a pessoa abre o app e o sistema junta tweets de todo mundo que ela segue. Caminho 2: quando alguém tweeta, o tweet é copiado para a "caixa de entrada" de cada seguidor.

**NARRAÇÃO:**
Um caso clássico, com números publicados pelo próprio Twitter em 2012.
Os usuários postavam, em média, quatro mil e seiscentos tweets por segundo, com picos acima de doze mil. Mas abriam o feed trezentas mil vezes por segundo.
Existiam dois jeitos de montar o feed.
**Jeito 1, trabalhar na leitura:** quando você abre o app, o sistema busca todo mundo que você segue, pega os tweets de cada um e junta tudo na hora. Postar é barato. Ler é caro.
**Jeito 2, trabalhar na escrita:** cada pessoa tem uma caixa de entrada pronta. Quando alguém posta, o tweet é copiado para a caixa de cada seguidor. Ler fica baratíssimo. Postar fica caro.
O Twitter começou no jeito 1 e não aguentou. Como as leituras eram muito mais frequentes que as postagens, mudou para o jeito 2.
Mas o jeito 2 tinha um preço: uma celebridade com trinta milhões de seguidores gera trinta milhões de cópias num único tweet.
A solução final foi **misturar**: jeito 2 para quase todo mundo, jeito 1 só para as celebridades.
Nenhum dos dois jeitos era o melhor. A resposta certa veio dos números do problema.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a balança volta. No prato "o que eu pago", aparece o rótulo "explicar a escolha". Depois, duas portas lado a lado: uma de vaivém, com o rótulo "biblioteca de gráficos: decida rápido", e uma pesada, com o rótulo "banco onde moram os pedidos: faça a conta".

**NARRAÇÃO:**
E aqui o trade-off desta aula: pensar assim dá trabalho. Você não pode mais copiar a resposta de alguém.
Toda escolha precisa vir com a justificativa: o que eu ganho, o que eu pago e por que, neste problema, vale a pena.
Mas nem toda escolha merece o mesmo tempo. Pergunte: é fácil desfazer? Trocar a biblioteca de gráficos é uma porta que abre para os dois lados: decida rápido. Escolher o banco onde vão morar os pedidos é difícil de voltar atrás: aí vale fazer a conta com calma.

### 5. A troca aparece em todo lugar (≈ 55 s)

**TELA:** três cartões lado a lado, cada um com a sua pequena balança. "dinheiro: 0,10 + 0,20 ≠ 0,30 no número comum · decimal exato ↔ mais lento · centavos inteiros ↔ cuidar do arredondamento" · "senha: cálculo lento de propósito ↔ entrar fica um pouco mais caro" · "padrão de projeto: resolve um problema ↔ vem com uma lista de desvantagens". No terceiro cartão, a lista "desvantagens" ganha três linhas.

**NARRAÇÃO:**
Essa troca não aparece só em arquitetura grande. Ela está nas decisões pequenas também.
O número com vírgula comum do processador, o **ponto flutuante**, não guarda dez centavos exatamente. Some dez e vinte centavos, e o resultado não dá trinta exatos. Por isso, dinheiro nunca vai em ponto flutuante. Há dois caminhos: um tipo decimal exato, que acerta a conta mas calcula mais devagar, ou guardar os centavos como número inteiro, que é exato e rápido, mas pede cuidado com arredondamento. Numa animação, o ponto flutuante serve muito bem.
Na senha, a troca é feita de propósito: o sistema usa um cálculo **lento** para guardar a senha. Fica um pouquinho mais caro para você entrar, e muito mais caro para quem tenta adivinhar milhões de senhas. Isso volta no módulo quatro.
E até os padrões de projeto famosos vêm com uma lista de desvantagens. Nenhum é de graça. Se nem eles são perfeitos, procurar o código perfeito não faz sentido.

### 6. Da prática (≈ 55 s)

**TELA:** um triângulo com os vértices "escopo", "prazo" e "custo"; no centro, "qualidade". Primeiro, dois vértices acendem e o terceiro cede (fica tracejado), três vezes, um vértice de cada vez. Depois os três acendem travados ao mesmo tempo, e o centro "qualidade" racha, na cor de alerta. Por fim, um cartão: "melhores para quê? velocidade · consistência · disponibilidade · custo · facilidade de mudar".

**NARRAÇÃO:**
Agora um conselho de quem vive isso em projeto real. A gestão de projetos tem um modelo clássico, o **triângulo de ferro**: escopo, prazo e custo. Você fixa dois, e o terceiro cede. Tudo o que foi pedido, na data marcada? Custa mais gente ou mais horas. Mesmo custo e mesmo escopo? Precisa de mais prazo. Data e custo travados? O escopo encolhe.
O problema aparece quando alguém trava os três de uma vez. Aí cede o que fica no meio do triângulo: a **qualidade**. Teste que não é escrito, refatoração empurrada, código que ninguém revisa. A conta chega depois, como defeito e retrabalho.
É o mesmo raciocínio desta aula: alguma coisa sempre cede. A diferença é escolher o que cede, em voz alta, em vez de deixar que ceda sozinho.
E quando alguém pedir "as melhores práticas", pergunte de volta: **melhores para quê?** Velocidade, consistência, disponibilidade, custo, facilidade de mudar? Melhorar uma quase sempre piora outra.

### 7. Com a IA (≈ 25 s)

**TELA:** um cartão gerado pelo tile neutro "IA" com o título "vantagens": quatro linhas com ✓ e nenhuma linha de custo. O prato "o que eu pago" da balança fica vazio e ganha o halo de alerta. Ao lado, um trecho de código genérico, "preco: float", com a palavra "float" circulada.

**NARRAÇÃO:**
Peça à IA, para cada escolha do seu projeto, o que se ganha, o que se paga e em que número a escolha mudaria.
Dois erros comuns. Ela lista vantagens e esquece o custo, ou responde só "depende", sem dizer do quê. Se o prato do custo vier vazio, a análise não acabou.
E, no código, ela ainda escreve preço como número de ponto flutuante. Procure por isso em todo código que mexe com dinheiro.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: não existe solução perfeita. Existe a troca certa para o seu problema, e quem decide são os números e os requisitos, não a moda.
Na próxima aula: o erro oposto, que é construir o que você ainda não precisa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um mural interno de uma empresa de 200 pessoas: todo mundo posta muito, e quase ninguém abre o mural. Você monta o mural na leitura ou na escrita? Por quê?
2. A IA gerou, no modelo do produto da loja, o campo `preco: float`. O que está errado, e quais são as duas correções possíveis?
3. Num projeto, alguém fixou escopo, prazo e custo ao mesmo tempo. O que acaba cedendo, e como isso aparece depois?

<details><summary>Respostas</summary>

1. Na leitura. Aqui a operação mais frequente é postar, e montar na escrita copiaria cada post para todos sem que quase ninguém leia. É o caso contrário ao do Twitter, e os números do problema decidem.
2. Ponto flutuante não guarda centavos exatamente, e a soma de preços erra. Correções: um tipo decimal exato, ou guardar o valor em centavos como número inteiro.
3. A qualidade, que fica no centro do triângulo de ferro: testes não escritos, refatoração adiada, código sem revisão. Aparece depois como defeito e retrabalho.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Para cada escolha abaixo, escreva **o que se ganha** e **o que se paga**:

1. Guardar o número de curtidas num contador separado, em vez de contar as curtidas toda vez.
2. Mostrar o feed a partir de um cache, em vez de buscar no banco a cada abertura.
3. Enviar o e-mail de confirmação do pedido por uma fila, em vez de enviar na hora.
4. Guardar os preços num tipo decimal exato, em vez do número com vírgula comum do processador.

Bônus: pense numa escolha técnica que você já fez ou viu alguém fazer. Ela foi justificada com o que se ganhava **e** com o que se pagava? E ela era fácil ou difícil de desfazer?

Com a IA: peça ao Claude Code, ou à IA que você usa, o ganho e o custo dos quatro itens acima. Compare com os seus. Marque onde ela só listou vantagens, e onde ela acertou um custo que você não tinha visto.

## Frase-resumo

> **Não existe solução perfeita: existe a troca certa para o seu problema. Diga sempre o que ganha e o que paga.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trade-off | a troca: ganhar uma coisa pagando com outra |
| Trabalhar na leitura | calcular o resultado na hora em que alguém pede |
| Trabalhar na escrita | calcular o resultado antes, no momento em que o dado chega |
| Fan-out | um evento que se multiplica em muitas operações (um tweet → milhões de cópias) |
| Ponto flutuante | o número com vírgula comum do processador: rápido, mas aproximado; nunca para dinheiro |
| Decisão reversível | escolha fácil de desfazer; merece menos análise do que uma difícil de voltar atrás |
| Triângulo de ferro | escopo, prazo e custo: fixe dois e o terceiro cede; travar os três sacrifica a qualidade |
