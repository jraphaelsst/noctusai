# Aula 4.3 — Senhas, sessões e tokens

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~4,1 min de narração (≈ 726 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe guardar senha do jeito certo (hash lento com sal, nunca a senha nem um hash rápido) e escolhe entre sessão no servidor e token assinado pelo que cada um custa, sobretudo na hora de revogar o acesso. |
| Pré-requisito | Aula 4.1 (autenticação) · Aula 4.2 (HTTPS) · Aula 3.1 (onde mora o estado) |
| Fontes (internas, não narradas) | S3 L03 51:00–51:30 · S3 insight I1-35 · OWASP Password Storage Cheat Sheet (Argon2id; bcrypt e scrypt como alternativas) · RFC 9106 (Argon2) · OWASP Session Management Cheat Sheet · RFC 6265 (cookies: HttpOnly, Secure) · RFC 7519 (JWT) · OpenID Connect Core 1.0 (ID token) · RFC 6749 (OAuth 2.0) |
| Aplicação de referência | "Entrar com Google" · o login do clone, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a peça **Banco de dados** do clone, com o rótulo "vazou". Dela sai uma tabela "usuários" com duas colunas, "e-mail" e "senha". A coluna "senha" está borrada, esperando a resposta.

**NARRAÇÃO:**
Imagine que o banco de dados do seu app vazou. Acontece com empresas grandes todo ano.
O atacante abre a tabela de usuários e chega na coluna das senhas. O que ele encontra ali?
A resposta para essa pergunta diz se o vazamento é um problema sério ou uma catástrofe.

### 2. Guardar senha: hash lento com sal (≈ 1 min)

**TELA:** a coluna "senha" mostra três versões, uma por vez. Primeira: "123456" em texto aberto, com um ✗ na cor de alerta. Segunda: uma sequência embaralhada com o rótulo "hash rápido", e um contador girando "bilhões de palpites por segundo" (valor de exemplo), também com ✗. Terceira: uma sequência embaralhada com o rótulo "hash lento + sal" e, embaixo, os nomes "Argon2id · bcrypt · scrypt", e o contador quase parado, com ✓.

**NARRAÇÃO:**
Primeira regra: **nunca guarde a senha**. Nem aberta, nem cifrada de um jeito que dê para voltar atrás.
O que se guarda é um **hash** da senha. Um hash é uma função de mão única: transforma a senha numa sequência embaralhada, e não existe caminho de volta. No login, o sistema calcula o hash do que a pessoa digitou e compara com o guardado.
Mas não serve qualquer hash. Os hashes rápidos, como o MD cinco e até o SHA duzentos e cinquenta e seis, foram feitos para processar muito dado depressa. Com uma placa de vídeo, o atacante testa bilhões de senhas por segundo até achar as que batem.
Para senha, usa-se um hash **lento de propósito**, que também gasta memória. A recomendação atual é o **Argon dois i-dê**. O bcrypt e o scrypt ainda são opções aceitas.
E cada senha ganha um **sal**: um valor aleatório, diferente para cada usuário, misturado antes do hash. Assim, duas pessoas com a mesma senha têm hashes diferentes, e as tabelas de senhas já calculadas param de servir.

### 3. Depois do login: o sistema precisa lembrar de você (≈ 20 s)

**TELA:** a peça **Cliente** manda um pedido para a peça **Servidor (API)**: "senha ✓". Logo depois, o mesmo Cliente manda "ver meu perfil", e o servidor mostra um ponto de interrogação: "quem é você mesmo?".

**NARRAÇÃO:**
A pessoa acertou a senha. E agora?
O HTTP não tem memória: cada pedido chega ao servidor como se fosse o primeiro. Ninguém quer digitar a senha a cada clique.
Então o login entrega uma **credencial**, e o app manda essa credencial em todo pedido. Existem dois jeitos principais de fazer isso.

### 4. Sessão ou token (≈ 1 min 10 s)

**TELA:** a tela se divide em duas colunas. À esquerda, "Sessão": o servidor gera um número de sessão, guarda numa tabela da peça **Banco de dados** (ou da peça **Cache**) e entrega ao Cliente dentro de um cookie. A cada pedido, o servidor consulta a tabela. À direita, "Token": o servidor monta um cartão "quem: Ana · vale até: 10h15" (valores de exemplo) com um selo de assinatura e entrega ao Cliente. A cada pedido, o servidor confere o selo, sem consultar nada.

**NARRAÇÃO:**
**Jeito um, a sessão.** O servidor cria um número aleatório, difícil de adivinhar, e guarda numa tabela: este número pertence à Ana. O número vai para o navegador num **cookie**. A cada pedido, o servidor consulta a tabela. Esse cookie vai marcado para viajar só por HTTPS e para ficar fora do alcance do JavaScript da página.
A vantagem: para tirar o acesso, basta apagar a linha. Logout, senha trocada, celular roubado: o acesso acaba na hora. O custo é uma consulta a cada pedido.
**Jeito dois, o token assinado.** O formato mais comum é o **JWT**. O servidor escreve um cartão, "esta é a Ana, vale até tal hora", e **assina** com uma chave secreta. A cada pedido, qualquer servidor que tem a chave confere a assinatura, sem consultar banco nenhum.
O custo aparece na hora de tirar o acesso. O token continua válido até vencer, mesmo que a Ana tenha saído. Por isso o token de acesso dura pouco, alguns minutos, e é renovado por um segundo token, que o servidor consegue cancelar.
E um detalhe que engana muita gente: o JWT é **assinado, não cifrado**. Qualquer pessoa que tenha o token lê o conteúdo. Nunca coloque segredo dentro dele.

### 5. "Entrar com Google" (≈ 25 s)

**TELA:** o Cliente do clone mostra o botão genérico "Entrar com provedor". O pedido sai para uma caixa cinza "provedor de identidade", que pede a senha. A caixa devolve ao clone um cartão assinado: "quem: ana@exemplo.com". O clone recebe o cartão e cria a própria sessão.

**NARRAÇÃO:**
E o "Entrar com Google"? Aqui o seu app nem vê a senha.
O Google faz a autenticação e devolve ao seu app um comprovante assinado dizendo quem a pessoa é. Esse fluxo segue padrões abertos: o **OAuth dois** e o **OpenID Connect**.
O seu app confere a assinatura e, a partir daí, cria a própria sessão ou o próprio token. A autenticação foi terceirizada. A autorização continua sendo sua.

### 6. O que você abre mão (≈ 15 s)

**TELA:** uma balança com dois pratos rotulados "Sessão: tirar o acesso é fácil, uma consulta por pedido" e "Token: sem consulta, tirar o acesso é difícil".

**NARRAÇÃO:**
A troca, então: a sessão guarda estado no servidor e deixa você cortar o acesso na hora. O token dispensa a consulta, mas cobra na hora de cortar o acesso.
E terceirizar o login traz outra troca: menos senha para guardar, mais dependência de outra empresa.

### 7. Da prática (≈ 35 s)

**TELA:** um bloco de código genérico, com o título "login caseiro", ganha um ✗ na cor de alerta. Ao lado, uma caixa "biblioteca de autenticação do framework" ganha um ✓.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: login não é guardar o e-mail e a senha e comparar. Senha é sempre hash lento com sal, e o MD cinco nunca aparece.
Outro conselho: não invente o seu próprio esquema. Use a biblioteca de autenticação madura do seu framework ou um provedor de identidade.
Na nossa opinião, para a maioria dos apps web, a sessão em cookie é o ponto de partida mais simples e mais fácil de controlar. O token começa a valer a pena quando muitos serviços precisam conferir a identidade sem passar por um lugar central.

### 8. Fechamento (≈ 10 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: senha se guarda como hash lento com sal. Depois do login, sessão ou token: escolha pelo que custa tirar o acesso.
Na próxima aula: quem pode chamar a sua API, e de onde.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que guardar o hash MD5 da senha não basta, se o hash não tem volta?
2. Para que serve o sal?
3. Um funcionário foi desligado e precisa perder o acesso agora. O que é mais fácil de cortar na hora: uma sessão guardada no servidor ou um token assinado que ainda não venceu? Por quê?

<details><summary>Respostas</summary>

1. Porque o MD5 é rápido: o atacante testa bilhões de palpites por segundo e acha as senhas comuns. Para senha, o hash tem que ser lento de propósito (Argon2id, bcrypt, scrypt).
2. Para que duas pessoas com a mesma senha tenham hashes diferentes, e para que tabelas de senhas já calculadas não sirvam.
3. A sessão: basta apagar a linha no servidor. O token continua valendo até vencer, a não ser que o sistema mantenha uma lista de tokens cancelados ou use tokens de vida curta.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o login do clone (ou um app seu). Escreva, em uma linha, **como a senha é guardada** e **qual credencial** o app usa depois do login: sessão ou token?
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever a função de cadastro e a de login com Argon2id na linguagem que você escolheu. Depois revise você mesmo, com esta lista:
   - a senha aberta nunca é gravada nem aparece em log?
   - o sal é gerado por usuário (ou a biblioteca faz isso por você)?
   - o login compara usando a função da biblioteca, e não comparando textos na mão?
3. Para o clone, escolha entre sessão e token e justifique em duas linhas: o que você ganha e o que você paga.

Atenção: se você abrir um JWT de verdade num decodificador on-line para ver o conteúdo, use um token de teste, nunca um token real de produção.

## Frase-resumo

> **Senha se guarda como hash lento com sal. Depois do login, escolha entre sessão e token pelo que custa tirar o acesso.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Hash | função de mão única: transforma um dado numa sequência fixa, sem caminho de volta |
| Hash de senha (Argon2id, bcrypt, scrypt) | hash lento de propósito, feito para deixar caro testar palpites |
| MD5 | hash rápido e antigo; nunca deve ser usado para senha |
| Sal (*salt*) | valor aleatório por usuário, misturado à senha antes do hash |
| Credencial | o que o cliente apresenta a cada pedido para dizer quem é |
| Sessão | o servidor guarda "este número pertence a esta pessoa" e consulta a cada pedido |
| Cookie | pequeno dado que o navegador guarda e manda de volta ao site em cada pedido; marcado como `Secure` (só HTTPS) e `HttpOnly` (fora do alcance do JavaScript) quando carrega uma sessão |
| Token assinado (JWT) | cartão com quem é e até quando vale, assinado pelo servidor; conferido sem consulta |
| Revogar | cortar um acesso antes do prazo |
| Token de renovação (*refresh token*) | token de vida longa, que o servidor pode cancelar, usado para pegar novos tokens de acesso curtos |
| OAuth 2.0 / OpenID Connect | padrões abertos para delegar o login a outro provedor (ex.: "Entrar com Google") |
| Provedor de identidade | o serviço que faz a autenticação no lugar do seu app |
