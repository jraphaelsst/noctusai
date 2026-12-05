# Mapa de necessidades — aula por aula (v2.1)

> **v2.1, 2026-12-04: decisões aplicadas.** O dono delegou ("siga o caminho recomendado; avalio
> depois"). As decisões da §2 e as mudanças da §3 levam agora uma coluna **Status**:
> *aplicada por recomendação (dono avalia)* ou *não aplicada* (com o motivo). As tabelas por
> aula abaixo já usam a numeração da [`GRADE.md`](GRADE.md) v2 (105 aulas); a §2 e a §3
> citam a numeração v1, em que foram escritas (tabela de renumeração no histórico da GRADE).
> O plano de construção está em [`PLANO-DE-ARQUITETURA.md`](PLANO-DE-ARQUITETURA.md).

> v2, 2026-12-04. **Reavaliação depois de estudar o canal inteiro do Renato Augusto**
> (66 vídeos, cerca de 28 horas, com cadernos visuais de 31 deles). É o passo 3 da ordem
> do dono: (1) mapear as necessidades em esqueleto ✓ · (2) aprender todo o material do
> especialista ✓ · **(3) reavaliar o mapa e as decisões** ← este arquivo · (4) planejar a
> arquitetura · (5) construir os módulos 5–16 · (6) adaptar os módulos 0–4.
> Base: [`GRADE.md`](GRADE.md) v1 (102 aulas), [`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md),
> [`LINHA-DE-DESIGN.md`](LINHA-DE-DESIGN.md) §3 e `../../METODOLOGIA.md` §4 e §7.
>
> **Postura** (`../../METODOLOGIA.md` §4): o Renato é a primeira fonte, não uma fonte
> inquestionável. Onde a experiência dele vence o livro, adotamos. Onde ele simplifica ou
> existe alternativa melhor, ensinamos a versão precisa e dizemos por quê.
>
> **Repositório público.** Aqui só entram id do vídeo, timestamp e paráfrase nossa. Nenhuma
> citação, transcrição ou quadro. A análise completa (cobertura, divergências, flags de
> precisão, cadernos visuais) é material de estudo privado, fora do git.

## Legenda

- **Da prática (fonte):** onde o Renato cobre o assunto, como `APELIDO [mm:ss]` (tabela de
  apelidos abaixo). Sem material dele, a célula começa com `—` e diz o **tipo de fonte
  substituta**: livro, documentação oficial, RFC, artigo ou blog de engenharia público.
  `⚑` = o bloco "Da prática" dos módulos 1–4 que hoje é nosso e foi reavaliado.
  `⚠` = flag de precisão: ele simplifica e a aula ensina a versão precisa.
- **Já temos:** S1 = DDIA cap. 1 · S2 K1–K9 · S3-P1/P2 · I1-/I2-xx = insights · Gn = lacunas.
- **Cobertura** (do material dele): **forte** = dá o núcleo ou o "Da prática" inteiro ·
  **média** = um bloco bom · **leve** = um exemplo ou gancho · **—** = nada dele.
- **Prioridade** = quanto a aula depende de experiência de quem pratica (alta) ou só de
  livro (baixa). Não mudou de sentido desde o esqueleto.

### Apelidos dos vídeos

| Apelido | Id | Assunto (nossas palavras) | Apelido | Id | Assunto |
|---|---|---|---|---|---|
| SAGA | `wfcEM5GNOaE` | saga no checkout | ES | `jzMghF8n26E` | event sourcing |
| CQRS | `8Z8JAtEEan0` | CQRS a partir dos sintomas | DUAL | `voeWcHeYzLI` | dual write e outbox |
| EDA | `8xFBQc1A4B8` | arquitetura orientada a eventos | BUSCA | `UYOr-rpQs1I` | busca de texto no banco |
| PLACAR | `GwK9hxNS7l4` | placar ao vivo | TICKET | `3XSijmIZxXU` | venda de ingressos |
| SSE | `uiT4oK19hu4` | transportes de tempo real | YT | `JBivKeZVex0` | plataforma de vídeo |
| DRIVE | `qMPfjCH3qQU` | armazenamento de arquivos | URL | `m_anIoKW7Jg` | encurtador de URL |
| LB | `hhy6EDDjy-o` | balanceamento de carga | SHARD | `xJllDyCIyws` | sharding |
| BANCO | `bhw4-Kq_RPs` | escolher um banco, CAP | 1M | `9g7twJrXqoY` | do zero a um milhão |
| CACHE | `vRO0UfvsbDw` | cache-aside (laboratório) | SENHA | `VW2mywTTz80` | senhas no banco |
| FLOAT | `vFBUWtrzz48` | dinheiro e ponto flutuante | THERAC | `4WCYIdJxTQw` | acidente do Therac-25 |
| ARIANE | `fybymNqbzLg` | falha do Ariane 5 | COLAPSO | `oDXDYjksMds` | história da crise do software |
| PRAZO | `sspJOwT9_Mo` | estimativa de prazo | ESTUDO | `EaD3st7Sdus` | como estudar |
| SOLUC | `FfigYiI2fKc` | arquiteto de soluções | POS | `pEvc5sILvgo` | pós-graduação |
| 10ANOS | `TREjh6d5fLg` | lições de carreira | LIVROS | `7rRp9H3ynBY` | livros de arquitetura |
| DESTAQUE | `1HdiNu28djk` | destacar-se no mercado | IA | `Y4Tu8Sl0iK0` | carreira e IA |
| QA | `zKkMquLXioI` | perguntas e respostas | | | |
| DDIA | `i98cIh6x_CI` | resenha do DDIA | MICRO | `JXeJUfBCg4U` | armadilha dos microsserviços |
| DIP | `s8g32ePcPps` | inversão de dependência | PODRE | `S2mMFopw_ww` | código apodrecendo |
| YAGNI | `wjtfJ9c4KdM` | YAGNI | ARQ5 | `mKIltWid_L0` | caminho para arquiteto |
| PERFEITO | `yZRd_EWUs1g` | código perfeito | GO | `YzapWW6RK18` | linguagem Go |
| ADAPTER · FACADE · STATE · OBSERVER · PROXY · GETSET · DEMETER · ISP · LSP · OCP | `Fg1kEjaaBrs` · `4Aq9UHQ5f5Y` · `OrCgWzpNszk` · `mv9JxI85Ac8` · `el1MtIPXTqo` · `PXHqooNlkVM` · `KXaPJhG9yCk` · `jHbI9ej5O1Y` · `f6-5ANuTkys` · `T6pF7BfAPIo` | vídeos de padrões e SOLID, só como **ponte** de até 1 min | | | |

---

## Módulo 00 — Antes de começar

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 00.1 Como o curso funciona | níveis, teste, prova; **projeto-espinha** | IA [11:00–14:01] o valor sai da execução e vai para o julgamento; ESTUDO [16:30] um projeto que cresce com o aluno | mapa de metrô; o projeto-espinha ganhando uma estação por módulo | a própria escola | I1-02, I1-13, I2-79 | média | baixa |
| 00.2 Estudar sem travar | necessidade primeiro; pular e voltar; prática de recuperação; IA tutora | ESTUDO [07:31], [14:31–18:30], [23:01]; 10ANOS [12:30–16:30]; DESTAQUE [08:01], [16:00]; QA [01:31]; PERFEITO [02:01–03:00]; COLAPSO [24:30–28:31]. ⚠ pirâmide de aprendizagem e curva do "monte" não têm base: ensinar prática de recuperação e repetição espaçada | ciclo necessidade → fazer → quebrar → consertar → explicar | aluno com IA tutora | I1-01–I1-10, I1-92 | forte | alta |
| 00.3 Os papéis | dev × arq. software × arq. soluções; certificação (sidebar) | ARQ5 [00:30–02:31], [07:31–11:01]; SOLUC [01:30–09:30]; QA [13:31], [22:00]; POS [10:31–12:02]. ⚠ a porcentagem atribuída a soft skills é mito; LLD × HLD é convenção dele (em entrevista, LLD costuma ser design de classes) | o mesmo checkout em baixo e alto nível, lado a lado; checklist de fundamentos | e-commerce | S3-P2 §1; I2-01–I2-07; G23 | forte | alta |

## Módulo 0 — Como pensar em sistemas

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 0.1 O que é system design | 5 peças; falha, cresce, muda | DDIA (S2); COLAPSO [01:34–12:54] por que a disciplina existe | 5 peças montando o app; linha do tempo curta, 4 marcos escritos à mão | iFood | S1 "The frame"; S2 K1, K4, K8; I2-38 | média | média |
| 0.2 Sistema de dados | ciclo do dado; original × derivado | S2 K1, K9; ES [07:31–08:31] o saldo é reflexo do extrato | rio com afluentes; cartão de extrato em que o saldo é a soma das linhas | iFood · Instagram · extrato | S2 K1, K9; I2-30 | média | média |
| 0.3 Arquitetura é comportamento | crescer, falhar, pressão, evoluir | S2 K2; 1M (cada passo move o gargalo) | mesmo desenho, 4 situações; "arquitetura atual" com o gargalo mudando de peça | iFood domingo · Pix fora | S1 "Three concerns"; S2 K2; I2-06 | leve | média |
| 0.4 Trade-off | ganho × custo; a escolha depende do objetivo | IA [11:00–12:30]; PRAZO [17:01–19:00] triângulo de ferro; PERFEITO [03:30–05:01]; FLOAT [11:01] precisão × velocidade; SENHA (lentidão de propósito) | triângulo com os vértices que acendem e a qualidade no centro | Twitter · WhatsApp · hash de senha | S2 K6, K7; I2-47, I2-58 | forte | alta |
| 0.5 KISS e YAGNI | over-engineering; carga real; quando abstrair | YAGNI (inteiro); PERFEITO [05:30–06:30]; MICRO [06:31–07:31]; COLAPSO [13:54–19:00]; DRIVE [06:32]; EDA [39:00]. ⚠ YAGNI vale para capacidade especulativa, não para adiar refatoração | portão antes do muro; 8 conectores apagados e 1 aceso; régua over × under com o ponto marcado pela carga | clínica pequena (sim) · meios de pagamento no dia 1 | I1-56, I1-62, I1-63, I2-10, I2-31 | forte | alta |

## Módulo 1 — Computador e rede

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 1.1 Memória e processador | RAM × disco; ordens de grandeza; número em binário | CACHE [07:00] (escada a refazer); FLOAT [02:10–04:18] a fração que não cabe; ARIANE [09:50–10:12] inteiro de 16 bits; THERAC [26:04] contador de 8 bits. ⚠ Redis pela rede ≈ 0,1–0,5 ms, não 100 ns | escada de latências (tabela padrão); 16 caixas com o bit de sinal; contador 254, 255, **0** | Google Search · CSV (sim) | S3-P1 §2 #1–3; I1-17, I1-20 | média | baixa |
| 1.2 Processos e threads | processo, thread, limite de conexões | SSE [33:31–35:01] uma conexão compartilhada por processo, não uma por cliente | SO como porteiro; N requisições, 1 conexão | servidor local (sim) | S3-P1 §2 #2–4; I1-18, I1-21; G5 | leve | média |
| 1.3 Concorrência × paralelismo | alternar × simultâneo; laço de eventos | SENHA [22:06–26:32] paralelismo de GPU como arma do atacante. ⚠ a conta dele é ilustrativa, não medida | 1 cozinheiro × vários; fileira de núcleos testando senhas | WhatsApp · quebra de senha | S3-P1 §3 #8c; I1-22 | leve | média |
| 1.4 Cliente e servidor | papéis; não confiar no cliente | — docs: MDN (modelo cliente-servidor) + OWASP; ponte DRIVE [10:30–11:30] (o dono vem do token, não do corpo) | caminho da curtida | Instagram | S3-P1 §2 #11; I1-26 | leve | média |
| 1.5 IP, DNS, TCP, UDP | endereço, DNS, TCP × UDP, QUIC | LB [13:30–16:01] camadas 4 e 7 aplicadas ao balanceador. ⚠ TLS fica acima do TCP | envelope, lista telefônica; bolo de camadas com só L4 e L7 acesas | youtube.com · chamada · jogo online | S3-P1 §2 #11; I1-31, I1-33, I1-45 | leve | baixa |
| 1.6 HTTP: ler uma requisição e uma resposta | métodos, status, cabeçalhos, cache | URL [06:01–07:31], [44:30–47:00] 201, 301 × 302, Location; SSE [09:00–11:00] stream e 101; YT [11:15–15:15], DRIVE [13:30–16:31] 413, 408, 504. ⚠ 302 vence por controle e medição; `Cache-Control` ajusta; 307/308 existem | duas sequências 301 × 302 lado a lado; cartão com o trio 413/408/504 | encurtador · upload grande | S3-P1 §2 #13; I1-32, I1-39, I1-110 | média | média |
| 1.7 Latência é física | ida e volta; banda ≠ latência | ⚑ EDA [06:30–07:31] latência somada de uma cadeia síncrona; TICKET [45:31] quem está perto do servidor chega antes | cadeia de chamadas com o relógio somando; mapa com a distância | marketplace com nota fiscal · fila de ingressos · Netflix no Brasil | S1 "Describing performance"; I1-20 | média | média |

## Módulo 2 — APIs

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 2.1 API como contrato | fronteira; comportamento visível | ⚑ EDA [15:30–17:31] um serviço que conhece três contratos e quebra quando um muda; SAGA [25:30] | porta com contrato; um endpoint muda e três chamadores ficam em alerta | marketplace · Stripe / Mercado Pago (fecho) | S3-P1 §2 #13; G1 | leve | média |
| 2.2 REST na prática | recursos, métodos, status, HATEOAS | URL [06:01–07:31]; TICKET [12:31–14:00]; DRIVE [09:30–11:30] (cartões de endpoint) | substantivos × verbos | encurtador · ingressos · clone de Twitter | I1-39, I1-40, I1-111 | leve | média |
| 2.3 Paginação | limite; offset × cursor | ⚑ fica o nosso; DRIVE [38:00–40:00] como 2º exemplo: sincronizar por horário do cliente perde mudanças, cursor emitido pelo servidor não | lista cortada em páginas; dois relógios discordando × log numerado | Instagram · Mercado Livre · sincronização de arquivos | I1-41, I1-42 | leve | média |
| 2.4 Versionamento | compatível × incompatível; v1 ao lado de v2 | ⚑ fica o nosso — docs: versionamento da API do Stripe; ponte opcional GO [05:30] (promessa de compatibilidade da linha 1.x, na versão precisa) | v1 e v2 lado a lado | Stripe | I1-43 | — | média |
| 2.5 REST, gRPC, GraphQL | estilo pelo problema | — docs: gRPC, especificação GraphQL, APIs REST e GraphQL do GitHub | 3 jeitos de pedir | GitHub | I1-44 | — | média |

## Módulo 3 — Dados básicos

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 3.1 Onde mora o estado | guardado, calculado, temporário | ES [07:31–08:31] estado derivado; cópias que sobrevivem ao original: exemplo genérico nosso (mensagem de chat apagada que fica na notificação, no índice de busca e no backup) | "se sumir, o que se perde?"; apagar a fonte e o rastro tracejado ficar | carrinho do Mercado Livre · mensagem de chat apagada | S1 "The frame"; I1-78, I1-79 | leve | média |
| 3.2 Relacional e SQL | chaves, cardinalidade, JOIN; tipo de coluna | FLOAT (inteiro) dinheiro como coluna; ES [10:00–11:01]. ⚠ decimal é inteiro + escala, não texto; float64 e int64 têm 8 bytes; faltam arredondamento, moeda junto, nunca o tipo `money` | tabelas ligadas; R$ 10,99 → 1099 centavos | pedidos do iFood · carteira | S3-P1 §2 #9; I1-28, I1-46, I1-47 | média | média |
| 3.3 Transações e ACID | commit/rollback; cada letra; onde a transação acaba | ⚑ SAGA [01:30–03:30] o checkout do monólito numa transação só; DUAL [11:01–13:01] o broker fica fora da transação | caixa com 4 cartões; uma caixa com três gavetas e a moldura da transação parando na borda do banco | Pix · checkout | I1-23, I1-48; S3-P2 §8 | média | média |
| 3.4 Índices | árvore B; índice invertido; custo na escrita | ⚑ BUSCA [08:31], [19:01], [26:31–28:30] EXPLAIN ao vivo, de 139 ms para 0,3 ms; CQRS [10:01–11:30] cada índice encarece a escrita. ⚠ a varredura cresce linear; só o `%` inicial derruba a árvore B | índice de livro; índice invertido com duas linhas acendendo; cartão de escrita ganhando o halo de custo | busca por @ · busca de produto | S3-P1 §3 #8d; I1-52 | forte | média |
| 3.5 N+1 | consultas crescendo com a lista | — docs: ORMs (Django, SQLAlchemy, Prisma) + log de consultas | log de consultas crescendo | clone de Instagram | I1-24, I1-53 | — | média |

## Módulo 4 — Segurança básica

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 4.1 Autenticação × autorização | 401 × 403; BOLA | ⚑ DRIVE [10:30–11:30] o dono vem do token verificado (a checagem de dono é nossa); QA [19:02] abertura: segurança de quem constrói ≠ ofensiva. ⚠ JWT é assinado, não cifrado | crachá × chave | Google Drive | S3-P1 §2 #12; I1-36 | leve | média |
| 4.2 HTTPS e TLS | sigilo, integridade, identidade | ⚑ fica o nosso — RFC 8446 (TLS 1.3); fecho de 30 s com exemplo genérico nosso (notebook ou servidor com disco cifrado): cifra só protege com a chave fora da memória | envelope × postal; servidor desligado × rodando | app de banco · notebook ou servidor com disco cifrado | I1-34 | leve | baixa |
| 4.3 Senhas, sessões, tokens | escada de ataque; Argon2id; sessão × JWT; OAuth | SENHA (inteiro); SSE [35:31] token na URL como anti-exemplo. ⚠ bcrypt ainda aceitável; pepper como HMAC num cofre; tabela de consulta ≠ rainbow table | a mesma tabela mudando uma coluna por quadro; strings bcrypt/Argon2id anotadas por partes | base vazada com MD5 (sem marca) · "Entrar com Google" | I1-35 | forte | média |
| 4.4 CORS | origem; preflight; protege o usuário | — docs: MDN (CORS) + Fetch Standard (WHATWG) | porteiro do navegador | front do clone | I1-37, I1-111, I2-69 | — | média |

## Módulo 5 — Requisitos e estimativas

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 5.1 Perguntas primeiro | clarificar; "o que este problema testa?" | URL [11:01] em entrevista, pergunte só o que falta; DRIVE [42:30] descobrir o foco do desafio | checklist antes do quadro | Uber · armazenamento de arquivos | S2 K4; I2-71, I2-74; G22 | média | alta |
| 5.2 RF × RNF | o que faz × como se comporta | SOLUC [06:01–09:01], [23:01–24:01]; YT [01:31]; TICKET [01:00–06:00] | duas colunas | Uber · ingressos | S1 "Requirements vocabulary"; I2-01 | média | média |
| 5.3 Escalar o quê? | parâmetros de carga | CQRS [03:00–07:31] assimetria de volume e de custo | 4 mostradores | Twitter · WhatsApp · YouTube | S1 "Describing load"; S2 K3 | leve | média |
| 5.4 Capacity planning | RPS, utilização, saturação, instâncias; amplificação | EDA [11:31–12:30] um clique vira cinco chamadas; TICKET [47:00] taxa de admissão (cálculo nosso) | copo enchendo; contadores nas linhas multiplicando | checkout Black Friday · marketplace | S3-P2 §3 #1; I2-41–I2-44 | média | alta |
| 5.5 Guardanapo | contas rápidas; fator de pico; tráfego de fundo | URL [12:01–20:01] estimativa completa; DRIVE [05:01–06:01]; YT [04:01–05:00]; PRAZO como contraste. ⚠ estimar pela média com fator de pico; contar tráfego de fundo; capacidade ≠ prazo | guardanapo: por dia → por segundo → × leitura → × retenção → × pico | YouTube · encurtador · armazenamento de arquivos | S3-P2 §4; I2-74 | forte | alta |
| 5.6 Leitura × escrita | fan-out; celebridades | CQRS [03:00–07:31]; URL [09:32] 10:1; TICKET 100:1. ⚠ a maioria dos sistemas para usuário é de leitura pesada | carteiro × correio; altura do cartão = custo | Twitter · encurtador | S1 "Describing load"; S2 K3 | média | média |
| 5.7 Custo é requisito | nuvem × próprio; elástico × fixo; gerenciado × próprio | SOLUC [24:30]; YT [45:01], [47:31]; ARQ5 [06:31] | duas curvas de custo | startup (sim) · vídeo com CDN | I1-90, I2-45; G3, G16 | leve | alta |

## Módulo 6 — Desempenho

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 6.1 Throughput × latência | vazão × demora; taxa de erro | EDA [31:00–31:31] vazão por consumidor | estrada: faixas × velocidade | Pix | S1; S2 K5; I2-43 | leve | baixa |
| 6.2 Percentis | p50/p95/p99; cauda | — livro: DDIA cap. 1; Google SRE book (monitoramento); artigo "The Tail at Scale" (Dean e Barroso, 2013) | histograma com cauda | app do iFood | S1; S2 K5 | — | média |
| 6.3 Gargalos | recurso que satura primeiro | 1M [12:30]; CQRS [07:31]; CACHE [03:30–05:00]; SHARD [01:00–03:00] | ampulheta; halo de gargalo descendo de peça a cada passo | clone sob carga · busca com LIKE multiplicada | S3-P2 §3 #1–2; I2-44, I2-48 | forte | alta |
| 6.4 Vertical × horizontal | vertical primeiro; horizontal como complemento | LB [05:32], [28:30]; CQRS [08:00–09:30]; MICRO [02:31]; ARQ5 [04:10] | servidor que engorda com CPU/RAM escritos; multidão crescendo até o servidor saturar e virar três | Instagram | S1 "Coping with load"; I2-48 | forte | média |
| 6.5 Balanceador e stateless | distribuir; estado fora; algoritmos | LB (inteiro); 1M [08:01–11:31]. ⚠ sticky é ponte de legado; L4 balanceia por conexão; o balanceador também é ponto único | recepcionista; molde fixo com cinco algoritmos; ponto que sempre vai ao mesmo nó | app com várias instâncias | S3-P2 §3 #2; I2-46 | forte | média |
| 6.6 Cache | cache-aside; despejo × escrita × invalidação; avalanche | CACHE (inteiro, vira o laboratório); TICKET [19:30–21:01]; URL [43:00]; ponte PROXY [08:00–17:01]. ⚠ LRU é despejo, não invalidação; apagar depois do commit; trava de voo único | fluxo 1-2-3 miss/hit; dado velho em alerta com o anel de TTL | perfil de celebridade · vitrine de e-commerce | S3-P1 §3 #8; I1-78, I1-79 | forte | alta |
| 6.7 CDN | borda; estáticos | YT [45:01–46:30]; docs: RFC 9111 (cache HTTP) + docs públicas de CDN | pontos de borda; 1ª requisição miss, a próxima hit | Netflix / YouTube | S3-P1 §3 #8e; I1-85 | leve | baixa |
| 6.8 Trabalho assíncrono | fila, worker, 202; quem consome é idempotente | 1M [33:00–35:31]; EDA [31:00–31:31] fila como amortecedor; YT [33:02]; ponte ISP [07:31] | espera × recibo; mensagens empilhando na fila com o consumidor lento | e-mail de pedido · relatório PDF · transcodificação | S3-P1 §3 #8b; I1-80–I1-84 | média | alta |
| 6.9 Anti-padrões | Busy DB, No Caching, Chatty I/O, Retry Storm… | CACHE (No Caching); CQRS [12:01–13:02] (Busy Database); EDA [08:30–09:01] (cascata); SSE [17:01] polling sem querer, [34:00] conexão por requisição; docs: catálogo de anti-padrões do Azure Architecture Center | uma cena por anti-padrão | painel lento (sim) · relatório de BI | S3-P2 §3 #2; I2-49, I2-50; G17 | média | alta |

## Módulo 7 — Confiabilidade e operação

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 7.1 Falha × defeito | hardware, software, humano | THERAC (inteiro); ARIANE (inteiro); FLOAT [06:02–07:30]. ⚠ números refeitos das investigações públicas (Therac: 6 acidentes, 3 mortes; Patriot: ponto fixo de 24 bits; Ariane: política de exceção + interface) | defeito → erro → falha em três quadros | Therac-25 · Ariane 5 · Patriot | S1 "Reliability" | forte | média |
| 7.2 Redundância e failover | réplica promovida; geográfica; modo comum | 1M [24:31], [29:00–31:30]; PLACAR [20:31]; LB [04:02]; ARIANE (modo comum vem do relatório oficial, não dele). ⚠ failover entre data centers é por DNS/GSLB; primária exige promoção | duas regiões, uma apagada; duas caixas idênticas caindo juntas | réplica no clone · Ariane 5 | S3-P2 §3 #4; I2-63, I2-65 | média | alta |
| 7.3 Noves e SLA | % em minutos; SLO | SOLUC [23:01–24:01] cláusula de 99,5%. ⚠ 99,5% dá 7 min 12 s por dia (o mensal dele está certo) | tabela de noves | página de status · contrato com SLA | S3-P2 §3 #4, §8; I2-61 | média | média |
| 7.4 Degradação, retry, disjuntor | backoff com jitter; circuit breaker; cascata | EDA [08:30–10:31] cascata de timeouts (abertura); livro: Google SRE book cap. 22; Nygard, *Release It!*; docs: AWS Builders' Library (timeouts, retries e backoff com jitter) | disjuntor de casa; ✗ pulando para trás na cadeia | Netflix · marketplace com nota fiscal | S3-P2 §3 #2, #4; I2-66; G18 | leve | alta |
| 7.5 Idempotência *(era 12.3)* | chave de idempotência; consumidor idempotente | — direto. Ganchos: ponte ISP [07:31] (webhook de pagamento que chega duas vezes); os furos em DUAL, PLACAR e SAGA viram exemplos; docs: requisições idempotentes do Stripe; RFC 9110 §9.2.2; rascunho IETF do cabeçalho `Idempotency-Key` | botão "pagar" 3× | Stripe · webhook do Pix | S3-P2 §3 #3; I2-59 | leve | alta |
| 7.6 Observabilidade | logs, métricas, tracing | EDA [32:00–33:00] profundidade de fila; correlação por horário só dentro de um servidor (exemplo genérico nosso); THERAC [10:24] mensagem críptica; DUAL [15:00]. ⚠ em arquitetura de eventos rastrear fica mais difícil | trace como linha do tempo com etiquetas de horário; mensagem críptica × mensagem com causa e ação | clone · Therac-25 | S3-P2 §3 #4; I2-68; G19 | média | alta |
| 7.7 Deploy sem parar | CI/CD, canário, rollback | — livro: Google SRE book (engenharia de release); *Accelerate* (métricas DORA); docs: rollout do Kubernetes | trocar pneu andando | lançamento gradual | S3-P1 §3 #10; I1-88, I1-93, I2-64; G4 | — | alta |
| 7.8 Chaos engineering | quebrar de propósito | ESTUDO [17:31]; LIVROS [19:01–19:30]; docs: *Principles of Chaos Engineering* + blog de engenharia da Netflix | macaco desligando servidores | Chaos Monkey | S1 "Reliability"; I2-67 | leve | média |

## Módulo 8 — Modelos de dados

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 8.1 Relacional × documento | localidade; joins; esquema; JSONB | ES [10:00–11:01]; SOLUC [15:30]. ⚠ frequência de acesso não é motivo para documento; JSONB é o meio-termo | ficha única × tabelas | LinkedIn · catálogo com atributos variados | I1-50, I2-36 | leve | média |
| 8.2 Chave-valor, wide-column, grafos e busca | problema de cada tipo; escada da busca | BUSCA (núcleo); TICKET [24:30–32:31]; CQRS [17:00–18:00]; ES [32:31]; SOLUC [15:01–16:30]. ⚠ Cassandra é wide-column, não colunar analítico | grade de tipos com as peças; escada LIKE → FTS → motor como projeção | sessão · PYMK · busca de produto · ingressos | S3-P1 §3 #1; I1-50; G10 | forte | média |
| 8.3 Dados no disco | log, árvore B × LSM | — livro: DDIA cap. 3; docs: Postgres (B-tree, WAL) e RocksDB (LSM); artigo de O'Neil et al. (1996) | caderno × fichário | métricas (sim) | — (S2 só nomeia) | — | baixa |
| 8.4 OLTP × análise | operacional × analítico | CQRS [12:01–13:02] painel de BI que derruba o banco | caixa × contador; cronômetro de alerta sobre o banco | iFood · relatório gerencial | S2 K9 | média | média |
| 8.5 Escolher um banco | acesso, consistência, operação; PACELC da configuração | BANCO (núcleo); DRIVE [06:01–09:00]; YT e URL como contraexemplo; BUSCA [32:31–34:30]. ⚠ rótulo CAP descreve configuração, não produto; decide-se por números | árvore de decisão com um eixo PACELC | armazenamento de arquivos · YouTube · encurtador | I2-33, I2-36, I2-56 | forte | alta |

## Módulo 9 — Evolução

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 9.1 Manutenibilidade | operar, simplificar, evoluir | PODRE; DIP [03:01] | quadro de luz bagunçado; quatro sintomas como checklist | sistema interno (sim) | S1 "Maintainability"; I1-57 | média | média |
| 9.2 Formatos e compatibilidade | compat. para trás/frente; faixas de valor | ARIANE [38:00–39:01] componente velho, faixa de entrada nova | duas versões convivendo; o mesmo componente recebendo um número que não cabe | app antigo × API nova · Ariane 5 | I1-38, I1-43 | média | média |
| 9.3 Dívida e legado | dívida intencional × apodrecimento | PODRE (núcleo); 10ANOS [06:30]; PRAZO; ARIANE [13:31–14:30]; COLAPSO. ⚠ reuso por biblioteca antes de serviço; técnicas com nome (caracterização, seams, strangler) | juros compostos; duas curvas cruzando | banco antigo + app novo | S3-P1 §3 #7; I1-71–I1-73; G9 | forte | alta |
| 9.4 Monólito → microsserviços | modular primeiro; extrair | MICRO (núcleo); EDA [15:00], [36:00], [40:01]; PODRE [09:00]; SHARD [40:30]. ⚠ o caso Prime Video foi um componente; o mesmo artefato escala por papel | jornada com obstáculos; três colunas monólito / modular / distribuído | Shopify · Prime Video (versão precisa) · Netflix | S3-P2 §2 #3–4; I2-31–I2-35; G14 | forte | alta |

## Módulo 10 — Domínio e fronteiras

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 10.1 Subdomínios | core, suporte, genérico | MICRO [09:00–11:31]; POS [15:00] churn como sinal; livro: Khononov, *Learning Domain-Driven Design* | ilhas de tamanhos diferentes | iFood | S3-P2 §2 #1; I2-10–I2-12 | leve | alta |
| 10.2 Bounded contexts | mesma palavra, sentidos diferentes | MICRO [05:06–05:12], [09:00]; ponte GETSET [13:00]; livro: Khononov | "pedido" em 3 salas; serviço = fronteira de time | iFood | I2-13; G11 | leve | alta |
| 10.3 Event Storming | eventos, comandos, políticas | EDA [37:30–40:30] por que precisa; QA [24:31]; livro: Brandolini, *Introducing EventStorming* | parede de post-its | delivery (sim) | S3-P2 §2 #1a; I2-15, I2-16, I2-19; G12 | leve | alta |
| 10.4 Context map e ACL | relações; anticorrupção | DIP [08:00–15:00]; ponte ADAPTER [12:30] (adaptador × ACL); livro: Khononov, Evans | tradutor na fronteira | gateway de pagamento | I2-14, I2-20 | leve | alta |
| 10.5 Limpa e hexagonal | dependência para dentro; porta do núcleo | DIP (núcleo); MICRO [14:00–15:00]; pontes ADAPTER, FACADE, GETSET, DEMETER, LSP. ⚠ a porta pertence ao núcleo; `Protocol` + fábrica bastam | tomada "pagamento" com adaptadores diferentes; hexágono | troca de gateway de pagamento (principal) · banco trocável (2º) | S3-P2 §2 #2; I2-24–I2-29; G13 | forte | média |

## Módulo 11 — Replicação e particionamento

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 11.1 Por que distribuir | a escada antes de distribuir | SHARD [04:02–07:01] (sem números: completar com DDIA cap. 5–6 e blogs públicos de engenharia) | máquina maior → índice → cache → réplicas → só então partição | Instagram | I2-48, I2-51 | média | alta |
| 11.2 Réplicas e atraso | primária + réplicas; leitura de decisão × de exibição | CQRS [13:30–16:31]; BANCO [09:31–12:00]; 1M [14:00–18:32]; SHARD [05:01]. ⚠ primária/réplica; atraso normal é de ms a s; réplica escala leitura | primária com réplicas e o cronômetro do atraso | perfil do Instagram | S3-P2 §3 #2; I2-52, I2-54 | forte | média |
| 11.3 Síncrona × assíncrona | durabilidade × latência | BANCO [13:01–15:00]. ⚠ síncrona para uma réplica ou quórum, nunca para todas | carta registrada × simples; o ponto esperando o ✓ × voltando logo | banco × curtidas | I2-55 | média | baixa |
| 11.4 Multi-líder e quórum | conflitos; quórum ajustável | BANCO [28:00–37:31] quórum; multi-líder: livro DDIA cap. 5. ⚠ RF=3 e QUORUM=2; R + W > RF não dá linearizabilidade | votação; régua A ↔ C com ONE / QUORUM / ALL | Google Docs · banco wide-column | — (S2 só nomeia) | média | baixa |
| 11.5 Sharding | chave de partição; faixa × hash | SHARD [14:00–29:31]; PLACAR [29:01–34:30]; URL [15:30]. ⚠ faixa é comum (partição por tempo); módulo é resto da divisão; aumentar partições quebra a ordem por chave | tabela que se parte com as linhas visíveis; `hash(id) % N` como máquina | Discord · SaaS multi-tenant (tenant como chave) | I2-51 | forte | média |
| 11.6 Hot spots | chave quente; rebalancear | SHARD [15:30–18:01], [30:31]. ⚠ consistent hashing não é como todo NoSQL faz; sufixo aleatório na chave quente | partição mais nova acesa; mod 3 → mod 5 × anel | celebridade (genérica) · Black Friday | S1 (de passagem) | média | média |

## Módulo 12 — Consistência e transações

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 12.1 Race conditions | atualização perdida; escrita atômica; travas | THERAC [20:01–23:01] (abertura); TICKET [11:01], [36:31–42:00]; URL [42:00]; ponte STATE [09:31–10:30]. ⚠ quem impede a venda dupla é isolamento + restrição ou escrita atômica, não o "C" | linha do tempo com dois dedos e a janela em alerta; painel "pedido × aplicado" | Therac-25 · Sympla | — (I1-22 só a base) | forte | alta |
| 12.2 Isolamento | níveis e anomalias | — livro: DDIA cap. 7; docs: Postgres (Transaction Isolation); artigo de Berenson et al. (1995); gancho nosso no TICKET [11:01] | escada de níveis com a anomalia que cada um bloqueia | carteira (sim) · plantão médico (write skew) | — | — | média |
| 12.3 O que dá errado | rede, relógios, pausas, processo que morre | DUAL [07:00–13:01] processo que morre entre dois efeitos; DRIVE [38:30] relógio do cliente; URL [42:00] failover que reemite IDs; livro: DDIA cap. 8 | relógios descompassados; queda na linha do COMMIT | sincronização de arquivos · gerador de IDs | — | média | média |
| 12.4 Consistência por dado | forte, fraca, eventual; decisão × exibição | ES [24:30–26:00] o Pix gasto duas vezes; BANCO [18:30–21:00], [40:01]; CQRS [27:31–28:30]; CACHE [28:30] | vitrine × saldo; o Pix duplo em alerta | e-commerce × saldo | S3-P2 §3 #3; I2-52, I2-53 | forte | alta |
| 12.5 CAP e PACELC | versão precisa; classificar configurações | BANCO [16:00–17:31] (arco narrativo). ⚠ CAP só morde **durante** uma partição; "CA" não é escolha distribuída; Spanner é CP; prova de 2002; PACELC é framework | árvore "partição? A ou C : L ou C" sobre uma configuração | WhatsApp sem rede · saldo bancário | S3-P2 §8; I2-57 | média | média |
| 12.6 ACID × BASE | o que cada um promete | SAGA [01:30–03:30] | balança | curtidas × transferência | I1-23, I2-60 | leve | baixa |
| 12.7 Dual write e outbox *(nova, G2)* | escrever em dois lugares; processo que morre entre dois efeitos; outbox; relay; consumidor idempotente; CDC como degrau de escala | DUAL (núcleo) [07:00–13:01], [15:00], [17:30], [20:31–22:00]. ⚠ pelo menos uma vez, nunca exatamente uma: consumidor idempotente; id serial não dá ordem global (ordem por chave); vários relays com `FOR UPDATE SKIP LOCKED`; outbox genérica, sem FK; 2PC é a alternativa rejeitada | P3 (quatro destinos do dual write); P20 (moldura de transação com a outbox dentro e o broker fora) | checkout publicando "pedido criado" | S3-P2 §2 #5; I2-17 | forte | alta |
| 12.8 Saga: compensar, pivô e reexecutar | compensável, pivô, reexecutável | SAGA (núcleo); DUAL (outbox, vista na 12.7); SHARD [34:30–37:02]; IA [07:01–08:00]. ⚠ passos idempotentes; estado "pendente"; orquestração × coreografia são dois eixos; 2PC existe e é a alternativa rejeitada | linha T1…T5 com o pivô aceso, desfazer à esquerda, retry à direita | checkout de e-commerce | S3-P2 §2 #4; I2-05 | forte | alta |
| 12.9 Raft | líder, maioria, log | — (BANCO [39:00] só aponta uma animação externa). Artigo de Ongaro e Ousterhout (2014); raft.github.io; DDIA cap. 9; docs do etcd | eleição de 3 nós | etcd no Kubernetes | — (S2 só nomeia) | — | baixa |

## Módulo 13 — Dados derivados

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 13.1 Original × derivado | fonte da verdade; projeções; CDC | CQRS [21:30–24:30]; ES [32:31]; PLACAR [37:00]; ponte OCP [14:31] | fonte em tinta, derivado tracejado; LOCAL × REMOTO; WAL → CDC → busca | pedido × relatório · sincronização de arquivos | S2 K9 | forte | média |
| 13.2 Fila × log | apagar × reter e reler; entrega pelo menos uma vez | PLACAR [22:00–28:58]; EDA [20:31]. ⚠ grupo de consumidores distribui trabalho, não deduplica; SQS × SNS é topologia | esteira × livro-razão; fileira de offsets com o ponteiro voltando ao 0 | e-mails × histórico · placar | I1-83, I1-84 | média | alta |
| 13.3 Lote | processar depois, em volume | — livro: DDIA cap. 10; artigo MapReduce (Dean e Ghemawat, 2004); docs do Spark | caminhão | Retrospectiva do Spotify · fechamento mensal (sim) | — (S2 só nomeia) | — | baixa |
| 13.4 Fluxo | tempo real; janelas | PLACAR (consumo do log em tempo real, sem janelas); livro: DDIA cap. 11; artigo *The Dataflow Model* (Akidau et al., 2015); docs Flink / Kafka Streams | esteira contínua cortada em janelas | antifraude · posição do entregador | — (S2 só nomeia) | leve | média |
| 13.5 Orientada a eventos | pub/sub; evento gatilho; custo | EDA (núcleo); SAGA [17:30–24:30]; DUAL; ponte OBSERVER [01:01–03:31]. ⚠ EDA ≠ microsserviços com Kafka; cria duplicata, ordem, DLQ, versão de esquema | espaguete → estrela, posições fixas | marketplace: "pedido criado" → "nota emitida" → entrega | S3-P2 §2 #5; I2-16–I2-18 | forte | alta |
| 13.6 CQRS: a escada *(G3)* | modelos separados → tabelas/visões de leitura no mesmo banco → loja de leitura por CDC | CQRS (núcleo) [03:00–07:31], [13:30–16:31], [19:31–24:30]. ⚠ CQRS exige só modelos separados; réplica não é CQRS; o desenho dele (dois serviços, dois bancos, CDC) é o último degrau | P19 (escada); duas raias escrita/leitura; P2 (halo no banco de escrita) | página de produto · painel de BI | S3-P2 §2 #5, §8; I2-54 | forte | alta |
| 13.7 Event sourcing: quando paga *(G3)* | histórico como eventos; projeção; snapshot; concorrência otimista; custo | ES (núcleo); PLACAR [23:01] replay. ⚠ snapshot é da aplicação; replay não reescreve o passado (evento corretivo); validar comando exige append com versão esperada; ES e CQRS são independentes | P12 (fileira de slots + projeção + snapshot); escada tabela de histórico → log de transições → event store | extrato bancário | S3-P2 §8; I2-21, I2-58 | forte | alta |

## Módulo 14 — Nuvem, custo e segurança

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 14.1 Mapa da nuvem | conceito primeiro; equivalências | YT [47:31]; SOLUC [20:01] (rótulos AWS como padrão) | caixas viram serviços; tabela AWS / GCP / Azure | clone na nuvem | S3-P1 §3 #9; I1-90–I1-92; G3 | leve | alta |
| 14.2 Auto-scaling | mínimo, pico, margem; atraso | EDA [12:30–15:00] o atraso do auto-scaling; 1M [26:31–28:01] | sanfona entre mínimo e máximo | Black Friday | I2-45; G16 | média | alta |
| 14.3 Serverless | funções sob demanda | YT [39:30] função como callback; docs: AWS Lambda (limites, cold start) | luz com sensor | miniatura de foto (sim) · callback de transcodificação | S3-P2 §2 #6; G21 | leve | média |
| 14.4 Segurança de infra | rede privada, WAF, DDoS, cifra em repouso, minimização | TICKET [45:01–47:31] sala de espera × robôs; cópias derivadas e minimização: exemplo genérico nosso (conta excluída que segue em backup, logs, cache, índice e exportação); LB [06:31] rede privada; SENHA [35:02] segredo fora do banco. ⚠ minimização = coletar só o necessário (LGPD art. 6º, III). DDoS sem fonte dele: docs públicas de mitigação (Cloudflare, AWS Shield) | castelo com muralhas; IP público só no balanceador | sala de espera · ataque DDoS público | S3-P2 §3 #5; I2-69; G20 | média | alta |
| 14.5 Microsserviços na prática | gateway, descoberta, comunicação | SAGA [04:01]; MICRO [03:48–06:31]; TICKET [15:01] | portaria + lista telefônica; inventário de custo das peças | Uber / Netflix | S3-P2 §2 #4; I2-34–I2-40; G15 | média | alta |

## Módulo 15 — Projetos de ponta a ponta

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 15.1 Roteiro da entrevista | etapas, rubrica; laço ingênuo → problemas → correção | YT [01:31–11:31], DRIVE, URL (o roteiro, igual nos três); DRIVE [42:30]; PLACAR [00:31], [16:01] | trilho de etapas; lista de problemas do desenho ingênuo | qualquer app | S3-P2 §4; I2-73–I2-77; G22 | forte | alta |
| 15.2 Encurtador de URL | IDs, leitura pesada, cache, 301 × 302 | URL (inteiro). ⚠ aleatório + insert condicional dá ~1,1 tentativa; Hashids ofusca, não protege; contador em cache pode repetir no failover | tabela 62ⁿ; contador → conversor base62; 301 × 302 | Bitly | — | forte | média |
| 15.3 Feed | fan-out híbrido | PLACAR [45:00]; SHARD [32:31]; livro: DDIA cap. 1; palestra pública sobre timelines do Twitter (2013); Alex Xu, *System Design Interview* vol. 1 | fan-out na escrita × na leitura; celebridade no caminho híbrido | Twitter · Instagram | S1 "Describing load"; S2 K3 | leve | alta |
| 15.4a Tempo real por difusão: placar ao vivo *(G1)* | servidor → cliente; escada polling → long polling → SSE → WebSocket; Pub/Sub; conexões por nó | PLACAR (núcleo); SSE (núcleo). ⚠ long polling é legítimo; Pub/Sub perde mensagem no reconectar (serve porque cada mensagem é o estado completo); `id:` + `Last-Event-ID` + heartbeat; nunca token na URL; conexões por nó contadas | P13 (quatro transportes nas mesmas linhas de vida, P3); P12 | placar ao vivo | — | forte | alta |
| 15.4b Chat *(G1)* | bidirecional; confirmação de entrega; ordem por conversa; histórico; presença | — dele (só o transporte, via 15.4a). RFC 6455 (WebSocket); MDN (SSE); blog público de engenharia do Discord (armazenamento de mensagens); Alex Xu vol. 1. ⚠ enviar por POST e receber por SSE é válido; log/Streams no lugar de Pub/Sub | linhas de vida com tiques de entrega | WhatsApp · Discord | — | leve | alta |
| 15.5 Checkout Black Friday | capacidade + fila + idempotência + saga | EDA [11:31]; 1M [35:01]; SAGA (pivô no checkout) | fila de entrada | Mercado Livre | I1-81, I2-42, I2-59 | média | alta |
| 15.6 Ingressos | reserva em duas camadas; sala de espera | TICKET (inteiro); SOLUC [07:31–08:31]. ⚠ `SET NX PX` + liberar conferindo o dono; corrida TTL × pagamento pede escrita condicional + estorno; Sentinel ≠ Cluster | mapa de assentos com anel de 7 min; sala de espera admitindo lotes | Sympla (app) · estrutura do caso de grandes shows | — | forte | alta |
| 15.7 Vídeo | upload × reprodução; multipart; ABR; CDN; banda | YT (inteiro); DRIVE (multipart, retomada). ⚠ parte ≥ tamanho ÷ 10.000; o cliente fecha o multipart; banda ≈ 5 Tbps (hipótese nossa) | arquivo inteiro numa seta com ✗; partes numeradas direto ao armazenamento; escada de resoluções | YouTube · armazenamento de arquivos (exercício) | S3-P2 §4; I2-74 | forte | alta |
| 15.8 Rate limiter | balde de fichas, janela deslizante; 429 | — (TICKET [15:01] e LB [24:00] só citam limite no gateway). RFC 6585 (429); RFC 9110 (`Retry-After`); rascunho IETF dos cabeçalhos RateLimit; docs de limite da API do GitHub; blogs públicos de engenharia do Stripe e da Cloudflare | balde de fichas | API do GitHub | — | — | média |

## Módulo 16 — Projeto final

| Aula | Conceito | Da prática (fonte) | Visual | Exemplo real | Já temos | Cobertura | Prioridade |
|---|---|---|---|---|---|---|---|
| 16.1 ADR | contexto, opções, custo, dívida | ARIANE [13:31–14:30] decisão sem justificativa; PRAZO [17:01–19:00] qual vértice cedeu; PODRE [09:32]; ARQ5 [10:31]; artigo de Nygard (2011) sobre ADR | ficha de ADR; o ADR que faltou | decisão do projeto-espinha | S2; I1-72, I2-03 | média | média |
| 16.2 Projeto final | redesenho completo | ESTUDO [14:31–18:30] o projeto-espinha | desenho em camadas | projeto-espinha do aluno | I2-03, I2-71, I2-76 | leve | alta |

---

## 1 · Lacunas e plano de fonte substituta

**Antes:** 12 aulas sem cobertura. **Depois do Renato:** 4 preenchidas (15.6, 12.1, 15.2, 11.4
em quórum), 3 parciais (15.4 só difusão, 12.4, 13.4) e **5 vazias**. Das 102 aulas, 90 têm
material dele (29 fortes, 33 médias, 28 leves).

### Vazias (nada dele): fonte substituta

| Aula | Prioridade | Fonte substituta | Caso real ou simulado | Gancho do Renato |
|---|---|---|---|---|
| 15.8 Rate limiter | média | RFC 6585 (429) + RFC 9110 (`Retry-After`); rascunho IETF dos cabeçalhos RateLimit; docs de limite da API do GitHub; blogs públicos do Stripe e da Cloudflare (janela deslizante); docs do Redis (contador atômico) | API do GitHub (real) + **caso próprio**: o limite da API do clone, medido | o gateway dos casos TICKET [15:01] e LB [24:00] lista limite de taxa sem explicar |
| 12.9 Raft | baixa | Ongaro e Ousterhout (2014); raft.github.io (só como referência de estudo); DDIA cap. 9; docs do etcd | etcd no Kubernetes; cluster de 3 nós (sim) | BANCO [39:00] aponta para uma animação externa |
| 13.3 Lote | baixa | DDIA cap. 10; MapReduce (Dean e Ghemawat, 2004); docs do Spark; o que for público sobre a retrospectiva anual de música | Retrospectiva do Spotify; fechamento mensal de uma loja (sim) | 1M [32:15–33:45] relatório pesado tirado da requisição (vira contraste lote × fila) |
| 8.3 Dados no disco | baixa | DDIA cap. 3; docs do Postgres (B-tree, WAL) e do RocksDB (LSM); O'Neil et al. (1996) | métricas de sensores (sim) | TICKET [27:05–31:40] o WAL como origem do CDC (liga 8.3 a 13.1) |
| 12.2 Isolamento | média | DDIA cap. 7; docs do Postgres (Transaction Isolation); Berenson et al. (1995); testes públicos de isolamento por banco | carteira (sim); escala de plantão médico (write skew) | TICKET [11:01]: a confusão entre o "C" e o "I" do ACID abre a aula |

### Finas (gancho dele, núcleo de outra fonte)

| Aula | Prioridade | O que ele dá | Fonte substituta para o núcleo |
|---|---|---|---|
| 7.5 Idempotência (era 12.3) | alta | nunca ensina; deixa o furo em DUAL, PLACAR e SAGA, e o webhook duplicado da ponte ISP [07:31] | docs do Stripe (requisições idempotentes) e o blog público deles sobre chaves de idempotência; RFC 9110 §9.2.2; rascunho IETF `Idempotency-Key`; docs do Pix (identificador da transação) |
| 7.4 Retry e disjuntor | alta | EDA [08:30–10:31] a cascata de timeouts | Google SRE book cap. 22; AWS Builders' Library (timeouts, retries, jitter); Nygard, *Release It!*; padrões Retry e Circuit Breaker do Azure Architecture Center |
| 15.3 Feed | alta | PLACAR [45:00] fan-out para milhões (conta nossa); SHARD [32:31] top-N entre shards | DDIA cap. 1; palestra pública sobre timelines do Twitter (2013); blog de engenharia do Instagram; Alex Xu vol. 1 |

### Parciais

- **15.4b chat** (a difusão virou a 15.4a, forte: PLACAR + SSE): chat bidirecional, confirmação de entrega e
  ordem por conversa vêm de RFC 6455, blog público do Discord sobre armazenamento de
  mensagens e Alex Xu vol. 1.
- **12.3** (era 12.4): processo que morre e partição vêm dele (DUAL); relógios vêm do DDIA cap. 8.
- **13.4 fluxo**: só consumo de log em tempo real; janelas e agregação vêm do DDIA cap. 11 e
  do artigo *The Dataflow Model*.

### Aulas dos módulos 0–4 que seguem só com fonte nossa

1.4, 2.4, 2.5, 3.5 e 4.4 (e 6.2 e 7.7 no nível 2). O "Da prática" dessas aulas continua
sendo nosso; a regra é marcá-lo como experiência nossa, não dele.

---

## 2 · Decisões revisadas depois do Renato

Tipo de veredito: **adotar o dele** · **manter o nosso** (com o motivo) · **ensinar os dois**
(com a regra que decide). A pergunta que decide quase todas: *a que carga, medida, isto
responde?* Quando a diferença vem do contexto (empresa grande, outra stack), mantemos o
nosso. Quando vem de experiência que nos faltava, adotamos o dele.

### 2.1 Estrutura da grade

| # | Antes | Depois | Por quê | Veredito | Status |
|---|---|---|---|---|---|
| 1 | 15.4 chat é o único projeto de tempo real (WebSocket) | dividir em difusão (placar, SSE) e chat; escada polling → long polling → SSE → WebSocket | a maioria das necessidades é servidor → cliente (SSE [09:31]; PLACAR) | ensinar os dois. Regra: só servidor → cliente, SSE; bidirecional de verdade, WebSocket; enviar por POST e receber por SSE é válido | aplicada por recomendação (dono avalia) |
| 2 | 4.3 em uma aula plana (senha, sessão, JWT, OAuth) | aula construída sobre a escada de ataque (texto puro → hash → sal → custo → Argon2id + pepper); avaliar separar sessão × token | a resposta só se entende pela história do ataque (SENHA) | ensinar os dois: estrutura dele, nossos ajustes (bcrypt aceitável, pepper como HMAC) | aplicada em parte por recomendação (dono avalia): a escada de ataque entra na 4.3 no passo 6; separar a 4.3 não (ver G5) |
| 3 | 13.6 junta event sourcing e CQRS | duas aulas: CQRS (a escada) e event sourcing (quando paga) | são independentes e cada um tem um vídeo-núcleo dele | manter o nosso (precisão), com o material dele | aplicada por recomendação (dono avalia) |
| 4 | outbox era um detalhe dentro da 12.8 | dual write e outbox ganham aula própria antes da saga | é um problema inteiro, comum em entrevista, e base da nossa arquitetura de eventos (DUAL) | adotar o dele (estrutura), com nossos ajustes (consumidor idempotente, outbox genérica) | aplicada por recomendação (dono avalia) |
| 5 | idempotência só no nível 3 (12.3) | ensinar logo depois do retry (módulo 7) | retry sem idempotência duplica efeito; todo padrão assíncrono do nível 2 já depende dela | manter o nosso (regra: todo padrão assíncrono termina com "quem consome é idempotente"), motivada pelas omissões dele | aplicada por recomendação (dono avalia) |
| 6 | 15.1: perguntas → estimativa → API → desenho → aprofundar → trade-offs | + passo 0 "o que este problema testa?", + entidades (metadado × blob), estimar o que pode machucar, laço ingênuo → problemas → correções | prática de quem faz entrevista (YT, DRIVE, URL, TICKET, PLACAR) | adotar o dele, **mantendo** a escolha do banco depois do padrão de acesso (ele escolhe antes e se contradiz) | aplicada por recomendação (dono avalia) |
| 7 | módulo 15 sem caso de arquivos | armazenamento de arquivos como exercício da 15.7 (mesmo multipart) + sincronização como aprofundamento | caso muito comum em entrevista (DRIVE) | ensinar os dois | aplicada por recomendação (dono avalia) |
| 8 | 12.1 abre com "dois compradores, um ingresso" | abre com o Therac-25 (corrida que só aparece quando o operador fica rápido) e segue no banco | dá as apostas e a dependência de velocidade | ensinar os dois | aplicada por recomendação (dono avalia) |
| 9 | aulas práticas = vários clones separados | clones continuam como casos + um **projeto-espinha** do aluno que ganha uma capacidade por módulo | retenção vem de conviver com um projeto (ESTUDO [16:30]) | ensinar os dois (00.1, 00.2, 16.2) | aplicada por recomendação (dono avalia); plano por módulo no `PLANO-DE-ARQUITETURA.md` |
| 10 | apêndice com Clean Code, SOLID e padrões; módulo 10 só com S3 | apêndice "Leitura recomendada" na ordem que ele propõe para o caminho de arquiteto; Khononov antes de Evans no módulo 10 | otimiza o caminho de arquiteto (LIVROS) e bate com I2-23 | adotar o dele | aplicada por recomendação (dono avalia) |

### 2.2 Exemplos e aplicações de referência

| # | Antes | Depois | Por quê | Veredito | Status |
|---|---|---|---|---|---|
| 11 | 12.8 com "viagem com desfazer" (voo + hotel + carro) | checkout com passos compensável / pivô / reexecutável; depois do pivô, só reexecutar ou fila manual | caso real de e-commerce brasileiro (SAGA [12:30–15:30]) | adotar o dele; a viagem fica como visual opcional | aplicada por recomendação (dono avalia) |
| 12 | 10.5 com "clone com banco trocável" | troca de gateway de pagamento como exemplo principal; banco trocável em segundo | troca de fornecedor acontece; troca de banco quase nunca (DIP) | adotar o dele | aplicada por recomendação (dono avalia) |
| 13 | 15.6 com Sympla e sala de espera, corrida resolvida no banco | Sympla continua o app; estrutura em duas camadas: trava com TTL no cache (experiência) + restrição no banco (barreira final); sala de espera que admite lotes | com milhões de pessoas o banco não pode receber cada clique (TICKET) | ensinar os dois (12.1 mostra a camada do banco; 15.6 põe o cache por cima), com `NX` e a corrida TTL × pagamento corrigidos | aplicada por recomendação (dono avalia) |
| 14 | 9.4 com Shopify × Netflix | + Prime Video na versão precisa (um componente de alto volume com granularidade errada) | o exemplo dele é bom, mas contado como "voltou ao monólito" | ensinar os dois | aplicada por recomendação (dono avalia) |
| 15 | 9.2 = evolução de esquema | + compatibilidade de faixas de valor e premissas (Ariane) | componente reaproveitado com entrada nova (ARIANE) | ensinar os dois | aplicada por recomendação (dono avalia) |
| 16 | 7.1 com "quedas públicas" genéricas | Therac-25, Ariane 5 e Patriot, com os números refeitos das investigações públicas | casos fortes e bem documentados (THERAC, ARIANE, FLOAT) | adotar o dele + precisão | aplicada por recomendação (dono avalia) |
| 17 | 3.2 sem o caso do dinheiro | dinheiro em centavos inteiros ou decimal, com arredondamento definido e moeda junto | o vídeo inteiro é sobre isso (FLOAT) | adotar o dele + precisão | aplicada por recomendação (dono avalia) |
| 18 | 0.5 só com a clínica pequena | + "todos os meios de pagamento no dia 1" (8 conectores apagados, 1 aceso) | exemplo concreto de capacidade especulativa (YAGNI [00:24]) | adotar o dele | aplicada por recomendação (dono avalia) |
| 19 | 8.2 com tipos de banco como "4 gavetas" paralelas | busca como **escada**: LIKE → FTS do banco (`tsvector` gerado + GIN + `ts_rank` + `pg_trgm` + `unaccent`) → motor de busca como projeção → semântica; o caso de ingressos é o degrau de escala | o banco resolve a maior parte antes do motor (BUSCA [32:31–34:30]) | adotar a ordem dele, com a receita completa nossa | aplicada por recomendação (dono avalia) |
| 20 | 8.1 neutro | JSONB como meio-termo entre relacional e documento | ele indica documento para atributos variados (SOLUC [15:30]) | ensinar os dois | aplicada por recomendação (dono avalia) |
| 21 | 11.5 neutro entre faixa e hash | continua neutro; partição por tempo como caso comum de faixa; tenant como chave natural em SaaS | ele trata hash como padrão e faixa como rara (SHARD [20:00]) | manter o nosso | aplicada por recomendação (dono avalia) |

### 2.3 Ferramentas e padrões ensinados

| # | Antes | Depois | Por quê | Veredito | Status |
|---|---|---|---|---|---|
| 22 | 6.4 como escolha neutra | vertical primeiro, horizontal como complemento | custo e simplicidade (LB [05:32], [28:30]); bate com 0.5 | adotar o dele | aplicada por recomendação (dono avalia) |
| 23 | 6.5: serviço sem estado é o alvo | sem estado continua o alvo; sticky session entra como ponte de legado, com as falhas mostradas | pragmatismo com legado (LB [34:00]) | ensinar os dois | aplicada por recomendação (dono avalia) |
| 24 | 6.6: cache-aside, write-through e TTL | mantém + apagar ao escrever, avalanche e trava de voo único; a demonstração dele vira o laboratório | o recorte dele mistura despejo e invalidação | manter o nosso + laboratório dele | aplicada por recomendação (dono avalia) |
| 25 | 13.6 "CQRS verdadeiro" corrigiria a fonte | ele mesmo distingue réplica de CQRS (CQRS [13:30]); a aula usa a voz dele e ensina a escada: modelos separados → tabelas/visões de leitura no mesmo banco → loja de leitura por CDC | o CQRS dele é o último degrau | adotar a voz dele + escada nossa (atualizar a nota I2-54) | aplicada por recomendação (dono avalia) |
| 26 | 13.5 arquitetura de eventos | escada Observer → evento gravado na mesma transação → outbox → broker → log; broker só quando atravessa processos ou times | ele centra tudo no broker (EDA [10:31], [37:01]) | manter o nosso | aplicada por recomendação (dono avalia) |
| 27 | 13.6 event sourcing só onde dinheiro, passado ou contenção pagam | mantém, com a escada tabela de histórico → log de transições → event store e uma seção "custo do ES" | ele apresenta ES sem "quando não usar" (ES [33:00]) | manter o nosso + ensinar os dois | aplicada por recomendação (dono avalia) |
| 28 | 8.5: escolher pela consistência e pelo acesso | + eixo PACELC **da configuração** e a pergunta "dá para ajustar a consistência?" | lente de sistema distribuído (BANCO) | manter o nosso + adotar o eixo | aplicada por recomendação (dono avalia) |
| 29 | 12.6 "do jeito certo" sem roteiro | arco narrativo dele (saldo velho → síncrono falha → CAP → PACELC → curtidas × banco), com os rótulos corrigidos | o arco é ótimo; os rótulos por produto não | adotar o arco dele | aplicada por recomendação (dono avalia) |
| 30 | 11.1 "até onde vai um Postgres?" com números | a escada dele (vertical → índices → cache → consultas → réplicas → sharding) como esqueleto, números de outras fontes | ele não dá números (SHARD [04:02]) | adotar a escada | aplicada por recomendação (dono avalia) |
| 31 | 15.2 relacional + cache, IDs sem posição | contador base62 (curto, enumerável, precisa de serviço de ID durável) **ao lado** de aleatório + insert condicional (impossível de adivinhar); banco justificado pelo armazenamento, não pela vazão | ele usa contador em cache + ofuscação (URL) | ensinar os dois, pela regra: link privado → aleatório | aplicada por recomendação (dono avalia) |
| 32 | 15.7 estima armazenamento e banda | o fluxo é dele; os números são nossos, com banda e média | ele só estima o pior caso de armazenamento (YT) | manter o nosso + fluxo dele | aplicada por recomendação (dono avalia) |
| 33 | Postgres por padrão; decidir por números | mantém; a contradição dele (banco wide-column por padrão em dois casos, desclassificado por números no terceiro) vira lição da 8.5 | DRIVE [06:32] × YT/URL | manter o nosso | aplicada por recomendação (dono avalia) |
| 34 | 5.5 estimativas de guardanapo | separar **estimativa de capacidade** (confiável em 10×) de **estimativa de prazo**; todo número leva fator de pico e tráfego de fundo | ele fala de prazo (PRAZO) e esquece pico e fundo (URL, DRIVE) | ensinar os dois, separados | aplicada por recomendação (dono avalia) |
| 35 | 5.1 o aluno esclarece tudo antes | em entrevista o requisito costuma vir dado: pergunte o que falta; com cliente real, esclareça tudo | URL [11:01] | ensinar os dois | aplicada por recomendação (dono avalia) |
| 36 | autenticação de stream não estava escrita | nunca token na URL; cookie HttpOnly, ticket curto de uso único ou SSE por fetch com cabeçalho | atalho de demonstração dele (SSE [35:31]) | manter o nosso | aplicada por recomendação (dono avalia) |
| 37 | 0.5/10.5: toda porta de IO tem Fake + Real + fábrica | mantém, com a regra que resolve a contradição dele (YAGNI × DIP): abstrair quando embrulha IO que não controlamos **e** já tem 2 implementações hoje (o Fake conta) | ele julga só pela chance de troca em produção | manter o nosso + ensinar a regra | aplicada por recomendação (dono avalia) |
| 38 | 9.3 dívida como decisão registrada | dívida intencional (registrada) × apodrecimento (diagnosticado pelos quatro sintomas) | ele descreve o que se herda; nós, o que se escolhe (PODRE) | ensinar os dois | aplicada por recomendação (dono avalia) |
| 39 | 7.2 redundância mantém de pé | + ressalva obrigatória: cópias idênticas falham juntas (modo comum) | relatório oficial do Ariane 5 | adotar (da fonte oficial, não dele) | aplicada por recomendação (dono avalia) |
| 40 | 00.2 IA como tutora | regra "explique antes de aceitar": o aluno explica e prevê toda decisão que a IA tomou; testes e conta de guardanapo como checagem | ele critica IA como muleta (COLAPSO; ESTUDO [21:31]) | manter o nosso + adotar a regra (sem citar as opiniões dele sobre IA) | aplicada por recomendação (dono avalia) |
| 41 | 14.1 mapa genérico | conceito primeiro, tabela AWS / GCP / Azure, rótulos AWS como padrão; certificação numa sidebar da 00.3; nuvem continua no módulo 14 | mercado brasileiro (SOLUC [20:01]; ARQ5) | ensinar os dois | aplicada por recomendação (dono avalia) |

### 2.4 Blocos ⚑ "Da prática" dos módulos 1–4

| Aula | Antes | Depois | Veredito | Status |
|---|---|---|---|---|
| 1.7 | nosso | latência somada de uma cadeia síncrona (EDA [06:30–07:31]) + vantagem de quem está perto na fila (TICKET [45:31]) | adotar o dele | aplicada por recomendação (dono avalia) |
| 2.1 | nosso | o serviço que conhece três contratos (EDA [15:30–17:31]); Stripe / Mercado Pago fica como fecho | adotar em parte | aplicada por recomendação (dono avalia) |
| 2.3 | nosso | fica o nosso; o caso de sincronização por horário do cliente (DRIVE [38:00–40:00]) entra como 2º exemplo, corrigido | manter o nosso | aplicada por recomendação (dono avalia) |
| 2.4 | nosso | fica o nosso; ponte opcional de 20 s (GO [05:30]) na versão precisa | manter o nosso | aplicada por recomendação (dono avalia) |
| 3.3 (metade) | nosso | atomicidade do checkout no monólito (SAGA [01:30–03:30]) + onde a transação acaba (DUAL [11:01–13:01]) | adotar o dele | aplicada por recomendação (dono avalia) |
| 3.4 | nosso | EXPLAIN ao vivo, GIN, custo do índice na escrita (BUSCA; CQRS [10:01–11:30]) | adotar o dele + precisão | aplicada por recomendação (dono avalia) |
| 4.1 | nosso | dono vem do token verificado (DRIVE [10:30–11:30]); a checagem de dono (BOLA) continua nossa | adotar em parte | aplicada por recomendação (dono avalia) |
| 4.2 | nosso | fica o nosso para trânsito; fecho de 30 s com exemplo genérico nosso (disco cifrado: desligado × ligado), volta forte na 14.4 | manter o nosso + gancho | aplicada por recomendação (dono avalia) |

### 2.5 Peças propostas da linha de design

| Antes (LINHA §3) | Depois | Por quê | Status |
|---|---|---|---|
| "próximas peças prováveis: servidor/API, balanceador, CDN, réplica e partição", cada uma com cor própria | só **balanceador** e **gateway** viram peça nova com cor; réplica, partição, CDN, log e worker viram **variantes** de peças existentes | quase tudo que o Renato desenha como peça nova é uma cópia ou um papel de peça que já temos; cor nova para cada um esgotaria a paleta (detalhe na §4) | aplicada por recomendação (dono avalia) |

### 2.6 Decisões confirmadas sem mudança

Status: confirmadas (nada a aplicar).

Postgres por padrão · monólito modular primeiro · eventos gravados na mesma transação, sem
broker na nossa escala · event sourcing só onde paga · serviço sem estado como alvo · token
nunca em URL · enum no dado · refatoração contínua (não "só quando precisar") · 3 níveis e
16 módulos · nuvem no módulo 14 · módulo 4 no nível 1 para todos (abrindo com "segurança
de quem constrói ≠ ofensiva") · clones como veículo, publicados com ADR, números de carga e
trade-offs · SOLID e padrões fora do núcleo (apêndice + pontes de até 1 min) · decidir com
números, nunca com nome de tecnologia · Sympla como app de 15.6 · RabbitMQ antes de Kafka
para mensageria (o placar vira contraste fila × log) · Go como sidebar de carreira, depois
dos fundamentos · "Da prática" nosso em 2.3, 2.4 e 4.2.

Itens que o estudo levantou para a **nossa engenharia** (máquina de estados como primitiva,
tipos de identificador, `org_id` em toda chave de cache, nada de estado por requisição em
instância compartilhada) não são decisões do curso e seguem para a triagem de engenharia.

---

## 3 · Mudanças na GRADE

Aplicadas na `GRADE.md` v2 por recomendação (o dono avalia depois), exceto a G5.

| # | Mudança | Proposta | Motivo | Impacto | Status |
|---|---|---|---|---|---|
| G1 | **Dividir 15.4** | 15.4a "Tempo real por difusão: placar ao vivo" (SSE, Pub/Sub, conexões por nó) · 15.4b "Chat" (WebSocket, confirmação de entrega, ordem por conversa, histórico) | decisão #1 | +1 aula; 15.4a forte, 15.4b com fonte substituta | aplicada por recomendação (dono avalia) |
| G2 | **Nova aula de dual write e outbox** | "12.8 Escrever em dois lugares: dual write e outbox" antes da saga; saga vira 12.9 e Raft 12.10 | decisão #4 | +1 aula; renumera o fim do módulo 12 | aplicada por recomendação (dono avalia) |
| G3 | **Dividir 13.6** | 13.6 "CQRS: a escada" · 13.7 "Event sourcing: quando paga" | decisão #3 | +1 aula | aplicada por recomendação (dono avalia) |
| G4 | **Mover idempotência** | 12.3 sai do nível 3 e entra no módulo 7 logo depois de 7.4 (retry), como "7.5 Idempotência"; o módulo 7 renumera a partir daí | decisão #5 | 0 aulas; renumera módulos 7 e 12 | aplicada por recomendação (dono avalia) |
| G5 | **Dividir 4.3** (opcional) | 4.3a "Senhas: a escada de ataque" · 4.3b "Sessões e tokens" | decisão #2 | +1 aula; a 4.3 já tem roteiro v0, então isso entra no passo 6 | **não aplicada**: a 4.3 já tem roteiro v0, e sessões e tokens cabem nas aulas de autenticação que já existem |
| G6 | **Renomear 8.2** | "Chave-valor, wide-column, grafos e busca" (no lugar de "colunas") | "colunas" confunde wide-column com colunar analítico | só título | aplicada por recomendação (dono avalia) |
| G7 | **Renomear 12.8** (atual) | "Saga: compensar, pivô e reexecutar" | decisão #11 | só título | aplicada por recomendação (dono avalia) |
| G8 | **Novo objetivo da 15.1** | "o que este problema testa? → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → aprofundar → trade-offs; desenho ingênuo primeiro, problemas, correções" | decisão #6 | objetivo | aplicada por recomendação (dono avalia) |
| G9 | **Novo objetivo da 6.4** | "Escalar primeiro na vertical e saber quando a horizontal entra (e por que o banco é o último)" | decisão #22 | objetivo | aplicada por recomendação (dono avalia) |
| G10 | **Novo objetivo da 5.5** | + fator de pico, tráfego de fundo e a diferença entre estimar capacidade e estimar prazo | decisão #34 | objetivo | aplicada por recomendação (dono avalia) |
| G11 | **Novo objetivo da 7.2** | + "e reconhecer quando a redundância falha junto (modo comum)" | decisão #39 | objetivo | aplicada por recomendação (dono avalia) |
| G12 | **Novo objetivo da 3.3** | + "e onde a transação acaba (o que fica fora dela)" | ⚑ 3.3 | objetivo | aplicada por recomendação (dono avalia) |
| G13 | **Exercício na 15.7** | armazenamento de arquivos (multipart, retomada) como exercício; sincronização como aprofundamento opcional | decisão #7 | 0 aulas | aplicada por recomendação (dono avalia) |
| G14 | **Projeto-espinha** | 00.1 apresenta; cada módulo fecha com uma capacidade nova no projeto do aluno; 16.2 é o redesenho dele | decisão #9 | objetivos de 00.1 e 16.2 | aplicada por recomendação (dono avalia) |
| G15 | **Apêndice "Leitura recomendada"** | ordem pensada para o caminho de arquiteto (pragmatismo → fundamentos de arquitetura → Khononov → trade-offs de sistemas distribuídos → microsserviços → entrevista → caos); livros de código como opcional | decisão #10 | seção "Fora do escopo" | aplicada por recomendação (dono avalia) |

**Contagem:** com G1, G2 e G3 aplicadas e a G5 não, a grade vai de 102 para **105 aulas**. G4
não muda a contagem. Nenhuma mudança de ordem entre módulos: só G4 move uma aula de nível.
**Numeração final:** 7.5 Idempotência (7.6–7.8 deslocadas); módulo 12 sem a antiga 12.3, com
12.7 Dual write e outbox, 12.8 Saga e 12.9 Raft; 13.6 CQRS e 13.7 Event sourcing; 15.4a e 15.4b.

---

## 4 · Padrões visuais a adotar (propostas para a linha de design)

**Status: aplicados por recomendação (dono avalia)** na linha de design v1.4: P1–P21 e a
lista "Evitar" viraram a seção "Padrões de tela"; as peças e variantes da §4.2 entraram no
registro (balanceador com cor validada, gateway como variante do servidor). Números de aula
desta seção já seguem a GRADE v2.
Tudo redesenhado com as nossas peças, cores e o ponto de dado; nada de logo, foto, marca ou
pessoa real.

### 4.1 Padrões de tela

| # | Padrão | O que é (nossas palavras) | Aulas |
|---|---|---|---|
| P1 | **Um quadro que cresce** | um único desenho titulado "arquitetura atual"; as peças ficam paradas no lugar e só entra uma peça nova por passo; a câmera anda devagar (casa com o limite de 3% de deriva por cena) | 0.3, 6.3, 6.4, 11.1, todo o módulo 15 |
| P2 | **Halo de gargalo que se move** | a peça saturada ganha um halo na cor de alerta; quando a solução entra, o halo pula para a próxima peça | 6.3, 6.4, 6.6, 11.1, 13.6 |
| P3 | **Mesmo molde, N variantes** | um desenho base fixo e só a parte que muda se mexe: quatro transportes nas mesmas duas linhas de vida; cinco algoritmos no mesmo balanceador; quatro destinos de dual write | 6.5, 12.7 (outbox), 15.4a, 15.4b |
| P4 | **Antes/depois com posições fixas** | as mesmas peças nos mesmos lugares, só as ligações mudam: espaguete de chamadas → estrela em volta da fila; uma caixa com três gavetas → três caixas sem transação comum | 3.3, 9.4, 13.5 |
| P5 | **A mesma tabela, uma mudança por quadro** | uma tabela que ganha uma coluna ou muda uma célula por quadro (texto puro → hash → sal → custo → pepper) | 3.2, 4.3, 11.5 |
| P6 | **Estrutura anotada por partes** | uma string ou um número dividido em pedaços, cada um com cor e seta (formato de hash de senha, inteiro de 16 bits) | 1.1, 2.x, 4.3, 9.2 |
| P7 | **Lado a lado de estados** | dois ou três estados do mesmo objeto com o que muda aceso (servidor desligado × rodando; monólito / modular / distribuído; triângulo com o vértice que cede) | 0.4, 4.2, 9.4, 12.4, 14.4 |
| P8 | **O ponto que sempre vai ao mesmo destino** | o ponto de dado escolhendo um nó por algoritmo; com afinidade ou hashing consistente, o mesmo ponto sempre no mesmo nó | 6.5, 11.5, 11.6 |
| P9 | **Linha do tempo com etiquetas de horário** | eventos numa linha horizontal com horário em etiqueta; é o nosso trace | 7.6, 12.1, 12.3 |
| P10 | **Altura do cartão como custo** | dois cartões, a altura mostra o custo (escrita curta, leitura longa), sem números | 3.4, 5.6, 6.3 |
| P11 | **Linha com o ponto de não retorno** | passos numa linha, o pivô aceso no meio, desfazer tracejado à esquerda, laço de retry à direita | 12.8, 15.5 |
| P12 | **Fileira de slots numerados** | um log como fila de posições numeradas, com o ponteiro de cada consumidor; voltar o ponteiro = replay; snapshot como cartão embaixo de um slot | 13.2, 13.7, 15.4a |
| P13 | **Linhas de vida** | cliente e servidor como duas verticais, mensagens como setas entre elas; base de toda sequência | 1.6 (301 × 302), 4.3, 15.4a, 15.4b |
| P14 | **Marca de falha com nome** | um ✗ grande na cor de alerta sobre a seta que falhou, com o nome do erro (413, timeout); um ✗ por falha, entrando na palavra | 1.6, 7.4, 12.8, 15.7 |
| P15 | **Trilho de etapas** | as etapas do roteiro de entrevista numa faixa no topo, a atual acesa | 15.1–15.8 |
| P16 | **Lista de problemas do desenho ingênuo** | desenho simples primeiro, depois uma lista numerada de problemas que vão sendo riscados conforme o desenho melhora | 15.1 e todo projeto do módulo 15 |
| P17 | **LOCAL × REMOTO** | quadro dividido ao meio: a cópia local (derivada, tracejada) e a fonte da verdade no servidor, com o ponto circulando entre as metades | 13.1, 15.7 (exercício) |
| P18 | **Régua de consistência** | régua de "disponível" a "consistente" com marcas ONE / QUORUM / ALL; o ponto desliza e os nós do anel acendem | 11.4, 12.5 |
| P19 | **A escada de degraus** | cada degrau é uma solução com o seu custo; a solução do especialista aparece acesa no topo e a aula sobe do primeiro degrau | 8.2 (busca), 13.5, 13.6, 15.4a, 6.6 |
| P20 | **Moldura de transação** | retângulo tracejado em tinta em volta das linhas que entram na mesma transação; o que fica fora (broker) aparece do lado de fora da moldura | 3.3, 12.7 (outbox) |
| P21 | **Anel de contagem regressiva** | um anel em volta da peça que esvazia até zero (TTL do cache, reserva de assento, URL pré-assinada) | 6.6, 15.6, 15.7, 4.x |

**Evitar:** logo e tela real de produto, foto de arquivo, recorte de pessoa real (a
"celebridade" vira um tile genérico de usuário-estrela), cartão escuro com palavra em
vermelho (no nosso papel claro o equivalente é o título em tinta), o diagrama de três
círculos "escolha 2 de 3" do CAP, emoji de fogo (vira o halo de alerta do P2).

### 4.2 Peças

| Peça | Proposta | Ícone | Cor | Estreia |
|---|---|---|---|---|
| **Balanceador** | peça nova | garfo de setas (uma entrada, três saídas) | nova, a validar no kit contra acento, alerta e as peças existentes (candidata: oliva escuro, `#7E7A22`) | 6.4 (fim) / 6.5 |
| **Gateway** | peça nova, ou variante do servidor/API com um portão no glifo | portão | se for peça nova, uma cor a validar; recomendação: **variante** do servidor/API (mesma cor), já que é um servidor com papel de portaria | 14.5 (aparece antes em 15.x e 7.4 como servidor) |
| **Réplica** | variante do banco | cilindro do banco | a do banco, com contorno tracejado e o cinza "derivado" | 7.2 / 11.2 |
| **Partição** | variante do banco | cilindro com uma fatia e rótulo P0, P1… | a do banco | 11.5 |
| **CDN** | variante do armazenamento de arquivos | pasta com um ponto de borda | a da pasta, tracejada (é cópia na borda) | 6.7 |
| **Log / tópico** | variante da fila | fileira de slots numerados (P12) | a da fila | 13.2 |
| **Worker / consumidor** | variante do servidor | caixa com engrenagem | a do servidor | 6.8 |
| **Broker** | sem peça nova | a própria peça de fila no centro da estrela (P4) | a da fila | 13.5 |
| **Evento** | sem peça nova | o ponto de dado com uma etiqueta de nome | luz | 13.5 |

Regra proposta: **só papel novo vira peça nova**; cópia, fatia ou modo de uma peça vira
variante da mesma cor. Assim a paleta ganha no máximo duas cores (balanceador e, se o dono
quiser, gateway).

---

## 5 · Ajustes nos módulos 0–4 (o que o passo 6 vai mudar)

Os roteiros v0 já existem. Esta tabela é a lista de trabalho do passo 6; o passo 6 também
aplica as regras gerais: números do Renato refeitos antes de entrar, opinião marcada como
opinião, e "Da prática" sem nenhuma citação.

| Aula | ⚑ / Da prática | Flags de precisão | Gancho ou visual novo |
|---|---|---|---|
| 0.1 | entra a história curta da crise do software (COLAPSO [01:34–12:54]) | se SOLID for citado: princípios reunidos por Robert Martin, sigla de Michael Feathers | linha do tempo de 4 marcos escritos à mão |
| 0.2 | entra o extrato: o saldo é reflexo das linhas (ES [07:31–08:31]) | — | cartão de extrato; prepara a aula de event sourcing |
| 0.3 | entra "cada passo move o gargalo" (1M) | — | P1 + P2: "arquitetura atual" com o halo mudando de peça |
| 0.4 | troca para o Renato: triângulo de ferro (PRAZO [17:01–19:00]), todo padrão tem custo (PERFEITO), precisão × velocidade (FLOAT [11:01]) | — | triângulo com o vértice que cede; hash lento de propósito como trade-off deliberado |
| 0.5 | YAGNI inteiro + portão antes do muro + régua over × under (COLAPSO [13:54–19:00]) + carga medida (DRIVE [06:32]) | YAGNI vale para capacidade especulativa, não para adiar refatoração; sem "SINE"; sem a frase atribuída a Da Vinci | 8 conectores apagados e 1 aceso; regra "IO que não controlamos + 2 implementações hoje" |
| 1.1 | entram o número que não cabe (FLOAT, ARIANE) e o contador de 8 bits (THERAC [26:04]) | escada de latências pela tabela padrão; Redis pela rede ≈ 0,1–0,5 ms | P6: 16 caixas com o bit de sinal; 254, 255, **0** |
| 1.2 | entra "uma conexão por processo, não por cliente" (SSE [33:31–35:01]) | instância única dona da raiz de composição, sem estado mutável por requisição, é certa; acesso global é o problema | N requisições, 1 conexão |
| 1.3 | entra a GPU do atacante (SENHA [22:06–26:32]) | a conta dele é ilustrativa; trava otimista quase não custa com pouca contenção | fileira de núcleos testando senhas |
| 1.4 | — (segue nosso); ponte DRIVE [10:30] para "não confie no cliente" | — | — |
| 1.5 | gancho: camadas 4 e 7 no balanceador (LB [13:30–16:01]) | TLS fica acima do TCP | bolo de camadas com só L4 e L7 acesas |
| 1.6 | entram 201, 301 × 302 e Location (URL), 101 e stream (SSE), o trio 413/408/504 (YT, DRIVE) | 302 vence por medição e controle; `Cache-Control` ajusta; 307/308 existem | P13: duas sequências 301 × 302; cartão do trio |
| 1.7 | **⚑ troca**: cadeia síncrona somando latência (EDA [06:30–07:31]) + vantagem de quem está perto (TICKET [45:31]) | — | cadeia com o relógio somando; mapa de distância |
| 2.1 | **⚑ troca parcial**: serviço com três contratos (EDA [15:30–17:31]); Stripe / Mercado Pago como fecho | — | um endpoint muda, três chamadores em alerta |
| 2.2 | exemplos de endpoint dos casos (URL, TICKET, DRIVE) | — | — |
| 2.3 | **⚑ fica**; 2º exemplo: sincronização por horário do cliente | cursor emitido pelo servidor, monotônico, nunca horário do cliente | dois relógios discordando × log numerado |
| 2.4 | **⚑ fica**; ponte opcional GO [05:30] | é a garantia de compatibilidade da linha 1.x | — |
| 2.5 | — (segue nosso) | — | — |
| 3.1 | entram estado derivado (ES) e cópias que sobrevivem ao original (exemplo genérico nosso) | o nome certo é proliferação de cópias derivadas; minimização é coletar só o necessário | apagar a fonte e o rastro tracejado ficar |
| 3.2 | entra o dinheiro como tipo de coluna (FLOAT) | decimal = inteiro + escala; construir de string; arredondamento definido; moeda junto; `numeric` ou centavos `bigint`; nunca o tipo `money`; dinheiro em JSON como string ou centavos | R$ 10,99 → 1099 centavos |
| 3.3 | **⚑ troca a metade nossa**: o checkout do monólito numa transação (SAGA [01:30–03:30]) + o broker fora dela (DUAL [11:01–13:01]) | — | P4 + P20: uma caixa com três gavetas × três caixas; a moldura parando na borda do banco |
| 3.4 | **⚑ troca**: EXPLAIN ao vivo e GIN (BUSCA); custo do índice na escrita (CQRS [10:01–11:30]) | varredura cresce linear; só o `%` inicial derruba a árvore B; `pg_trgm` para `%x%`; "custo" do plano é estimativa, compare o tempo real | índice invertido com duas linhas acendendo; P10: cartão de escrita com halo |
| 3.5 | — (segue nosso) | — | — |
| 4.1 | **⚑ troca parcial**: dono vem do token verificado (DRIVE [10:30–11:30]); abertura com "segurança de quem constrói ≠ ofensiva" (QA [19:02]) | JWT é assinado, não cifrado; o servidor confere que o recurso é daquele usuário | — |
| 4.2 | **⚑ fica**; fecho de 30 s com exemplo genérico nosso (notebook ou servidor com disco cifrado) | — | P7: servidor desligado × rodando, chave fora ou dentro da memória |
| 4.3 | reescrita sobre a escada de ataque (SENHA); anti-exemplo do token na URL (SSE [35:31]); G5 não aplicada: a aula continua uma só | tabela de consulta ≠ rainbow table; OWASP: Argon2id, depois scrypt, bcrypt aceitável em legado, PBKDF2 para FIPS; pepper como HMAC num cofre (concatenar estoura os 72 bytes do bcrypt); refazer hash quando os parâmetros mudam; comparação em tempo constante; limite de tentativas; MFA; não construa autenticação sozinho | P5 + P6: a mesma tabela mudando por quadro; strings anotadas |
| 4.4 | — (segue nosso) | — | — |

---

## 6 · Regras que saíram da reavaliação (valem para os passos 4 e 5)

1. **Nomeie a escala antes de importar a solução.** Toda solução de entrevista de empresa
   grande entra com a pergunta "a que carga, medida, isto responde?".
2. **A solução do especialista costuma ser o último degrau.** A aula sobe a escada inteira
   (P19) e mostra o custo de cada degrau.
3. **Todo padrão assíncrono termina com "e quem consome é idempotente".**
4. **Correção mora no invariante; cache, trava e projeção são experiência.** Decisões leem a
   fonte da verdade, telas leem cópias.
5. **Classifique configurações, não produtos** (CAP, consistência ajustável, failover × cluster).
6. **Todo número de vídeo é refeito antes de entrar**, com fator de pico e tráfego de fundo.
7. **Na ordem e na contenção, a experiência dele vence o livro** (vertical primeiro, monólito
   modular primeiro, busca do banco antes do motor, pivô da saga, sala de espera).
8. **Quando ele se contradiz, a contradição vira regra testável** na aula.
9. **O princípio viaja, a cerimônia não**: a ideia dele no idioma da stack do aluno.
10. **História sim, estatística de carreira não**: conselhos entram, números sem base não.

---

## 7 · O que mudou do esquema anterior para a v2

| Mudança | Motivo |
|---|---|
| Coluna "Da prática" virou fonte (vídeo + timestamp, ou tipo de fonte substituta) | o material do especialista foi estudado inteiro |
| Novas colunas "Cobertura"; visuais e exemplos atualizados aula por aula | cadernos visuais completos dos 31 vídeos |
| Lacunas reescritas: 5 vazias, 3 finas, 3 parciais, cada uma com plano de fonte | resultado da busca nas 66 legendas |
| Novas seções 2 a 6 (decisões, grade, visuais, módulos 0–4, regras) | passo 3 da ordem do dono |
| Saíram os "termos de busca no canal" | serviram ao passo 2, que terminou |
