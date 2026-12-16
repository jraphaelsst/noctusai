# Banco de perguntas — Aula 6.7 — CDN

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- CDN, borda, origem → §2
- acerto e falta na borda (*hit* / *miss*): o primeiro pedido de cada lugar busca na origem → §2
- como o usuário chega à borda mais próxima: DNS geográfico e *anycast* → §2 (DNS: aula 1.5 §2)
- o que vai para a borda (igual para todo mundo) e o que não vai (pessoal) → §3
- cabeçalhos de cache: `public`, `private`, `no-store`, `no-cache`, `max-age`, `s-maxage`, `immutable` → §3, A1
- nome versionado (marca no nome) → §3
- purga, e por que ela não alcança o navegador → §3
- página de entrada em `no-cache` → §3
- endereço assinado por pedido → §5
- chave de cache → A3
- taxa de acerto → A2
- `Age` e o cabeçalho de acerto do fornecedor → A1

**2. Números e contas**
- distância custa ida e volta (150 ms de exemplo) → §1 (física: aula 1.7 §2)
- banda total = pessoas ao mesmo tempo × taxa do vídeo; conversão Mbps → Gbps → Tbps → §5, A2
- pedidos na origem = total × (1 − taxa de acerto); o que importa é o que falta para 100% → A2
- `max-age=31536000` = um ano → §3, A1

**3. Como fazer**
- abrir a aba Rede e ler o `Cache-Control` de uma resposta → A1 (aba Rede: exercício da aula 1.6)
- saber se a resposta veio da borda (`Age`, `CF-Cache-Status`, `X-Cache`) e separar o cache do navegador ("Desativar cache") → A1
- trocar um arquivo: novo nome com marca + página de entrada em `no-cache` → §3
- proteger mídia privada sem derrotar a borda: cookie ou token conferido na borda, chave sem a assinatura → §5, A3
- fazer a conta de banda e de carga na origem → §5, A2

**4. Julgamento**
- igual para todo mundo → borda; pessoal → `private`/`no-store` → §3
- purga × nome versionado: a purga é rápida nas bordas, mas não alcança o navegador → §3
- quando a CDN quase não ajuda (conteúdo pessoal, cauda longa, poucos usuários perto da origem) → A2
- a chave de cache tem de conter tudo o que muda a resposta, e nada além → A3
- preço: cópias que não voltam, custo por volume, dependência do fornecedor, risco de vazar dado pessoal → §4

**5. Crenças erradas**
- "servidor mais rápido resolve a distância" — a velocidade da luz não muda; a saída é chegar perto → §1
- "`no-cache` quer dizer não guardar" — quem diz isso é `no-store`; `no-cache` guarda e confere → A1, §3
- "com purga em segundos, não preciso de nome versionado" — a purga não alcança o navegador nem outros caches → §3
- "a página de entrada pode ter a mesma validade longa dos outros arquivos" — ela aponta para os nomes velhos por um ano → §3
- "cachear todo GET na CDN deixa a API mais rápida" — resposta pessoal marcada como pública vaza; caso da Steam (2015) → §3, §7 (caso: aula 1.6 §6)
- "endereço assinado novo a cada pedido protege e a CDN continua ajudando" — para a borda cada endereço é um arquivo; taxa de acerto despenca → §5, A3
- "subir a taxa de acerto de 95% para 99% é um ganho pequeno" — a origem passa a receber um quinto → A2

**6. Casos reais**
- Netflix Open Connect: servidores da própria Netflix dentro dos provedores e em pontos de troca de tráfego (página pública do Open Connect) → §5 (também aula 1.7 §4)
- Steam, 25/12/2015: páginas de conta servidas a outros usuários por configuração de cache (incidente público) → aula 1.6 §6
- conta de banda de 1,7 milhão × 3 Mbps ≈ 5 Tbps: hipótese nossa, valores de exemplo, não é caso real → §5

