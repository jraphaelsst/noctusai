# Aula 4.4 — CORS e fronteiras de confiança

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~3,6 min de narração (≈ 622 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quem pode chamar a sua API e de onde: entende que o CORS é uma regra do navegador para ler respostas de outra origem (não uma proteção da API), configura a lista de origens permitidas e trata tudo que vem do cliente como não confiável. |
| Pré-requisito | Aula 1.6 (HTTP: métodos e cabeçalhos) · Aulas 4.1 a 4.3 |
| Fontes (internas, não narradas) | S3 L03 52:00 · S3 insights I1-37, I1-111 (CORS como pergunta clássica), I2-69 (segurança como requisito) · WHATWG Fetch Standard (seção CORS: requisição simples, preflight, credenciais) · RFC 6454 (conceito de origem) · MDN "Cross-Origin Resource Sharing (CORS)" e "Same-origin policy" · OWASP API Security Top 10 2023 · sem material do Renato Augusto neste tema: o "Da prática" é experiência nossa |
| Aplicação de referência | o front-end do clone chamando a API em outro domínio, real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" marcado como experiência nossa; exercício fecha o módulo com a capacidade nova do projeto-espinha |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** à esquerda, a peça **Cliente** com o endereço "https://app.clone.exemplo". À direita, a peça **Servidor (API)** com "https://api.clone.exemplo". Um terminal genérico chama a API e recebe ✓. Em seguida o Cliente faz o mesmo pedido, e um console genérico mostra, na cor de alerta: "bloqueado pela política de CORS".

**NARRAÇÃO:**
Você subiu o front-end do seu clone num endereço e a API em outro.
Pelo terminal, a API responde normalmente. Pela página, no navegador, aparece um erro em vermelho: bloqueado pela política de CORS.
O mesmo pedido, para o mesmo servidor. Por que um funciona e o outro não?

### 2. O conceito: origem e a regra da mesma origem (≈ 40 s)

**TELA:** o endereço "https://app.clone.exemplo:443" se divide em três partes coloridas: "esquema", "domínio", "porta", com o título **Origem**. Depois, uma página "site-malicioso.exemplo" tenta ler a resposta da peça **Servidor (API)** de um banco; o navegador fica no meio e segura a resposta.

**NARRAÇÃO:**
Primeiro, um termo: **origem**. É a combinação de três coisas no endereço: o esquema, como https; o domínio; e a porta. Se qualquer uma muda, é outra origem. O app e a API do clone estão em domínios diferentes, então são origens diferentes.
O navegador segue uma regra chamada **política de mesma origem**: o código de uma página só lê respostas da própria origem.
Por quê? Imagine que você está logado no seu banco e, em outra aba, abre um site malicioso. Se não houvesse essa regra, o código daquele site poderia chamar o banco usando o seu login e ler o seu extrato.
A regra protege **você**, o usuário, dentro do navegador.

### 3. CORS: a API diz quem pode ler (≈ 45 s)

**TELA:** o pedido do Cliente vai para o Servidor (API) e volta com um cabeçalho em destaque: "Access-Control-Allow-Origin: https://app.clone.exemplo". O navegador compara com a origem da página e libera a resposta com ✓. Depois, um pedido "DELETE" ganha antes um pequeno pedido "OPTIONS", com o rótulo **pré-voo**.

**NARRAÇÃO:**
Só que a web moderna precisa, de propósito, chamar outras origens. É aí que entra o **CORS**, sigla em inglês para compartilhamento de recursos entre origens.
O CORS é um jeito de a API dizer ao navegador: "estas origens podem ler as minhas respostas". Ela diz isso num **cabeçalho** da resposta. O navegador compara a origem da página com a lista. Se bate, entrega a resposta ao código. Se não bate, segura.
Para alguns pedidos, como apagar um recurso, enviar dados em JSON ou mandar cabeçalhos próprios, o navegador faz antes uma pergunta rápida, o **pré-voo**: "posso mandar este pedido?". Só depois de um sim ele manda o pedido de verdade.
E agora o detalhe que responde à pergunta do começo: o terminal **não é um navegador**. Ele ignora o CORS. Outro servidor também ignora.

### 4. Fronteira de confiança (≈ 35 s)

**TELA:** uma linha vertical grossa, em cinza, com o rótulo **Fronteira de confiança**. À esquerda, fora: o Cliente, o terminal e um robô genérico. À direita, dentro: o Servidor (API) e o **Banco de dados**. Na linha, três portões acendem, um por vez: "quem é você?", "pode fazer isso?", "o dado faz sentido?".

**NARRAÇÃO:**
Então guarde isto: **o CORS não protege a sua API**. Ele não impede ninguém de chamá-la. Ele só decide se o código de uma página, num navegador, pode ler a resposta.
Quem protege a API é a própria API, na sua **fronteira de confiança**: a linha entre o que você controla e o que você não controla.
Tudo que chega de fora dessa linha é suspeito: o navegador, o app, o terminal, um robô. Na fronteira, a API autentica, autoriza e valida cada dado que recebe. É o que vimos nas aulas anteriores, agora com nome.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. No prato "o que eu pago", os rótulos "lista de origens para manter" e "um pré-voo a mais". No prato "o que eu ganho", "só o meu front lê a API no navegador". Ao lado, uma alternativa: Cliente e Servidor (API) sob o mesmo endereço, "https://clone.exemplo" e "https://clone.exemplo/api", sem CORS nenhum.

**NARRAÇÃO:**
O custo: uma lista de origens para manter, com o endereço de produção, o de testes, o do seu computador. E, nos pedidos com pré-voo, uma ida e volta a mais, que o navegador pode guardar por um tempo.
Existe outro caminho: servir o front e a API **na mesma origem**, com a API num caminho como barra api. Aí o CORS nem entra em jogo. Em troca, os dois passam a depender da mesma porta de entrada.

### 6. Da prática (≈ 35 s)

**TELA:** um bloco de configuração genérico com "Access-Control-Allow-Origin: *" e o rótulo "copiado da internet", marcado na cor de alerta. Ele é substituído por uma lista curta de origens explícitas, com ✓.

**NARRAÇÃO:**
Da nossa experiência: o CORS é uma das perguntas mais comuns em entrevista, justamente porque muita gente usa sem entender.
O erro clássico é ver o aviso vermelho e colar da internet a configuração que libera **qualquer origem**. O aviso some e o problema fica.
Se você pedir ajuda à sua IA para resolver o erro, leia a solução antes de aceitar. Se ela liberar tudo, peça a lista explícita das suas origens.
E se a API usa cookie de login, o próprio padrão proíbe combinar "qualquer origem" com credenciais. É um sinal de que a lista precisa ser explícita.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o CORS é o navegador protegendo o usuário. A sua API se protege sozinha, na fronteira de confiança: autentica, autoriza e valida tudo que chega.
Com isso, fecha o nível de fundamentos. O próximo passo é a prova do nível: desenhar um app que você conhece, de ponta a ponta.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "https://app.clone.exemplo" e "https://api.clone.exemplo" são a mesma origem? Por quê?
2. Você configurou o CORS da sua API para aceitar só o seu front-end. Um atacante ainda consegue chamar a API pelo terminal? O que protege a API nesse caso?
3. Por que liberar "qualquer origem" para tirar o erro de CORS é uma má ideia?

<details><summary>Respostas</summary>

1. Não. A origem é esquema, domínio e porta; os domínios são diferentes (app e api), então são origens diferentes.
2. Sim. O CORS só vale dentro do navegador. Quem protege a API é ela mesma: autenticação, autorização e validação na fronteira de confiança.
3. Porque o aviso some sem que você saiba quem passou a poder ler as respostas no navegador. E, com login por cookie, o padrão nem aceita "qualquer origem" junto com credenciais.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para o clone, escreva a **lista de origens** que a API deve aceitar: produção, testes e o endereço do seu computador (ex.: "http://localhost:5173", valor de exemplo).
2. Desenhe a **fronteira de confiança** do clone: o que fica fora (o que você não controla) e o que fica dentro. Em cima da linha, escreva as três checagens que a API faz em todo pedido.
3. Com a sua IA: provoque um erro de CORS de propósito (chame a API a partir de uma origem que não está na lista) e cole a mensagem do console no Claude Code, ou na IA que você usa. Peça para ela explicar **por que** o navegador bloqueou. Depois corrija a configuração você mesmo, sem liberar qualquer origem.
4. **Projeto-espinha (fecha o módulo 4):** dê à sua loja, ou ao seu projeto, a capacidade nova do módulo: **login seguro de ponta a ponta**. Senha com Argon2id, sessão em cookie `Secure` e `HttpOnly`, toda rota conferindo que o recurso é de quem pede, HTTPS e uma lista explícita de origens. Anote, numa linha cada, as quatro perguntas do módulo e como a sua loja responde a elas.

## Frase-resumo

> **O CORS é o navegador protegendo o usuário. A sua API se protege sozinha, na fronteira de confiança.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Origem | a combinação de esquema, domínio e porta de um endereço |
| Política de mesma origem | regra do navegador: o código de uma página só lê respostas da própria origem |
| CORS (*Cross-Origin Resource Sharing*) | o jeito de a API dizer ao navegador quais outras origens podem ler as respostas dela |
| `Access-Control-Allow-Origin` | o cabeçalho de resposta em que a API diz qual origem pode ler |
| Pré-voo (*preflight*) | pedido `OPTIONS` que o navegador manda antes de alguns pedidos, para perguntar se pode |
| Credenciais | cookies e cabeçalhos de login enviados junto com o pedido |
| Fronteira de confiança | a linha entre o que você controla e o que não controla; tudo que a cruza é verificado |
| Validação | conferir se o dado recebido tem o formato e os valores esperados antes de usá-lo |
