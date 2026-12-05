# Aula 1.4 — Cliente e servidor

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~3,9 min de narração (≈ 684 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno desenha o caminho de um clique até o banco de dados e de volta (cliente, rede, servidor, banco, resposta) e diz quem decide o quê em cada etapa. |
| Pré-requisito | Aulas 1.1 a 1.3 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópico 11: cliente e servidor) · S3 insight I1-26 · conhecimento consolidado de arquitetura web (modelo cliente e servidor, servidor sem confiança no cliente, atualização otimista) · as "falácias da computação distribuída" (L. P. Deutsch e outros), como referência para "a rede não é uma função local" · Renato Augusto, YouTube `qMPfjCH3qQU` [10:30–11:30] (ponte: o dono do pedido vem do token, não do corpo da requisição; a checagem de dono é aprofundada na 4.1) · OWASP API Security Top 10 2023 (API1, BOLA) · MDN (modelo cliente-servidor) |
| Aplicação de referência | o toque em "curtir" no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): no passo 3, a ponte "quem pediu vem da credencial verificada, nunca do corpo da requisição" |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um celular desenhado em formas simples, com uma foto genérica e um coração embaixo. Um dedo toca o coração; ele fica vermelho e o contador passa de "1.203" para "1.204". A cena congela com a pergunta: "onde isso aconteceu?". Nota: "valores de exemplo".

**NARRAÇÃO:**
Você toca no coração de uma foto. Ele fica vermelho e o número de curtidas sobe. Parece que tudo aconteceu dentro do seu celular.
Não aconteceu. A curtida precisa sair do celular, atravessar a internet, ser gravada num banco de dados, e alguém precisa avisar o seu celular que deu certo.
Vamos seguir esse caminho, peça por peça.

### 2. O conceito: cliente e servidor (≈ 45 s)

**TELA:** à esquerda, a peça **Cliente** (um celular e um navegador). À direita, a peça **Servidor (API)**. Entre os dois, a peça **Rede**. Uma seta "requisição" vai; uma seta "resposta" volta. Depois, o Servidor (API) ganha uma segunda seta, para a peça **Banco de dados**, e um rótulo aparece sobre ele: "cliente do banco".

**NARRAÇÃO:**
Quase todo sistema na internet segue o modelo **cliente e servidor**.
O **cliente** é quem pede: o app no celular, o navegador, às vezes outro programa. O **servidor** é quem atende: um programa rodando numa máquina que fica ligada o tempo todo, esperando pedidos.
O cliente manda uma **requisição**. O servidor faz o trabalho e devolve uma **resposta**. Neste modelo, quem começa a conversa é sempre o cliente.
Repare que cliente e servidor são **papéis**, não tipos de máquina. O servidor da aplicação, quando vai gravar a curtida, vira cliente do banco de dados. A mesma peça atende de um lado e pede do outro.
E por que a curtida não fica só no seu celular? Porque outras pessoas precisam vê-la. O dado tem que morar num lugar que todo mundo alcança, e esse lugar é o servidor.

### 3. Exemplo real: o caminho da curtida (≈ 1 min 25 s)

**TELA:** o caminho se monta em cinco passos numerados: (1) o Cliente monta a requisição "curtir foto 42" com uma credencial; (2) a requisição atravessa a Rede; (3) o Servidor (API) confere "quem é você?" e "essa foto existe?"; (4) o Banco de dados grava uma linha "pessoa 7 curtiu foto 42"; (5) a resposta "ok" volta e o coração fica confirmado. No passo 3, um cartão compara duas origens do "quem": "usuário: 9" escrito no corpo, riscado com uma marca de falha, e "pessoa 7" vinda da credencial verificada, com um ✓. Num segundo momento, o coração fica vermelho já no passo 1, com o rótulo "otimista", e no passo 5 aparece "confirmado". Por fim, a peça **Cache** surge ao lado do Banco de dados guardando "curtidas da foto 42: 1.204". Nota: "valores de exemplo".