**7. Ligações**
- vem de: aula 1.5 §2 (DNS e validade), aula 1.6 §5–6 (cache HTTP, `ETag`/`304`, `private`/`no-store`), aula 1.7 §4 (Netflix e YouTube perto de você), aula 6.6 (contrato da entrada, TTL)
- vai para: 6.8 (trabalho fora da requisição); estimativas de banda nas entrevistas do Módulo 15 (só nomear)
- confunde-se com: o cache do servidor da aula 6.6 (lá o cache fica perto do banco; aqui, perto do usuário); purga × expiração; `no-cache` × `no-store`

**Lacunas encontradas e o que foi feito:**
- o exercício pede ler `Cache-Control` na aba Rede, mas a aula não ensinava a ler as instruções uma a uma nem como saber se a resposta veio da borda → A1;
- taxa de acerto e a conta da carga na origem não existiam; a conta de banda não tinha a conversão de unidades → A2;
- "quando a CDN não ajuda" não aparecia → A2;
- "chave de cache" era usada na narração (§5) sem definição → A3 e glossário.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar como a borda reduz ao mesmo tempo a latência e a carga na origem, e como o usuário chega à borda mais próxima;
- **O2** · diferenciar o que vai para a borda do que não vai, e as marcações `public`, `private`, `no-store` e `no-cache`;
- **O3** · encontrar, na aba Rede, o `Cache-Control` de uma resposta e dizer se ela veio da borda;
- **O4** · calcular a banda de um app de vídeo e a carga que sobra para a origem a partir da taxa de acerto, e decidir se a CDN compensa;
- **O5** · decidir como publicar uma versão nova (nome versionado e página de entrada em `no-cache`) e criticar a purga como solução única;
- **O6** · criticar o endereço assinado por pedido e escolher a alternativa para mídia pública e para mídia privada;
- **O7** · revisar uma configuração de cabeçalhos (gerada pela IA ou não) e apontar os erros.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras por que uma CDN melhora duas coisas diferentes de uma vez. Quais são elas, e de onde vem cada ganho?
- *Gabarito:* a latência cai porque a cópia está perto de quem pede (a viagem cruza a cidade, não o oceano); a carga na origem cai porque a maior parte dos pedidos para na borda. São ganhos de natureza diferente: um é distância, o outro é trabalho evitado.
- *Erro típico:* "a CDN tem servidores mais rápidos". O ganho não é velocidade de máquina; é distância menor e pedidos que nem chegam à origem.

**P2 · O1 · explicar · → §2; aula 1.5 §2**
Uma pessoa em Recife abre um site que tem bordas em Recife e em São Paulo. Explique os dois jeitos de o celular dela ser levado à borda de Recife.
- *Gabarito:* (1) DNS geográfico: o mesmo nome responde com endereços diferentes conforme o lugar de onde vem a pergunta; (2) *anycast*: o mesmo endereço é anunciado em vários lugares, e a própria rede leva o pedido ao ponto mais próximo.
- *Erro típico:* "o celular testa todas as bordas e escolhe a mais rápida". Quem escolhe é a resposta do DNS ou o caminho da rede, não o aparelho.

**P3 · O4 · calcular · → §5, A2**
Uma final de campeonato terá 400 mil pessoas assistindo ao mesmo tempo, a 5 Mbps cada (valores de exemplo). Qual a banda total? Com taxa de acerto de 98% na borda, quanto a origem precisa entregar?
- *Gabarito:* 400.000 × 5 Mbps = 2.000.000 Mbps = 2.000 Gbps = **2 Tbps**. A origem entrega 2% disso: **40 Gbps**. Sem a borda, a origem teria de entregar os 2 Tbps sozinha.
- *Erro típico:* errar a conversão (achar 2 Gbps ou 2.000 Tbps). 1 Gbps = 1.000 Mbps e 1 Tbps = 1.000 Gbps.

**P4 · O4 · calcular · → A2**
Um site serve 30 mil pedidos de imagem por segundo. A taxa de acerto na borda sobe de 90% para 99% depois de você trocar os endereços assinados por nomes fixos. Quantos pedidos por segundo a origem recebia antes e quantos recebe depois?
- *Gabarito:* antes, 30.000 × 0,10 = **3.000/s**; depois, 30.000 × 0,01 = **300/s**: dez vezes menos. O que conta é o que falta para 100% (10% → 1%).
- *Erro típico:* "a taxa subiu 9 pontos, então a origem recebe uns 9% a menos". A carga na origem é proporcional à falta, não ao acerto.

