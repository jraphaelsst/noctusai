# Aula 4.3 — Senhas, sessões e tokens

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~13,1 min de narração (≈ 2291 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe guardar senha do jeito certo, entendendo cada degrau pela história do ataque (texto puro → hash rápido → sal → custo → Argon2id + pepper), e escolhe entre sessão no servidor e token assinado pelo que cada um custa, sobretudo na hora de revogar o acesso. |
| Pré-requisito | Aula 4.1 (autenticação) · Aula 4.2 (HTTPS) · Aula 3.1 (onde mora o estado) |
| Fontes (internas, não narradas) | S3 L03 51:00–51:30 · S3 insight I1-35 · E1, vídeo `E1:V19` [02:02–37:00] (a escada de ataque inteira: texto puro, hash rápido, mesma senha na mesma linha, tabela pré-calculada de senhas vazadas, sal, fator de custo, GPU, Argon2id com custo de memória, pepper) · E1, vídeo `E1:V11` [35:31–36:00] (token na URL, usado aqui como anti-exemplo) · OWASP Password Storage Cheat Sheet (ordem: Argon2id; scrypt; bcrypt com custo ≥ 10 em legado; PBKDF2 quando FIPS é exigido; pepper por HMAC ou cifra do hash, chave num cofre de segredos; refazer o hash no login quando os parâmetros mudam) · OWASP Authentication Cheat Sheet (comparação em tempo constante, limite de tentativas, MFA) · formato PHC de string de hash (Argon2) e formato modular do bcrypt (`$2b$`, 22 caracteres de sal, 31 de hash; lê no máximo 72 bytes da entrada) · Oechslin (2003) (rainbow table: cadeias com funções de redução, diferente de uma tabela de consulta simples) · RFC 9106 (Argon2) · OWASP Session Management Cheat Sheet · RFC 6265 (cookies: HttpOnly, Secure) · RFC 7519 (JWT) · OpenID Connect Core 1.0 (ID token) · RFC 6749 (OAuth 2.0) · OWASP Password Storage Cheat Sheet (piso para Argon2id: 19 MiB, 2 passadas, paralelismo 1) · OWASP Session Management e Authentication Cheat Sheets (novo identificador de sessão no login, fixação de sessão; mensagem de erro genérica, enumeração de contas) · checagem de fatos 2026-12-15: OWASP Password Storage Cheat Sheet: Argon2id mínimo m=19456 (19 MiB), t=2, p=1; bcrypt com custo mínimo 10, https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (lido 2026-12-15) · `exp` 1767225600 = 2026-01-01 00:00 UTC (conferido com `date -u -r 1767225600`) |
| Aplicação de referência | uma base vazada com senhas em MD5 (genérica, sem marca) · "Entrar com Google" · o login do clone (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): reescrita sobre a escada de ataque (texto puro → hash rápido → sal → custo → Argon2id + pepper), com bcrypt aceitável, pepper como HMAC num cofre e token na URL como anti-exemplo; continua uma aula só (G5 não aplicada) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão ortográfica ("criptografia" minúsculo); piso de parâmetros da OWASP na tela; sessão: número novo a cada login (fixação) e apagar sessões ao sair ou trocar a senha; "Da prática" ganha a mensagem única de login (enumeração de contas); bloco novo "Com a IA" (hash rápido ou sal fixo, comparação com `==`, senha no log); checklist do exercício com log e mensagem de erro · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 14 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1 (a conta do atacante, com e sem sal, rápido × lento), A2 (ler a coluna de senha pelo formato), A3 (as três funções da biblioteca, refazer o hash), A4 (ler um JWT: base64url, `exp` em tempo Unix, `alg` fixado pelo servidor), A5 (revogar: janela de exposição, rotação do token de renovação), A6 (ver o cookie no navegador; `HttpOnly` × `document.cookie`), A7 (OAuth 2.0 × OpenID Connect, ID token); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Versões precisas ensinadas | tabela de consulta ≠ rainbow table · bcrypt continua aceitável (custo ≥ 10) onde já existe; a conta de GPU da fonte é ilustrativa, não medida · pepper aplicado como chave de HMAC, guardado num cofre (concatenar pode passar dos 72 bytes que o bcrypt lê) · hash ≠ criptografia · JWT é credencial de portador: "não é segredo" vale para o conteúdo, não para o token |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a peça **Banco de dados** do clone com o rótulo "vazou". Dela sai uma tabela "usuários" com as colunas "nome" e "senha" e três linhas: Ana, Bruno, Carla. A tabela fica no centro da tela; nos próximos quadros, ela é a mesma e só muda uma coluna por vez.

**NARRAÇÃO:**
O banco de dados do seu app vazou. O atacante abre a tabela de usuários. Quanto tempo ele leva para descobrir as senhas?
A resposta depende de um degrau por vez de uma escada. Cada degrau nasceu de um ataque que derrubou o anterior.

### 2. Texto puro e hash rápido (≈ 1 min)

**TELA:** primeiro quadro: a coluna "senha" mostra "123456", "amor2010", "123456" em texto aberto, com um ✗ na cor de alerta. Segundo quadro: a mesma coluna vira "hash MD5" com sequências embaralhadas; a linha de Ana e a de Carla mostram **o mesmo hash** e se acendem juntas. Ao lado, uma lista enorme "senhas vazadas → hash" (valores de exemplo) e um contador "bilhões de palpites por segundo".

**NARRAÇÃO:**
Degrau zero: a senha guardada em **texto puro**. Vazou o banco, vazaram as senhas, e quem repete senha em outros sites perde tudo.
Degrau um: guardar um **hash**. Um hash é uma função de mão única: a mesma entrada sempre dá a mesma saída, e não existe caminho de volta. No login, o sistema calcula o hash do que a pessoa digitou e compara. E hash não é criptografia: criptografia tem chave e volta; hash não volta.
Mas o hash rápido caiu por dois motivos. Primeiro, a mesma senha dá o mesmo hash: Ana e Carla aparecem iguais. Segundo, existem listas com bilhões de senhas reais, vindas de vazamentos antigos. O atacante calcula o hash de cada uma uma vez, numa **tabela de consulta**, e procura os hashes do seu banco nela. Com MD cinco ou SHA duzentos e cinquenta e seis, uma placa de vídeo testa bilhões por segundo.
Muita gente chama isso de rainbow table; a rainbow table é uma variante comprimida, e a tabela simples já basta.

### 3. Sal e custo (≈ 45 s)

**TELA:** terceiro quadro: a tabela ganha a coluna "sal", com um valor aleatório diferente por linha; os hashes de Ana e Carla deixam de ser iguais, e a lista pré-calculada ganha um ✗. Quarto quadro: a coluna "hash" vira uma string anotada por partes, cada parte com uma cor e uma seta: `$2b$` "algoritmo" · `12$` "custo" · 22 caracteres "sal" · 31 caracteres "hash". O contador de palpites cai para "poucos por segundo, por núcleo" (valores de exemplo). Depois, uma fileira de núcleos de placa de vídeo, cada um testando senhas em paralelo.

**NARRAÇÃO:**
Degrau dois: o **sal**. Um valor aleatório, diferente para cada usuário, misturado à senha antes do hash. O sal não é segredo; fica guardado ao lado do hash. Mas agora senhas iguais dão hashes diferentes, e a tabela pré-calculada para de servir. O atacante precisa atacar linha por linha.
Só que, com um hash rápido, linha por linha ainda é rápido. Daí o degrau três: o **custo**. Um hash feito para senha é **lento de propósito**. No bcrypt, o custo vai escrito na própria string, e cada ponto a mais dobra o tempo. Um quarto de segundo não pesa num login; pesa em bilhões de palpites.
O atacante responde com paralelismo: uma placa de vídeo tem milhares de núcleos, cada um testando uma senha. O bcrypt usa pouca memória, então cabem muitos ao mesmo tempo.

### 4. Argon2id e pepper (≈ 55 s)

**TELA:** quinto quadro: a string vira `$argon2id$v=19$m=65536,t=3,p=4$<sal>$<hash>`, anotada: "versão", "memória (64 MiB)", "passadas", "paralelismo", "sal", "hash" (valores de exemplo). A fileira de núcleos agora esbarra numa barra "memória da placa", e só alguns acendem. Sexto quadro: aparece uma chave, "pepper", **fora** do Banco de dados, dentro de um cofre com o rótulo "cofre de segredos"; uma seta "HMAC" liga a chave ao cálculo. Embaixo, uma escada com quatro degraus: "Argon2id · scrypt · bcrypt (legado, custo ≥ 10) · PBKDF2 (quando a norma exige)". Num canto, uma etiqueta pequena: "piso de referência da OWASP para Argon2id: 19 MiB, 2 passadas, paralelismo 1".

**NARRAÇÃO:**
Degrau quatro: o **Argon dois i-dê**. Além de tempo, ele exige **memória**: dezenas de megabytes para cada hash. A placa de vídeo tem muitos núcleos, mas pouca memória para cada um, e o paralelismo do atacante encolhe. É a primeira escolha hoje. Depois vem o scrypt. O bcrypt continua aceitável onde já existe, com custo de pelo menos dez. E o PBKDF dois, quando uma norma exige.
Degrau cinco, opcional: o **pepper**. É um segredo único do sistema, que **não** fica no banco. Ele entra como chave de um HMAC sobre a senha, e mora num cofre de segredos. Assim, quem leva só o banco não consegue nem começar. Não concatene o pepper à senha: o bcrypt só lê os primeiros setenta e dois bytes.
Dois cuidados. Quando você sobe os parâmetros, ou troca o pepper, refaça o hash no próximo login. E compare sempre com a função da biblioteca, que leva o mesmo tempo para acertar ou errar.

### 5. Depois do login: sessão ou token (≈ 1 min 10 s)

**TELA:** a tela se divide. À esquerda, "Sessão": o **Servidor (API)** guarda "número → Ana" na peça **Banco de dados** (ou **Cache**) e entrega o número ao **Cliente** num cookie com as etiquetas "Secure" e "HttpOnly". À direita, "Token": um cartão "quem: Ana · vale até: 10h15" com selo de assinatura (valores de exemplo). Depois, o mesmo cartão aparece colado num endereço, "…/eventos?token=…", e se espalha para três caixas na cor de alerta: "log do servidor", "histórico", "Referer".

**NARRAÇÃO:**
Para não pedir a senha a cada clique, o login entrega uma **credencial**.
**A sessão:** um número aleatório, guardado no servidor e enviado num **cookie** que só viaja por HTTPS e fica fora do alcance do JavaScript da página. Para cortar o acesso, basta apagar a linha. O custo é uma consulta por pedido. Dois cuidados: gere um número novo a cada login, para ninguém plantar um número conhecido antes; e apague as sessões quando a pessoa sai ou troca a senha.
**O token assinado**, quase sempre um **JWT**: o servidor escreve "esta é a Ana, até tal hora" e assina. Qualquer servidor confere sem consultar nada. O custo aparece ao cortar o acesso: ele vale até vencer. Por isso dura minutos e é renovado por um segundo token que o servidor consegue cancelar.
E nunca ponha o token no endereço. Você vai ver gente dizendo que o JWT não é segredo. O **conteúdo** não é, porque é assinado e não cifrado. Mas o token em si é uma credencial: quem tem, age como você. E endereço vaza em log, em histórico e no cabeçalho Referer. Use cookie, um ticket curto de uso único ou o cabeçalho de autorização.

### 6. "Entrar com Google" e o que você abre mão (≈ 20 s)

**TELA:** o Cliente do clone mostra o botão genérico "Entrar com provedor". Uma caixa cinza "provedor de identidade" pede a senha e devolve um cartão assinado "quem: ana@exemplo.com". Depois, uma balança: "hash lento: segundos de CPU e memória por login" × "o vazamento deixa de ser catástrofe".

**NARRAÇÃO:**
No "Entrar com Google", o seu app nem vê a senha. O provedor autentica e devolve um comprovante assinado, pelos padrões **OAuth dois** e **OpenID Connect**. A autorização continua sua.
O preço da escada: cada login gasta processamento e memória do seu servidor. Calibre os parâmetros medindo na sua máquina.

### 7. Da prática (≈ 40 s)

**TELA:** um bloco de código genérico "login caseiro" ganha um ✗. Ao lado, uma caixa "biblioteca de autenticação do framework ou provedor de identidade" ganha um ✓, com três etiquetas: "limite de tentativas", "segundo fator", "hash atualizado no login". Depois, duas telas de login com mensagens diferentes, "e-mail não cadastrado" e "senha errada", ganham ✗; elas se fundem numa só, "e-mail ou senha incorretos", com ✓.

**NARRAÇÃO:**
Da nossa experiência: **não construa autenticação sozinho**. Use a biblioteca madura do seu framework ou um provedor de identidade. Por cima do hash, limite as tentativas de login e ofereça um segundo fator.
E cuidado com o que a tela de login conta. "E-mail não cadastrado" e "senha errada" são mensagens diferentes, e com elas qualquer um descobre quais e-mails têm conta. Use uma mensagem só, "e-mail ou senha incorretos". O mesmo vale para o "esqueci minha senha".
Na nossa opinião, a sessão em cookie é o ponto de partida mais simples para a maioria dos apps web. O token vale a pena quando muitos serviços conferem a identidade sem um lugar central.

### 8. Aprofundando (≈ 6 min 35 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Sete cartões em duas fileiras. Senha: "A1 · a conta do atacante", "A2 · ler a coluna de senha", "A3 · o que a biblioteca faz". Depois do login: "A4 · ler um JWT", "A5 · revogar: a janela de exposição", "A6 · ver o cookie de sessão", "A7 · OAuth 2.0 × OpenID Connect".

**NARRAÇÃO:**
Até aqui, o básico: a escada da senha guardada, e a sessão ou o token depois do login. Agora, vamos aprofundar em sete partes curtas. Três sobre a senha: a conta do atacante, como ler a coluna de senha e o que a biblioteca faz por você. E quatro sobre o depois do login: ler um JWT, revogar o acesso, ver o cookie de sessão e a diferença precisa entre OAuth e OpenID Connect.

#### A1 — A conta do atacante

**TELA:** a fórmula "tempo = número de palpites ÷ palpites por segundo" e a nota "valores de exemplo: ordem de grandeza; a velocidade real depende da placa de vídeo e dos parâmetros". Uma pilha "100 milhões de senhas reais, de vazamentos antigos". Primeiro cartão: "MD5 sem sal · 10 bilhões por segundo → 100.000.000 ÷ 10.000.000.000 = 0,01 s", com um feixe saindo de cada hash calculado para todas as linhas do banco ao mesmo tempo: "o banco inteiro de uma vez".

**NARRAÇÃO:**
Quebrar senha é uma conta de divisão: o tempo é o número de palpites dividido pelos palpites por segundo. Os números aqui são de exemplo, só para mostrar a ordem de grandeza. A velocidade real depende da placa de vídeo e dos parâmetros.
O atacante tem uma lista de palpites: cem milhões de senhas reais, vindas de vazamentos antigos.
Contra **MD5 sem sal**, a dez bilhões de palpites por segundo: cem milhões divididos por dez bilhões dá um centésimo de segundo. E essa conta vale **para o banco inteiro de uma vez**. Cada hash calculado é comparado com todas as linhas, porque senhas iguais têm hashes iguais.

**TELA:** segundo cartão: "MD5 com sal: 0,01 s × 1 milhão de usuários = 10.000 s ≈ 3 h" e o rótulo "o sal multiplica pelo número de usuários". Terceiro: "bcrypt custo 12 · mil por segundo → 100.000 s ≈ 28 h **por usuário** · 1 milhão de usuários ≈ 3 mil anos · custo 13 → 56 h por usuário". Quarto: "força bruta, 8 letras minúsculas: 26⁸ ≈ 2,1 × 10¹¹ → a 10 bilhões/s (MD5): 21 s".

**NARRAÇÃO:**
**MD5 com sal**: cada linha tem o seu sal, então a conta se repete por usuário. Um centésimo de segundo vezes um milhão de usuários: dez mil segundos, quase três horas. O sal multiplicou o trabalho pelo número de usuários.
**Bcrypt com custo doze**, a mil palpites por segundo: cem milhões divididos por mil são cem mil segundos. Umas vinte e oito horas **por usuário**. Para um milhão de usuários, uns três mil anos. E o custo treze dobra: cinquenta e seis horas por usuário.
E a **força bruta pura**, sem lista? Uma senha de oito letras minúsculas tem vinte e seis elevado a oito combinações, uns duzentos e dez bilhões. A dez bilhões por segundo, com MD5, são vinte e um segundos. Por isso o hash lento importa. E a senha longa também.

#### A2 — Ler a coluna de senha: o que o formato conta

**TELA:** uma coluna `senha` de um banco, com quatro formatos, cada um com o seu rótulo:
- `e10adc39…` (32 caracteres de 0–9 e a–f) → "MD5, sem custo · duas linhas iguais = sem sal"
- 64 caracteres de 0–9 e a–f → "provavelmente SHA-256, rápido"
- `$2b$12$` + 53 caracteres → "bcrypt, custo 12 · os 22 primeiros depois do custo são o sal"
- `$argon2id$v=19$m=19456,t=2,p=1$…$…` → "Argon2id · versão 19 · 19 MiB de memória · 2 passadas · paralelismo 1 · sal · hash (piso de referência da OWASP)"

**NARRAÇÃO:**
Olhando só o texto guardado na coluna de senha, dá para saber muito.
Trinta e dois caracteres, só de dígitos e das letras de "a" a "f": quase certamente **MD5**, sem custo. E se duas linhas são iguais, também não há sal.
Sessenta e quatro caracteres do mesmo tipo: provavelmente **SHA-256**, também rápido.
Começa com "cifrão, dois b, cifrão, doze": é **bcrypt**, com custo doze. Os vinte e dois primeiros caracteres depois do custo são o sal.
Começa com "argon2id": é o **Argon2id**. Depois vêm a versão, a memória, que aqui é de dezenove mebibytes, as duas passadas e o paralelismo um. E então o sal e o hash. Esses parâmetros são o piso de referência da OWASP.
Como a própria string traz o algoritmo e os parâmetros, a biblioteca sabe conferir hashes antigos e novos ao mesmo tempo. E sabe quando um hash precisa ser refeito.

#### A3 — O que a biblioteca faz por você

**TELA:** três funções da biblioteca `argon2-cffi` (Python), cada uma num cartão:
- `ph.hash(senha)` → "gera o sal, aplica o Argon2id, devolve a string completa"
- `ph.verify(hash_guardado, senha_digitada)` → "confere, no mesmo tempo para acertar ou errar"
- `ph.check_needs_rehash(hash_guardado)` → "parâmetros mais fracos que os atuais? → depois de um login certo, grave um hash novo"

Embaixo, três ✗: "sal gerado na mão", "string montada na mão", "comparar com `==`".

**NARRAÇÃO:**
Uma biblioteca de hash de senha oferece três funções. O código do app só chama as três. Em Python, com a biblioteca argon2 cffi, por exemplo.
A primeira, "hash", gera o sal, aplica o Argon2id com os parâmetros configurados e devolve a string completa, para gravar.
A segunda, "verify", confere a senha digitada. E leva o mesmo tempo para acertar ou para errar, para o tempo não entregar nada.
A terceira, "check needs rehash", diz se a string foi feita com parâmetros mais fracos que os atuais. Se sim, logo depois de um login certo, quando a senha aberta está na mão, grave um hash novo.
Outras linguagens têm funções equivalentes. Se o código gera o sal na mão, monta a string na mão, ou compara com "igual igual", ele está refazendo o trabalho da biblioteca. E com risco.

#### A4 — Ler um JWT

**TELA:** um JWT dividido em três cores: `cabeçalho.conteúdo.assinatura`. Os dois primeiros pedaços se abrem ("base64url: qualquer um desfaz; não é cifra"):
- cabeçalho: `{"alg": "HS256", "typ": "JWT"}` → "o algoritmo da assinatura"
- conteúdo: `{"sub": "42", "exp": 1767225600}` → "`sub`: de quem é · `exp`: quando vence, em tempo Unix = 1º/1/2026, 00:00 UTC"

Depois, o servidor com o rótulo "confere com o algoritmo que **ele** espera"; um token com `"alg": "none"` é recusado com um ✗. Por fim, `exp` é conferido. Uma nota: "decodificar e estudar: só tokens de teste".

**NARRAÇÃO:**
Agora, depois do login. Um JWT são três pedaços separados por pontos: o cabeçalho, o conteúdo e a assinatura.
Os dois primeiros são JSON escrito em **base64url**, uma forma de transformar bytes em letras que qualquer um desfaz. Não é cifra.
Decodificado, o cabeçalho diz o algoritmo da assinatura. O conteúdo diz, no campo "sub", de quem é o token, e no campo "exp", quando ele vence. O vencimento vem em **tempo Unix**: segundos desde o primeiro de janeiro de 1970. O número da tela é o primeiro de janeiro de 2026, à meia-noite.
O servidor confere a assinatura **com o algoritmo que ele espera**, nunca com o que o token diz. Um token que chega dizendo "algoritmo: nenhum", ou seja, sem assinatura, é recusado. Depois, o servidor confere o vencimento.
E, para decodificar e estudar, use só tokens de teste.

#### A5 — Revogar na prática: a janela de exposição

**TELA:** duas linhas do tempo a partir de "credencial roubada". Sessão: a linha é apagada e o próximo pedido já falha: "janela ≈ 0". Token de acesso de 15 minutos: uma faixa vermelha de 15 min até `exp`. Depois, o token de renovação sendo trocado a cada uso (1 → 2 → 3); o token 1 reaparece, um alarme toca, e a família inteira (1, 2, 3) é cancelada. Por fim, uma "lista de tokens cancelados" consultada a cada pedido, com o rótulo "o custo da sessão de volta".

**NARRAÇÃO:**
Cortar o acesso. Quanto tempo quem roubou a credencial ainda tem? Essa é a janela de exposição.
**Sessão**: apagar a linha corta o acesso no próximo pedido. A janela é praticamente zero.
**Token assinado**: um token roubado vale até vencer. Se o token de acesso dura quinze minutos, quem o roubou tem até quinze minutos. Por isso ele dura pouco.
E o **token de renovação**, aquele que o servidor guarda e pode cancelar, é trocado por um novo a cada uso. Se um token de renovação antigo aparecer de novo, é sinal de roubo. E o servidor cancela a família inteira.
E se precisar cortar na hora, usando token? Só com uma lista de tokens cancelados, consultada a cada pedido. Aí o token volta a ter o custo da sessão: uma consulta por pedido.

#### A6 — Ver o cookie de sessão no navegador

**TELA:** o cabeçalho de resposta `Set-Cookie: sessao=k7Qm2xV9…; Secure; HttpOnly; Path=/` (valor de exemplo). Depois, as ferramentas do desenvolvedor (F12) → aba *Application* (Chrome) ou *Armazenamento* (Firefox) → *Cookies*: a linha do cookie com as colunas *HttpOnly* ✓ e *Secure* ✓ (a coluna *SameSite* fica apagada, com a etiqueta "aula 4.4"). Por fim, o console com `document.cookie`, que não mostra o cookie `HttpOnly`. Uma variação com o cookie aparecendo no console ganha um ✗: "um script malicioso também lê".

**NARRAÇÃO:**
Agora, ver o cookie de sessão. O servidor cria o cookie com um cabeçalho de resposta chamado Set-Cookie. Ele leva o nome e o valor, e duas marcas: "Secure", que quer dizer "só viaja por HTTPS", e "HttpOnly", que quer dizer "fora do alcance do JavaScript da página".
Para conferir, abra as ferramentas do desenvolvedor do navegador, com a tecla F12. Vá à aba Application, no Chrome, ou Armazenamento, no Firefox, e depois em Cookies. Cada cookie aparece numa linha, com essas duas colunas marcadas ou não. Uma terceira coluna, SameSite, é assunto da aula 4.4.
E um teste rápido. No console da página, o comando "document ponto cookie" **não** mostra os cookies marcados como HttpOnly. Se o cookie de sessão aparece ali, o JavaScript da página consegue lê-lo. E um script malicioso também.

#### A7 — OAuth 2.0 × OpenID Connect, com precisão

**TELA:** dois cartões. "**OAuth 2.0**: autorização delegada · 'deixar este app ler a minha agenda' → **token de acesso** para aquela API · não diz quem você é". "**OpenID Connect**: camada por cima do OAuth 2.0 · acrescenta autenticação → **ID token** (JWT) com `sub` (quem), `iss` (quem emitiu), `aud` (para qual app), `exp` (até quando) · 'Entrar com Google'". Embaixo, o app conferindo o ID token: "assinatura ✓ · emissor ✓ · `aud` = meu app ✓ · validade ✓", e uma seta "a autorização continua sua (aula 4.1)".

**NARRAÇÃO:**
Por fim, os dois padrões do "Entrar com Google", com precisão. Eles andam juntos, mas respondem a perguntas diferentes.
O **OAuth dois** é sobre **autorização delegada**. Você autoriza um app a usar uma API em seu nome, por exemplo, "deixar este app ler a minha agenda". E o app recebe um **token de acesso** para aquela API. O OAuth sozinho não diz ao app quem você é.
O **OpenID Connect** é uma camada por cima do OAuth dois que acrescenta a **autenticação**. O app recebe também um **ID token**, um JWT que diz quem fez login, quem emitiu, para qual app ele é, e até quando vale. O "Entrar com Google" usa o OpenID Connect.
O app confere o ID token: a assinatura, o emissor, o destinatário, que precisa ser o seu app, e a validade. E depois, a autorização continua sendo sua, como na aula 4.1.

### 9. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Escreva o cadastro e o login deste app com Argon2id, usando a biblioteca padrão da linguagem." O código devolvido rola, e um cartão "confira" com três itens se acende, cada um com a linha que o dispara: "`sha256(senha)` ou um sal fixo no código" ✗, "`if hash == hash_digitado`" ✗ e uma linha de log genérica com `"senha": "…"` no corpo do pedido ✗.

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. A IA escreve um login completo em segundos. Peça com Argon dois i-dê e a biblioteca padrão da sua linguagem, e confira três coisas.
Se aparecer um hash rápido, como SHA duzentos e cinquenta e seis, ou um sal fixo no código, recuse. É um degrau abaixo na escada.
Se a comparação for feita na mão, com um sinal de igual, troque pela função de verificação da biblioteca.
E procure os logs: é comum o código registrar o corpo inteiro do pedido, com a senha aberta dentro.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Agora o depois do login: emita o token de acesso e o token de renovação, e explique este JWT", com um token de teste colado. A explicação devolvida aparece, e três itens ganham ✗ um de cada vez: "'o JWT é cifrado, então pode levar o e-mail e o CPF'", "o servidor confere com o `alg` que vem no token" e "token de acesso com validade de 30 dias, sem renovação". Ao lado, um cartão "confira" com ✓: "`ph.check_needs_rehash` depois do login certo?", "`exp` em minutos?", "renovação trocada a cada uso?".

**NARRAÇÃO:**
Agora, aprofundando. Peça a emissão dos tokens e a leitura de um JWT de teste, como na parte quatro. Três erros para pegar.
A IA diz que o JWT é cifrado. Não é: o conteúdo é só codificado, e qualquer um lê. Nada de dado pessoal dentro.
Ela confere a assinatura com o algoritmo que o próprio token diz. O servidor usa o algoritmo que ele espera, e recusa o "nenhum".
E ela dá ao token de acesso trinta dias de vida. A janela de exposição é a validade: o token de acesso dura minutos, e a renovação é trocada a cada uso.
E confira se o login refaz o hash antigo, com a terceira função da biblioteca.

### 10. Fechamento (≈ 15 s)

**TELA:** a escada inteira, do texto puro ao Argon2id com pepper, e a frase-resumo.

**NARRAÇÃO:**
Resumindo: senha se guarda com hash lento, com sal e custo de memória, e o pepper fora do banco. Depois do login, sessão ou token, escolhidos pelo custo de cortar o acesso.
Na próxima aula: quem pode chamar a sua API, e de onde.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um banco vazou com as senhas em MD5, sem sal. Por que o atacante descobre a maior parte delas rápido, se o hash não tem volta? `→ §2, A1`
2. O sal não é segredo e fica guardado ao lado do hash. Então para que ele serve? E por que ele sozinho não basta? `→ §3, A1`
3. Um colega quer mandar o JWT no endereço de uma rota de eventos ("o JWT não é segredo"). O que está certo e o que está errado nessa frase? `→ §5, A4`

<details><summary>Respostas</summary>

1. Porque o MD5 é rápido e sem sal a mesma senha dá sempre o mesmo hash: ele calcula uma vez o hash de bilhões de senhas vazadas (tabela de consulta) e procura os hashes do banco nela (§2, A1).
2. Faz senhas iguais terem hashes diferentes e inutiliza tabelas pré-calculadas, obrigando a atacar linha por linha. Sozinho não basta porque, com hash rápido, testar linha por linha ainda é rápido: falta o custo (hash lento, como Argon2id) (§3, §4, A1).
3. Certo: o conteúdo do JWT é só assinado, não cifrado, então não se põe segredo dentro. Errado: o token é uma credencial de portador, e o endereço vaza em logs, histórico e Referer. Use cookie HttpOnly, um ticket curto de uso único ou o cabeçalho de autorização (§5, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. **A escada na mão:** desenhe a tabela "usuários" do clone (ou da sua loja) em cinco versões: texto puro, MD5, MD5 com sal, bcrypt, Argon2id com pepper. Em cada uma, escreva em uma linha o que o atacante faz com o banco vazado.
2. **Com a sua IA:** peça ao Claude Code, ou à IA que você usa, as funções de cadastro e de login com Argon2id na sua linguagem. Revise você mesmo:
   - a senha aberta nunca é gravada nem aparece em log?
   - o sal é gerado por usuário (ou a biblioteca faz isso)?
   - a comparação usa a função de verificação da biblioteca, e não uma comparação de textos na mão?
   - os parâmetros (memória, passadas) estão na string e o login refaz o hash quando eles mudam?
   - se houver pepper, ele vem de um cofre de segredos, e não do código nem do banco?
   - algum log grava o corpo do pedido de login (com a senha dentro)?
   - a mensagem de erro é a mesma para e-mail inexistente e senha errada?
3. Para o clone, escolha sessão ou token e justifique em duas linhas: o que você ganha e o que paga.

Atenção: se abrir um JWT num decodificador on-line, use um token de teste, nunca um token real de produção.

## Frase-resumo

> **Senha se guarda com hash lento, com sal e custo de memória (Argon2id), e o pepper num cofre fora do banco. Depois do login, escolha sessão ou token pelo que custa cortar o acesso.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Texto puro (*plain text*) | a senha guardada exatamente como foi digitada |
| Hash | função de mão única: a mesma entrada dá sempre a mesma saída, sem caminho de volta |
| Hash ≠ criptografia | criptografia tem chave e pode ser desfeita; hash não |
| MD5, SHA-256 | hashes rápidos, feitos para muito dado; nunca sozinhos para senha |
| Tabela de consulta | hashes pré-calculados de uma lista de senhas, para achar a senha pelo hash |
| Rainbow table | variante comprimida da tabela pré-calculada (cadeias com funções de redução) |
| Sal (*salt*) | valor aleatório por usuário, guardado ao lado do hash; faz senhas iguais terem hashes diferentes |
| Custo (fator de trabalho) | parâmetro que deixa o hash lento de propósito; no bcrypt, cada ponto dobra o tempo |
| Argon2id | hash de senha recomendado hoje; exige tempo e memória, o que atrapalha o ataque com placa de vídeo |
| bcrypt, scrypt, PBKDF2 | outros hashes de senha: scrypt é a segunda opção; bcrypt é aceitável em sistemas que já o usam; PBKDF2 quando uma norma exige |
| Pepper | segredo único do sistema, fora do banco, aplicado como chave de HMAC; guardado num cofre de segredos |
| HMAC | hash calculado com uma chave secreta; sem a chave, não se reproduz |
| Comparação em tempo constante | comparar levando o mesmo tempo para acertar ou errar, para não dar pistas |
| Credencial | o que o cliente apresenta a cada pedido para dizer quem é |
| Sessão | o servidor guarda "este número pertence a esta pessoa" e consulta a cada pedido |
| Cookie (`Secure`, `HttpOnly`) | dado que o navegador guarda e devolve ao site; `Secure` = só HTTPS, `HttpOnly` = fora do alcance do JavaScript |
| Token assinado (JWT) | cartão com quem é e até quando vale, assinado; o conteúdo é legível, o token é credencial de portador |
| Revogar | cortar um acesso antes do prazo |
| Fixação de sessão | ataque em que alguém planta um número de sessão conhecido antes do login; evita-se gerando um número novo a cada login |
| Enumeração de contas | descobrir quais e-mails têm conta pelas mensagens ou pelo tempo de resposta do login e do "esqueci minha senha" |
| Token de renovação (*refresh token*) | token de vida longa, cancelável pelo servidor, usado para pegar novos tokens curtos |
| OAuth 2.0 / OpenID Connect | padrões abertos para delegar o login a outro provedor (ex.: "Entrar com Google") |
| Provedor de identidade | o serviço que faz a autenticação no lugar do seu app |
