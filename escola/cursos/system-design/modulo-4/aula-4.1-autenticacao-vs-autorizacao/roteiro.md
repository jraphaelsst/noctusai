# Aula 4.1 — Autenticação vs autorização

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~10,8 min de narração (≈ 1891 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa "quem é você" (autenticação) de "o que você pode fazer" (autorização), sabe que a autorização é decidida no servidor a cada pedido (conferir que o recurso é daquele usuário, com a identidade tirada do token verificado e nunca do corpo do pedido) e reconhece o erro de checar só o login. Sabe que link público usa código aleatório e longo (identificador enumerável não é chave) e testa a autorização com códigos exatos. |
| Pré-requisito | Módulo 1 (cliente e servidor, HTTP) e Módulo 2 (API como contrato) |
| Fontes (internas, não narradas) | S3 L03 51:30–52:00 (G2) · S3 insight I1-36 · RFC 9110 §15.5.2 e §15.5.4 (401 e 403) · OWASP API Security Top 10 2023, API1 (BOLA) · central de ajuda do Google Drive (papéis de compartilhamento: leitor, comentarista, editor) · RFC 7519 (JWT: assinado; o conteúdo é legível) · E1, vídeo `E1:V23` [19:02–20:01] (segurança ofensiva como especialização; aqui virou a abertura "segurança de quem constrói") · E1, vídeo `E1:V15` [10:30–11:30] (o id do usuário vem do token, não do corpo do pedido; a conferência de dono é nossa). Versão precisa ensinada: o JWT é assinado, não cifrado, e a identidade do token não basta sem a conferência de dono · OWASP API Security Top 10 2023 (API1 BOLA: preferir identificadores aleatórios sem substituir a checagem; 404 para recurso alheio) · E1, caixa de ferramentas (privada): identificador público não enumerável; ofuscação não é proteção (URL [32:31–36:32]) |
| Aplicação de referência | Google Drive: o login vs "quem pode ver este arquivo", real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (13 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): abertura "segurança de quem constrói"; Da prática com o dono vindo do token verificado + conferência de dono (BOLA); JWT assinado, não cifrado · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão: a prova acontece no login, mas a credencial é conferida a cada pedido; link público como chave (identificador enumerável × código aleatório longo; embaralhar não protege); 404 no lugar de 403 para não confirmar existência; bloco novo "Com a IA" (dono vindo do cliente, busca sem o dono, teste "401 ou 404" como falso verde; testes no mesmo endereço com o do dono provando que a rota existe); teste e exercício ajustados · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 13 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1 (a conta do link aleatório e o gerador criptográfico), A2 (testar a conferência de dono com duas contas e `curl`), A3 (401 × 403 × 404, `WWW-Authenticate`), A4 (papéis × lista de acesso); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 45 s)

**TELA:** duas colunas. À esquerda, "segurança ofensiva": uma lupa sobre um sistema que não é seu, com o rótulo "especialização". À direita, "segurança de quem constrói": as peças **Cliente**, **Servidor (API)** e **Banco de dados**, com quatro cadeados pequenos que acendem um por vez: "quem é", "o caminho", "a senha", "de onde vem". Depois, a cena muda: uma tela genérica de lista de arquivos, com o rótulo "logado como Ana". Ana clica num arquivo de outra pessoa. Aparece um cartão: "Você precisa de acesso".

**NARRAÇÃO:**
Antes de começar, uma distinção. Invadir sistemas para achar falhas, a segurança ofensiva, é uma especialização, para depois de saber construir. Este módulo é outra coisa: é a **segurança de quem constrói**. São quatro perguntas que todo sistema responde, e que todo mundo que escreve um sistema precisa saber responder.
A primeira começa assim. Você entrou na sua conta de um serviço de arquivos, como o Google Drive. Digitou a senha, passou pelo código no celular. O sistema sabe exatamente quem você é.
Aí você abre o link de um arquivo de outra pessoa, e aparece: "você precisa de acesso".
Se o sistema já sabe quem você é, por que ele não te deixa entrar?
Porque saber quem você é e decidir o que você pode fazer são duas perguntas diferentes.

### 2. O conceito: duas perguntas, duas respostas (≈ 1 min)

**TELA:** duas portas em sequência entre a peça **Cliente** e a peça **Servidor (API)**. Na primeira porta, o rótulo "Quem é você?" e o termo **Autenticação**. Na segunda, "O que você pode fazer?" e o termo **Autorização**. Um pedido (o ponto amarelo) passa pela primeira porta e é parado na segunda.

