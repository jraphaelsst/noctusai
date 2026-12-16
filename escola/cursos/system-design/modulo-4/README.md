# Módulo 4 — Segurança básica (todo sistema precisa)

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno sabe as quatro perguntas de segurança que todo sistema responde: quem é você e o que pode fazer (autenticação e autorização), o que protege o dado no caminho (HTTPS e TLS), como guardar senha e lembrar do login (hash, sessão, token) e quem pode chamar a API e de onde (CORS e fronteira de confiança). |
| Pré-requisito | Módulos 1 (cliente e servidor, HTTP) e 2 (API como contrato); a aula 4.3 usa a aula 3.1 (onde mora o estado) |
| Aulas | 4 |
| Duração total de narração | ≈ 48,1 min de roteiro (soma das fichas: 1.891 + 1.948 + 2.291 + 2.291 = 8.421 palavras a ~175 palavras/min; sem teto de tempo, com a seção narrada "Aprofundando" em cada aula; era ≈ 45,0 min, 7.869 palavras, antes do Com a IA em IA1/IA2 (2026-12-15); ≈ 21,5 min, 3.759 palavras, antes de 2026-12-15), mais as pausas de interação |
| Aplicações de referência | Google Drive (4.1) · app de banco no Wi-Fi público (4.2) · base vazada com senhas em MD5, sem marca, "Entrar com Google" e o login do clone (4.3) · o front-end do clone chamando a API em outro domínio (4.4) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | S3 (S3: L03 48:30–53:30, lacuna G2, insights I1-34 a I1-37, I1-111, I2-69). As fontes S1 e S2 não cobrem o módulo; o conteúdo técnico vem de fontes primárias: RFC 9110 (HTTP), RFC 8446 (TLS 1.3), RFC 6797 (HSTS), RFC 6265 (cookies), RFC 7519 (JWT), RFC 6749 (OAuth 2.0), OpenID Connect Core 1.0, RFC 9106 (Argon2), RFC 6454 (origem), WHATWG Fetch Standard (CORS), guias da OWASP (Password Storage, Session Management, API Security Top 10 2023) e MDN |
| Fontes do especialista (E1) | YouTube `E1:V23` (4.1) · `E1:V15` (4.1) · `E1:V19` (4.3) · `E1:V11` (4.3) — crédito só aqui e nas fichas; a 4.4 segue só com fonte nossa |
| Fio condutor | o pedido que sai do **Cliente** e chega ao **Servidor (API)**: quem é (4.1), como viaja (4.2), que credencial carrega (4.3) e de onde pode vir (4.4); a fronteira de confiança, nomeada na 4.4, junta as quatro |
| Próximo módulo | Prova do Nível 1; depois, Módulo 5 · Requisitos e estimativas |
| Status | roteiros v1 das 4 aulas (2026-12-04), adaptados com o material do especialista (E1) (passo 6); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [4.1](aula-4.1-autenticacao-vs-autorizacao/roteiro.md) | Autenticação vs autorização | segurança de quem constrói; "quem é você" × "o que você pode fazer"; 401 × 403; o dono vem do token verificado e o servidor confere que o recurso é dele, a cada pedido; link público não enumerável; testes com o código exato | ~10,8 min | v1 | não produzida |
| [4.2](aula-4.2-https-e-tls/roteiro.md) | HTTPS e TLS | o que a criptografia em trânsito protege (sigilo, integridade, identidade do servidor) e o que não protege; o dado parado só está protegido com a chave fora da memória; renovação automática de certificado; nunca desligar a verificação | ~11,1 min | v1 | não produzida |
| [4.3](aula-4.3-senhas-sessoes-e-tokens/roteiro.md) | Senhas, sessões e tokens | a escada de ataque: texto puro → hash rápido → sal → custo → Argon2id + pepper; sessão × token pelo custo de revogar; sessão nova a cada login; token nunca na URL; mensagem única de login; "Entrar com Google" | ~13,1 min | v1 | não produzida |
| [4.4](aula-4.4-cors-e-fronteiras-de-confianca/roteiro.md) | CORS e fronteiras de confiança | CORS não protege a API: é a regra do navegador para ler respostas de outra origem; o pedido ainda sai (CSRF, `SameSite`); a API se defende na fronteira (validação, consulta parametrizada); fecha o módulo no projeto-espinha | ~13,1 min | v1 | não produzida |

## Termos que o módulo introduz

autenticação · autorização · autenticação em dois fatores · lista de acesso · 401 × 403 ·
autorização quebrada no nível do objeto (BOLA) · OWASP · HTTPS · TLS · criptografia em
trânsito · homem no meio · certificado digital · autoridade certificadora · handshake ·
fixação de certificado (*pinning*) · onde o TLS termina · HSTS · criptografia do dado guardado ·
segurança de quem constrói · texto puro · hash · hash ≠ criptografia · tabela de consulta ·
rainbow table · hash de senha (Argon2id, scrypt, bcrypt, PBKDF2) · sal · custo · pepper · HMAC ·
comparação em tempo constante · credencial · sessão · cookie (`Secure`, `HttpOnly`) ·
token assinado (JWT) · revogar · token de renovação · OAuth 2.0 / OpenID Connect ·
provedor de identidade · origem · política de mesma origem · CORS · pré-voo · credenciais ·
fronteira de confiança · validação · identificador enumerável · 404 no lugar de 403 · renovação automática de
certificado · fixação de sessão · enumeração de contas · CSRF · `SameSite` · injeção de SQL ·
consulta parametrizada. A definição de cada um está no glossário da aula que o
apresenta.

