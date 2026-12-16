# Banco de perguntas — Aula 4.1 — Autenticação vs autorização

> Documentação interna (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.1 da `GRADE.md` ("separar quem é você de o que você pode fazer; autorização no servidor, a cada pedido; link público com código aleatório longo, não enumerável") e com a ficha do módulo.

**1. Conceitos**
- autenticação ("quem é você") e os três tipos de prova (sabe, tem, é); dois fatores → §2
- autorização ("o que pode fazer, neste recurso, agora") → §2
- credencial conferida a cada pedido, prova só no login → §2
- lista de acesso e papéis (proprietário, editor, comentarista, leitor) → §3, A4
- autenticação e autorização são independentes (autenticado sem autorização; autorizado sem autenticação no link público) → §3
- link público como chave; identificador enumerável → §3, A1
- autorização mora no servidor → §4
- identidade vem do token verificado, nunca do corpo → §6
- JWT assinado, não cifrado → §6
- BOLA (autorização quebrada no nível do objeto), OWASP API1 → §6
- 404 no lugar de 403 → §6, A3

**2. Números e contas**
- 401 × 403 × 404 → §2, §6, A3
- quantos palpites para achar um link: sequencial (10 mil ÷ 50 por segundo) × aleatório (62²² ≈ 2,7 × 10³⁹, ~131 bits) → A1
- UUID v4: 122 bits de acaso; `token_urlsafe(16)` = 22 caracteres → A1

**3. Como fazer**
- testar a conferência de dono com duas contas e `curl -i` (o que ler: a linha de status) → A2
- corrigir na consulta: `WHERE id = … AND cliente_id = <id do token>`; zero linhas → 404 → A2 (usa aula 3.2 §3)
- gerar código com o gerador criptográfico (`secrets`, `crypto`), nunca `random()` → A1
- testes no mesmo endereço com código exato (sem login 401; dono 200; outra pessoa 404 ou 403) → §8, A3
- revisar a rota escrita pela IA (de onde vem o usuário; a busca filtra pelo dono?) → §8

**4. Julgamento**
- esconder botão é UX, não proteção → §4
- 403 quando a pessoa já pode ver o recurso; 404 quando não pode nem ver → A3
- custo de checar a cada pedido e de regras finas; vale a pena → §5
- papéis globais não respondem "é dela?" → A4
- link público só para o que o dono decidiu abrir; nas rotas com login, o código aleatório não substitui a conferência → §3 (teste, resposta 2)

**5. Crenças erradas (e o que as refuta)**
- "logado = pode tudo" → Carla logada recebe 403 ao editar (§3)
- "401 quer dizer não autorizado, então é autorização" → o nome é histórico; 401 é autenticação (§2)
- "escondi o botão, está protegido" → `DELETE /arquivos/42` direto na API (§4)
- "o cliente manda o dono no corpo, e pronto" → o corpo quem escreve é o cliente (§6)
- "o JWT é cifrado, ninguém lê" → é só assinado; qualquer um lê o conteúdo (§6)
- "embaralhar o número protege" → quem descobre a regra percorre os 10 mil (§3, A1)
- "com o id do token já está seguro" → token diz quem, não diz se o pedido 1002 é dela (§6)
- "teste que aceita 401 ou 404 está bom" → passa quando a rota nem existe (§8, A3)

**6. Casos reais**
- Google Drive: papéis de compartilhamento e "qualquer pessoa com o link" (central de ajuda do Google Drive) → §3
- OWASP API Security Top 10, edição de 2023: API1 é BOLA → §6
- caso de incidente com marca: não usado (decisão do dono de 2026-12-04: exemplos genéricos)

**7. Ligações**
- vem de: aula 1.6 (cabeçalhos; credencial nunca no endereço), aula 2.2 §4 (códigos de status) e §8 (rota por número sem dono), aula 3.2 §3 (`WHERE`)
- vai para: 4.2 (o caminho), 4.3 (como a credencial nasce: sessão e token), 4.4 (fronteira de confiança junta tudo)
- confunde-se com: 401 × 403 (nome histórico); autenticação × identificação; papel × lista de acesso

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre autenticação e autorização, inclusive que são independentes;
- **O2** diferenciar 401, 403 e 404 e decidir qual responder em cada caso;
- **O3** explicar por que a autorização é decidida no servidor, a cada pedido, com a identidade tirada do token verificado;
- **O4** encontrar uma falha de BOLA com duas contas e interpretar as respostas;
- **O5** calcular e decidir o formato de um link público (sequencial × aleatório longo, gerador criptográfico);
- **O6** criticar uma rota ou um teste escritos pela IA (dono vindo do cliente, busca sem o dono, teste "401 ou 404").

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2, §3**
Num app de agenda compartilhada, você entrou com senha e código do celular, mas não consegue apagar um evento criado pela sua chefe. Explique com suas palavras qual das duas perguntas foi respondida "sim" e qual foi respondida "não".
- *Gabarito:* autenticação ("quem é você?") respondeu sim: o app sabe quem você é. Autorização ("o que você pode fazer neste evento, agora?") respondeu não: a lista de acesso do evento não dá a você a ação "apagar".
- *Erro típico:* "o login falhou". O login funcionou; quem disse não foi a regra do recurso.

**B2 · O1 · diferenciar · → §3**
Dê um exemplo de "autenticado e não autorizado" e um de "autorizado sem estar autenticado", diferentes dos da aula.
- *Gabarito:* autenticado e não autorizado: um funcionário logado no sistema da empresa tenta abrir a folha de pagamento e recebe 403. Autorizado sem autenticação: um cardápio digital aberto por link ou QR code, que o dono deixou público para leitura.
- *Erro típico:* achar que o segundo caso é impossível ("sem login ninguém pode nada"). Quem decide abrir é o dono do recurso.

**B3 · O2 · diferenciar · → §2, A3**
Qual a diferença entre 401 e 403? Dê a situação de cada um num app de banco.
- *Gabarito:* 401: o pedido chegou sem credencial ou com credencial vencida ("faça login"); ex.: o app ficou aberto até a sessão vencer. 403: o banco sabe quem você é, mas você não pode; ex.: um usuário com perfil "consulta" da conta da empresa tenta fazer uma transferência.
- *Erro típico:* usar 401 para "não tem permissão" porque o nome em inglês é *Unauthorized*. O nome é histórico; 401 trata de autenticação.

**B4 · O2 · decidir · → A3, §6**
Numa plataforma de cursos, (a) um aluno matriculado tenta apagar uma aula que ele consegue assistir; (b) um aluno pede `/certificados/5521`, que é de outra pessoa; (c) alguém sem login pede `/minha-conta`. Que código você responde em cada caso, e por quê?
- *Gabarito:* (a) 403: ele já vê a aula, então dizer "você não pode" não revela nada. (b) 404: para ele o certificado nem existe; responder 403 confirmaria que o número 5521 é válido. (c) 401, com o cabeçalho `WWW-Authenticate`.
- *Erro típico:* responder 403 em (b). Funciona, mas confirma a existência do recurso a quem testa números.

**B5 · O3 · explicar · → §4**
O time de front escondeu o botão "Cancelar pedido" para quem não é gerente. Explique por que isso não basta e onde a regra precisa morar.
- *Gabarito:* qualquer pessoa pode mandar o pedido direto para a API, sem passar pela tela (com `curl`, por exemplo). Esconder o botão melhora a experiência; a proteção é o servidor conferir, em todo pedido, quem pede, qual recurso e qual ação. Se a regra não está no servidor, ela não existe.
- *Erro típico:* "o usuário comum não sabe chamar a API". Basta um curioso, ou um robô.

**B6 · O3 · refutar · → §6**
Um colega diz: "O JWT é seguro, então posso pôr o CPF e o saldo do cliente dentro dele, ninguém lê". Responda.
- *Gabarito:* o JWT é **assinado, não cifrado**: a assinatura impede alteração, mas qualquer um que tenha o token lê o conteúdo. CPF e saldo ficariam expostos a quem pegar o token.
- *Erro típico:* confundir "não dá para alterar" com "não dá para ler".

**B7 · O3 · decidir · → §6**
A rota `POST /comentarios` recebe `{ "post": 314, "texto": "…", "autor": 58 }`. O que você muda no contrato, e o que o servidor confere antes de gravar?
- *Gabarito:* tirar `autor` do corpo; o autor é o id de quem pede, vindo do token verificado. Antes de gravar, conferir que essa pessoa pode comentar no post 314 (o post existe e está aberto a ela).
- *Erro típico:* conferir só que `autor` bate com o token e manter o campo. O campo é inútil e convida a erro; e ainda falta a checagem do post.

**B8 · O4 · achar · → A2**
Você quer saber se a API de faturas da sua loja tem BOLA. Descreva o passo a passo do teste, com o que você manda e o que você olha na resposta.
- *Gabarito:* criar duas contas de teste, A e B; com A, criar uma fatura e anotar o número; pedir esse número com o token de A (espera 200), com o token de B (espera 404, ou o 403 que a API escolheu) e sem credencial (espera 401). Com `curl -i`, olhar a linha de status. Se B recebe 200 com a fatura de A, há BOLA.
- *Erro típico:* testar com uma conta só. A falha só aparece com duas pessoas.

**B9 · O4 · interpretar · → A2, A3**
Você rodou o teste de duas contas e viu:
```
token de A  → HTTP/1.1 200 OK   {"id": 2077, "cliente": "A", "total": 8990}
token de B  → HTTP/1.1 200 OK   {"id": 2077, "cliente": "A", "total": 8990}
sem token   → HTTP/1.1 401 Unauthorized
```
O que estes resultados dizem, e onde provavelmente está o erro no código?
- *Gabarito:* a autenticação funciona (sem token, 401), mas a autorização por objeto não: B recebe a fatura de A. É BOLA. O erro provável está na consulta, que busca só pelo id (`WHERE id = 2077`) sem o dono tirado do token (`AND cliente_id = …`); com o filtro, B teria zero linhas e 404.
- *Erro típico:* "está tudo certo, porque sem token deu 401". O 401 prova só a primeira pergunta.

**B10 · O5 · calcular · → A1**
Um app de convites usa links `/convite/<número>` com números de 500.000 a 899.999, todos válidos. Um robô faz 200 pedidos por segundo. Quanto tempo ele leva para percorrer todos? E quantas combinações tem um código de 10 caracteres com 62 símbolos possíveis?
- *Gabarito:* 400.000 ÷ 200 = 2.000 s ≈ 33 minutos. 62¹⁰ ≈ 8,4 × 10¹⁷ combinações (~60 bits). É muito mais que os 400 mil, mas bem menos que o código de 22 caracteres da aula; para um link que vale como chave, prefira o tamanho de 16 bytes de acaso (22 caracteres).
- *Erro típico:* fazer 62 × 10 = 620 combinações. Cada posição **multiplica** as possibilidades: é 62 elevado a 10.

**B11 · O5 · refutar · → §3, A1**
Um colega diz: "Vou gerar o código do link com `Math.random()` e transformar em texto; é aleatório, então serve". Responda.
- *Gabarito:* `Math.random()` (e `random()` em outras linguagens) não é feito para segredo: a sequência pode ser prevista por quem observa alguns valores. Link que vale como chave usa o gerador criptográfico (`crypto.getRandomValues()`, `crypto.randomUUID()`, `secrets.token_urlsafe(16)` em Python).
- *Erro típico:* achar que "parece aleatório" basta. O que importa é ninguém conseguir prever o próximo.

**B12 · O6 · interpretar · → §8, A3**
A IA entregou este teste para a rota `GET /pedidos/{id}`:
```
resposta = cliente_sem_login.get("/pedidos/1001")
assert resposta.status_code in (401, 404)
```
O que está errado, e que testes você pede no lugar?
- *Gabarito:* aceitar "401 ou 404" deixa o teste verde mesmo se a rota não existir (404 por falta de rota) ou se a autenticação estiver quebrada. Pedir, no mesmo endereço: sem login → exatamente 401; o dono pede o próprio pedido → 200 (prova que a rota existe); outra pessoa pede → o código exato escolhido (404 ou 403).
- *Erro típico:* "o teste é mais flexível, então é melhor". Flexível aqui quer dizer que ele não prova nada.

**B13 · O6 · decidir · → §8, §6**
Você pediu à IA a rota "listar minhas mensagens" e ela escreveu `SELECT * FROM mensagens WHERE conversa_id = :conversa_id`, com `conversa_id` vindo do endereço. Você aceita? O que pede para mudar?
- *Gabarito:* não aceita como está: a busca filtra só pela conversa, que vem do cliente. Falta conferir que quem pede (id do token verificado) participa daquela conversa, por exemplo juntando a tabela de participantes ou checando antes; se não participa, 404.
- *Erro típico:* aceitar porque "a rota exige login". Login responde quem é; não responde se a conversa é dela.

**B14 · O4 · interpretar · → §8, A2**
A IA rodou os três testes da rota `GET /pedidos/{id}` e resumiu: "sem login → 401 ✓ · A pede 1001 → 200 ✓ · B pede 1001 → 200, com o pedido de A ✓ (a rota funciona para usuários logados)". O que esse resumo mostra, e o que você pede?
- *Gabarito:* o terceiro resultado não é sucesso: B recebeu o pedido de A, a API tem BOLA. A autenticação funciona (401 sem login), a conferência de dono não. O teste de B devia esperar o código exato escolhido (404, ou 403) e falhar com 200. Peça a correção na consulta: buscar pelo número e pelo dono tirado do token (`WHERE id = :id AND cliente_id = :usuario_id`), com zero linhas → 404.
- *Erro típico:* ler o ✓ da IA e seguir. Um teste que espera 200 para outra pessoa transforma a falha em resultado esperado.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; banco com 13 perguntas, todos os 7 tipos (explicar B1, B5 · diferenciar B2, B3 · decidir B4, B7, B13 · refutar B6, B11 · achar B8 · interpretar B9, B12 · calcular B10). Conteúdo novo só na leitura: A1 (a conta do link: sequencial × aleatório, bits, gerador criptográfico, UUID v4), A2 (teste com duas contas e `curl -i`; correção na consulta), A3 (401 × 403 × 404, `WWW-Authenticate`, código exato no teste), A4 (papéis × lista de acesso). Narração sem mudança (981 palavras contadas nas linhas NARRAÇÃO). Teste da aula mantido, com ponteiros.
- **Conferência nos dois sentidos:** O1: B1, B2 · O2: B3, B4 · O3: B5, B6, B7 · O4: B8, B9, B14 · O5: B10, B11 · O6: B12, B13. Todo item do mapa aponta para §2–§8 ou A1–A4; os ponteiros de outras aulas são só para aulas anteriores (1.6, 2.2, 3.2). O exercício (apps do aluno, pergunta do servidor, bônus com três testes) usa só §2–§8 e A2–A3.
- **Lacunas que ficaram:** nenhum caso real de incidente com marca (decisão do dono, exemplos genéricos). Controle de acesso por atributos (ABAC) e políticas centralizadas ficam fora do Nível 1.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§8) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1, A2 e A3); A2 dizia que o "Da prática" (que conta a BOLA) "vai contar de novo": agora o §6 vem antes e a ponte diz "contou"; os ponteiros §8 continuam valendo; nova B14 (interpretar a saída da IA, → §8, A2).