**NARRAÇÃO:**
A primeira pergunta é: **quem é você?** Responder a ela se chama **autenticação**.
Você prova que é você com algo que sabe, como uma senha; algo que tem, como o celular que recebe um código; ou algo que você é, como a digital. Usar dois desses juntos é a **autenticação em dois fatores**.
A segunda pergunta é: **o que essa pessoa pode fazer, neste recurso, agora?** Responder a ela se chama **autorização**.
A prova de quem você é acontece no login. Depois, cada pedido leva uma credencial, que o servidor confere de novo. E a autorização acontece **a cada pedido**: abrir este arquivo, editar aquele, apagar outro.
Você viu na aula dois ponto dois que o protocolo da web tem um código para cada falha. **Quatrocentos e um** quer dizer: eu não sei quem você é, faça login. **Quatrocentos e três** quer dizer: eu sei quem você é, e você não pode.
Um detalhe que confunde todo mundo: o nome oficial do quatrocentos e um, em inglês, quer dizer "não autorizado", mas ele fala de autenticação. É um nome histórico; o significado é o que vale.

### 3. Exemplo real: o compartilhamento do Drive (≈ 1 min)

**TELA:** um arquivo no centro, com uma lista ao lado: "Ana · proprietária", "Bruno · editor", "Carla · leitor". Bruno e Carla tentam a mesma ação, "editar". Bruno passa com ✓; Carla recebe "403" (valores de exemplo). Depois aparece uma quarta linha: "qualquer pessoa com o link · leitor", e um visitante sem login abre o arquivo. Por fim, dois links lado a lado: ".../arquivos/1001", em que o número muda para 1002, 1003 e cada um abre um arquivo (✗, na cor de alerta, "dá para adivinhar"); e ".../arquivos/k7Qm2xV9…" com o rótulo "aleatório, longo" (✓). Embaixo, uma faixa: "o link difícil de adivinhar não substitui a conferência de dono".

**NARRAÇÃO:**
No Drive, o login responde à primeira pergunta. Cada arquivo responde à segunda.
Todo arquivo tem uma lista de acesso: quem é dono, quem é editor, quem pode comentar, quem só pode ler.
Bruno e Carla estão logados, os dois. Os dois pedem para editar o mesmo documento. Bruno consegue, porque é editor. Carla não, porque é leitora. A autenticação foi igual para os dois. A autorização foi diferente.
E repare no outro extremo: "qualquer pessoa com o link pode ler". Aqui o dono decidiu autorizar a leitura **sem exigir autenticação**.
Isso mostra que as duas coisas são independentes. Você pode estar autenticado e não autorizado. E pode estar autorizado sem estar autenticado, quando o dono escolheu abrir o recurso.
Nesse caso, o próprio link vira a chave. Então ele não pode ser adivinhado. Se o endereço fosse "arquivo mil e um", bastaria trocar para mil e dois para abrir o arquivo de outra pessoa. Link público usa um código aleatório e longo, impossível de chutar. E embaralhar o número sequencial não é proteção: quem descobre a regra desembaralha todos.

### 4. Onde a autorização mora (≈ 25 s)

**TELA:** a mesma lista de arquivos. Um botão "Excluir" some da tela de Carla. Em seguida, um pedido direto "DELETE /arquivos/42" sai do Cliente, sem passar pelo botão, e chega ao Servidor (API). O servidor consulta a lista de acesso e responde "403".

**NARRAÇÃO:**
Agora o ponto que separa o iniciante do profissional: **a autorização é decidida no servidor**.
Esconder o botão de excluir na tela é bom para quem usa, mas não protege nada. Qualquer pessoa pode mandar o pedido direto para a API, sem passar pela tela.
Por isso o servidor confere, em todo pedido: quem está pedindo, qual recurso, qual ação. Se a regra não está no servidor, ela não existe.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. No prato "o que eu ganho", o rótulo "cada um vê só o que pode". No prato "o que eu pago", os rótulos "uma checagem por pedido" e "regras para manter".

**NARRAÇÃO:**
O custo: checar permissão a cada pedido é trabalho a mais. Às vezes é uma consulta a mais no banco de dados, às vezes uma regra a mais para manter.
E quanto mais fina a regra, por arquivo, por pasta, por pessoa, mais difícil fica de testar e de explicar. Esse custo se paga; o contrário é vazar o dado de alguém.