**P5 · O3 · achar · → A1**
Você quer saber se a imagem do topo da página de um site veio de uma cópia guardada na CDN ou da origem. Onde você olha e o que procura?
- *Gabarito:* na aba Rede das ferramentas de desenvolvedor, com "Desativar cache" marcado (para tirar o cache do navegador da conta), clicando na requisição da imagem e lendo os cabeçalhos da resposta: `Age` maior que zero indica cópia guardada; o cabeçalho do fornecedor (por exemplo `CF-Cache-Status: HIT` ou `X-Cache: Hit from cloudfront`) diz acerto ou falta.
- *Erro típico:* olhar só a coluna de tempo ("veio rápido, então veio da CDN") ou ver "(disk cache)" e concluir que foi a borda: esse é o cache do próprio navegador.

**P6 · O2 · diferenciar · → A1, §3**
Qual a diferença entre `no-cache` e `no-store`? Dê um exemplo de resposta que deve usar cada um.
- *Gabarito:* `no-store`: ninguém guarda, nem o navegador (ex.: o extrato da conta). `no-cache`: pode guardar, mas precisa conferir com a origem antes de usar, com `ETag` e `304` (ex.: o `index.html`, que precisa apontar sempre para os nomes de arquivo mais novos).
- *Erro típico:* tratar os dois como sinônimos de "não guarde". Com isso, a página de entrada vira `no-store` e perde a economia do `304`, ou o dado sensível vira `no-cache` e fica guardado no aparelho.

**P7 · O2 · diferenciar · → §3** *(teste da aula, pergunta 2)*
Qual destas respostas pode ir para a borda: o logotipo do site, a página "meus pedidos", o arquivo de estilos? Por quê?
- *Gabarito:* o logotipo e o arquivo de estilos, porque são iguais para todo mundo. "Meus pedidos" é pessoal e deve sair marcada como privada (`private`) ou "não guarde" (`no-store`).
- *Erro típico:* "meus pedidos também, com validade curta". Validade curta não resolve: durante ela, a borda entrega a página de uma pessoa a outra.

**P8 · O5 · decidir · → §3** *(teste da aula, pergunta 1)*
Você publicou uma versão nova do front-end, com nomes versionados nos arquivos. Horas depois, parte dos usuários ainda vê a versão antiga. Onde está o erro mais provável, e qual é a correção?
- *Gabarito:* na página de entrada (`index.html`) guardada com validade longa: ela continua apontando para os nomes velhos. A correção é `no-cache` na página de entrada (confere com a origem a cada visita); validade longa só nos arquivos com marca no nome.
- *Erro típico:* "purgar a CDN". Resolve nas bordas, mas não no navegador de quem já guardou a página por um ano.

**P9 · O6 · decidir · → §5, A3**
Uma escola online vende vídeo-aulas. Só quem pagou pode assistir, e as aulas são assistidas por milhares de alunos. Hoje cada pedaço de vídeo sai por um endereço assinado gerado a cada pedido, e a fatura da origem é alta. O que você propõe?
- *Gabarito:* é mídia privada: a permissão vai num cookie assinado ou num token que a borda confere, e a chave de cache fica **sem** a assinatura. Assim a borda confere quem pode ver e entrega a mesma cópia para todos os alunos pagantes, e a origem só recebe o primeiro pedido de cada pedaço em cada borda.
- *Erro típico:* "tornar os vídeos públicos com nome fixo". Resolve o cache, mas entrega o conteúdo pago a qualquer um que tenha o endereço; nome fixo é a saída para mídia **pública**.