## Decisões do módulo

- 2026-12-04: o módulo segue a lacuna G2 do S3 ("segurança básica"): o S3 só cita os temas, então o conteúdo vem de fontes primárias (RFCs, OWASP, MDN), reescrito por nós; nada é citado.
- 2026-12-04: onde a fonte simplifica, a aula ensina a versão precisa: o 401 trata de autenticação apesar do nome "Unauthorized" (4.1); o TLS não esconde os metadados nem prova que o site é honesto (4.2); o JWT é assinado, não cifrado, e o SHA-256 também é rápido demais para senha (4.3); o CORS não protege a API, só controla a leitura da resposta no navegador (4.4).
- 2026-12-04: opiniões marcadas como opinião na narração: cifrar também dentro da rede (4.2) e "sessão em cookie é o ponto de partida mais simples para a maioria dos apps web" (4.3).
- 2026-12-04: nomes técnicos com algarismos aparecem escritos como se falam na NARRAÇÃO ("TLS um ponto três", "SHA duzentos e cinquenta e seis", "Argon dois i-dê", "OAuth dois"); a TELA e o glossário usam o nome oficial (TLS 1.3, SHA-256, Argon2id, OAuth 2.0). Siglas curtas que a voz lê bem (MD5, JWT) ficam como estão; conferir na produção.
- 2026-12-04: a 4.4 fecha o Nível 1 e aponta para a prova do nível, como diz a `GRADE.md`.
- 2026-12-04 (passo 6, adaptação com o material do especialista (E1)): a 4.3 foi reescrita sobre a escada de ataque (texto puro → hash rápido → sal → custo → Argon2id + pepper). A mudança G5 da `GRADE.md` (dividir em 4.3a senhas e 4.3b sessões e tokens) **não foi aplicada**: a 4.3 continua uma aula só, com sessão × token e OAuth comprimidos no fim.
- 2026-12-04: versões precisas ensinadas no passo 6 (METODOLOGIA §4): tabela de consulta ≠ rainbow table; bcrypt continua aceitável (custo ≥ 10) onde já existe, com a ordem da OWASP (Argon2id, scrypt, bcrypt, PBKDF2 quando a norma exige); pepper como chave de HMAC guardada num cofre de segredos, nunca concatenado (o bcrypt só lê 72 bytes); refazer o hash no login quando os parâmetros mudam; comparação em tempo constante, limite de tentativas e segundo fator; a conta de placa de vídeo da fonte é ilustrativa e não entra como medida (4.3). JWT é assinado, não cifrado, e é credencial de portador: nunca no endereço (4.3); a identidade vem do token verificado, nunca do corpo, e ainda assim o servidor confere o dono (4.1).
- 2026-12-04: a 4.1 abre com "segurança de quem constrói ≠ segurança ofensiva": o módulo continua no Nível 1 para todos (a segurança ofensiva é especialização; a de quem constrói, não).
- 2026-12-04: o fecho da 4.2 (cifra em repouso só protege com a chave fora da memória) volta forte na 14.4. Autenticação de stream (cookie, ticket curto, SSE por fetch com cabeçalho) volta na 15.4a e na 15.4b.
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-04: a 4.4 fecha o módulo com a capacidade nova do projeto-espinha (GRADE G14): login seguro de ponta a ponta na loja do aluno.
- 2026-12-05 (revisão de conteúdo e enriquecimento, aplicada por recomendação, dono avalia): **bloco novo "Com a IA" (≈ 30 s) em todas as aulas do módulo**, entre "Da prática" e "Fechamento": o que pedir à IA e os erros típicos que o aluno precisa pegar (dono vindo do cliente, busca sem o dono e teste "401 ou 404" como falso verde, 4.1; desligar a verificação de certificado, 4.2; hash rápido ou sal fixo, comparação com `==`, senha no log, 4.3; origem refletida com credenciais, 4.4).
- 2026-12-05 (idem): conteúdo novo por aula: 4.1 precisão (a credencial é conferida a cada pedido, não só no login), link público com código aleatório longo (identificador enumerável; embaralhar não protege) e 404 no lugar de 403; 4.2 custo da fixação de certificado, validade máxima caindo (200 → 100 → 47 dias, CA/Browser Forum) e TLS nas chamadas de saída; 4.3 piso de parâmetros da OWASP, sessão nova a cada login e mensagem única de login; 4.4 seção nova sobre CSRF (a mesma origem impede ler, não enviar; `SameSite`; nada de mudança de estado em GET) e injeção de SQL × consulta parametrizada na fronteira. O projeto-espinha do módulo ganha `SameSite` e consultas parametrizadas. A 4.3 fica com 5,7 min; a divisão G5 continua não aplicada.
- 2026-12-15: **revisão 2 (destrinchar antes de perguntar)**, skill `escola-conteudo-e-perguntas`: cada aula ganhou `banco-de-perguntas.md` ao lado do roteiro (mapa do assunto em 7 camadas, objetivos O1–O6, banco com gabarito comentado e erro típico: 4.1 13 perguntas, 4.2 13, 4.3 14, 4.4 14, todas com os 7 tipos) e a seção "Para aprofundar (leitura, fora do vídeo)": 4.1 A1–A4 (a conta do link aleatório e o gerador criptográfico; teste de duas contas com `curl`; 401 × 403 × 404; papéis × lista de acesso), 4.2 A1–A6 (ler o certificado no navegador e com `curl -v`; cadeia de confiança; a conta das idas e voltas; HSTS e pré-carga; IP, DNS e SNI; ACME), 4.3 A1–A7 (a conta do atacante; ler a coluna de senha; funções da biblioteca; ler um JWT; janela de revogação; ver o cookie; OAuth 2.0 × OpenID Connect), 4.4 A1–A6 (pedido simples × pré-voo; cabeçalhos e pré-voo com `curl`; custo do pré-voo; origem × site e `SameSite`; injeção de SQL passo a passo; o que validar). Precisão corrigida na narração da 4.2: o HSTS protege **depois da primeira visita** (906 → 909 palavras). As demais narrações não mudaram. Testes da aula mantidos, com ponteiros `→ §n` / `→ An`; os objetivos das aulas na tabela não mudaram. Casos reais com marca seguem fora (decisão de 2026-12-04).
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 4.1 refere à 2.2 (códigos de status e conferência de dono), em vez de apresentar como novos.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono: a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado; sem leitura fora do vídeo e sem teto de 6 min; METODOLOGIA §2 e §3 item 4a). Cada roteiro ganhou a seção "Aprofundando" (TELA + NARRAÇÃO) com as mesmas partes A1, A2… (os ponteiros `→ An` dos bancos continuam valendo); a leitura foi apagada; durações novas na tabela. Nenhuma pergunta mudou; nenhuma mídia produzida (fase de conteúdo).
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3): em cada aula, IA1 (o básico feito com um assistente, o Claude Code como exemplo: o pedido, a resposta e o que conferir) e IA2 (partes do Aprofundando aplicadas com a IA, com os erros típicos que já existiam). Dependências: 4.1 A2 (a BOLA "que o Da prática vai contar" → "contou"); 4.2 A1 passa a explicar ali o `-k` (identidade desligada, homem no meio), A2 diz direto "desligar a verificação nunca é a correção", A4 diz que o HSTS já apareceu no "Da prática"; 4.4 A2 passa a ensinar a origem refletida com credenciais e a origem `null`, antes só no Com a IA. Cada banco ganhou 1 pergunta de interpretar a saída da IA. Narração do módulo: 7.869 → 8.421 palavras.