### 6. Da prática (≈ 1 min 15 s)

**TELA:** um cartão de pedido "POST /arquivos" com o corpo `{ "pasta": 7, "nome": "contrato.pdf", "dono": 99 }` (valores de exemplo). O campo "dono" ganha um ✗ na cor de alerta e sai do corpo; ele reaparece dentro de um cartão com selo, o token, com o rótulo "assinado pelo servidor". Depois, uma segunda checagem acende no Servidor (API): "a pasta 7 é de quem pede?". Por fim, o endereço "/pedidos/1001" muda para "/pedidos/1002" e a tela mostra o pedido de outra pessoa, com o aviso "dado de outro cliente".

**NARRAÇÃO:**
Um caso que aparece muito quando se desenha um serviço de arquivos. A rota que cria um arquivo recebe a pasta, o nome e o tamanho. E o dono? **Nunca no corpo do pedido.** O corpo quem escreve é o cliente, e o cliente pode mentir. O id de quem pede vem do token que o servidor verificou.
Só que isso resolve metade. O token diz **quem** pede. Ele não diz se aquela pasta é dessa pessoa. E um cuidado: o token comum, o JWT, é **assinado, não cifrado**. A assinatura impede que alguém o altere, mas qualquer um lê o que está dentro.
A outra metade é a conferência de dono, que a aula dois ponto dois já anunciou. Sem ela, o sistema confere o login, devolve o pedido mil e um, você troca o número para mil e dois, e ele devolve o pedido de outra pessoa.
Esse erro tem nome: **autorização quebrada no nível do objeto**. É o primeiro da lista de riscos de APIs da OWASP, uma organização aberta de segurança. A pergunta que o evita: **este recurso pertence a quem está pedindo?**
E quando a resposta é não, muita API responde quatrocentos e quatro, "não encontrado", em vez de quatrocentos e três. Para quem não tem acesso, o recurso não existe. Assim, quem testa números não descobre nem quais pedidos existem.

### 7. Aprofundando (≈ 4 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Quatro cartões: "A1 · quanto é 'longo': a conta do link público", "A2 · testar a conferência de dono com duas contas", "A3 · 401, 403 ou 404: como escolher", "A4 · papéis e listas de acesso".

**NARRAÇÃO:**
Até aqui, o básico: autenticação e autorização são duas perguntas diferentes, e a autorização mora no servidor. Agora, vamos aprofundar em quatro partes. A conta que diz quando um link público é longo o bastante. Como testar a conferência de dono com duas contas. Como escolher entre quatrocentos e um, quatrocentos e três e quatrocentos e quatro. E o que são papéis e listas de acesso.

#### A1 — Quanto é "longo": a conta do link público

**TELA:** uma chave com a etiqueta "link público = quem tem o endereço entra". Cartão "número sequencial": pedidos de 1001 a 11000 → "10 mil endereços, todos válidos". Um robô a 50 pedidos por segundo: "10.000 ÷ 50 = 200 s ≈ 3 min".

**NARRAÇÃO:**
Um link público é uma chave: quem tem o endereço entra. Então a pergunta é quantos palpites um robô precisa para acertar um.
Com **número sequencial**: se os pedidos vão de mil e um a onze mil, existem dez mil endereços, e todos são válidos. Um robô que faz cinquenta pedidos por segundo percorre todos em duzentos segundos. Pouco mais de três minutos.

**TELA:** cartão "código aleatório": 22 caracteres, cada um entre 62 símbolos (a–z, A–Z, 0–9) → "62²² ≈ 2,7 × 10³⁹ combinações ≈ 131 **bits** de acaso". Uma nota: "cada bit dobra o número de combinações". Depois, o robô: "1 milhão de links válidos · 1 bilhão de palpites por segundo → em média ≈ 2,7 × 10³³ palpites → na casa de 10¹⁶ anos".

**NARRAÇÃO:**
Com **código aleatório**: um código de vinte e dois caracteres, cada um escolhido entre sessenta e dois símbolos, as letras minúsculas, as maiúsculas e os dígitos. São sessenta e dois elevado a vinte e dois combinações. Um número com quarenta dígitos.
Também se diz isso em **bits** de acaso: uns cento e trinta e um. Cada bit dobra o número de combinações.
Mesmo que existam um milhão de links válidos, e o robô tente um bilhão de códigos por segundo, ele precisaria, em média, de um número com trinta e quatro dígitos de palpites para acertar um. Isso dá na casa de dez mil trilhões de anos.

