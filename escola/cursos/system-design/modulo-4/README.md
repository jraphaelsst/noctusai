# Módulo 4 — Segurança básica (todo sistema precisa)

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno sabe as quatro perguntas de segurança que todo sistema responde: quem é você e o que pode fazer (autenticação e autorização), o que protege o dado no caminho (HTTPS e TLS), como guardar senha e lembrar do login (hash, sessão, token) e quem pode chamar a API e de onde (CORS e fronteira de confiança). |
| Pré-requisito | Módulos 1 (cliente e servidor, HTTP) e 2 (API como contrato); a aula 4.3 usa a aula 3.1 (onde mora o estado) |
| Aulas | 4 |
| Duração total de narração | ≈ 14,9 min de roteiro (soma das fichas: 628 + 627 + 726 + 626 = 2.607 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | Google Drive (4.1) · app de banco no Wi-Fi público (4.2) · "Entrar com Google" e o login do clone (4.3) · o front-end do clone chamando a API em outro domínio (4.4) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Mapa do Arquiteto (S3: L03 48:30–53:30, lacuna G2, insights I1-34 a I1-37, I1-111, I2-69). As fontes S1 e S2 não cobrem o módulo; o conteúdo técnico vem de fontes primárias: RFC 9110 (HTTP), RFC 8446 (TLS 1.3), RFC 6797 (HSTS), RFC 6265 (cookies), RFC 7519 (JWT), RFC 6749 (OAuth 2.0), OpenID Connect Core 1.0, RFC 9106 (Argon2), RFC 6454 (origem), WHATWG Fetch Standard (CORS), guias da OWASP (Password Storage, Session Management, API Security Top 10 2023) e MDN |
| Fio condutor | o pedido que sai do **Cliente** e chega ao **Servidor (API)**: quem é (4.1), como viaja (4.2), que credencial carrega (4.3) e de onde pode vir (4.4); a fronteira de confiança, nomeada na 4.4, junta as quatro |
| Próximo módulo | Prova do Nível 1; depois, Módulo 5 · Requisitos e estimativas |
| Status | roteiros v0 das 4 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [4.1](aula-4.1-autenticacao-vs-autorizacao/roteiro.md) | Autenticação vs autorização | "quem é você" × "o que você pode fazer"; 401 × 403; a autorização mora no servidor, a cada pedido | ~3,6 min | v0 | não produzida |
| [4.2](aula-4.2-https-e-tls/roteiro.md) | HTTPS e TLS | o que a criptografia em trânsito protege (sigilo, integridade, identidade do servidor) e o que não protege | ~3,6 min | v0 | não produzida |
| [4.3](aula-4.3-senhas-sessoes-e-tokens/roteiro.md) | Senhas, sessões e tokens | hash lento com sal (Argon2id); sessão × token escolhidos pelo custo de revogar; "Entrar com Google" | ~4,1 min | v0 | não produzida |
| [4.4](aula-4.4-cors-e-fronteiras-de-confianca/roteiro.md) | CORS e fronteiras de confiança | origem e política de mesma origem; o CORS protege o usuário, não a API; a API se defende na fronteira | ~3,6 min | v0 | não produzida |

## Termos que o módulo introduz

autenticação · autorização · autenticação em dois fatores · lista de acesso · 401 × 403 ·
autorização quebrada no nível do objeto (BOLA) · OWASP · HTTPS · TLS · criptografia em
trânsito · homem no meio · certificado digital · autoridade certificadora · handshake ·
fixação de certificado (*pinning*) · onde o TLS termina · HSTS · hash · hash de senha
(Argon2id, bcrypt, scrypt) · sal · credencial · sessão · cookie (`Secure`, `HttpOnly`) ·
token assinado (JWT) · revogar · token de renovação · OAuth 2.0 / OpenID Connect ·
provedor de identidade · origem · política de mesma origem · CORS · pré-voo · credenciais ·
fronteira de confiança · validação. A definição de cada um está no glossário da aula que o
apresenta.

## Decisões do módulo

- 2026-12-04: o módulo segue a lacuna G2 do S3 ("segurança básica"): o S3 só cita os temas, então o conteúdo vem de fontes primárias (RFCs, OWASP, MDN), reescrito por nós; nada é citado.
- 2026-12-04: onde a fonte simplifica, a aula ensina a versão precisa: o 401 trata de autenticação apesar do nome "Unauthorized" (4.1); o TLS não esconde os metadados nem prova que o site é honesto (4.2); o JWT é assinado, não cifrado, e o SHA-256 também é rápido demais para senha (4.3); o CORS não protege a API, só controla a leitura da resposta no navegador (4.4).
- 2026-12-04: opiniões marcadas como opinião na narração: cifrar também dentro da rede (4.2) e "sessão em cookie é o ponto de partida mais simples para a maioria dos apps web" (4.3).
- 2026-12-04: nomes técnicos com algarismos aparecem escritos como se falam na NARRAÇÃO ("TLS um ponto três", "SHA duzentos e cinquenta e seis", "Argon dois i-dê", "OAuth dois"); a TELA e o glossário usam o nome oficial (TLS 1.3, SHA-256, Argon2id, OAuth 2.0). Siglas curtas que a voz lê bem (MD5, JWT) ficam como estão; conferir na produção.
- 2026-12-04: a 4.4 fecha o Nível 1 e aponta para a prova do nível, como diz a `GRADE.md`.

## Peças novas propostas

As aulas deste módulo desenham o caminho do pedido, então precisam de duas peças que ainda
não estão no registro (`../LINHA-DE-DESIGN.md` §3). Nenhuma cor foi escolhida aqui: a cor e
o ícone entram no registro antes de a primeira aula com elas ser produzida. Se os Módulos 1
a 3 já registrarem essas peças com outro nome, vale o nome do registro.

| Peça (nome usado nos roteiros) | O que representa | Onde aparece | Sugestão de ícone |
|---|---|---|---|
| **Cliente** | o navegador ou o app no celular de quem usa | 4.1, 4.2 (o celular com o rótulo "app do banco"), 4.3, 4.4 | tela de aparelho |
| **Servidor (API)** | o programa no servidor que recebe os pedidos e aplica as regras | 4.1, 4.2, 4.3, 4.4 | caixa com chaves `{ }` |

Elementos de cena que **não** são peças (usam só as cores que já existem na linha):
- **cadeado / envelope lacrado** (4.2): tinta e linha;
- **atacante / mão que altera o pedido** (4.2) e **site malicioso** (4.4): cor de alerta, que já é a cor de risco;
- **provedor de identidade** (4.3): caixa cinza com rótulo. Se ele voltar em outros módulos (por exemplo, o 14), vale promovê-lo a peça;
- **fronteira de confiança** (4.4): linha vertical **contínua** e grossa em cinza, para não ser confundida com o contorno tracejado dos dados derivados.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 4.1 | Google Drive | real | o login responde "quem é você"; a lista de acesso de cada arquivo (proprietário, editor, comentarista, leitor, "qualquer pessoa com o link") responde "o que você pode fazer" |
| 4.2 | app de banco no Wi-Fi público | real | o caminho do Pix pelo roteador do café e pelo provedor; o que o TLS esconde e o que fica visível; a fixação de certificado de alguns apps de banco |
| 4.3 | "Entrar com Google" · login do clone | real | o login do clone guarda a senha com Argon2id e escolhe sessão ou token; o "Entrar com Google" mostra a autenticação delegada |
| 4.4 | front-end do clone em `app.clone.exemplo` chamando a API em `api.clone.exemplo` | real (clone) | o erro de CORS que todo aluno vai ver; a lista de origens; a alternativa de servir tudo na mesma origem |

Os endereços do clone são fictícios, só para a aula (`.exemplo` não é um domínio real); nenhuma
marca ou tela real é desenhada.
