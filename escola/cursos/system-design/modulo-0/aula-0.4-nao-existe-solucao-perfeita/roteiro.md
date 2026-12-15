# Aula 0.4 — Não existe solução perfeita, existe trade-off

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~10,4 min de narração (≈ 1.815 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno explica qualquer escolha técnica dizendo o que ganha, o que perde e por quê, em vez de procurar "a melhor tecnologia". |
| Pré-requisito | Aulas 0.1 a 0.3 |
| Fontes (internas, não narradas) | DDIA cap. 1 (Twitter, pp. 9–11) · IEEE 754 (ponto flutuante binário) · Amazon, carta aos acionistas de 2015 (decisões de "porta de mão dupla") · S2 K6, K7 · S3 insights I2-47, I2-58 · E1, vídeo `E1:V34` [17:01–19:00] (triângulo de ferro; qualidade no centro, sacrificada quando os três vértices travam) · `E1:V58` [03:30–05:01] (todo padrão de projeto tem desvantagens) · `E1:V35` [11:01–11:40] (precisão exata × velocidade) · `E1:V05` [11:00–12:30] ("melhores para quê?") · `E1:V19` (hash lento de propósito, detalhado na 4.3). Não usado, por precisão: "trava pessimista ou otimista destrói a vazão" (otimista quase não custa com pouca contenção) · checagem de fatos 2026-12-15: Amazon, carta aos acionistas de 2015 (decisões Tipo 1, "one-way doors", e Tipo 2, "two-way doors"), https://sec.gov/Archives/edgar/data/1018724/000119312516530910/d168744dex991.htm (lido 2026-12-15) · palestra "Timelines at Scale" (R. Krikorian, Twitter, QCon 2012) resumida em https://highscalability.com/the-architecture-twitter-uses-to-deal-with-150m-active-users/ (lido 2026-12-15: 300 mil leituras de feed/s, >12 mil tweets/s em grandes eventos, contas com 23–31 milhões de seguidores; 4.600/s e 75 seguidores do DDIA cap. 1 não reconferidos) |
| Aplicação de referência | Twitter/X (feed pré-calculado vs na hora), real · dinheiro em tipo exato e hash de senha lento, como trocas pequenas (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P3, P5 e P10 do banco (`banco-de-perguntas.md`, 14 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo triângulo de ferro e pela pergunta "melhores para quê?"; nova seção com trocas pequenas (dinheiro exato, hash lento, padrões com desvantagens) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão no dinheiro (o problema do ponto flutuante é representar centavos, não só a velocidade; ensina os dois caminhos, decimal exato e centavos inteiros); o pico do Twitter (acima de 12 mil/s) ao lado da média; decisão reversível × difícil de desfazer; nova seção 7 "Com a IA" (só vantagens; `float` para preço); teste reescrito em cenários (mural interno, `preco: float`); exercício ganha a comparação com a IA; glossário ganha ponto flutuante e decisão reversível; marcadores de tempo recontados · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 14 perguntas em `banco-de-perguntas.md`; narração sem mudança (876 palavras); nova seção "Para aprofundar" (A1 a conta do Twitter: proporção e fan-out; A2 ver o ponto flutuante errar, o decimal certo e as parcelas em centavos; A3 o cartão de uma escolha; A4 portas de mão dupla e de mão única); teste com ponteiros; glossário ganha "proporção leitura/escrita" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

> Nota interna (não narrada): conferido em 2026-12-15 no resumo público da mesma palestra do Twitter (High Scalability, 2013): ~300 mil leituras de feed/s, picos acima de 12 mil tweets/s em grandes eventos, contas com 23 a 31 milhões de seguidores. [não verificado: a média de 4.600 tweets/s e os ~75 seguidores por tweet vêm do DDIA cap. 1, que não foi aberto nesta checagem (página da O'Reilly bloqueada); o resumo de 2013 dá ~5 mil/s de média diária.]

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

### 7. Aprofundando (≈ 4 min 37 s)

**TELA:** a balança da seção 2 volta, com os pratos "o que eu ganho" e "o que eu pago". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico: toda escolha é uma troca. Agora, quatro partes para fazer essa troca com números e por escrito: a conta do Twitter, o ponto flutuante errando na sua frente, o cartão de uma escolha e as portas de mão única e de mão dupla.

#### A1 — A conta do Twitter: proporção e fan-out

**TELA:** os números de 2012 (fonte no canto: *Designing Data-Intensive Applications*, cap. 1). Conta 1: "300.000 aberturas do feed/s ÷ 4.600 tweets/s ≈ 65 leituras por tweet". Uma seta: "muita leitura → pague na escrita".

**NARRAÇÃO:**
Os números de dois mil e doze, citados no livro *Designing Data-Intensive Applications*, permitem duas contas que decidem o caso.
A primeira é a **proporção entre leitura e escrita**. Trezentas mil aberturas do feed por segundo, divididas por quatro mil e seiscentos tweets por segundo, dão umas sessenta e cinco leituras para cada tweet. Com tanta leitura, vale pagar na escrita para a leitura ficar barata.

**TELA:** conta 2, o fan-out: um tweet se abrindo em leque para as caixas de entrada. "≈ 75 seguidores por tweet, em média · 4.600 × 75 ≈ 345.000 gravações/s: alto, mas possível". Depois, uma conta com "30.000.000 seguidores": o leque explode em "30 milhões de gravações num tweet só", com o halo de alerta e a etiqueta "a exceção".

**NARRAÇÃO:**
A segunda conta é o custo da escrita. Copiar um tweet para a caixa de cada seguidor tem nome: **fan-out**, que é espalhar em leque. Em média, cada tweet ia para uns setenta e cinco seguidores. Quatro mil e seiscentos vezes setenta e cinco dá umas trezentas e quarenta e cinco mil gravações por segundo nas caixas de entrada. É alto, mas possível.
Agora, para uma conta com trinta milhões de seguidores, um tweet sozinho vira trinta milhões de gravações. Aí está a exceção.

**TELA:** a regra, em duas linhas: "muita leitura por escrita → trabalhe na escrita" · "quem tem seguidores demais → trabalhe na leitura". Pequeno: "aula 5.6".

**NARRAÇÃO:**
A regra que sai das contas: muita leitura por escrita, trabalhe na escrita. Quem tem seguidores demais, trabalhe na leitura. O Twitter fez os dois, cada um onde a conta pedia. A aula cinco ponto seis aprofunda.

#### A2 — Veja o ponto flutuante errar (e o jeito certo)

**TELA:** um console do Python:
```
>>> 0.1 + 0.2
0.30000000000000004
```
Ao lado, em tinta: "0,1 em base 2 não é exato · como 1/3 em base 10 = 0,333…".

**NARRAÇÃO:**
Agora, veja o ponto flutuante errar na sua frente. Abra o console do Python, ou o do navegador, em JavaScript, e digite zero ponto um mais zero ponto dois. A resposta não é zero vírgula três. É zero vírgula três, seguido de uma fila de zeros e um quatro no final.
Por quê? O número com vírgula comum guarda uma aproximação em base dois. E zero vírgula um não tem representação exata em base dois, assim como um terço não tem em base dez: vira zero vírgula três, três, três, sem fim.

**TELA:** caminho 1, decimal exato:
```
>>> from decimal import Decimal
>>> Decimal("0.10") + Decimal("0.20")
Decimal('0.30')
>>> Decimal(0.1)
Decimal('0.1000000000000000055511151231257827021181583404541015625')
```
As aspas de `Decimal("0.10")` ganham um círculo ✓; a última linha ganha o halo de alerta.

**NARRAÇÃO:**
O primeiro caminho certo é o **decimal exato**. No Python, crie o decimal a partir de texto, com aspas: decimal de zero ponto dez mais decimal de zero ponto vinte dá zero vírgula trinta, exato.
Cuidado com as aspas. Se você escrever o decimal de zero ponto um sem aspas, ele copia a aproximação do ponto flutuante, e você vê na tela aquele número enorme, com dezenas de casas depois da vírgula.

**TELA:** caminho 2, centavos inteiros: "R$ 19,90 → 1990". Depois: "R$ 100,00 em 3 parcelas = 10.000 ÷ 3 = 3.333, sobra 1" → "3.333 + 3.333 + 3.334 = 10.000 ✓".

**NARRAÇÃO:**
O segundo caminho é guardar **centavos inteiros**. Dezenove e noventa vira mil novecentos e noventa. Somar e subtrair inteiros é exato.
O cuidado é na divisão. Cem reais em três parcelas são dez mil centavos divididos por três: três mil trezentos e trinta e três, com sobra de um centavo. As parcelas ficam três mil trezentos e trinta e três, três mil trezentos e trinta e três e três mil trezentos e trinta e quatro. A sobra vai para uma delas, e a soma fecha os cem reais.

**TELA:** no PostgreSQL, duas colunas: "exato: `numeric` (ex.: `numeric(12,2)`)" · "ponto flutuante: `real`, `double precision`". Depois, um terminal do `psql` com `\d nome_da_tabela` e a lista de colunas, com a coluna de tipo circulada. Ao lado: "ou abra a migração que cria a tabela".

**NARRAÇÃO:**
No banco de dados, o tipo também importa. No PostgreSQL, o tipo numeric, por exemplo numeric doze vírgula dois, é exato. Já real e double precision são ponto flutuante.
Para conferir uma tabela, abra o arquivo que a cria, a migração. Ou, no psql, digite barra d e o nome da tabela: a lista mostra o tipo de cada coluna.

#### A3 — O cartão de uma escolha

**TELA:** um cartão de seis linhas, preenchido com o exemplo "contador de curtidas separado":
- **Decisão** · guardar o número de curtidas num contador, em vez de contar toda vez
- **O que ganho** · o post abre rápido, sem contar milhares de linhas
- **O que pago** · uma cópia que pode ficar diferente do original (aula 0.2) e o trabalho de mantê-la certa
- **Por que vale aqui** · o post é aberto muito mais vezes do que é curtido
- **Que número mudaria a escolha** · se contar na hora levasse poucos milissegundos, o contador não pagaria o custo
- **Fácil de desfazer?** · sim: dá para apagar o contador e voltar a contar

**NARRAÇÃO:**
Para não esquecer metade da balança, escreva toda escolha importante num cartão de seis linhas. Vamos preencher um, com o contador de curtidas.
Decisão: guardar o número de curtidas num contador, em vez de contar toda vez.
O que ganho: o post abre rápido, sem contar milhares de linhas.
O que pago: uma cópia que pode ficar diferente do original, como na aula passada, e o trabalho de mantê-la certa.
Por que vale aqui: o post é aberto muito mais vezes do que é curtido.
Que número mudaria a escolha: se contar as curtidas na hora levasse poucos milissegundos, o contador não pagaria o custo.
Fácil de desfazer? Sim: dá para apagar o contador e voltar a contar.
Se a linha "o que pago" ficar vazia, a análise não acabou.

#### A4 — Portas de mão dupla e de mão única

**TELA:** as duas portas da seção 4 voltam. A de vaivém ganha o rótulo "mão dupla: desfaz com pouco custo → rápido, poucas pessoas". A pesada, "mão única: difícil ou impossível de desfazer → calma, conta e conversa". No canto: "carta aos acionistas da Amazon, 2015".

**NARRAÇÃO:**
Por último, as portas. Na carta aos acionistas de dois mil e quinze, a Amazon separou as decisões em dois tipos.
As de **mão única** são difíceis ou impossíveis de desfazer. Merecem calma, conta e conversa.
As de **mão dupla** se desfazem com pouco custo. Devem ser tomadas rápido, por poucas pessoas.

**TELA:** os dois erros, lado a lado. "Tudo como mão única": um time em volta de um botão, com um calendário de uma semana. "Mão única como mão dupla": o formato do número do pedido escolhido às pressas, já impresso em notas e mensagens, com um cadeado. Embaixo, a pergunta: "se eu errar, quanto custa voltar atrás?".

**NARRAÇÃO:**
Os dois erros são simétricos.
Tratar tudo como mão única deixa o time lento, discutindo a cor de um botão por uma semana.
Tratar uma mão única como mão dupla gera o erro caro. Por exemplo, escolher às pressas o formato do número do pedido, que vai impresso em notas e mensagens aos clientes, e descobrir depois que ele não pode mais mudar.
A pergunta que separa os dois tipos é uma só: se eu errar, quanto custa voltar atrás?

### 8. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Para esta escolha da minha loja, 'guardar o número de curtidas num contador', diga o que se ganha, o que se paga e em que número a escolha mudaria." A resposta (exemplo), um cartão com o título "vantagens": quatro linhas com ✓, "o post abre rápido · menos carga no banco · escala melhor · boa prática", e nenhuma linha de custo. Embaixo: "em que número mudaria? depende". A balança da aula volta: o prato "o que eu pago" fica vazio e ganha o halo de alerta.

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: para uma escolha do seu projeto, peça o que se ganha, o que se paga e em que número a escolha mudaria.
Voltaram quatro vantagens e nenhum custo. E, na pergunta do número, só "depende", sem dizer do quê. São os erros típicos deste assunto. Se o prato do custo vier vazio, a análise não acabou. Pergunte de volta: o que eu pago com isso? E depende de quê?

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Preencha o cartão de seis linhas para a escolha do formato do número do pedido. Depois, escreva a função que soma os itens do carrinho." A resposta (exemplo): o cartão, com a última linha "Fácil de desfazer? sim, é só um campo"; e um trecho de código genérico, "soma: float = 0.0 · para cada item: soma += item.preco". Marcas em tinta: "vai impresso em notas e mensagens → mão única (A4)" · a palavra "float" circulada: "dinheiro em ponto flutuante (A2) → Decimal("…") ou centavos inteiros".

**NARRAÇÃO:**
Agora, aprofundando. Peça o cartão de seis linhas para uma escolha, e um código que mexe com dinheiro.
No cartão, a linha "fácil de desfazer?" veio com "sim, é só um campo". Mas o número do pedido vai impresso em notas e em mensagens aos clientes. Pelo A quatro, é uma porta de mão única: merece calma, conta e conversa.
E, no código, ela ainda escreve preço como número de ponto flutuante. Você viu no A dois o que acontece: zero vírgula um mais zero vírgula dois não dá zero vírgula três. Troque por decimal criado a partir de texto, ou por centavos inteiros. Procure por isso em todo código que mexe com dinheiro.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: não existe solução perfeita. Existe a troca certa para o seu problema, e quem decide são os números e os requisitos, não a moda.
Na próxima aula: o erro oposto, que é construir o que você ainda não precisa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um mural interno de uma empresa de 200 pessoas: todo mundo posta muito, e quase ninguém abre o mural. Você monta o mural na leitura ou na escrita? Por quê? *(→ §3; A1)*
2. A IA gerou, no modelo do produto da loja, o campo `preco: float`. O que está errado, e quais são as duas correções possíveis? *(→ §5; §8; A2)*
3. Num projeto, alguém fixou escopo, prazo e custo ao mesmo tempo. O que acaba cedendo, e como isso aparece depois? *(→ §6)*

<details><summary>Respostas</summary>

1. Na leitura. Aqui a operação mais frequente é postar, e montar na escrita copiaria cada post para todos sem que quase ninguém leia. É o caso contrário ao do Twitter, e os números do problema decidem. (§3; A1)
2. Ponto flutuante não guarda centavos exatamente, e a soma de preços erra. Correções: um tipo decimal exato, ou guardar o valor em centavos como número inteiro. (§5; A2)
3. A qualidade, que fica no centro do triângulo de ferro: testes não escritos, refatoração adiada, código sem revisão. Aparece depois como defeito e retrabalho. (§6)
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
| Proporção leitura/escrita | quantas leituras acontecem para cada escrita; decide se vale trabalhar na escrita |