**TELA:** cartão "gerador certo". Em destaque: Python `secrets.token_urlsafe(16)` ("16 bytes de acaso → 22 caracteres") e JavaScript `crypto.randomUUID()` / `crypto.getRandomValues()`. Riscados: `random()` e `Math.random()`, com o rótulo "jogo e sorteio de tela: a sequência pode ser prevista". Uma nota: "UUID v4 = 122 bits de acaso: suficiente, se vier de gerador criptográfico". Por fim, cartão "embaralhar não soma acaso": 1001 → "x9k2" por uma regra fixa; o contador continua "10 mil valores".

**NARRAÇÃO:**
Mas o código precisa vir do gerador certo: o **gerador de números aleatórios criptográfico** da linguagem, feito para que ninguém preveja o próximo valor. Em Python, a função do módulo "secrets", segredos. Em JavaScript, as funções do objeto "crypto".
Funções como "random", no Python, ou "Math ponto random", no JavaScript, servem para jogo e sorteio de tela. Não para chave: a sequência delas pode ser prevista.
Um UUID versão quatro, aquele identificador comprido com hífens, tem cento e vinte e dois bits de acaso. É suficiente, quando ele vem de um gerador criptográfico.
E **embaralhar não soma acaso**. Transformar mil e um em "x nove k dois", com uma regra fixa, continua tendo só dez mil valores possíveis. Quem descobre a regra percorre todos.

#### A2 — Como testar a conferência de dono com duas contas

**TELA:** duas contas de teste, A e B. A cria um pedido e anota "1001". Depois, três chamadas com a ferramenta de terminal `curl` (nota: "`-i` mostra o status e os cabeçalhos · `Authorization` leva a credencial, aula 1.6"):

```
curl -i https://api.loja.exemplo/pedidos/1001 -H "Authorization: Bearer <token de A>"
HTTP/1.1 200 OK            ← o dono vê o próprio pedido: a rota existe

curl -i https://api.loja.exemplo/pedidos/1001 -H "Authorization: Bearer <token de B>"
HTTP/1.1 404 Not Found     ← outra pessoa: "não existe", para ela

curl -i https://api.loja.exemplo/pedidos/1001
HTTP/1.1 401 Unauthorized  ← sem credencial: "quem é você?"
```

Nota: "endereços e valores de exemplo; `.exemplo` não é um domínio real". Depois, a segunda chamada é refeita numa API com defeito e devolve `200` com o pedido de A, em vermelho: "BOLA".

**NARRAÇÃO:**
A falha que a aula 2.2 anunciou, e que o "Da prática" desta aula contou de novo, é a falta da conferência de dono. E ela só aparece quando existem **duas** pessoas. O teste manual é este.
Crie duas contas de teste, A e B. Com A, crie um pedido e anote o número. Depois, peça esse mesmo número três vezes, com a ferramenta de terminal "curl". A opção "menos i" mostra a linha de status e os cabeçalhos da resposta. E o cabeçalho Authorization leva a credencial, como na aula 1.6.
Primeira chamada, com o token de A: duzentos. O dono vê o próprio pedido, e você sabe que a rota existe.
Segunda, com o token de B: quatrocentos e quatro. Para B, o pedido não existe.
Terceira, sem credencial: quatrocentos e um. "Quem é você?"
Se a segunda chamada devolver **duzentos**, com o pedido de A, a API tem autorização quebrada no nível do objeto. A sigla em inglês é BOLA.

**TELA:** a consulta da rota, antes e depois. Antes: `SELECT … FROM pedidos WHERE id = 1001`. Depois: `SELECT … FROM pedidos WHERE id = 1001 AND cliente_id = <id do token>`. Zero linhas → `404`.

**NARRAÇÃO:**
Onde a correção mora: na consulta ao banco. Em vez de buscar só pelo número, a rota busca pelo número **e** pelo dono tirado do token. Se a consulta volta vazia, com zero linhas, a resposta é quatrocentos e quatro. Você viu essa condição, o "where", na aula 3.2.

#### A3 — 401, 403 ou 404: como escolher