**P10 · O2 · refutar · → §3; aula 1.6 §6**
Um colega diz: "Vamos pôr a API inteira atrás da CDN com `Cache-Control: public, max-age=300`. Tudo fica mais rápido." Responda com um caso real.
- *Gabarito:* as rotas com dado pessoal (carrinho, pedidos, conta) passariam a ser guardadas e entregues a outras pessoas. Foi o que aconteceu com a Steam em 25/12/2015: páginas de conta servidas a outros usuários por configuração de cache. Só vai para a borda o que é igual para todo mundo; resposta pessoal sai `private` ou `no-store`.
- *Erro típico:* "o risco é só o dado ficar 5 minutos velho". O risco maior é vazamento, não atraso.

**P11 · O5 · refutar · → §3**
Um colega diz: "A nossa CDN purga em dois segundos. Então não precisamos de nome versionado: a cada deploy, a gente purga tudo." O que falta nesse raciocínio?
- *Gabarito:* a purga apaga as cópias nas bordas, mas não alcança o cache do navegador de cada pessoa nem outros caches no caminho. Quem já guardou o arquivo antigo continua com ele até vencer. Com nome versionado, a página nova pede um nome novo, que ninguém tem guardado.
- *Erro típico:* "purgar é a mesma coisa que trocar o nome". Purga age só onde a CDN manda.

**P12 · O7 · interpretar · → §3, §7, A1**
A IA configurou os cabeçalhos do seu site assim. Aponte o que está errado e o que você trocaria:

| Caminho | `Cache-Control` |
|---|---|
| `/index.html` | `public, max-age=31536000` |
| `/assets/app.9d1e.js` | `public, max-age=31536000, immutable` |
| `/api/meus-pedidos` | `public, max-age=300` |
| `/api/produtos/77` | `public, max-age=60` |
| `/img/logo.png` | `no-store` |

- *Gabarito:* `index.html` com um ano está errado: aponta para os nomes velhos por um ano → `no-cache`. `app.9d1e.js` está certo (marca no nome, nunca muda). `/api/meus-pedidos` como `public` vaza dado pessoal → `private` ou `no-store`. `/api/produtos/77` público com 60 s é aceitável se o produto é igual para todos e um minuto de atraso é aceito (contrato da aula 6.6). `logo.png` com `no-store` não está "errado" por segurança, mas desperdiça a borda: é igual para todo mundo; melhor nome versionado e validade longa.
- *Erro típico:* marcar só a API pessoal e deixar o `index.html` passar, porque "arquivo estático pode tudo". A página de entrada é a exceção entre os estáticos.

**P13 · O6 · decidir · → §5, A3** *(teste da aula, pergunta 3)*
As fotos públicas dos produtos são servidas por endereços assinados, gerados de novo a cada pedido. A CDN está ligada, mas a origem continua recebendo quase todos os pedidos. Por quê, e o que mudar?
- *Gabarito:* para a borda, cada endereço diferente é um arquivo diferente (a chave de cache inclui a assinatura): toda foto vira "não tenho" e vai à origem. Foto pública ganha endereço fixo, de preferência com a marca do conteúdo no nome; se fosse privada, a borda conferiria cookie ou token assinado e guardaria a cópia sem a assinatura na chave.
- *Erro típico:* "aumentar o `max-age`". A validade não ajuda: cada endereço novo nunca foi guardado.

**P14 · O3 · interpretar · → A1**
Você pede o mesmo arquivo três vezes, com "Desativar cache" marcado, e vê estes cabeçalhos de resposta:

| Pedido | `Age` | `X-Cache` |
|---|---|---|
| 1º | (ausente) | `Miss from cloudfront` |
| 2º | `12` | `Hit from cloudfront` |
| 3º | `95` | `Hit from cloudfront` |

O que aconteceu em cada pedido?
- *Gabarito:* no 1º, a borda não tinha a cópia, buscou na origem e guardou. No 2º, a borda entregou a cópia, que tinha 12 segundos desde que saiu da origem. No 3º, a mesma cópia, agora com 95 segundos: a origem não foi consultada nos pedidos 2 e 3.
- *Erro típico:* "`Age: 95` quer dizer que a resposta demorou 95 segundos". `Age` é a idade da cópia, não o tempo de resposta.