## Peças novas propostas

Nenhuma. O **Cliente** e o **Servidor (API)**, que este módulo propunha na v0, já estão no
registro da linha de design v1.4 (`../LINHA-DE-DESIGN.md` §3), junto com Banco de dados e Cache.

Elementos de cena que **não** são peças (usam só as cores que já existem na linha):
- **cadeado / envelope lacrado** (4.2): tinta e linha;
- **atacante / mão que altera o pedido** (4.2) e **site malicioso** (4.4): cor de alerta, que já é a cor de risco;
- **provedor de identidade** (4.3): caixa cinza com rótulo. Se ele voltar em outros módulos (por exemplo, o 14), vale promovê-lo a peça;
- **cofre de segredos** (4.3, o pepper) e **retângulo "memória"** (4.2, a chave carregada): tinta e linha, sem cor nova;
- **fronteira de confiança** (4.4): linha vertical **contínua** e grossa em cinza, para não ser confundida com o contorno tracejado dos dados derivados.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 4.1 | Google Drive | real | a rota que cria um arquivo tira o dono do token verificado, nunca do corpo, e confere que a pasta é de quem pede; o login responde "quem é você"; a lista de acesso de cada arquivo (proprietário, editor, comentarista, leitor, "qualquer pessoa com o link") responde "o que você pode fazer" |
| 4.2 | app de banco no Wi-Fi público | real | o caminho do Pix pelo roteador do café e pelo provedor; o que o TLS esconde e o que fica visível; a fixação de certificado de alguns apps de banco |
| 4.3 | base vazada com senhas em MD5 (genérica, sem marca) · "Entrar com Google" · login do clone | simulada + real | a mesma tabela de usuários sobe a escada de ataque até Argon2id + pepper; o login do clone escolhe sessão ou token; o "Entrar com Google" mostra a autenticação delegada |
| 4.4 | front-end do clone em `app.clone.exemplo` chamando a API em `api.clone.exemplo` | real (clone) | o erro de CORS que todo aluno vai ver; a lista de origens; a alternativa de servir tudo na mesma origem |

Os endereços do clone são fictícios, só para a aula (`.exemplo` não é um domínio real); nenhuma
marca ou tela real é desenhada.