**TELA:** três cartões. "401: sem credencial, ou vencida, ou inválida · vem com o cabeçalho `WWW-Authenticate` (RFC 9110)". "403: a pessoa é conhecida e **pode saber** que o recurso existe, mas não pode fazer a ação (ex.: Carla, leitora, tenta editar)". "404: a pessoa não tem acesso nem para ver; 'não existe' evita confirmar que o pedido 1002 existe".

**NARRAÇÃO:**
Agora, como escolher o código.
**Quatrocentos e um**: o pedido chegou sem credencial, ou com uma credencial vencida ou inválida. Pela regra do HTTP, essa resposta vem com um cabeçalho chamado WWW-Authenticate, que diz como se autenticar.
**Quatrocentos e três**: a pessoa é conhecida e **pode saber** que o recurso existe, mas não pode fazer aquela ação. É a Carla, do exemplo do Drive. Ela é leitora do documento, ela o vê. Então responder quatrocentos e três ao "editar" não revela nada novo.
**Quatrocentos e quatro**: a pessoa não tem acesso nem para ver o recurso. Responder "não existe" evita confirmar que o pedido mil e dois existe.

**TELA:** um teste com `assert status in (401, 404)` riscado, e uma rota inexistente que também responde 404 e faz o teste passar ("não prova nada"). No lugar, `assert status == 401`, aceso. Embaixo: "um código por caso · escrito no contrato · testado exato".

**NARRAÇÃO:**
E a regra de ouro dos testes: escolha um código para cada caso, escreva isso no contrato da API, e teste o código **exato**.
Um teste que aceita "quatrocentos e um ou quatrocentos e quatro" passa também quando a rota nem existe, porque uma rota que não existe responde quatrocentos e quatro. E aí ele não prova nada.

#### A4 — Papéis e listas de acesso

**TELA:** três pacotes de ações: "leitor: ler" · "comentarista: ler, comentar" · "editor: ler, comentar, alterar", com o rótulo "**papéis**". Ao lado, um arquivo com a sua **lista de acesso**: "Bruno → editor · Carla → leitora". Depois, um sistema só com papéis globais, "administrador" e "cliente", responde "o que este tipo de pessoa pode fazer?" ✓, mas fica com um ponto de interrogação diante de "este pedido é dela?". A conferência de dono volta, em todo pedido.

**NARRAÇÃO:**
Por fim, dois nomes. No Drive, "editor", "comentarista" e "leitor" são **papéis**. Cada papel é um pacote de ações: o leitor lê; o editor lê e altera.
A **lista de acesso** de cada arquivo diz qual papel cada pessoa tem **naquele** arquivo.
Muitos sistemas usam só papéis globais, como "administrador" e "cliente". Isso responde "o que este tipo de pessoa pode fazer". Mas não responde "este pedido é dela?". Por isso, mesmo com papéis, a conferência de dono continua, em todo pedido.

### 8. Com a IA (≈ 1 min)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Escreva a rota que devolve um pedido pelo número. Só o dono do pedido pode ver." O código devolvido aparece, e um cartão "confira" com duas perguntas se acende, cada uma apontando uma linha: "de onde vem o usuário?" → `usuario_id = corpo["usuario_id"]` ✗; "a busca filtra pelo dono?" → `SELECT … WHERE id = :id` ✗. Depois, a correção pedida: `usuario_id` tirado do token verificado e `WHERE id = :id AND cliente_id = :usuario_id` ✓.

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. A IA escreve rotas rápido, e costuma errar nos mesmos pontos. Peça a rota do pedido e confira duas perguntas da aula.
De onde vem o usuário: do token verificado, ou de um campo que o cliente manda? Aqui, veio do corpo. O cliente pode mentir.
A busca: ela filtra pelo número e pelo dono, ou só pelo número? Aqui, só pelo número. É a porta aberta para a autorização quebrada no nível do objeto.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Escreva os testes desta rota, com duas contas, A e B, e diga que código cada caso responde." A primeira versão devolvida: um teste só, `assert status in (401, 404)`, com ✗. Depois, os testes certos, no mesmo endereço: "sem login → 401", "A pede o seu pedido → 200" e "B pede o pedido de A → 404", cada um com ✓. Num canto, um cartão "link público?" com `random.choice(...)` riscado e `secrets.token_urlsafe(16)` aceso.