**P15 · O4 · decidir · → A2**
Uma empresa tem um painel interno usado por 25 pessoas, todas no mesmo escritório, a poucos quilômetros do servidor. Quase todas as telas mostram dados pessoais de clientes. Alguém propõe contratar uma CDN "para ficar mais rápido". Vale a pena?
- *Gabarito:* quase não: as respostas pessoais não podem ir para a borda, então a taxa de acerto seria baixíssima; os usuários já estão perto da origem, então a distância quase não pesa; e o volume é pequeno. No máximo os arquivos estáticos do front-end ganhariam algo, e o cache do navegador com nomes versionados já resolve isso.
- *Erro típico:* "CDN sempre deixa mais rápido". Ela só ajuda quando o mesmo arquivo é pedido muitas vezes, perto do mesmo lugar, longe da origem.

**P16 · O7 · interpretar · → §7, A1**
A IA configurou: `index.html` com `public, max-age=86400, immutable`; toda rota GET da API com `public, max-age=30`; e o extrato com `no-cache  # não guarda nada`. Na aba Rede, `GET /api/carrinho` volta com `Age: 20` e `X-Cache: Hit from cloudfront`. O que está errado, e o que a aba Rede mostra?
- *Gabarito:* a página de entrada não pode ter validade longa nem `immutable`: leva `no-cache`, para conferir com a origem a cada visita (senão o usuário pede os nomes velhos). A regra "toda GET pública" marca respostas pessoais como públicas: carrinho e extrato levam `private` ou `no-store`. O comentário do extrato está errado: `no-cache` guarda e confere; quem não guarda é `no-store`. E a aba Rede mostra o vazamento: o carrinho veio da borda (`Hit`, cópia de 20 s), então pode ser o carrinho de outra pessoa.
- *Erro típico:* ler `no-cache` como "não guarde".

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2 · O2: P6, P7, P10 · O3: P5, P14 · O4: P3, P4, P15 · O5: P8, P11 · O6: P9, P13 · O7: P12, P16.
- Tipo → perguntas: explicar P1, P2 · calcular P3, P4 · achar P5 · diferenciar P6, P7 · decidir P8, P9, P13, P15 · refutar P10, P11 · interpretar P12, P14, P16 · **Total: 16**.
- Ponteiros externos: aula 1.5 §2 (DNS: resolvedor, validade), aula 1.6 §6 (caso Steam, `private`/`no-store`); P12 usa o contrato da aula 6.6 §3 só como apoio do gabarito. Todos para aulas anteriores; seções conferidas.
- "Como fazer": ler `Cache-Control` e `Age` na aba Rede está em A1 (a aba Rede foi aberta no exercício da aula 1.6); a conta de banda com conversão está em A2.
- Teste da aula = P8, P7, P13 (as três perguntas que já estavam no roteiro, mantidas; ganharam ponteiros).
- Releitura como aluno: P14 exige saber o que é `Age` e `X-Cache`, ensinados em A1; P15 exige "quando a CDN não ajuda", ensinado em A2.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas. Roteiro: seção nova "Para aprofundar" com A1 (ler os cabeçalhos de cache, `Age` e cabeçalho de acerto do fornecedor, cache do navegador × borda), A2 (taxa de acerto, carga na origem, conversão de unidades de banda, quando a CDN não ajuda) e A3 (chave de cache; mídia pública × privada; a chave deve conter tudo o que muda a resposta). Glossário ganha taxa de acerto, chave de cache e `Age`. Teste mantido, com ponteiros. Narração sem mudança (873 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- Lacunas que ficaram: os nomes de cabeçalho de acerto de outros fornecedores além de Cloudflare e CloudFront não foram listados (o A1 manda procurar "cache" na lista); destino: nenhum, por decisão (variam por fornecedor e versão).
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.696 palavras (Aprofundando: 823).
- 2026-12-15 — checagem de fatos: 1 confirmado (Open Connect dentro dos provedores e em pontos de troca), 0 corrigidos, 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §7 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §7 continuam valendo; +1 pergunta de interpretar a saída da IA (P16, → §7).
