# Aula 1.4 — Cliente e servidor

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~9,3 min de narração (≈ 1.622 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno desenha o caminho de um clique até o banco de dados e de volta (cliente, rede, servidor, banco, resposta) e diz quem decide o quê em cada etapa; sabe que uma chamada pela rede tem três resultados (certo, erro, não sei) e quando usar atualização otimista. |
| Pré-requisito | Aulas 1.1 a 1.3 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópico 11: cliente e servidor) · S3 insight I1-26 · conhecimento consolidado de arquitetura web (modelo cliente e servidor, servidor sem confiança no cliente, atualização otimista) · as "falácias da computação distribuída" (L. P. Deutsch e outros), como referência para "a rede não é uma função local" · E1, vídeo `E1:V15` [10:30–11:30] (ponte: o dono do pedido vem do token, não do corpo da requisição; a checagem de dono é aprofundada na 4.1) · OWASP API Security Top 10 2023 (API1, BOLA) · MDN (modelo cliente-servidor) · Deutsch e outros, "falácias da computação distribuída" (a rede não é confiável; resultado desconhecido) · RFC 9110 §9.2.2 (operação que aguenta repetição; idempotência de negócio fica na 7.5) |
| Aplicação de referência | o toque em "curtir" no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (13 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): no passo 3, a ponte "quem pediu vem da credencial verificada, nunca do corpo da requisição" · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o servidor que precisa avisar (conexão aberta ou notificação, ponte para o módulo 15); regra de quando usar atualização otimista (barato de desfazer; nunca em pagamento); "Da prática" ganha os três resultados de uma chamada (certo, erro, não sei) e a ação que aguenta repetição; bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A3 (achar a requisição nas ferramentas de desenvolvedor do navegador, para o bônus do exercício; definir × somar e o que fazer com o "não sei"; quando a tela pode se adiantar, com o relógio do WhatsApp); teste com ponteiros; narração sem mudança (903 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um celular desenhado em formas simples, com uma foto genérica e um coração embaixo. Um dedo toca o coração; ele fica vermelho e o contador passa de "1.203" para "1.204". A cena congela com a pergunta: "onde isso aconteceu?". Nota: "valores de exemplo".

**NARRAÇÃO:**
Você toca no coração de uma foto. Ele fica vermelho e o número de curtidas sobe. Parece que tudo aconteceu dentro do seu celular.
Não aconteceu. A curtida precisa sair do celular, atravessar a internet, ser gravada num banco de dados, e alguém precisa avisar o seu celular que deu certo.
Vamos seguir esse caminho, peça por peça.

### 2. O conceito: cliente e servidor (≈ 1 min)

**TELA:** à esquerda, a peça **Cliente** (um celular e um navegador). À direita, a peça **Servidor (API)**. Entre os dois, a peça **Rede**. Uma seta "requisição" vai; uma seta "resposta" volta. Depois, o Servidor (API) ganha uma segunda seta, para a peça **Banco de dados**, e um rótulo aparece sobre ele: "cliente do banco".

**NARRAÇÃO:**
Quase todo sistema na internet segue o modelo **cliente e servidor**.
O **cliente** é quem pede: o app no celular, o navegador, às vezes outro programa. O **servidor** é quem atende: um programa rodando numa máquina que fica ligada o tempo todo, esperando pedidos.
O cliente manda uma **requisição**. O servidor faz o trabalho e devolve uma **resposta**. Neste modelo, quem começa a conversa é o cliente.
E quando o servidor precisa avisar algo, como uma mensagem nova? Ou o cliente deixa uma conexão aberta para o servidor falar por ela, ou o aviso chega por uma notificação do sistema do celular. Isso volta no módulo quinze.
Repare que cliente e servidor são **papéis**, não tipos de máquina. O servidor da aplicação, quando vai gravar a curtida, vira cliente do banco de dados. A mesma peça atende de um lado e pede do outro.
E por que a curtida não fica só no seu celular? Porque outras pessoas precisam vê-la. O dado tem que morar num lugar que todo mundo alcança, e esse lugar é o servidor.

### 3. Exemplo real: o caminho da curtida (≈ 1 min 45 s)

**TELA:** o caminho se monta em cinco passos numerados: (1) o Cliente monta a requisição "curtir foto 42" com uma credencial; (2) a requisição atravessa a Rede; (3) o Servidor (API) confere "quem é você?" e "essa foto existe?"; (4) o Banco de dados grava uma linha "pessoa 7 curtiu foto 42"; (5) a resposta "ok" volta e o coração fica confirmado. No passo 3, um cartão compara duas origens do "quem": "usuário: 9" escrito no corpo, riscado com uma marca de falha, e "pessoa 7" vinda da credencial verificada, com um ✓. Num segundo momento, o coração fica vermelho já no passo 1, com o rótulo "otimista", e no passo 5 aparece "confirmado"; ao lado, um botão "pagar" com o rótulo "espera o servidor". Por fim, a peça **Cache** surge ao lado do Banco de dados guardando "curtidas da foto 42: 1.204". Nota: "valores de exemplo".

**NARRAÇÃO:**
Um: o app monta uma requisição. Ela diz o que você quer fazer, curtir, em qual foto, e leva uma credencial que prova quem você é.
Dois: a requisição atravessa a rede até os servidores da empresa. Na frente deles, normalmente, há um balanceador, que escolhe qual das muitas máquinas vai atender. Isso fica para o módulo seis.
Três: o servidor da aplicação, a **API**, confere a credencial e confere se a foto existe e se você pode vê-la. O servidor nunca confia no cliente só porque ele pediu: qualquer pessoa consegue montar uma requisição.
Por isso, quem curtiu sai da credencial verificada, nunca de um campo "usuário" escrito no corpo do pedido. O corpo, quem escreve é o cliente, e ele pode escrever o nome de outra pessoa.
Quatro: o servidor grava a curtida no banco de dados, uma linha dizendo "esta pessoa curtiu esta foto". O banco confirma.
Cinco: o servidor devolve a resposta, "deu certo". O app recebe e mantém o coração vermelho.
Agora um detalhe que engana. Em muitos apps, o coração fica vermelho **antes** de a resposta chegar. O app aposta que vai dar certo e mostra na hora. Se a resposta vier com erro, ele desfaz. Isso se chama **atualização otimista**: a tela se adianta, mas quem decide se a curtida existe é o servidor.
Use quando a ação é barata de desfazer e quase sempre dá certo, como curtir. Num pagamento, nunca: ali a tela espera a resposta do servidor.
E o número de curtidas? Contar milhões de linhas a cada visualização sairia caro. Por isso é comum guardar um contador pronto, muitas vezes num **cache**.
Tudo isso, do toque à confirmação, costuma levar uma fração de segundo. E a maior parte desse tempo não é o servidor trabalhando: é a viagem pela rede. A aula sete mostra por quê.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Num prato, "servidor central": "uma verdade só" e "regras protegidas". No outro: "cada ação é uma viagem pela rede" e "servidor fora do ar, todos parados".

**NARRAÇÃO:**
O modelo cliente e servidor centraliza. A verdade mora no servidor, e as regras ficam protegidas lá, longe do celular de quem poderia trapacear.
O preço: cada ação vira uma viagem pela rede, que custa tempo e pode falhar no meio. E se o servidor cai, milhões de clientes param ao mesmo tempo.
Existe outro modelo, o **ponto a ponto**, em que os aparelhos conversam direto entre si. Ele aparece em chamadas de vídeo, por exemplo. Mesmo ali, quase sempre há um servidor apresentando uma ponta à outra.
Boa parte deste curso é sobre diminuir esses dois custos.

### 5. Da prática (≈ 50 s)

**TELA:** uma linha de código, "curtir(foto)", que parece uma chamada qualquer. A câmera se afasta e mostra uma seta longa saindo dela, cruzando a Rede até o Servidor (API), com três avisos ao longo do caminho: "pode demorar", "pode não responder", "pode chegar duas vezes". Depois, três cartões de resultado lado a lado: "deu certo", "deu erro" e, aceso, "não sei: a resposta não chegou". Por fim, duas gravações comparadas: "curtidas = curtidas + 1" (duas chegadas, duas curtidas, marca de falha) × "pessoa 7 curtiu a foto 42" (duas chegadas, uma linha só, ✓).

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: frameworks escondem a rede. No código, curtir uma foto parece chamar uma função qualquer. Não é.
Uma função local responde em nanossegundos e não falha no meio do caminho. Uma chamada pela rede demora milissegundos, pode ficar sem resposta e pode até chegar duas vezes.
Quem programa como se a rede fosse uma função comum escreve sistemas que quebram de jeitos estranhos. Desenhe o caminho, sempre.
E repare que uma chamada pela rede tem três resultados, não dois: deu certo, deu erro e "não sei". Se a resposta não chegou, a curtida pode ter sido gravada e só a resposta se perdeu.
Por isso, desenhe a ação para aguentar repetição. "Esta pessoa curtiu esta foto" pode chegar duas vezes e continua uma curtida só. "Some um ao contador" chegando duas vezes vira duas.

### 6. Aprofundando (≈ 3 min 17 s)

**TELA:** os cinco passos do caminho da curtida voltam pequenos, numerados de 1 a 5. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, três partes: como achar a requisição de uma ação no seu navegador, como fazer uma ação aguentar repetição, e quando a tela pode se adiantar.

#### A1 — Achar a requisição de uma ação, no navegador

**TELA:** um navegador genérico com as ferramentas de desenvolvedor abertas. Os passos acendem um por vez: "1 · F12 (Windows, Linux) · Cmd + Option + I (Mac) · ou botão direito → Inspecionar" · "2 · aba Rede (Network) · limpar a lista" · "3 · filtro Fetch/XHR" · "4 · faça a ação → uma linha nova" · "5 · clique na linha".

**NARRAÇÃO:**
Todo navegador de computador tem **ferramentas de desenvolvedor**, que mostram as requisições que a página faz. Vamos achar a de uma ação.
Um: abra o site e as ferramentas. Tecla F doze, no Windows e no Linux, ou Command, Option e I, no Mac. Também dá pelo menu: botão direito na página, e "Inspecionar".
Dois: vá à aba Rede, em inglês Network. Se a lista estiver cheia, clique no ícone de limpar.
Três: filtre por Fetch barra XHR. São os pedidos que o código da página faz à API, sem imagens nem arquivos de estilo.
Quatro: faça a ação. Curtir, salvar, pôr no carrinho. Uma linha nova aparece: essa é a requisição.

**TELA:** a linha clicada se abre. Etiquetas apontam: "endereço chamado" · "verbo: `POST`" · "código da resposta: `200`" · "aba Payload: o corpo enviado" · "aba Response: a resposta" · "aba Timing: quanto levou cada parte". Depois, setas ligam essas partes aos passos 1, 3 e 5 do caminho da curtida; a credencial aparece "num cabeçalho ou num cookie". Pequeno: "ler cada campo: aula 1.6".

**NARRAÇÃO:**
Cinco: clique nela. Você vê o endereço chamado, o verbo do pedido, por exemplo POST, e o código da resposta, por exemplo duzentos. Na aba Payload, o corpo enviado. Na aba Response, a resposta. E a aba Timing mostra quanto tempo cada parte levou.
Nesta aula, basta achar a requisição e ligar cada parte aos cinco passos do caminho: ela saiu do cliente, levou uma credencial, num cabeçalho ou num cookie, e voltou com uma resposta. Ler cada campo com calma fica para a aula um ponto seis.

#### A2 — Aguentar repetição: definir × somar, e o que fazer com o "não sei"

**TELA:** um cliente envia a requisição; um relógio "tempo limite" corre e se esgota sem resposta. Um balão: "não sei". Do lado do servidor, a curtida já está gravada ✓; só a resposta se perdeu no caminho. Um ✗ sobre a etiqueta "tratar como 'falhou'".

**NARRAÇÃO:**
O cliente não espera para sempre: ele tem um **tempo limite**. Passou dele sem resposta, o resultado é "não sei". O pedido pode ter sido gravado, e só a resposta se perdeu. Tratar isso como "falhou" é o erro.

**TELA:** a tabela, linha por linha: "Somar (não aguenta) · Definir (aguenta)" · "'some um ao contador de curtidas' · 'a pessoa 7 curtiu a foto 42' (uma linha por par)" · "'adicione um item ao carrinho' · 'o carrinho tem 2 unidades do produto 15'" · "'desconte R$ 50 do saldo' · outra ferramenta (aula 7.5)". Depois, a tabela de curtidas no banco com uma trava "unicidade (pessoa, foto)": uma segunda linha "7 · 42" bate na trava e não entra.

**NARRAÇÃO:**
Uma ação aguenta repetição quando chegar duas vezes dá o mesmo estado final que chegar uma vez. A regra prática é **definir**, em vez de **somar**.
"Some um ao contador de curtidas" não aguenta: chegou duas vezes, contou duas. "A pessoa sete curtiu a foto quarenta e dois" aguenta: é uma linha por par de pessoa e foto.
"Adicione um item ao carrinho" não aguenta. "O carrinho tem duas unidades do produto quinze" aguenta.
E "desconte cinquenta reais do saldo"? Dinheiro precisa de outra ferramenta, com aula própria, a sete ponto cinco.
No banco, a linha "pessoa sete curtiu foto quarenta e dois" fica protegida por uma regra de **unicidade**: o banco recusa uma segunda linha com o mesmo par. A segunda chegada não cria nada.

**TELA:** o balão "não sei" com duas saídas: "repetir o pedido (só se a ação aguenta repetição)" · "perguntar o estado: 'eu curti a foto 42?' e mostrar o que o servidor disser".

**NARRAÇÃO:**
E com o "não sei", o cliente tem duas saídas. Repetir o pedido, o que é seguro só se a ação aguenta repetição. Ou perguntar o estado ao servidor, "eu curti a foto quarenta e dois?", e mostrar o que ele disser.

#### A3 — Quando a tela pode se adiantar

**TELA:** duas condições, com ✓: "quase sempre dá certo" + "desfazer é barato para quem usa". Depois, a tabela, linha por linha: "Ação · A tela se adianta? · Por quê" · "curtir, favoritar, marcar como lida · sim · se falhar, desfazer não prejudica ninguém" · "enviar uma mensagem · em parte: mostra com 'enviando' · o usuário precisa saber que ainda não chegou" · "pagar, transferir, fechar pedido · não: espera a resposta · um 'deu certo' falso custa dinheiro e confiança".

**NARRAÇÃO:**
Por último, quando a tela pode se adiantar. A atualização otimista vale quando duas coisas são verdade: a ação quase sempre dá certo, e desfazer é barato para quem usa.
Curtir, favoritar, marcar como lida: sim, a tela se adianta. Se falhar, desfazer não prejudica ninguém.
Enviar uma mensagem: em parte. A tela mostra a mensagem, mas com um sinal de "enviando", porque o usuário precisa saber que ela ainda não chegou.
Pagar, transferir, fechar pedido: não. A tela espera a resposta, porque um "deu certo" falso custa dinheiro e confiança.

**TELA:** uma mensagem num app de conversa genérico passa por três estados: "reloginho (ainda não chegou ao servidor)" → "um tique (o servidor recebeu)" → "dois tiques (chegou ao outro celular)". Etiqueta: "a tela se adianta, mas não mente sobre o estado".

**NARRAÇÃO:**
O WhatsApp mostra esse meio-termo de forma visível. A mensagem aparece na hora com um reloginho, porque ainda não chegou ao servidor. Ganha um tique quando o servidor recebe, e dois quando chega ao outro celular.
A tela se adianta, mas não mente sobre o estado.

### 7. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Desenhe o caminho da ação 'curtir uma foto' passo a passo, do toque à confirmação, e marque os pontos de falha." A resposta (exemplo): "1 · o app monta a requisição com {usuario_id: 7, foto_id: 42} · 2 · rede até o balanceador ⚡ · 3 · a API confere · 4 · o banco grava ⚡ · 5 · resposta 200". Marcas em tinta: "usuario_id no corpo → quem curtiu sai da credencial verificada" · "falta um ponto de falha: a resposta não chega → 'não sei'".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça o caminho de uma ação passo a passo, com os pontos de falha marcados. É um ótimo jeito de achar o que você esqueceu, e o que ela esqueceu.
Os cinco passos batem com a aula. Confira dois detalhes. No passo um, quem curtiu vai num campo do corpo da requisição. É um erro típico: o dono da ação sai da credencial verificada, nunca do corpo, que quem escreve é o cliente. E falta um ponto de falha: a resposta que não chega. Pelo Da prática, uma chamada pela rede tem três resultados: deu certo, deu erro e "não sei".

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Escreva a curtida e o pagamento do pedido, com a tela atualizando na hora e a chamada repetida se a resposta não chegar." A resposta (exemplo): "curtir: contador = contador + 1 · sem resposta em 5 s, repete" e "pagar: a tela mostra 'pago ✓' na hora e confirma depois". Marcas em tinta: "somar + repetir = duas curtidas → definir: uma linha por pessoa e foto, com unicidade (A2)" · "atualização otimista no pagamento ✗ → a tela espera a resposta (A3)".

**NARRAÇÃO:**
Agora, aprofundando. Peça o código de duas ações, com a tela atualizando na hora e a chamada repetida quando a resposta não chega.
Dois erros típicos. Ela repete a chamada sem a ação aguentar repetição: a curtida soma um ao contador, e, chegando duas vezes, conta duas. Pelo A dois, a ação define em vez de somar: uma linha por pessoa e foto, protegida por unicidade. Aí repetir é seguro.
E ela usou atualização otimista onde o erro custa caro: no pagamento, a tela mostra "pago" antes da resposta. Pelo A três, pagar, transferir e fechar pedido esperam o servidor. Um "deu certo" falso custa dinheiro e confiança.

### 8. Fechamento (≈ 10 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o cliente pede, o servidor decide e o banco guarda. Todo clique é uma ida e volta por esse caminho.
Na próxima aula: o que acontece dentro dessa seta que a gente chama de "rede".

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (13 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um serviço de pedidos atende o app e, para fechar cada pedido, chama o serviço de frete e o banco de dados. Que papel ele faz em cada uma dessas conversas? (→ §2)
2. Uma pessoa lê o código do app e descobre que a requisição de "curtir" leva o campo `"usuario": 7`. Ela troca para 9 e envia. O que um servidor bem feito faz, e por quê? (→ §3)
3. Você toca em "curtir" sem sinal bom, a tela fica vermelha e, depois de 10 segundos, o app mostra "falha de conexão". A curtida foi gravada? O que o app deve fazer agora? (→ §5, A2)

<details><summary>Respostas</summary>

1. Servidor para o app (atende o pedido) e cliente do serviço de frete e do banco (pede a eles). Cliente e servidor são papéis, não tipos de máquina. (§2)
2. Ignora o campo do corpo e usa a identidade que vem da credencial verificada; se o corpo diz 9 e a credencial diz 7, a curtida é da pessoa 7 (ou o pedido é recusado). O corpo é escrito pelo cliente, e qualquer um monta uma requisição. (§3)
3. Não dá para saber: o pedido pode ter sido gravado e só a resposta se perdeu. Como "curtir" foi desenhado para aguentar repetição ("esta pessoa curtiu esta foto"), o app pode simplesmente tentar de novo, ou perguntar ao servidor o estado atual. Desfazer a tela sem perguntar pode mostrar errado. (§5; definir × somar e o que fazer com o "não sei": A2)
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Escolha uma ação num app que você usa: mandar uma mensagem, pôr um produto no carrinho, salvar um post.
2. Desenhe o caminho dela em até 6 passos, usando as peças da aula: Cliente, Rede, Servidor (API), Banco de dados (e Cache, se fizer sentido). Em cada passo, escreva quem decide o quê.
3. Peça à IA que você usa (no piloto, o Claude Code) para descrever o mesmo caminho e apontar onde ele pode falhar. Compare com o seu desenho e corrija o que concordar; no que discordar, escreva por quê.

Bônus: abra as ferramentas de desenvolvedor do navegador (aba "Rede" ou "Network"), faça uma ação num site e encontre a requisição que ela gerou (passo a passo em A1).

## Frase-resumo

> **O cliente pede, o servidor decide e o banco guarda. Todo clique é uma ida e volta por esse caminho.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cliente | quem faz o pedido: app, navegador ou outro programa |
| Servidor | o programa que espera pedidos e devolve respostas |
| Requisição | o pedido que o cliente envia ao servidor |
| Resposta | o que o servidor devolve depois de fazer o trabalho |
| API | a porta de entrada do servidor da aplicação: o conjunto de pedidos que ele aceita |
| Credencial | a prova de quem você é, enviada junto com a requisição |
| Atualização otimista | a tela mostra o resultado antes da confirmação e desfaz se der erro |
| Resultado desconhecido | quando a resposta não chega: o pedido pode ou não ter sido feito; não é o mesmo que "falhou" |
| Ponto a ponto | modelo em que os aparelhos conversam direto entre si, sem um servidor no meio da conversa |
| Ferramentas de desenvolvedor | painel do navegador que mostra, entre outras coisas, cada requisição que a página faz (A1) |
| Tempo limite (*timeout*) | quanto o cliente aceita esperar pela resposta; passou dele, o resultado é "não sei", não "falhou" (A2) |
