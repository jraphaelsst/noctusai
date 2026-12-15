# Banco de perguntas — Aula 4.4 — CORS e fronteiras de confiança

> Documentação interna (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.4 da `GRADE.md` ("quem pode chamar sua API, e de onde; CORS não protege a API; a mesma origem não impede o pedido de sair (CSRF, SameSite); consulta parametrizada na fronteira") e com a ficha do módulo.

**1. Conceitos**
- origem (esquema + domínio + porta) → §2
- política de mesma origem: protege o usuário no navegador → §2
- CORS: a API diz quais origens podem ler; `Access-Control-Allow-Origin` → §3, A2
- pré-voo (`OPTIONS`) e pedido simples → §3, A1
- terminal e outros servidores ignoram o CORS → §3
- CSRF: o pedido sai com o cookie; ninguém precisa ler a resposta → §4
- `SameSite` (`Strict`, `Lax`, `None`); site × origem → §4, A4
- código anti-CSRF → §4, A4
- fronteira de confiança; autenticar, autorizar, validar → §5
- validação no servidor × na tela → §5, A6
- injeção de SQL × consulta parametrizada → §5, A5
- credenciais; "qualquer origem" não combina com credenciais → §7, A2
- origem refletida com credenciais; a origem `null` → A2, §9

**2. Números e contas**
- custo do pré-voo: 1 ida e volta a mais por pedido não simples; `Max-Age` reduz a 1 por prazo → §6, A3
- `Max-Age` em segundos → A2, A3
- mesma origem: zero pré-voo → §6, A3

**3. Como fazer**
- decidir se dois endereços são a mesma origem → §2
- montar a lista de origens (produção, testes, computador local) → §6, exercício
- ler um pré-voo: `curl -i -X OPTIONS` com `Origin`; aba *Network* e *Console* do navegador → A2
- configurar o cookie de sessão com `SameSite` explícito → §4, A4
- escrever consulta parametrizada; nome de coluna por lista fixa → §5, A5
- validar na fronteira: tipo, faixa, lista fixa, campos que não deviam vir → A6
- revisar a configuração de CORS escrita pela IA → §9

**4. Julgamento**
- CORS com lista × servir front e API na mesma origem (troca: mesma porta de entrada) → §6
- `Strict` × `Lax` (segurança × pessoa parecer deslogada ao chegar por link) → A4
- código anti-CSRF "onde for preciso" → §4, A4
- validação da tela ajuda; a do servidor conta → §5, A6

**5. Crenças erradas (e o que as refuta)**
- "CORS protege a minha API" → o terminal chama normalmente (§1, §3, §5)
- "se a página não lê a resposta, o ataque não funciona" → CSRF muda o e-mail sem ler nada (§4)
- "`Access-Control-Allow-Origin: *` resolve" → o aviso some e o problema fica; com credenciais, o padrão nem aceita (§7)
- "devolver a origem do pedido é uma lista dinâmica, então é seguro" → qualquer site lê com o login de quem visita (A2, §9)
- "app.x e api.x são a mesma origem porque o domínio principal é o mesmo" → mudou o domínio, mudou a origem (§2)
- "SameSite resolve qualquer CSRF, inclusive de subdomínio" → o SameSite olha o site, não a origem (A4)
- "validar no front basta" → quem chama a API direto pula a tela (§5)
- "escapar as aspas evita injeção" → a defesa é a consulta parametrizada (A5)

**6. Casos reais**
- WHATWG Fetch Standard: pré-voo, pedidos simples e a proibição de `*` com credenciais → §3, §7, A1, A2
- RFC 6454 (origem) → §2
- OWASP: guias de prevenção de CSRF e de injeção de SQL; API Security Top 10 2023 → §4, §5
- o erro "bloqueado pela política de CORS" do clone (`app.clone.exemplo` → `api.clone.exemplo`), que todo aluno vai ver → §1
- incidentes com marca: não usados (decisão do dono de 2026-12-04: exemplos genéricos)

**7. Ligações**
- vem de: aula 1.6 (cabeçalhos; cache do HTTP, para o `Vary`), aula 3.2 §3 (consulta com `WHERE`), aula 4.1 (autenticar e autorizar; o dono vem do token), aula 4.2 (o esquema https faz parte da origem), aula 4.3 (cookie de sessão `Secure`, `HttpOnly`)
- vai para: a prova do Nível 1; segurança de infraestrutura no módulo 14
- confunde-se com: origem × site; CORS × autenticação; CORS × CSRF; validação × sanitização

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é origem, a política de mesma origem e o que o CORS controla (a leitura no navegador, não o acesso à API);
- **O2** diferenciar ler a resposta de enviar o pedido, e decidir as defesas contra CSRF (`SameSite`, nada de mudança em GET, código anti-CSRF);
- **O3** encontrar e ler os cabeçalhos de um pré-voo (no `curl` e no navegador) e calcular o custo do pré-voo;
- **O4** decidir a configuração de CORS: lista explícita, credenciais, ou a mesma origem;
- **O5** explicar e aplicar a fronteira de confiança: validação no servidor e consulta parametrizada;
- **O6** criticar uma configuração de CORS sugerida pela IA.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · diferenciar · → §2**
Quais destes pares são a mesma origem? (a) `https://loja.exemplo` e `https://loja.exemplo:8443`; (b) `http://loja.exemplo` e `https://loja.exemplo`; (c) `https://loja.exemplo/api` e `https://loja.exemplo/app`.
- *Gabarito:* (a) não: a porta mudou (443 implícita × 8443). (b) não: o esquema mudou. (c) sim: o caminho não faz parte da origem.
- *Erro típico:* achar que (c) é diferente porque o endereço é diferente. A origem é só esquema, domínio e porta.

**B2 · O1 · explicar · → §2**
Explique quem a política de mesma origem protege, usando o caso de alguém logado no app de um banco que abre um site qualquer em outra aba.
- *Gabarito:* protege o **usuário** no navegador. Sem a regra, o código do outro site chamaria o banco com o login dessa pessoa (o navegador anexa o cookie) e leria o extrato. Com a regra, o navegador segura a resposta.
- *Erro típico:* "protege o servidor do banco". O servidor continua recebendo pedidos de qualquer lugar.

**B3 · O1 · refutar · → §3, §5**
Um colega diz: "Pode deixar a rota de exportar clientes sem login, o CORS só aceita o nosso front". Responda.
- *Gabarito:* o CORS só decide se o código de uma página, num navegador, lê a resposta. Um `curl`, um script ou outro servidor chamam a rota e recebem todos os clientes. Quem protege a API é a própria API: autenticar e autorizar na fronteira de confiança.
- *Erro típico:* confiar no erro vermelho do navegador como se fosse um bloqueio do servidor.

**B4 · O2 · diferenciar · → §4**
Qual a diferença entre "a página não consegue ler a resposta" e "o pedido não sai"? Dê um ataque que se aproveita dessa diferença.
- *Gabarito:* a política de mesma origem impede a leitura, mas o pedido pode ter saído e sido executado. O CSRF se aproveita: um formulário escondido em outro site faz o navegador enviar "trocar o e-mail" com o cookie da pessoa; a API executa; o atacante não lê nada e não precisa.
- *Erro típico:* "se o navegador bloqueou, nada aconteceu no servidor".

**B5 · O2 · explicar · → A1, §4**
Explique por que um formulário HTML de outro site consegue disparar um `POST` na sua API sem pré-voo, mas um `fetch` com `DELETE` não.
- *Gabarito:* o `POST` de formulário é um **pedido simples** (método e tipo de corpo que formulários já mandavam antes do CORS), e o navegador o envia direto. O `DELETE` não é simples: o navegador pergunta antes (pré-voo) e, se a API não permite aquela origem, o pedido de verdade nem sai.
- *Erro típico:* "todo pedido de outra origem passa pelo pré-voo".

**B6 · O2 · decidir · → §4, A4**
A loja usa cookie de sessão e tem a rota `GET /carrinho/limpar`. Você vai revisar a segurança contra CSRF. O que muda, e que valor de `SameSite` você põe no cookie?
- *Gabarito:* a rota muda estado, então deixa de ser `GET` (vira `POST` ou `DELETE`): com `Lax`, um link de outro site ainda dispararia um `GET`. O cookie de sessão ganha `SameSite=Lax` (ou `Strict`, aceitando que quem chega por link pareça deslogado na primeira página), declarado explicitamente, mais `Secure` e `HttpOnly`. Onde houver ações sensíveis, um código anti-CSRF.
- *Erro típico:* pôr `SameSite` e manter a limpeza num `GET`.

**B7 · O2 · refutar · → A4**
Um colega diz: "Com `SameSite=Strict`, o `blog.loja.exemplo`, que é hospedado por um parceiro, não consegue mandar pedido com o cookie para `api.loja.exemplo`". Responda.
- *Gabarito:* o `SameSite` olha o **site**, não a origem. `blog.loja.exemplo` e `api.loja.exemplo` são origens diferentes, mas o mesmo site (`loja.exemplo`): o cookie vai. Um subdomínio controlado por outra pessoa precisa de outra defesa (código anti-CSRF, cookie restrito ao próprio subdomínio, ou tirar o blog do domínio).
- *Erro típico:* confundir origem com site.

**B8 · O3 · interpretar · → A2**
Você simulou um pré-voo e recebeu:
```
HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://painel.loja.exemplo
Access-Control-Allow-Methods: GET, POST
Access-Control-Max-Age: 3600
```
O front em `https://painel.loja.exemplo` tenta um `PATCH` com cookie de login. O que o navegador faz, e por quê? O que falta?
- *Gabarito:* o navegador barra: `PATCH` não está em `Allow-Methods`, e falta `Access-Control-Allow-Credentials: true` para o pedido com cookie. Falta acrescentar `PATCH` aos métodos e a permissão de credenciais (com a origem exata, nunca `*`). O `Max-Age: 3600` quer dizer que esta resposta pode ser guardada por uma hora.
- *Erro típico:* "a origem bate, então passa". A origem é uma das condições.

**B9 · O3 · achar · → A2**
Você recebeu o aviso "bloqueado pela política de CORS". Onde, no navegador, você vê qual pedido foi barrado e quais cabeçalhos a API devolveu? E como você reproduz o pré-voo no terminal?
- *Gabarito:* F12 → aba *Network* (*Rede*): a linha `OPTIONS` (o pré-voo) e o pedido de verdade, com os cabeçalhos de resposta; o motivo exato aparece na aba *Console*. No terminal: `curl -i -X OPTIONS <endereço> -H "Origin: <origem da página>" -H "Access-Control-Request-Method: <método>"` e ler os `Access-Control-Allow-*` da resposta.
- *Erro típico:* testar com `curl` comum, ver 200 e concluir que "a API está certa". O `curl` não aplica o CORS; é preciso ler os cabeçalhos.

**B10 · O3 · calcular · → A3**
Uma tela faz 15 pedidos `PUT` para o mesmo endereço, com ida e volta de 120 ms (valor de exemplo). Quanto tempo de pré-voo ela gasta sem guardar a resposta, e com `Access-Control-Max-Age` maior que a duração da tela? E se front e API estiverem na mesma origem?
- *Gabarito:* sem guardar: 15 × 120 = 1.800 ms. Com `Max-Age`: 1 pré-voo, 120 ms. Na mesma origem: zero, porque não há CORS.
- *Erro típico:* contar o pré-voo também nos `GET` simples. Pedido simples não tem pré-voo.

**B11 · O4 · decidir · → §6, §7**
Seu front roda em `https://app.agenda.exemplo`, testes em `https://teste.agenda.exemplo` e, no seu computador, em `http://localhost:5173`. A API usa cookie de login. Monte a configuração de CORS. E qual seria a alternativa sem CORS, com o seu custo?
- *Gabarito:* uma lista explícita com as três origens, `Access-Control-Allow-Credentials: true` e a resposta devolvendo a origem do pedido **só se ela estiver na lista** (com `Vary: Origin`). Nada de `*`. Alternativa: servir front e API na mesma origem (`https://agenda.exemplo` e `https://agenda.exemplo/api`): sem CORS e sem pré-voo; em troca, os dois dependem da mesma porta de entrada.
- *Erro típico:* `Access-Control-Allow-Origin: *` com credenciais. O navegador recusa essa combinação.

**B12 · O5 · interpretar · → §5, A5**
No log da API aparece esta consulta, executada com sucesso:
```
SELECT * FROM pedidos WHERE codigo = 'A1' OR '1'='1'
```
O campo `codigo` vem de um formulário de rastreio. O que aconteceu, o que essa consulta devolveu e como o código deve ser escrito?
- *Gabarito:* injeção de SQL: alguém digitou `A1' OR '1'='1` e o código colou o texto na consulta. Como `'1'='1'` é sempre verdade, ela devolveu **todos** os pedidos. Correção: consulta parametrizada, `WHERE codigo = %s` (ou `?`, `$1`) com o valor passado separado; o texto vira dado e nunca comando.
- *Erro típico:* "basta proibir aspas no formulário". A tela é pulada por quem chama a API direto, e escapar à mão não é a defesa.

**B13 · O5 · decidir · → A6, §5, aula 4.1 §6**
A rota `POST /pedidos` recebe `{ "produto": 88, "quantidade": -3, "preco": 1, "status": "pago" }`. O que a validação na fronteira faz com cada campo?
- *Gabarito:* `produto`: conferir que é inteiro e que existe. `quantidade`: −3 está fora da faixa (ex.: 1 a 99) → recusar. `preco`: não devia vir do cliente; o preço vem do banco → recusar ou ignorar. `status`: também não é do cliente; o pedido nasce "aberto" pela regra do servidor. A resposta de erro diz o que está errado (4xx).
- *Erro típico:* validar só o formato (são números) e aceitar `preco` e `status` do cliente.

**B14 · O6 · interpretar · → §9, §7**
A IA sugeriu este trecho para "resolver o CORS":
```
origem = request.headers["Origin"]
resposta.headers["Access-Control-Allow-Origin"] = origem
resposta.headers["Access-Control-Allow-Credentials"] = "true"
```
O que ele faz na prática, e o que você pede no lugar?
- *Gabarito:* devolve a origem do pedido, seja ela qual for, com permissão de credenciais: qualquer site passa a ler a sua API com o login de quem visita. É o "qualquer origem" disfarçado, e pior, porque com credenciais. Pedir: lista fixa de origens; devolver a origem só se estiver na lista; a origem `null` nunca entra.
- *Erro típico:* aceitar "porque não usa o `*`". O efeito é o mesmo de liberar tudo, com o login junto.

**B15 · O3 · interpretar · → §9, A2**
Depois da correção da IA, você simula o pré-voo com `curl -i -X OPTIONS ... -H "Origin: https://site-qualquer.exemplo"` e recebe `Access-Control-Allow-Origin: https://site-qualquer.exemplo`, `Access-Control-Allow-Credentials: true` e nenhum `Vary`. O que essa resposta mostra?
- *Gabarito:* a API devolve a origem que chegou, qualquer que seja, com credenciais: a correção não usa lista fixa, é a origem refletida, e qualquer site lê a API com o login de quem visita. Uma origem fora da lista não devia receber o cabeçalho. E falta `Vary: Origin`: um cache do caminho pode entregar a uma origem a resposta feita para outra. Pedir: lista fixa conferida item por item, sem `null`, e `Vary: Origin`.
- *Erro típico:* achar que "o curl recebeu o cabeçalho, então o CORS está funcionando". O teste certo é mandar uma origem que não está na lista e ver o cabeçalho sumir.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; banco com 14 perguntas, todos os 7 tipos (diferenciar B1, B4 · explicar B2, B5 · refutar B3, B7 · decidir B6, B11, B13 · interpretar B8, B12, B14 · achar B9 · calcular B10). Conteúdo novo na leitura: A1 (pedido simples × pré-voo), A2 (cabeçalhos do CORS; pré-voo com `curl`; aba Network), A3 (custo do pré-voo; `Max-Age`), A4 (origem × site; `Strict`/`Lax`/`None`; código anti-CSRF), A5 (injeção de SQL passo a passo), A6 (o que validar). Narração sem mudança (871 palavras nas linhas NARRAÇÃO). O exercício (item 3, provocar o erro) aponta para A2, que ensina onde olhar. Teste da aula mantido, com ponteiros; a resposta 1 ganhou "mesmo site" (A4).
- **Conferência nos dois sentidos:** O1: B1, B2, B3 · O2: B4, B5, B6, B7 · O3: B8, B9, B10, B15 · O4: B11 · O5: B12, B13 · O6: B14. Ponteiros de outras aulas: só anteriores (1.6, 3.2, 4.1, 4.2, 4.3). Todo item do mapa tem seção ou A-item.
- **Lacunas que ficaram:** os tetos de `Access-Control-Max-Age` foram conferidos em 2026-12-15 na MDN (Chromium 2 h desde a v76, Firefox 24 h, padrão 5 s) e agora são narrados no A3; nenhuma pergunta cobra o número. O padrão de cada navegador para cookie sem `SameSite` também não é cobrado (A4 manda declarar). XSS (código injetado na própria página, que anula `SameSite` e o código anti-CSRF) não é ensinado no Nível 1 e não é cobrado.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). A narração passou a dizer os tetos (Chrome 2 h, Firefox 24 h, padrão 5 s). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§9) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A2 e A5). Dependência corrigida: A2 dizia que a origem refletida era "um erro que você vai ver no Com a IA, no fim da aula" e agora o ensina ali mesmo (origem devolvida sem conferir + credenciais, e a origem `null` fora da lista); o mapa do assunto aponta esses itens também para A2. Os ponteiros §9 continuam valendo; nova B15 (interpretar a saída da IA, → §9, A2).