**NARRAÇÃO:**
Agora, aprofundando. Peça os testes, com as duas contas da parte dois. A primeira versão costuma vir com um teste só, que aceita "quatrocentos e um ou quatrocentos e quatro". Ele passa até quando a rota nem existe.
Peça os três, no mesmo endereço: sem login, exatamente quatrocentos e um; o dono recebe o pedido; outra pessoa recebe o código exato que a sua API escolheu.
E, se a IA gerar um link público, olhe o gerador: tem que ser o criptográfico da linguagem, não o "random" comum.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: autenticação responde quem você é. Autorização responde o que você pode fazer, e é decidida no servidor, a cada pedido.
Na próxima aula: o que protege os dados no caminho entre o seu celular e o servidor.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Carla está logada no Drive, mas não consegue editar um documento. O problema é de autenticação ou de autorização? Qual código HTTP combina com isso? `→ §2, §3, A3`
2. Um app de fotos gera links públicos como `/fotos/1001`, `/fotos/1002`. O time propõe trocar por um código "embaralhado" do mesmo número. Isso resolve? O que você faria? `→ §3, A1`
3. Uma rota recebe `{ "dono": 99 }` no corpo do pedido para criar um arquivo. O que está errado? E, com o id tirado do token, o que ainda falta checar? `→ §6, A2`

<details><summary>Respostas</summary>

1. De autorização: o sistema sabe quem ela é, mas ela não tem permissão para editar. O código é 403: ela vê o documento, então o 403 não revela nada novo (§2, §3, A3).
2. Não. O link público é a própria chave; se dá para adivinhar ou desembaralhar, qualquer um percorre todas as fotos. Use um código aleatório e longo, gerado para cada link, e só para o que o dono decidiu abrir. Nas rotas que exigem login, o servidor continua conferindo o dono em todo pedido; o código difícil de adivinhar não substitui essa checagem (§3, A1).
3. O dono não pode vir do corpo, que o cliente escreve como quiser; vem do token verificado pelo servidor. E ainda falta conferir que a pasta (o recurso) pertence a quem pede, ou que essa pessoa tem permissão sobre ela (§6, A2).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa e que tem conteúdo compartilhado (Drive, um grupo de mensagens, um app de banco com conta conjunta, um sistema da sua empresa).

1. Como o app faz a **autenticação**? Só senha, ou mais de um fator?
2. Liste **3 ações** do app e, para cada uma, **quem pode fazê-la** (ex.: "apagar uma mensagem do grupo: quem enviou e os administradores").
3. Escolha uma dessas ações e escreva a pergunta que o servidor precisa responder antes de executá-la, no formato: "este ______ pertence a ______, e essa pessoa pode ______?".

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar uma rota de API que devolve um pedido pelo número. Depois revise o código você mesmo: ele confere se o pedido pertence a quem está logado? Se não conferir, explique para a IA o que falta e por quê. Por fim, peça três testes no mesmo endereço: sem login (exatamente 401), o dono abrindo o próprio pedido (200) e um segundo usuário tentando abrir o pedido do primeiro (o código exato que a sua API escolheu, 404 ou 403, nunca "um ou outro"). O teste do dono prova que a rota existe.

## Frase-resumo

> **Autenticação: quem é você. Autorização: o que você pode fazer, decidido no servidor, a cada pedido.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Autenticação (*authentication*, *authn*) | provar quem você é: senha, código no celular, digital |
| Autorização (*authorization*, *authz*) | decidir se uma identidade pode fazer uma ação num recurso |
| Autenticação em dois fatores | usar duas provas de tipos diferentes juntas (ex.: senha e código no celular) |
| Lista de acesso | a lista, presa a um recurso, de quem pode fazer o quê com ele |
| 401 | resposta HTTP para "não sei quem você é"; o nome oficial é *Unauthorized*, mas trata de autenticação |
| 403 | resposta HTTP para "sei quem você é, e você não pode" |
| Segurança de quem constrói | a segurança que todo sistema precisa ter desde o começo; diferente da segurança ofensiva, que é uma especialização |
| JWT | token assinado pelo servidor: ninguém o altera sem ser percebido, mas qualquer um lê o conteúdo (não é cifrado) |
| Autorização quebrada no nível do objeto (BOLA) | a API confere o login, mas não confere se o recurso pedido é de quem pede |
| OWASP | organização aberta que publica guias e listas de riscos de segurança de software |
| Identificador enumerável | identificador que dá para adivinhar contando (1001, 1002…); nunca serve sozinho como chave de acesso |
| 404 no lugar de 403 | responder "não encontrado" a quem não tem acesso, para não confirmar que o recurso existe |
