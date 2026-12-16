# Aula 00.1 — Como este curso funciona

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 00 · Antes de começar: como estudar este curso |
| Duração-alvo | ~11,3 min de narração (≈ 1.977 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe como o curso está organizado (o Módulo 00 de abertura e dezessete módulos em três níveis, uma aula por conceito, com o bloco "Com a IA" em cada aula), usa o teste opcional, a prova de nível e o mapa, escolhe o seu **projeto-espinha** e sabe que acompanha o curso com qualquer IA. |
| Pré-requisito | nenhum (é a primeira aula) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V05` [11:00–14:01] (o valor sai da execução e vai para o julgamento; "melhores práticas para quê?") · E1, vídeo `E1:V08` [14:31–19:30] (um projeto único que cresce e fabrica os próprios problemas) · S3 insights I1-02, I1-13, I2-79 · `../../GRADE.md` (níveis, provas) · `../../../../METODOLOGIA.md` §0–§3 · mapa de necessidades v2, decisão #9 e G14 |
| Aplicação de referência | o próprio curso e a escola (real); o projeto-espinha do aluno, com "loja (exemplo)", a loja do aluno, como exemplo na tela (simulado) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P5, P6 e P8 do banco (`banco-de-perguntas.md`, 10 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | v0.1 (2026-12-04): exemplo do projeto-espinha trocado de "agenda de clínica" para "loja (exemplo)", o padrão do curso (O1, aplicada por recomendação (dono avalia)); a narração muda numa frase da seção 4 e foi recontada: 847 palavras · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção da contagem de módulos (dezessete nos três níveis, mais o 00; a narração dizia "dezessete, contando este"); o formato da aula na seção 3 ganha o bloco "Com a IA"; nova seção 8 "Com a IA" (a IA infla o projeto e concorda com você); teste reescrito em cenários; glossário ganha "Com a IA"; marcadores de tempo recontados · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 10 perguntas em `banco-de-perguntas.md`; a seção 3 ganha uma frase sobre os ponteiros do teste (967 → 978 palavras); nova seção "Para aprofundar" (A1 teste, ponteiros e prova de nível; A2 fabricar o problema com número; A3 o tamanho certo do projeto-espinha); teste com ponteiros; glossário ganha "ponteiro" e "fabricar o problema" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo); o §3 ganha o bloco "Aprofundando" no formato da aula (TELA e uma frase), e "aulas curtas" vira "aulas" · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma folha em branco com o título em tinta "o sistema que você quer construir". Em volta, nomes de tecnologia caem e se empilham sem ordem: "cache", "fila", "microsserviços", "sharding", "nuvem". A pilha balança.

**NARRAÇÃO:**
Você quer aprender a projetar sistemas. Abre a internet e encontra uma pilha de nomes: cache, fila, microsserviços, sharding, nuvem. Tudo parece urgente, e nada parece ter um começo.
Esta aula é o mapa. Em poucos minutos, você vai saber como o curso está organizado, como cada aula funciona e qual é o projeto que vai acompanhar você do primeiro ao último módulo.

### 2. O mapa: três níveis, dezessete módulos (≈ 50 s)

**TELA:** a pilha de nomes se desfaz e vira um mapa de metrô horizontal, em tinta e cinza (sem cores de peça). Uma plataforma de embarque com o rótulo "00". Depois, três linhas: "Nível 1 · Fundamentos" (estações 0 a 4), "Nível 2 · Sistemas que aguentam" (estações 5 a 9) e "Nível 3 · Arquiteto" (estações 10 a 16). No fim de cada linha, um portão com o rótulo "prova de nível". Uma seta curva sai de antes do primeiro portão e entra depois dele, com o rótulo "quem já sabe, pula".

**NARRAÇÃO:**
O curso tem três níveis.
O **Nível um, Fundamentos**, é para quem começa do zero: como pensar em sistemas, como o computador e a rede funcionam, APIs, dados e segurança básica.
O **Nível dois, Sistemas que aguentam**, é para quem já programa: requisitos e estimativas, desempenho, confiabilidade, modelos de dados e evolução.
O **Nível três, Arquiteto**, é para quem projeta: fronteiras de domínio, dados distribuídos, eventos, nuvem e projetos completos, de ponta a ponta.
São dezessete módulos nos três níveis, mais este de abertura, e pouco mais de cem aulas. Cada aula ensina **um conceito só**.
No fim de cada nível existe uma **prova de nível**. Ela serve para quem já trabalha na área: se você já domina os fundamentos, faz a prova do Nível um e pula direto para o dois. Para quem está começando, a prova fecha o nível e mostra se o conhecimento se juntou.

### 3. Como cada aula funciona (≈ 1 min 25 s)

**TELA:** uma aula em miniatura, como uma faixa de blocos em ordem: "pergunta" → "conceito" → "exemplo real" → "o que você abre mão" → "da prática" → "aprofundando" → "com a IA" → "resumo". Entre alguns blocos, um pequeno marcador com o rótulo "checagem". Abaixo da faixa, três caixas menores: "teste (opcional)", "exercício", "glossário". A caixa do teste tem um cadeado aberto.

**NARRAÇÃO:**
Toda aula segue a mesma ordem, para você não gastar energia descobrindo o formato.
Começa com uma **pergunta**. Vem o **conceito** e, logo depois, um **exemplo real**, quase sempre um aplicativo que você conhece.
Depois, **o que você abre mão**. Em arquitetura, toda ideia tem um custo, e a aula diz qual é.
Aí entra a **Da prática**: o que quem já fez isso no trabalho sabe e o livro não conta. Quando for opinião, a aula avisa que é opinião.
Em seguida, o **Aprofundando**: tudo o que vai além do básico, como as contas, os casos e o como fazer, narrado na própria aula, em partes com nome, A um, A dois, e assim por diante. Nada fica para ler depois.
Por último, o **Com a IA**: a aula feita com uma IA, na sua frente. Primeiro o básico, depois o aprofundamento, com os erros que ela costuma cometer, para você pegar antes que entrem no seu projeto.
E a aula fecha com uma frase-resumo.
Em alguns pontos, a tela para e pergunta se está fazendo sentido. Se tiver dúvida, pergunte ali mesmo: o tutor responde, e a aula continua.
No fim, há um **teste de três perguntas**. Ele é opcional: não bloqueia nada e não dá nota. Serve para você ver o que ficou. Cada pergunta diz em que trecho da aula está a resposta. Depois vem um **exercício curto**, aplicado a um sistema de verdade, e um glossário com os termos da aula.

### 4. O projeto-espinha (≈ 1 min 10 s)

**TELA:** na plataforma "00", surge um tile na cor de acento com o rótulo "seu projeto" e, embaixo, escrito à mão: "loja (exemplo)". O tile embarca no trem. A cada estação, ganha uma etiqueta: "1 · caminho da requisição", "3 · modelo de dados", "5 · números de carga", "6 · cache, se os números pedirem", "12 · estoque sem venda dupla". Na estação 16, o tile se abre num desenho completo com o rótulo "redesenho final". Por último, uma frase em tinta: "uma peça só entra com o problema que ela resolve".

**NARRAÇÃO:**
Agora, a peça mais importante do curso, e ela é sua: o **projeto-espinha**.
Escolha um sistema para acompanhar você do começo ao fim. Pode ser o clone de um app que você usa, como um delivery. Pode ser o sistema em que você trabalha. Ou o padrão do curso: a loja do aluno.
Cada módulo termina com um exercício que acrescenta **uma capacidade nova** a esse projeto. No Módulo um, você desenha o caminho de uma requisição. No três, o modelo de dados. No cinco, os números de carga. No seis, o cache, se os números pedirem. E assim por diante.
No Módulo dezesseis, o último, você redesenha o projeto inteiro, com cada escolha justificada.
Por que um projeto só, e não um exercício solto por aula? Porque é convivendo com o mesmo sistema que as peças se ligam. O cache do Módulo seis mexe no modelo de dados do três, e você vê o sistema reagir.
E uma regra para o projeto não virar um monstro: **uma peça só entra quando você tem o problema que ela resolve**. Ainda não tem o problema? Você pode fabricá-lo. Gere carga de teste, insira milhões de registros fictícios, derrube uma instância de propósito. Aí a peça entra com um número que a justifica.

### 5. Com IA, qualquer IA (≈ 30 s)

**TELA:** o tile do projeto no centro. À esquerda, o rótulo "você: pergunta, decide, revisa". À direita, um tile neutro em cinza com o rótulo "IA: ajuda a construir". Embaixo, três tiles genéricos, "IA A", "IA B", "IA C", e o rótulo "o método é o mesmo".

**NARRAÇÃO:**
Este curso ensina a construir **com uma IA ao lado**. Nas aulas práticas, você vai ver o trabalho feito no Claude Code, mas pode acompanhar com a IA que você já usa. O que se ensina não é a ferramenta: é o raciocínio, as perguntas certas e a revisão.
A divisão é simples. A IA ajuda a escrever. **Você pergunta, decide e revisa.** E toda decisão que entra no seu projeto, você precisa conseguir explicar com as suas palavras. A próxima aula mostra como fazer isso.

### 6. O que você abre mão (≈ 20 s)

**TELA:** uma balança. No prato "o que eu ganho": "as peças se ligam" e "um sistema que eu sei defender". No prato "o que eu pago": "tempo fora do vídeo" e "escolher sozinho".

**NARRAÇÃO:**
O custo deste formato: o projeto-espinha pede tempo fora do vídeo. Um exercício leva de dez minutos a uma hora, e ninguém escolhe o sistema por você.
O ganho é que, no fim, você não tem só um monte de aulas assistidas. Tem um sistema que você projetou e consegue defender, decisão por decisão.

### 7. Da prática (≈ 35 s)

**TELA:** dois cartões lado a lado com o mesmo pedido para a IA: "implemente com as melhores práticas". No primeiro, o código aparece direto. No segundo, antes do código, surgem perguntas em tinta: "melhor para quê? latência? custo? consistência?" e "e se chegarem dois pedidos ao mesmo tempo?". O segundo cartão ganha o ✓.

**NARRAÇÃO:**
Uma observação de quem trabalha com arquitetura há anos: a IA deixou o **fazer** muito mais barato. Escrever código ficou rápido. O que ganhou valor foi o **julgar**: qual solução escolher e qual dor aceitar.
Pedir "use as melhores práticas" não diz nada. Melhores para quê? Para responder rápido, para custar pouco, para nunca mostrar um dado errado? Cada uma melhora uma coisa e piora outra.
Duas pessoas com a mesma IA chegam a resultados muito diferentes. A diferença está nas perguntas que elas fazem antes de aceitar a resposta. É isso que este curso treina.

### 8. Aprofundando (≈ 4 min 29 s)

**TELA:** a faixa de blocos da seção 3 volta; o bloco "aprofundando" acende.

**NARRAÇÃO:**
Até aqui, o básico. Agora, o aprofundamento: a parte de cada aula que vai além do básico, com as contas, os casos e o como fazer. Nesta aula são três: o teste e a prova, como fabricar um problema, e o tamanho certo do seu projeto.

#### A1 — O teste, os ponteiros e a prova de nível

**TELA:** uma tabela escrita à mão, linha por linha: "· Quando aparece · Para que serve · Bloqueia?".
- **Checagem** · no meio da aula, numa pausa · ver se o trecho fez sentido; o tutor responde a dúvida na hora · não
- **Teste da aula** · no fim de cada aula, 3 perguntas · você ver o que ficou · não, nem dá nota
- **Prova de nível** · no fim de cada um dos três níveis · quem já trabalha: mostrar que domina e pular o nível; quem estuda: ver se o nível se juntou · não bloqueia o curso; diz por onde seguir

**NARRAÇÃO:**
Três coisas parecidas, com funções diferentes.
A **checagem** aparece no meio da aula, numa pausa. Serve para ver se o trecho fez sentido, e o tutor responde a dúvida na hora. Não bloqueia.
O **teste da aula** aparece no fim de cada aula, com três perguntas. Serve para você ver o que ficou. Não bloqueia e nem dá nota.
A **prova de nível** aparece no fim de cada um dos três níveis. Para quem já trabalha na área, serve para mostrar que domina e pular o nível. Para quem está estudando, serve para ver se o nível se juntou. Ela também não bloqueia o curso: ela diz por onde seguir.

**TELA:** uma pergunta de teste com o ponteiro ao lado, e três etiquetas que se abrem dele: "`→ §3` · seção 3 desta aula (1. Abertura, 2. …)" · "`→ A2` · parte A2 do Aprofundando desta aula" · "`→ aula X.Y §n` · seção n de uma aula anterior (ex.: num teste do Módulo 1, `→ aula 0.3 §4`)". Embaixo: "sempre algo que você já viu".

**NARRAÇÃO:**
Ao lado de cada pergunta existe um **ponteiro**: a indicação de onde a resposta foi ensinada.
Ele tem três formas. O símbolo de seção com um número, como seção três, aponta para a seção três desta aula; as seções são numeradas, começando pela abertura, que é a um. A dois aponta para a parte A dois do aprofundamento desta aula, como as que você está vendo agora. E "aula X ponto Y, seção n" aponta para uma aula anterior. Por exemplo, num teste do Módulo um, "aula zero ponto três, seção quatro" aponta para uma aula do Módulo zero, que você já terá visto.
O ponteiro aponta sempre para algo que você já viu: esta aula ou uma anterior. Nenhuma pergunta cobra o que ainda não foi ensinado.

**TELA:** três passos em sequência: "vá ao ponteiro" → "releia só aquele trecho" → "feche o material e responda sem olhar".

**NARRAÇÃO:**
Errou uma pergunta? Vá ao ponteiro e releia só aquele trecho. Depois feche o material e tente responder de novo, sem olhar. A próxima aula mostra por que fechar o material ajuda tanto.
E a prova de nível, para quem já trabalha, serve para decidir onde começar. Quem passa na prova do Nível um começa no Nível dois. Quem erra uma parte volta só às aulas daquela parte, não ao nível inteiro.

#### A2 — Fabricar o problema: três jeitos e o número que cada um dá

**TELA:** a frase da seção 4 volta: "uma peça só entra com o problema que ela resolve". Embaixo, uma tabela que se preenche linha por linha: "Jeito · O que você faz · O número que sai".
- **Carga de teste** · um programa dispara muitos pedidos ao mesmo tempo (ferramentas como k6 ou JMeter) · quanto cada pedido demora e quantos pedidos por segundo o sistema aguenta antes de começar a errar
- **Registros fictícios** · um script insere, por exemplo, um milhão de produtos inventados no banco · quanto a busca ou a listagem demora com mil registros e com um milhão
- **Instância derrubada** · você para de propósito uma parte do sistema (o servidor, o processo que manda e-mail) · quantos pedidos falharam e quanto tempo levou para voltar

**NARRAÇÃO:**
A regra do projeto-espinha diz que uma peça só entra quando você tem o problema que ela resolve. Só que, num projeto de estudo, quase nunca há usuários de verdade para criar o problema. Então você cria o problema de propósito, e mede.
Existem três jeitos, e cada um dá um número.
**Carga de teste**: um programa dispara muitos pedidos ao mesmo tempo contra o seu sistema. Ferramentas como k6 ou JMeter fazem isso. O número que sai é quanto tempo cada pedido demora e quantos pedidos por segundo o sistema aguenta antes de começar a errar.
**Registros fictícios**: um script insere, por exemplo, um milhão de produtos inventados no banco. O número é quanto a busca ou a listagem demora com mil registros e com um milhão.
**Instância derrubada**: você para de propósito uma parte do sistema, como o servidor ou o processo que manda e-mail. O número é quantos pedidos falharam e quanto tempo levou para voltar.

**TELA:** valores de exemplo. Um pedido da loja como uma barra de tempo: "sem e-mail: 0,3 s". Ao lado, a mesma barra com o e-mail dentro: "com o e-mail dentro: 4 s". A diferença ganha o rótulo "3,7 s que a fila tira da espera do cliente". Por último, em tinta: "sem número, a peça espera".

**NARRAÇÃO:**
Um exemplo, com valores de exemplo. A loja manda o e-mail de confirmação dentro do pedido. Você dispara mil pedidos de teste e mede: o pedido demora três décimos de segundo sem o e-mail, e quatro segundos com o e-mail dentro. Agora a fila tem um número que a justifica: ela tira três vírgula sete segundos da espera do cliente.
Você não precisa saber usar essas ferramentas agora. Os Módulos cinco, seis e sete ensinam a medir carga, tempo e falha. Por enquanto, guarde a ideia: sem número, a peça espera.

#### A3 — O tamanho certo do projeto-espinha

**TELA:** um checklist de quatro itens, escrito à mão: "1 · dá para explicar em 1 minuto?" · "2 · guarda dados que mudam?" · "3 · tem uma ação principal que não pode falhar?" · "4 · tem 2 ou 3 tipos de usuário?".

**NARRAÇÃO:**
Por último, quatro perguntas para conferir o tamanho do seu projeto.
Um: dá para explicar em um minuto? Se não dá, está grande demais para começar.
Dois: ele guarda dados que mudam? Pedidos, horários, mensagens, estoque. Um sistema que não guarda nada quase não tem o que projetar: não há dado para crescer, para perder ou para ficar diferente entre duas cópias.
Três: tem uma ação principal que não pode falhar? Fechar um pedido, marcar um horário, enviar uma mensagem. É nela que os módulos vão fazer as perguntas difíceis.
Quatro: tem dois ou três tipos de usuário? Cliente e atendente, por exemplo. Isso já cria perguntas de quem pode ver e fazer o quê.

**TELA:** uma régua com três marcas. À esquerda, "pequeno demais: calculadora que não guarda nada" (o item 2 fica riscado). À direita, "grande demais: clone completo de marketplace, com vendedores, vídeo e logística, desde o dia 1" (o item 1 fica riscado). No meio, com ✓: "agenda de um salão: clientes, profissionais, lembrete antes do horário".

**NARRAÇÃO:**
Pequeno demais: uma calculadora que não guarda nada. Ela falha na pergunta dois.
Grande demais: o clone completo de um marketplace, com vendedores, vídeo e logística, desde o primeiro dia. Falha na pergunta um.
No meio: a agenda de um salão, com clientes, profissionais e um lembrete antes do horário.
A ambição pode ser grande. O projeto começa pequeno e cresce um módulo por vez.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com um selo pequeno no canto: "demonstração · a IA executa, você julga". O pedido, digitado: "Este é o meu projeto-espinha: 'loja do aluno: clientes veem os produtos, fazem o pedido e pagam'. Não me dê a resposta: faça três perguntas que me ajudem a ver se o tamanho está certo." A resposta da IA, num balão neutro (exemplo): "1 · Quem usa a loja? · 2 · Qual ação não pode falhar? · 3 · Você já pensou em usar microsserviços para escalar desde o começo?". Um cartão "confira": "1 e 2 ✓ são perguntas" · "3 ✗ é uma peça disfarçada de pergunta: que problema ela resolve?".

**NARRAÇÃO:**
Agora, uma demonstração do que esta aula ensinou, feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
Primeiro, o básico. Cole a frase do seu projeto e peça perguntas, não respostas: "faça três perguntas que me ajudem a ver se o tamanho está certo".
Leia o que voltou. As duas primeiras são boas: quem usa, e qual ação não pode falhar. A terceira parece pergunta, mas traz uma peça pronta: microsserviços desde o começo. Aplique a regra do projeto: que problema essa peça resolve? A sua loja ainda não tem cliente. A peça espera.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Confira a minha loja nas quatro perguntas de tamanho. Para cada peça que você sugerir, diga o problema que ela resolve e como eu fabrico esse problema para medir." A resposta (exemplo): "✓ explica em 1 min · ✓ guarda pedidos · ✓ fechar o pedido não pode falhar · ✓ cliente e atendente. Sugiro também: fila (escalabilidade futura), cache (boas práticas), 3 servidores (alta disponibilidade)." O tile do projeto, na cor de acento, fica pequeno; as três peças sugeridas caem em volta dele, ganham o halo de alerta e a etiqueta "que problema? que número?". Depois, o aluno escreve: "acho que preciso de microsserviços"; a IA responde: "ótima ideia!". O balão ganha ✗: "concordou sem perguntar o problema".

**NARRAÇÃO:**
Agora, aprofundando. Peça que a IA confira o projeto nas quatro perguntas de tamanho, e que cada peça sugerida venha com o problema que resolve e o jeito de fabricar esse problema.
As quatro respostas estão certas, e você confere uma por uma com a lista do A três. Mas repare no fim: fila, cache e três servidores, com motivos como "escalabilidade futura" e "boas práticas". É o primeiro erro típico: a IA tende a inflar. Nenhum motivo traz um problema que existe hoje, nem um número. Se quiser testar uma dessas peças, fabrique o problema, como no A dois, com carga de teste ou derrubando o servidor, e decida com o número.
O segundo erro: ela tende a concordar com o que você propõe. Diga "acho que preciso de microsserviços", e ela elogia. Concordar não é conferir. A pergunta continua sendo sua: que problema, e que número?

### 10. Fechamento (≈ 10 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: três níveis, uma aula por conceito, um teste que é só seu e um projeto que cresce com você. A IA ajuda a construir; quem decide é você.
Na próxima aula: como estudar sem travar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você trabalha há três anos com APIs e bancos de dados. Faz sentido assistir ao Nível 1 inteiro? O que o curso oferece para o seu caso? *(→ §2; A1)*
2. No Módulo 2, você tem vontade de pôr uma fila para os e-mails da loja, mas nenhum e-mail está lento ainda. O que a regra do projeto-espinha manda fazer? *(→ §4; A2)*
3. Para a sua loja, que ainda não tem cliente, a IA sugere microsserviços e três servidores. Antes de aceitar, que pergunta você faz para cada peça? *(→ §9; §4)*

<details><summary>Respostas</summary>

1. Não precisa. Faça a prova do Nível 1: se você já domina os fundamentos, ela mostra isso e você segue para o Nível 2. Se errar uma parte, volte só às aulas dela. (§2; A1)
2. Não colocar a fila ainda. Ou você espera ter o problema, ou o fabrica (por exemplo, dispara mil e-mails de teste e mede quanto o pedido demora) e coloca a fila com o número que a justifica. (§4; A2)
3. Que problema esta peça resolve, e que número mostra que eu já tenho esse problema? Sem resposta, a peça fica de fora por enquanto. (§9; §4)
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Escolha o seu **projeto-espinha** e escreva a ficha dele, em até meia página:

1. **Nome e uma frase:** o que o sistema faz (ex.: "loja do aluno: clientes veem os produtos, fazem o pedido e pagam").
2. **Quem usa:** dois ou três tipos de usuário (ex.: cliente, atendente, dono da loja).
3. **A ação principal:** a coisa que o sistema mais faz e que não pode falhar (ex.: fechar um pedido).
4. **Por que este:** um motivo seu (você usa o app, trabalha nele, tem curiosidade sobre como ele aguenta o pico).

Dica de tamanho: escolha algo que você consiga explicar em um minuto. Ele vai crescer ao longo do curso; não precisa nascer grande.

Bônus, com a sua IA: cole a ficha no Claude Code, ou na IA que você usa, e peça: "faça três perguntas que me ajudem a ver se este projeto é grande demais ou pequeno demais para um curso de system design". Responda às perguntas você mesmo antes de pedir a opinião dela.

## Frase-resumo

> **Três níveis, uma aula por conceito, um teste que é só seu e um projeto que cresce com você. A IA ajuda a construir; quem decide é você.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Nível | um bloco de módulos para um momento da carreira: Fundamentos, Sistemas que aguentam, Arquiteto |
| Prova de nível | avaliação no fim de cada nível; quem já domina o conteúdo usa para pular o nível |
| Teste da aula | três perguntas opcionais no fim da aula, só para autoavaliação; nunca bloqueia |
| Checagem | pausa dentro da aula em que a tela pergunta se está fazendo sentido e o tutor responde dúvidas |
| Com a IA | último trecho da aula, que a demonstra com uma IA: o básico (IA1) e o aprofundamento (IA2), com os erros que ela costuma cometer e que você pega na revisão |
| Da prática | trecho da aula com o que quem já fez aquilo no trabalho sabe e o livro não conta |
| Projeto-espinha | o sistema do aluno que atravessa o curso e ganha uma capacidade nova a cada módulo |
| Assistente de IA | ferramenta que ajuda a escrever e explorar; quem pergunta, decide e revisa é você |
| Ponteiro | a indicação, ao lado de cada pergunta, de onde a resposta foi ensinada: `→ §3` (seção desta aula), `→ A2` (parte A2 da seção Aprofundando), `→ aula X.Y §n` (seção n de uma aula anterior) |
| Fabricar o problema | criar de propósito a situação que uma peça resolve (carga de teste, registros fictícios, instância derrubada) para medir um número antes de pôr a peça |