**NARRAÇÃO:**
Um: o app monta uma requisição. Ela diz o que você quer fazer, curtir, em qual foto, e leva uma credencial que prova quem você é.
Dois: a requisição atravessa a rede até os servidores da empresa. Na frente deles, normalmente, há um balanceador, que escolhe qual das muitas máquinas vai atender. Isso fica para o módulo seis.
Três: o servidor da aplicação, a **API**, confere a credencial e confere se a foto existe e se você pode vê-la. O servidor nunca confia no cliente só porque ele pediu: qualquer pessoa consegue montar uma requisição.
Por isso, quem curtiu sai da credencial verificada, nunca de um campo "usuário" escrito no corpo do pedido. O corpo, quem escreve é o cliente, e ele pode escrever o nome de outra pessoa.
Quatro: o servidor grava a curtida no banco de dados, uma linha dizendo "esta pessoa curtiu esta foto". O banco confirma.
Cinco: o servidor devolve a resposta, "deu certo". O app recebe e mantém o coração vermelho.
Agora um detalhe que engana. Em muitos apps, o coração fica vermelho **antes** de a resposta chegar. O app aposta que vai dar certo e mostra na hora. Se a resposta vier com erro, ele desfaz. Isso se chama **atualização otimista**: a tela se adianta, mas quem decide se a curtida existe é o servidor.
E o número de curtidas? Contar milhões de linhas a cada visualização sairia caro. Por isso é comum guardar um contador pronto, muitas vezes num **cache**.
Tudo isso, do toque à confirmação, costuma levar uma fração de segundo. E a maior parte desse tempo não é o servidor trabalhando: é a viagem pela rede. A aula sete mostra por quê.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Num prato, "servidor central": "uma verdade só" e "regras protegidas". No outro: "cada ação é uma viagem pela rede" e "servidor fora do ar, todos parados".

**NARRAÇÃO:**
O modelo cliente e servidor centraliza. A verdade mora no servidor, e as regras ficam protegidas lá, longe do celular de quem poderia trapacear.
O preço: cada ação vira uma viagem pela rede, que custa tempo e pode falhar no meio. E se o servidor cai, milhões de clientes param ao mesmo tempo.
Existe outro modelo, o **ponto a ponto**, em que os aparelhos conversam direto entre si. Ele aparece em chamadas de vídeo, por exemplo. Mesmo ali, quase sempre há um servidor apresentando uma ponta à outra.
Boa parte deste curso é sobre diminuir esses dois custos.

### 5. Da prática (≈ 25 s)

**TELA:** uma linha de código, "curtir(foto)", que parece uma chamada qualquer. A câmera se afasta e mostra uma seta longa saindo dela, cruzando a Rede até o Servidor (API), com três avisos ao longo do caminho: "pode demorar", "pode não responder", "pode chegar duas vezes".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: frameworks escondem a rede. No código, curtir uma foto parece chamar uma função qualquer. Não é.
Uma função local responde em nanossegundos e não falha no meio do caminho. Uma chamada pela rede demora milissegundos, pode ficar sem resposta e pode até chegar duas vezes.
Quem programa como se a rede fosse uma função comum escreve sistemas que quebram de jeitos estranhos. Desenhe o caminho, sempre.

### 6. Fechamento (≈ 10 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o cliente pede, o servidor decide e o banco guarda. Todo clique é uma ida e volta por esse caminho.
Na próxima aula: o que acontece dentro dessa seta que a gente chama de "rede".

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que se diz que cliente e servidor são papéis, e não tipos de máquina?
2. Coloque em ordem: o banco grava a curtida · o app envia a requisição · a resposta volta · o servidor confere a credencial.
3. O coração ficou vermelho antes de a resposta chegar. A curtida já está garantida? Por quê?

<details><summary>Respostas</summary>

1. Porque a mesma peça pode atender de um lado e pedir do outro: o servidor da aplicação atende o app e é cliente do banco de dados.
2. O app envia a requisição → o servidor confere a credencial → o banco grava a curtida → a resposta volta.
3. Não. É uma atualização otimista: a tela se adianta, mas quem decide é o servidor. Se a resposta vier com erro, o app desfaz.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Escolha uma ação num app que você usa: mandar uma mensagem, pôr um produto no carrinho, salvar um post.
2. Desenhe o caminho dela em até 6 passos, usando as peças da aula: Cliente, Rede, Servidor (API), Banco de dados (e Cache, se fizer sentido). Em cada passo, escreva quem decide o quê.
3. Peça à IA que você usa (no piloto, o Claude Code) para descrever o mesmo caminho e apontar onde ele pode falhar. Compare com o seu desenho e corrija o que concordar; no que discordar, escreva por quê.

Bônus: abra as ferramentas de desenvolvedor do navegador (aba "Rede" ou "Network"), faça uma ação num site e encontre a requisição que ela gerou.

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
| Ponto a ponto | modelo em que os aparelhos conversam direto entre si, sem um servidor no meio da conversa |
