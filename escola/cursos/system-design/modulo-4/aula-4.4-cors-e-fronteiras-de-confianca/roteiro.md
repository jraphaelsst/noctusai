# Aula 4.4 — CORS e fronteiras de confiança

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~13,1 min de narração (≈ 2291 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quem pode chamar a sua API e de onde: entende que o CORS é uma regra do navegador para ler respostas de outra origem (não uma proteção da API), configura a lista de origens permitidas e trata tudo que vem do cliente como não confiável. Sabe que a mesma origem não impede o pedido de sair (CSRF, `SameSite`) e que dado de fora nunca vira código (consulta parametrizada). |
| Pré-requisito | Aula 1.6 (HTTP: métodos e cabeçalhos) · Aulas 4.1 a 4.3 |
| Fontes (internas, não narradas) | S3 L03 52:00 · S3 insights I1-37, I1-111 (CORS como pergunta clássica), I2-69 (segurança como requisito) · WHATWG Fetch Standard (seção CORS: requisição simples, preflight, credenciais) · RFC 6454 (conceito de origem) · MDN "Cross-Origin Resource Sharing (CORS)" e "Same-origin policy" · OWASP API Security Top 10 2023 · sem material do especialista (E1) neste tema: o "Da prática" é experiência nossa · WHATWG Fetch Standard e MDN (pedidos simples saem sem pré-voo; origem refletida com credenciais) · RFC 6265bis e MDN (`SameSite`) · OWASP (CSRF Prevention e SQL Injection Prevention Cheat Sheets) · checagem de fatos 2026-12-15: MDN, `Access-Control-Max-Age`: Firefox limita a 24 h (86.400 s), Chromium a 2 h (7.200 s) desde a v76, padrão 5 s, fonte da página da MDN em https://github.com/mdn/content/blob/main/files/en-us/web/http/reference/headers/access-control-max-age/index.md (lido 2026-12-15) |
| Aplicação de referência | o front-end do clone chamando a API em outro domínio, real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" marcado como experiência nossa; exercício fecha o módulo com a capacidade nova do projeto-espinha · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção nova "o que a regra não impede: o pedido sai" (CSRF; `SameSite`; nada de mudança de estado em GET; código anti-CSRF); fronteira de confiança ganha validação no servidor e injeção de SQL × consulta parametrizada; bloco novo "Com a IA" (origem refletida com credenciais; a origem `null`), com a frase sobre IA saindo do "Da prática"; teste 2 virou cenário de CSRF; projeto-espinha ganha `SameSite` e consultas parametrizadas · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 14 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1 (pedido simples × pré-voo: por que o formulário passa), A2 (os cabeçalhos do CORS; simular e ler um pré-voo com `curl`; aba Network), A3 (custo do pré-voo e `Max-Age`), A4 (origem × site; `Strict`, `Lax`, `None`; código anti-CSRF), A5 (injeção de SQL passo a passo; consulta parametrizada; nome de coluna por lista fixa), A6 (o que validar na fronteira); ponteiros no teste; exercício aponta para A2; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 4. O que a regra não impede: o pedido sai (≈ 45 s)

**TELA:** padrão "linhas de vida" (P13): três verticais, "site-malicioso.exemplo", "navegador de Ana" e a peça Servidor (API) de uma loja. O site malicioso entrega ao navegador um formulário escondido "POST /conta/email". O navegador manda o pedido para a loja **com o cookie de Ana** anexado; o servidor executa e responde; a resposta é barrada no navegador (cadeado), mas o e-mail da conta já mudou, com ✗ na cor de alerta. Depois, o cookie ganha a etiqueta "SameSite=Lax" e a mesma seta chega sem o cookie; o servidor responde "401".

**NARRAÇÃO:**
Atenção a um detalhe que pega muita gente. A regra de mesma origem impede a página de **ler** a resposta. Ela nem sempre impede o pedido de **sair**.
Um site malicioso pode fazer o navegador enviar um formulário para a sua loja. O navegador anexa o cookie de login de quem está ali, e a sua API executa: troca o e-mail da conta, por exemplo. O atacante nunca lê a resposta, e nem precisa.
Esse ataque se chama **falsificação de pedido entre sites**, ou CSRF. As defesas: o cookie de sessão com o atributo **SameSite**, que o navegador não manda em pedidos vindos de outro site; nenhuma mudança de estado num GET; e, onde for preciso, um código anti-CSRF que só a sua página conhece.

### 5. Fronteira de confiança (≈ 55 s)

**TELA:** uma linha vertical grossa, em cinza, com o rótulo **Fronteira de confiança**. À esquerda, fora: o Cliente, o terminal e um robô genérico. À direita, dentro: o Servidor (API) e o **Banco de dados**. Na linha, três portões acendem, um por vez: "quem é você?", "pode fazer isso?", "o dado faz sentido?". No terceiro portão, um texto `' OR '1'='1` tenta passar colado numa consulta SQL e ganha ✗; ao lado, a mesma consulta com um parâmetro `?` e o texto tratado só como dado, com ✓.

**NARRAÇÃO:**
Então guarde isto: **o CORS não protege a sua API**. Ele não impede ninguém de chamá-la. Ele só decide se o código de uma página, num navegador, pode ler a resposta.
Quem protege a API é a própria API, na sua **fronteira de confiança**: a linha entre o que você controla e o que você não controla.
Tudo que chega de fora dessa linha é suspeito: o navegador, o app, o terminal, um robô. Na fronteira, a API autentica, autoriza e valida cada dado que recebe. É o que vimos nas aulas anteriores, agora com nome.
A validação da tela ajuda quem usa, mas não conta: quem chama a API direto pula a tela. E o dado de fora nunca vira código. O exemplo clássico é montar uma consulta SQL colando o texto que o usuário digitou: ele pode digitar um pedaço de SQL, e o banco executa. Isso é **injeção de SQL**. A defesa é a **consulta parametrizada**: o texto vai separado, sempre tratado como dado.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma balança. No prato "o que eu pago", os rótulos "lista de origens para manter" e "um pré-voo a mais". No prato "o que eu ganho", "só o meu front lê a API no navegador". Ao lado, uma alternativa: Cliente e Servidor (API) sob o mesmo endereço, "https://clone.exemplo" e "https://clone.exemplo/api", sem CORS nenhum.

**NARRAÇÃO:**
O custo: uma lista de origens para manter, com o endereço de produção, o de testes, o do seu computador. E, nos pedidos com pré-voo, uma ida e volta a mais, que o navegador pode guardar por um tempo.
Existe outro caminho: servir o front e a API **na mesma origem**, com a API num caminho como barra api. Aí o CORS nem entra em jogo. Em troca, os dois passam a depender da mesma porta de entrada.

### 7. Da prática (≈ 30 s)

**TELA:** um bloco de configuração genérico com "Access-Control-Allow-Origin: *" e o rótulo "copiado da internet", marcado na cor de alerta. Ele é substituído por uma lista curta de origens explícitas, com ✓.

**NARRAÇÃO:**
Da nossa experiência: o CORS é uma das perguntas mais comuns em entrevista, justamente porque muita gente usa sem entender.
O erro clássico é ver o aviso vermelho e colar da internet a configuração que libera **qualquer origem**. O aviso some e o problema fica.
E se a API usa cookie de login, o próprio padrão proíbe combinar "qualquer origem" com credenciais. É um sinal de que a lista precisa ser explícita.

### 8. Aprofundando (≈ 7 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Seis cartões em duas fileiras. CORS: "A1 · pedido simples × pré-voo", "A2 · os cabeçalhos do CORS", "A3 · quanto custa o pré-voo", "A4 · origem × site e o `SameSite`". Fronteira: "A5 · injeção de SQL, passo a passo", "A6 · validar na fronteira".

**NARRAÇÃO:**
Até aqui, o básico: origem, a regra de mesma origem, o CORS, o que ele não impede, e a fronteira de confiança. Agora, vamos aprofundar em seis partes. Quatro sobre o navegador: quando há pré-voo, os cabeçalhos do CORS, quanto o pré-voo custa, e a diferença entre origem e site, com os valores do SameSite. E duas sobre a fronteira: a injeção de SQL, passo a passo, e o que conferir ao validar.

#### A1 — Pedido simples × pedido com pré-voo

**TELA:** um formulário HTML antigo enviando um pedido, com a etiqueta "já existia antes do CORS". A lista do **pedido simples** (sai sem pré-voo): "método `GET`, `HEAD` ou `POST`" · "só cabeçalhos de uma lista curta (`Accept`, `Content-Type`…)" · "corpo de formulário (`application/x-www-form-urlencoded`, `multipart/form-data`) ou `text/plain`". Ao lado, o que passa pelo **pré-voo**: "`PUT`, `DELETE`, `PATCH`", "corpo `application/json`", "cabeçalho `Authorization`", "cabeçalho inventado pela API".

**NARRAÇÃO:**
Primeiro: quando o navegador pergunta antes, com o pré-voo, e quando ele manda direto?
Ele manda direto, **sem pré-voo**, o pedido que um formulário HTML comum já conseguia mandar antes de existir o CORS. É o chamado **pedido simples**. Método GET, HEAD ou POST. Sem cabeçalhos próprios, só os de uma lista curta. E, se tiver corpo, com o tipo de um formulário, ou texto puro.
Todo o resto passa antes pelo pré-voo: PUT, DELETE, PATCH, corpo em JSON, o cabeçalho de autorização, ou qualquer cabeçalho inventado pela API.

**TELA:** o ataque da seção 4 de novo: um formulário escondido num site malicioso faz um `POST` de formulário para a loja. A seta sai direto, sem pré-voo; o servidor executa; só depois o navegador decide se a página pode ler a resposta.

**NARRAÇÃO:**
É por isso que o CSRF da seção quatro funciona com um formulário. O POST de formulário é um pedido simples. Ele sai sem perguntar, e o servidor executa antes de o navegador decidir se a página pode ler a resposta.

#### A2 — Os cabeçalhos do CORS e como ler um pré-voo

**TELA:** um pedido com o cabeçalho `Origin: https://app.clone.exemplo` aceso. Depois, o pré-voo simulado no terminal (valores de exemplo):

```
curl -i -X OPTIONS https://api.clone.exemplo/posts/7 \
  -H "Origin: https://app.clone.exemplo" \
  -H "Access-Control-Request-Method: DELETE"

HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://app.clone.exemplo
Access-Control-Allow-Methods: GET, POST, DELETE
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Allow-Credentials: true
Access-Control-Max-Age: 600
Vary: Origin
```

Cada cabeçalho da resposta se acende conforme a narração. Ao lado de `Allow-Credentials: true`, um `*` aparece riscado: "não funciona junto".

**NARRAÇÃO:**
Agora, os cabeçalhos. O navegador põe no pedido um cabeçalho chamado Origin, com a origem da página. No pré-voo, ele pergunta com o método OPTIONS e diz o que pretende fazer.
Dá para simular o pré-voo no terminal, com o curl. Na tela, a pergunta: a origem do app quer fazer um DELETE no post sete. E a resposta. Vamos ler.
"Allow origin" diz qual origem pode ler. Uma origem exata, ou o asterisco, que quer dizer qualquer uma.
"Allow methods" e "allow headers" dizem o que pode ser mandado: os métodos e os cabeçalhos.
"Allow credentials, true" permite cookies e cabeçalhos de login. E ele **não** funciona junto com o asterisco.
"Max age" diz por quantos segundos o navegador pode guardar esta resposta e não repetir o pré-voo.
E "Vary: Origin" avisa aos caches do caminho que a resposta muda conforme a origem. É o cache do HTTP, da aula 1.6. Assim, nenhum cache entrega a uma origem a resposta feita para outra.

**TELA:** uma lista fixa de origens: "produção", "testes", "meu computador". Três pedidos chegam com origens diferentes. Os dois que estão na lista recebem de volta `Allow-Origin` com a própria origem ✓; o que não está recebe uma resposta sem o cabeçalho. Ao lado, a versão errada: a resposta copia de volta qualquer origem que chegou, junto com `Allow-Credentials: true`, com ✗ e o rótulo "qualquer site, com o login do usuário"; e uma etiqueta "a origem `null` não entra". Depois, as ferramentas do desenvolvedor (F12): na aba *Network* (*Rede*), a linha `OPTIONS` antes do pedido de verdade; na aba *Console*, o motivo do bloqueio. Uma nota: "`curl` não é navegador: mostra, não bloqueia".

**NARRAÇÃO:**
Um detalhe: o "allow origin" aceita **uma** origem por resposta. Com várias origens permitidas, como produção, testes e o seu computador, o servidor confere a origem do pedido contra uma lista fixa. E devolve essa origem **só se ela estiver na lista**. Fora dela, não devolve o cabeçalho.
Essa é a versão certa de um erro comum, e mais escondido que o asterisco: devolver, na resposta, a origem que veio no pedido, seja ela qual for, junto com a permissão de credenciais. O aviso vermelho some, e qualquer site passa a ler a sua API com o login de quem visita. E a origem "null", que alguns navegadores mandam de arquivos locais e páginas isoladas, nunca entra na lista.
No navegador, a mesma conversa aparece nas ferramentas do desenvolvedor, na aba Rede: a linha do OPTIONS antes do pedido de verdade, com os cabeçalhos de cada um. E o motivo do bloqueio aparece na aba Console.
E lembre: o curl não é navegador. Ele mostra os cabeçalhos, mas não bloqueia nada.

#### A3 — Quanto custa o pré-voo

**TELA:** uma linha do tempo com 10 pedidos `DELETE` seguidos para o mesmo endereço, cada um precedido por um pré-voo: "10 × 80 ms = 800 ms só de pré-voo" (valor de exemplo). Depois, com `Access-Control-Max-Age`: um único pré-voo no começo, "1 × 80 ms". Uma nota: "cada navegador tem um teto para esse prazo: Chrome 2 h, Firefox 24 h (MDN, dez. 2026); sem o cabeçalho, 5 s". Por fim, front e API na mesma origem (seção 6): "0 pré-voo".

**NARRAÇÃO:**
Cada pré-voo é uma ida e volta a mais antes do pedido de verdade. Com oitenta milissegundos de ida e volta, e uma tela que faz dez DELETEs seguidos para o mesmo endereço, sem guardar a resposta do pré-voo: oitocentos milissegundos só de pré-voo.
Com o "max age", o navegador guarda a resposta do pré-voo daquele endereço e daquele método, e não pergunta de novo até o prazo vencer. Um pré-voo, oitenta milissegundos.
Os navegadores limitam esse prazo, cada um com o seu teto. Em dezembro de dois mil e vinte e seis, segundo a documentação da MDN, o Chrome guarda por no máximo duas horas, e o Firefox, vinte e quatro. Sem o cabeçalho, só cinco segundos.
E servir o front e a API na mesma origem, como na seção seis, zera esse custo.


#### A4 — Origem × site, e os três valores do `SameSite`

**TELA:** dois endereços, `app.clone.exemplo` e `api.clone.exemplo`. Uma régua "origem = esquema + domínio + porta" mostra: "origens diferentes". Uma régua maior, "site = domínio registrável e tudo abaixo", mostra: "mesmo site: `clone.exemplo`". Depois, `blog.clone.exemplo` é invadido; os pedidos dele passam pelo `SameSite` com o rótulo "conta como mesmo site".

**NARRAÇÃO:**
O SameSite, que você viu como defesa do CSRF, olha uma coisa diferente da origem: olha o **site**.
**Origem** é esquema, domínio e porta. **Site** é mais largo: o domínio registrável, aquele que alguém registrou, e tudo abaixo dele. "App ponto clone ponto exemplo" e "api ponto clone ponto exemplo" são origens diferentes, mas o mesmo site.
Então o SameSite não protege de um subdomínio do próprio site. Se o blog do mesmo domínio for invadido, os pedidos dele contam como "do mesmo site".

**TELA:** três cartões. "`Strict`: nunca vai em pedido que começou em outro site, nem no clique num link · preço: chega por link e parece deslogado". "`Lax`: vai quando a pessoa **navega** de outro site (clique: `GET` de página inteira) · não vai em `POST` de formulário, `fetch` ou imagem de outro site". "`None`: vai sempre · exige `Secure` · só para uso dentro de outros sites". Embaixo, um `GET /apagar?id=7` disparado por um link, com `Lax`, ganha um ✗: "nenhuma mudança de estado em GET". Por fim, um cookie sem `SameSite` recebendo tratamentos diferentes em navegadores diferentes: "declare o valor".

**NARRAÇÃO:**
O SameSite tem três valores.
**Strict**, estrito: o cookie nunca vai em pedido que começou em outro site. Nem quando a pessoa clica num link para o seu site. É o mais seguro. O preço: a pessoa chega por um link e parece deslogada na primeira página.
**Lax**, frouxo: o cookie vai quando a pessoa **navega** para o seu site vindo de outro, ou seja, clicou num link, um GET de página inteira. Mas não vai em formulário POST, em chamadas de JavaScript nem em imagens vindas de outro site. Por isso a regra "nenhuma mudança de estado em GET": com Lax, um GET que apaga algo ainda poderia ser disparado por um link.
**None**, nenhum: o cookie vai sempre, e exige a marca Secure. Só para quem precisa mesmo ser usado dentro de outros sites.
E **declare o valor**. Os navegadores tratam o cookie sem SameSite de formas diferentes: alguns assumem Lax, outros não. Não dependa do padrão do navegador.

**TELA:** o código anti-CSRF: o servidor gera um valor aleatório ligado à sessão → a página o devolve num campo escondido ou num cabeçalho → o servidor recusa o pedido sem ele. Um site malicioso tenta ler o valor e é barrado pela política de mesma origem.

**NARRAÇÃO:**
O **código anti-CSRF** completa a defesa onde é preciso. O servidor gera um valor aleatório ligado à sessão. A página o devolve num campo escondido, ou num cabeçalho. E o servidor recusa o pedido que chega sem ele. Outro site não consegue ler esse valor, por causa da política de mesma origem.

#### A5 — Injeção de SQL, passo a passo

**TELA:** uma rota de login montando a consulta por colagem de texto:

```
consulta = "SELECT * FROM usuarios WHERE email = '" + email + "'"
```

No campo e-mail, alguém digita `x' OR '1'='1`. A consulta montada aparece: `SELECT * FROM usuarios WHERE email = 'x' OR '1'='1'`, com `'1'='1'` aceso ("sempre verdade") e a tabela inteira saindo como resultado.

**NARRAÇÃO:**
Agora, a injeção de SQL, passo a passo. Uma rota de login monta a consulta colando o texto digitado: "selecione os usuários onde o e-mail é igual a", e cola o que veio.
Alguém digita, no campo e-mail: x, aspa, "or", aspa, um, aspa, igual, aspa, um. A consulta montada vira: onde o e-mail é "x", **ou** um é igual a um.
Como "um igual a um" é sempre verdade, ela devolve **todas** as linhas. Com outros textos, dá para ler outras tabelas ou apagar dados.

**TELA:** a consulta parametrizada:

```
cursor.execute("SELECT * FROM usuarios WHERE email = %s", (email,))
```

Uma nota: "o marcador muda com a biblioteca: `%s`, `?` ou `$1`". O valor viaja numa caixa separada com o rótulo "dado". Três avisos: "ORM com SQL à mão: mesma regra", "escapar aspas na mão ✗", "nome de tabela ou coluna não é parâmetro → só valores de uma lista fixa (ex.: 'ordenar por')".

**NARRAÇÃO:**
A defesa é a **consulta parametrizada**. O SQL vai com um marcador no lugar do valor, e o valor vai separado. O marcador muda com a biblioteca. O banco recebe o valor como **dado**: o que quer que ele contenha nunca vira comando.
Três cuidados. O ORM também deixa escrever SQL à mão, e aí vale a mesma regra. "Escapar as aspas na mão" não é a defesa. E nome de tabela ou de coluna não pode ser parâmetro. Então, se ele vem de fora, como num "ordenar por", aceite só valores de uma lista fixa.
Você viu a consulta com "where" na aula 3.2.

#### A6 — Validar na fronteira: o que conferir

**TELA:** o terceiro portão da fronteira, "o dado faz sentido?", com quatro conferências: "tipo e formato (quantidade inteira, e-mail com forma de e-mail, data é data)", "faixa (quantidade de 1 a 99; texto até 500 caracteres)", "lista fixa (status: `aberto` ou `fechado`)", "campos que não deviam vir (`\"preco\": 1`, `\"dono\": 99` → recusados ou ignorados; preço vem do banco, dono vem do token)". Ao lado, a validação da tela com o rótulo "avisa na hora" e a do servidor com o rótulo "é a que conta".

**NARRAÇÃO:**
Por fim, validar na fronteira. Validação é conferir, no servidor, que o dado tem o formato e os valores esperados, antes de usá-lo. Há quatro conferências.
**Tipo e formato**: quantidade é número inteiro; e-mail tem forma de e-mail; data é data.
**Faixa**: quantidade entre um e noventa e nove; texto com no máximo quinhentos caracteres.
**Lista fixa**, quando os valores são poucos: o status só pode ser "aberto" ou "fechado".
E **campos que não deviam vir**. Um corpo com "preço: um", ou "dono: noventa e nove", é recusado ou ignorado. O preço vem do banco, e o dono vem do token, como na aula 4.1.
A validação da tela continua útil, porque avisa a pessoa na hora. A do servidor é a que conta.

### 9. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto, com o aviso vermelho do console colado: "O front em `app.clone.exemplo` não consegue ler a resposta de `api.clone.exemplo`. Explique o erro: o que o CORS controla e o que ele não impede." A resposta, curta: "O navegador bloqueou a leitura porque a API não listou a sua origem. O CORS protege a API: sem ele, ninguém consegue chamá-la." A segunda frase ganha ✗. Um cartão "confira": "o CORS controla a leitura no navegador, não o acesso à API".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. Cole o aviso vermelho e peça a explicação: o que o CORS controla e o que ele não impede.
A primeira frase está certa: o navegador bloqueou a leitura, porque a API não disse que a sua origem pode ler. A segunda está errada, e é o erro que a aula desfez. O CORS não protege a API. Com o curl, ou de outro servidor, qualquer um chama. E o pedido do navegador sai do mesmo jeito; só a leitura é barrada.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Resolva este erro de CORS para produção, testes e o meu computador, com login por cookie. Depois, escreva a busca de usuário por e-mail." Um cartão "sugestão da IA" com um trecho de configuração genérico: a resposta copia de volta a origem que chegou no pedido, `Access-Control-Allow-Origin: <a origem do pedido>`, junto com `Access-Control-Allow-Credentials: true`, com ✗ e o rótulo "qualquer site, com o login do usuário". Ao lado, a busca: `"... WHERE email = '" + email + "'"`, com ✗. Um cartão "confira" com a lista fixa de origens, a etiqueta "a origem `null` não entra" e a consulta parametrizada, cada um com ✓.

**NARRAÇÃO:**
Agora, aprofundando. Peça a configuração de CORS e uma busca por e-mail. Leia a solução antes de aceitar.
Além de liberar qualquer origem, a IA costuma usar a forma mais escondida do mesmo erro, que você viu na parte dois: devolver a origem que veio no pedido, seja ela qual for, junto com a permissão de credenciais. O aviso some, e qualquer site passa a ler a sua API com o login de quem visita. Peça a lista fixa das suas origens, conferida item por item, e simule o pré-voo com o curl para ver os cabeçalhos.
E, na busca, se a consulta colar o texto digitado, é a injeção de SQL da parte cinco. Peça a consulta parametrizada.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o CORS é o navegador protegendo o usuário. A sua API se protege sozinha, na fronteira de confiança: autentica, autoriza e valida tudo que chega.
Com isso, fecha o nível de fundamentos. O próximo passo é a prova do nível: desenhar um app que você conhece, de ponta a ponta.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "https://app.clone.exemplo" e "https://api.clone.exemplo" são a mesma origem? Por quê? `→ §2`
2. Você configurou o CORS da sua API para aceitar só o seu front-end, e o login é por cookie. Um site malicioso consegue fazer o navegador de um cliente logado **mudar** o e-mail da conta? O que protege a API nesse caso? `→ §4, §5, A1, A4`
3. Por que liberar "qualquer origem" para tirar o erro de CORS é uma má ideia? `→ §7, §9`

<details><summary>Respostas</summary>

1. Não. A origem é esquema, domínio e porta; os domínios são diferentes (app e api), então são origens diferentes (§2). São, porém, o mesmo site (A4).
2. Pode conseguir: o CORS impede a leitura da resposta, mas um formulário de outro site pode sair com o cookie anexado (CSRF). Protegem: o cookie com `SameSite`, nenhuma mudança de estado em GET e, onde for preciso, um código anti-CSRF. E, pelo terminal, ninguém é barrado pelo CORS: a API se protege sozinha, com autenticação, autorização e validação na fronteira de confiança (§4, §5, A1, A4).
3. Porque o aviso some sem que você saiba quem passou a poder ler as respostas no navegador. E, com login por cookie, o padrão nem aceita "qualquer origem" junto com credenciais (§7, §9).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para o clone, escreva a **lista de origens** que a API deve aceitar: produção, testes e o endereço do seu computador (ex.: "http://localhost:5173", valor de exemplo).
2. Desenhe a **fronteira de confiança** do clone: o que fica fora (o que você não controla) e o que fica dentro. Em cima da linha, escreva as três checagens que a API faz em todo pedido.
3. Com a sua IA: provoque um erro de CORS de propósito (chame a API a partir de uma origem que não está na lista) e cole a mensagem do console no Claude Code, ou na IA que você usa. Peça para ela explicar **por que** o navegador bloqueou. Onde olhar e como ler os cabeçalhos: parte A2 do "Aprofundando". Depois corrija a configuração você mesmo, sem liberar qualquer origem.
4. **Projeto-espinha (fecha o módulo 4):** dê à sua loja, ou ao seu projeto, a capacidade nova do módulo: **login seguro de ponta a ponta**. Senha com Argon2id, sessão em cookie `Secure`, `HttpOnly` e `SameSite`, toda rota conferindo que o recurso é de quem pede, consultas parametrizadas, HTTPS e uma lista explícita de origens. Anote, numa linha cada, as quatro perguntas do módulo e como a sua loja responde a elas.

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
| CSRF (falsificação de pedido entre sites) | outro site faz o navegador enviar um pedido à sua API com o cookie do usuário; a API executa sem que ninguém leia a resposta |
| `SameSite` | atributo do cookie que faz o navegador não enviá-lo em pedidos vindos de outro site (`Lax` ou `Strict`) |
| Injeção de SQL | o texto vindo de fora, colado numa consulta, vira parte do SQL e é executado |
| Consulta parametrizada | consulta em que os valores vão separados do SQL, sempre tratados como dado |
