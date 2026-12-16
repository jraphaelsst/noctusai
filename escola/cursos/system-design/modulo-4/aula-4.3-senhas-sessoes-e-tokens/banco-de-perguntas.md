# Banco de perguntas — Aula 4.3 — Senhas, sessões e tokens

> Documentação interna (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.3 da `GRADE.md` ("guardar senha do jeito certo e escolher entre sessão e token") e com a ficha do módulo.

**1. Conceitos**
- texto puro; hash como função de mão única; hash ≠ criptografia → §2
- tabela de consulta × rainbow table → §2
- sal (aleatório por usuário, não secreto) → §3
- custo (fator de trabalho; lento de propósito) → §3
- paralelismo do atacante (placa de vídeo) e custo de memória (Argon2id) → §3, §4
- ordem recomendada: Argon2id, scrypt, bcrypt (legado, custo ≥ 10), PBKDF2 (norma) → §4
- pepper como chave de HMAC num cofre; não concatenar (72 bytes do bcrypt) → §4
- refazer o hash no login; comparação em tempo constante → §4, A3
- credencial; sessão; cookie `Secure` e `HttpOnly` → §5, A6
- token assinado (JWT): conteúdo legível, credencial de portador → §5, A4
- fixação de sessão; apagar sessões ao sair ou trocar a senha → §5
- token de renovação → §5, A5
- OAuth 2.0 × OpenID Connect; provedor de identidade → §6, A7
- enumeração de contas → §7

**2. Números e contas**
- tempo = palpites ÷ velocidade; sem sal vale para o banco inteiro; com sal, por usuário → A1
- bcrypt: cada ponto de custo dobra o tempo → §3, A1
- força bruta: 26⁸ ≈ 2,1 × 10¹¹ → A1
- piso da OWASP para Argon2id: 19 MiB, 2 passadas, paralelismo 1 → §4, A2
- bcrypt lê no máximo 72 bytes → §4
- `exp` em tempo Unix → A4
- janela de exposição do token = vida do token de acesso → A5

**3. Como fazer**
- ler a coluna de senha pelo formato (32 hex, 64 hex, `$2b$`, `$argon2id$`) → §3, §4, A2
- usar a biblioteca: `hash`, `verify`, `check_needs_rehash` → A3
- decodificar um JWT e ler `alg`, `sub`, `exp` (só token de teste) → A4
- ver o cookie no navegador (F12 → Cookies; `document.cookie`) → A6
- revisar o código de login da IA (hash rápido, sal fixo, `==`, senha no log) → §9
- calibrar os parâmetros medindo na própria máquina → §6

**4. Julgamento**
- não construir autenticação sozinho; biblioteca madura ou provedor → §7
- sessão em cookie como ponto de partida (opinião marcada); token quando muitos serviços conferem sem lugar central → §7
- sessão × token pelo custo de revogar → §5, A5
- preço da escada: CPU e memória por login → §6
- pepper é opcional → §4

**5. Crenças erradas (e o que as refuta)**
- "hash não tem volta, então o MD5 está seguro" → tabela de consulta de senhas vazadas (§2, A1)
- "SHA-256 é forte, serve para senha" → é rápido: bilhões por segundo (§2, §9)
- "hash é criptografia" → criptografia tem chave e volta (§2)
- "o sal precisa ser secreto" → fica ao lado do hash; serve para senhas iguais terem hashes diferentes (§3)
- "com sal, está resolvido" → com hash rápido, linha por linha ainda é rápido (§3, A1)
- "concatenar o pepper é igual a HMAC" → passa dos 72 bytes do bcrypt (§4)
- "o JWT não é segredo, pode ir na URL" → o token é credencial de portador; a URL vaza em log, histórico e Referer (§5)
- "token é sempre melhor que sessão" → token só corta acesso quando vence (§5, A5)
- "mensagens de erro específicas ajudam o usuário" → também ajudam a descobrir quais e-mails têm conta (§7)
- "OAuth é login" → OAuth 2.0 é autorização delegada; quem diz quem entrou é o OpenID Connect (A7)

**6. Casos reais**
- recomendações públicas da OWASP (Password Storage Cheat Sheet): ordem dos algoritmos e piso do Argon2id → §4
- RFC 9106 (Argon2), RFC 7519 (JWT), RFC 6265 (cookies), OpenID Connect Core 1.0 → §4, §5, §6, A4, A7
- "Entrar com Google" (comportamento público: o app não vê a senha) → §6
- vazamentos de senhas com marca: não usados (decisão do dono de 2026-12-04: a aula usa uma base genérica, sem marca)

**7. Ligações**
- vem de: aula 1.6 §9 (credencial no endereço vaza), aula 3.1 §3 (sessão na memória × compartilhada), aula 4.1 (autenticação; JWT assinado, não cifrado), aula 4.2 (cookie `Secure` depende do HTTPS)
- vai para: 4.4 (`SameSite` e CSRF sobre o cookie de sessão); autenticação de stream volta nas aulas 15.4a e 15.4b
- confunde-se com: hash × criptografia; sal × pepper; sessão × token; OAuth × OpenID Connect; tabela de consulta × rainbow table

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar cada degrau da escada (texto puro → hash rápido → sal → custo → Argon2id + pepper) pelo ataque que o derrubou;
- **O2** calcular o tempo de um ataque a partir da velocidade e do número de palpites, com e sem sal, com hash rápido e lento;
- **O3** encontrar o algoritmo e os parâmetros de um hash guardado e ler um JWT e um cookie;
- **O4** diferenciar sessão e token e decidir entre eles pelo custo de revogar;
- **O5** decidir cuidados do login: sessão nova a cada login, token fora da URL, mensagem única, biblioteca e provedor;
- **O6** criticar o código de login escrito pela IA.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2**
Explique por que um banco vazado com senhas em SHA-256 sem sal entrega a maior parte das senhas, mesmo que o SHA-256 não tenha caminho de volta.
- *Gabarito:* o atacante não "volta" o hash: ele calcula o hash de bilhões de senhas reais de vazamentos antigos e procura cada resultado no banco (tabela de consulta). Como o SHA-256 é rápido e não há sal, a mesma senha dá o mesmo hash em todas as linhas, e um cálculo serve para todo mundo.
- *Erro típico:* "SHA-256 é seguro porque é moderno". Seguro para outras coisas; para senha, rápido demais.

**B2 · O1 · diferenciar · → §3, §4**
Qual a diferença entre sal e pepper? Onde cada um fica guardado?
- *Gabarito:* sal: aleatório, um por usuário, não é segredo, fica na própria string do hash, ao lado; faz senhas iguais terem hashes diferentes. Pepper: um segredo único do sistema, fora do banco, num cofre de segredos, usado como chave de HMAC; quem leva só o banco não consegue nem começar.
- *Erro típico:* "o sal também precisa ficar escondido". Ele não precisa: o que o sal resolve independe de segredo.

**B3 · O1 · explicar · → §3, §4**
Por que o Argon2id atrapalha mais o ataque com placa de vídeo do que o bcrypt?
- *Gabarito:* a placa de vídeo ganha pelo paralelismo: milhares de núcleos testando senhas ao mesmo tempo. O bcrypt usa pouca memória, então cabem muitos cálculos em paralelo. O Argon2id exige dezenas de megabytes por hash, e a memória da placa não dá para todos os núcleos: o paralelismo do atacante encolhe.
- *Erro típico:* "porque o Argon2id é mais lento". O tempo os dois têm; a diferença está no custo de memória.

**B4 · O2 · calcular · → A1**
Valores de exemplo: um atacante testa 20 bilhões de palpites por segundo com MD5 e tem uma lista de 400 milhões de senhas vazadas. O banco tem 2 milhões de usuários. Quanto tempo ele leva (a) sem sal e (b) com sal por usuário?
- *Gabarito:* (a) 400.000.000 ÷ 20.000.000.000 = 0,02 s, para o banco inteiro (cada hash é comparado com todas as linhas). (b) 0,02 s por usuário × 2.000.000 = 40.000 s ≈ 11 horas. O sal multiplicou o trabalho pelo número de usuários, mas, com hash rápido, ainda é pouco.
- *Erro típico:* multiplicar pelos usuários também no caso sem sal. Sem sal, um cálculo serve para todas as linhas.

**B5 · O2 · calcular · → §3, A1**
Com bcrypt custo 11, o atacante testa 2.000 palpites por segundo (valor de exemplo). Você sobe o custo para 13. Quantos palpites por segundo ele testa agora, e quanto tempo leva uma lista de 50 milhões contra um usuário?
- *Gabarito:* cada ponto dobra o tempo: custo 13 = 4 vezes mais lento que 11 → 500 palpites por segundo. 50.000.000 ÷ 500 = 100.000 s ≈ 28 horas por usuário.
- *Erro típico:* achar que 13 é "2 pontos a mais = 2 vezes mais lento". É 2 × 2 = 4.

**B6 · O3 · interpretar · → A2, §3, §4**
Você herdou um sistema e a tabela `usuarios` mostra:
```
id | senha
 1 | 5f4dcc3b5aa765d61d8327deb882cf99
 2 | $2b$08$Xk3…(53 caracteres no total depois de $2b$08$)
 3 | 5f4dcc3b5aa765d61d8327deb882cf99
 4 | $argon2id$v=19$m=65536,t=3,p=4$…$…
```
O que cada linha diz, e o que você faz?
- *Gabarito:* linhas 1 e 3: 32 caracteres hexadecimais, quase certamente MD5; iguais, então sem sal e com a mesma senha. Linha 2: bcrypt com custo 8, abaixo do mínimo de 10. Linha 4: Argon2id com 64 MiB, 3 passadas, paralelismo 4, acima do piso. Fazer: configurar Argon2id e refazer o hash no próximo login de cada usuário (MD5 e bcrypt fraco), quando a senha aberta está na mão (A3).
- *Erro típico:* "a linha 2 está boa porque é bcrypt". Custo 8 está abaixo do mínimo.

**B7 · O3 · achar · → A6**
Como você confere, no navegador, se o cookie de sessão do seu app está com `HttpOnly` e `Secure`? Dê também um teste rápido pelo console.
- *Gabarito:* F12 → aba *Application* (Chrome) ou *Armazenamento* (Firefox) → *Cookies* → a linha do cookie de sessão, colunas *HttpOnly* e *Secure*. No console, `document.cookie`: se o cookie de sessão aparece, ele **não** está `HttpOnly`.
- *Erro típico:* procurar o cookie no corpo da resposta. Ele vem no cabeçalho `Set-Cookie` e fica guardado no navegador.

**B8 · O3 · interpretar · → A4, §5**
Você decodificou um token de teste e leu: cabeçalho `{"alg": "none"}`, conteúdo `{"sub": "17", "papel": "admin", "exp": 1798761600}`. O que cada campo diz, e o que o servidor deve fazer com esse token?
- *Gabarito:* `sub`: o usuário 17; `papel`: diz ser administrador; `exp`: o vencimento em tempo Unix (segundos desde 1/1/1970, UTC). `"alg": "none"` quer dizer sem assinatura: qualquer um escreveu isso. O servidor confere a assinatura com o algoritmo que **ele** espera e recusa o token. (1798761600 = 1º/01/2027, 00:00 UTC; o aluno não precisa converter de cabeça.)
- *Erro típico:* "o token ainda não venceu, então vale". Sem assinatura conferida, nada do conteúdo vale.

**B9 · O4 · diferenciar · → §5, A5**
Qual a diferença entre sessão e token assinado na hora de cortar o acesso de um funcionário demitido às 10h?
- *Gabarito:* sessão: apaga a linha no servidor e o próximo pedido já falha. Token: o que já foi emitido vale até vencer; com tokens de acesso de 10 minutos, ele pode agir até ~10h10, e o servidor cancela o token de renovação para ele não pegar outro. Corte imediato com token só com uma lista de cancelados consultada a cada pedido.
- *Erro típico:* "apaga o usuário do banco e pronto". O token não consulta o banco.

**B10 · O4 · decidir · → §7, §5**
Um app web de agendamento de uma clínica, com um servidor só e um front no navegador. Sessão em cookie ou JWT? Justifique pelo que ganha e o que paga.
- *Gabarito:* sessão em cookie (`Secure`, `HttpOnly`): ganha corte de acesso imediato e simplicidade; paga uma consulta por pedido, irrelevante com um servidor. O token compensa quando muitos serviços precisam conferir a identidade sem um lugar central, o que não é o caso.
- *Erro típico:* "JWT porque é o moderno". A escolha é pelo custo de revogar e pela arquitetura.

**B11 · O5 · decidir · → §5**
Seu app mantém o mesmo número de sessão de antes do login (o visitante já recebe um número ao abrir a página, e ele continua depois do login). Que ataque isso permite e o que você muda? E o que acontece com as sessões quando a pessoa troca a senha?
- *Gabarito:* fixação de sessão: alguém planta um número conhecido no navegador da vítima antes do login e, depois que ela entra, usa o mesmo número. Gerar um número novo a cada login. Ao trocar a senha (ou sair), apagar as sessões dela, para cortar quem eventualmente tinha acesso.
- *Erro típico:* "o número é aleatório, então não tem problema". O problema não é adivinhar; é o atacante já conhecer o número.

**B12 · O5 · refutar · → §7**
O time de produto pede: "No login, mostre 'Este e-mail não está cadastrado' para ajudar o cliente". Responda com o risco e a alternativa.
- *Gabarito:* mensagens diferentes para e-mail inexistente e senha errada deixam qualquer um descobrir quais e-mails têm conta (enumeração de contas), o que alimenta golpes e ataques de senha. Use uma mensagem só, "e-mail ou senha incorretos", e o mesmo cuidado no "esqueci minha senha".
- *Erro típico:* achar que é só questão de texto. É vazamento de informação.

**B13 · O5 · refutar · → §6, A7**
Um colega diz: "Usamos OAuth 2.0 com o Google, então o Google cuida da autorização do nosso app". Responda.
- *Gabarito:* o provedor cuida da **autenticação** (quem fez login), pelo OpenID Connect, que devolve o ID token. O OAuth 2.0 em si é autorização delegada para usar uma API em nome de alguém. O que cada pessoa pode fazer **no seu app** continua decidido pelo seu servidor, a cada pedido.
- *Erro típico:* tratar "Entrar com Google" como permissão para tudo.

**B14 · O6 · interpretar · → §9, §4**
A IA entregou este login. Aponte os problemas, do mais grave ao menos grave:
```
SAL = "loja2026"
def login(email, senha):
    log.info(f"login {request.json}")
    usuario = buscar(email)
    if sha256(SAL + senha) == usuario.hash:
        return criar_sessao(usuario)
```
- *Gabarito:* (1) o log grava o corpo do pedido, com a senha aberta; (2) hash rápido (SHA-256) para senha; (3) sal fixo no código, igual para todos (senhas iguais → hashes iguais); (4) comparação com `==`, em vez da função de verificação da biblioteca. Correção: Argon2id pela biblioteca (`hash`/`verify`), sem sal na mão, e log sem o corpo do login.
- *Erro típico:* parar no "SHA-256" e não ver o log, que grava a senha aberta num arquivo que muita gente lê.

**B15 · O6 · interpretar · → §9, A4, A5**
Você colou à IA um JWT de teste e ela explicou: "cabeçalho `{"alg": "none"}`; conteúdo `{"sub": "42", "email": "ana@exemplo.com", "exp": 1798761600}`; o token é válido por um ano e está seguro, porque é cifrado". O que você aponta em cada parte da explicação?
- *Gabarito:* `alg: none` quer dizer sem assinatura: o servidor tem que recusar, conferindo com o algoritmo que ele espera, nunca com o que o token diz. O JWT não é cifrado: o conteúdo é base64url, qualquer um lê o e-mail; não ponha dado pessoal dentro. E um token de acesso válido por um ano é uma janela de exposição de um ano se for roubado; o de acesso dura minutos, e a renovação, guardada no servidor, é trocada a cada uso.
- *Erro típico:* aceitar o "é cifrado" porque o texto parece embaralhado. Base64url só troca bytes por letras; desfaz-se sem chave.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; banco com 14 perguntas, todos os 7 tipos (explicar B1, B3 · diferenciar B2, B9 · calcular B4, B5 · interpretar B6, B8, B14 · achar B7 · decidir B10, B11 · refutar B12, B13). Conteúdo novo na leitura: A1 (a conta do atacante), A2 (ler a coluna de senha), A3 (as funções da biblioteca e refazer o hash), A4 (ler um JWT; `alg` fixado pelo servidor), A5 (revogar: janela de exposição, rotação do token de renovação), A6 (ver o cookie; `document.cookie`), A7 (OAuth 2.0 × OpenID Connect). Narração sem mudança (995 palavras nas linhas NARRAÇÃO). Teste da aula mantido, com ponteiros.
- **Precisão conferida, sem erro encontrado:** string do bcrypt (`$2b$`, 22 de sal, 31 de hash), 72 bytes, piso da OWASP (19 MiB, 2, 1), formato PHC do Argon2id (`v=19`, `m` em KiB), cada ponto de custo dobra o tempo. A7 deixa explícito o que a §6 resume: o comprovante assinado é o ID token do OpenID Connect.
- **Conferência nos dois sentidos:** O1: B1, B2, B3 · O2: B4, B5 · O3: B6, B7, B8 · O4: B9, B10 · O5: B11, B12, B13 · O6: B14, B15. Ponteiros de outras aulas: só anteriores (1.6, 3.1, 4.1, 4.2). O exercício usa §2–§9 e A2–A3 (parâmetros na string, refazer o hash).
- **Lacunas que ficaram:** velocidades de ataque são valores de exemplo (a §2 diz "bilhões por segundo" para MD5 e SHA-256 numa placa de vídeo, ordem de grandeza conhecida; números exatos por placa não entram). Migrar hashes antigos sem esperar o login (envolver o hash velho no novo) não é ensinado nem cobrado (a B6 cobra só refazer no login). Vazamentos reais com marca não entraram (decisão do dono).
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§9) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A3, A4 e A5); nenhuma parte A usava o Com a IA; os ponteiros §9 continuam valendo; nova B15 (interpretar a saída da IA, → §9, A4, A5).
