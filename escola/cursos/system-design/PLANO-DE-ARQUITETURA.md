# Plano de arquitetura do curso — antes de escrever os módulos 5–16

> v1, 2026-12-04. É o **passo 4** da ordem do dono: (1) mapa de necessidades ✓ · (2) aprender
> com o especialista ✓ · (3) reavaliar ✓ · **(4) planejar a arquitetura do curso** ← este
> arquivo · (5) construir os módulos 5–16 · (6) adaptar os módulos 0–4.
> Base: [`GRADE.md`](GRADE.md) v2 (105 aulas), [`MAPA-DE-NECESSIDADES.md`](MAPA-DE-NECESSIDADES.md)
> v2.1, [`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md) v1,
> [`LINHA-DE-DESIGN.md`](LINHA-DE-DESIGN.md) v1.4.
>
> **Status:** as decisões deste plano foram tomadas **por recomendação**, porque o dono delegou
> ("siga o caminho recomendado; avalio depois"). Tudo aqui pode ser revertido.
>
> **Repositório público.** Só entram apelido e id de vídeo, timestamp e paráfrase nossa
> (tabela de apelidos no mapa de necessidades). Nenhuma citação, transcrição ou quadro.

---

## 1 · O arco do curso

### 1.1 Níveis e módulos: o que cada um destrava

| Nível | Módulo | Aulas | Destrava (o aluno passa a conseguir…) |
|---|---|---:|---|
| — | 00 Antes de começar | 3 | estudar sem travar; escolher o projeto-espinha |
| 1 Fundamentos | 0 Como pensar em sistemas | 5 | olhar um app como sistema de dados e julgar por trade-off |
| | 1 Computador e rede | 7 | seguir uma requisição do clique ao banco, com o custo de cada salto |
| | 2 APIs | 5 | escrever o contrato que o resto do sistema respeita |
| | 3 Dados básicos | 5 | modelar, proteger com transação e achar rápido |
| | 4 Segurança básica | 4 | saber quem é quem e o que cada um pode, no servidor |
| 2 Sistemas que aguentam | 5 Requisitos e estimativas | 7 | **decidir com números** antes de desenhar |
| | 6 Desempenho | 9 | achar o gargalo e aliviá-lo (vertical, balanceador, cache, fila) |
| | 7 Confiabilidade e operação | 8 | falhar sem cair: retry seguro, idempotência, observabilidade, deploy |
| | 8 Modelos de dados | 5 | escolher o banco pelo acesso e pelos números |
| | 9 Evolução | 4 | mudar sem quebrar; monólito modular primeiro |
| 3 Arquiteto | 10 Domínio e fronteiras | 5 | cortar o sistema pelo domínio; portas e adaptadores |
| | 11 Replicação e particionamento | 6 | distribuir dados só depois da escada |
| | 12 Consistência e transações | 9 | manter invariantes quando há concorrência e mais de um lugar |
| | 13 Dados derivados | 7 | tratar cópias como derivadas: log, lote, fluxo, eventos, CQRS, ES |
| | 14 Nuvem, custo e segurança | 5 | traduzir o desenho em serviços, com custo e defesa |
| | 15 Projetos de ponta a ponta | 9 | resolver um problema inteiro no formato de entrevista |
| | 16 Projeto final | 2 | defender um redesenho com ADRs |

Total: **105 aulas** (nível 1: 29 com o módulo 00 · nível 2: 33 · nível 3: 43).

### 1.2 Grafo de dependências entre aulas

Só as arestas que importam para escrever: "B precisa de A". Uma aula pode **citar** uma aula
futura ("isso volta na 12.8"), mas nunca **depender** dela.

```mermaid
graph LR
  subgraph Fundamentos
    a14[1.4 cliente/servidor] --> a16[1.6 HTTP] --> a22[2.2 REST]
    a17[1.7 latência] --> a53[5.3 perfil de carga]
    a33[3.3 transação] --> a34[3.4 índices]
    a41[4.1 authN × authZ] --> a43[4.3 senhas e tokens]
  end
  a55[5.5 guardanapo] --> a63[6.3 gargalos] --> a64[6.4 vertical] --> a65[6.5 balanceador] --> a111[11.1 por que distribuir]
  a65 --> a66[6.6 cache] --> a67[6.7 CDN]
  a68[6.8 fila e worker] --> a74[7.4 retry] --> a75[7.5 idempotência]
  a33 --> a75
  a34 --> a82[8.2 escada da busca] --> a131[13.1 original × derivado]
  a84[8.4 OLTP × análise] --> a136[13.6 CQRS]
  a85[8.5 escolher banco] --> a111 --> a112[11.2 réplicas] --> a124[12.4 consistência por dado] --> a125[12.5 CAP/PACELC]
  a112 --> a136
  a113[11.3 síncrona] --> a114[11.4 quórum] --> a125
  a111 --> a115[11.5 sharding] --> a116[11.6 hot spots]
  a121[12.1 race] --> a122[12.2 isolamento]
  a123[12.3 o que dá errado] --> a127[12.7 outbox] --> a128[12.8 saga]
  a123 --> a129[12.9 Raft]
  a75 --> a127
  a126[12.6 ACID × BASE] --> a128
  a68 --> a132[13.2 fila × log] --> a134[13.4 fluxo]
  a132 --> a137[13.7 event sourcing]
  a127 --> a135[13.5 eventos]
  a94[9.4 monólito modular] --> a102[10.2 bounded contexts] --> a145[14.5 microsserviços na prática]
  a151[15.1 roteiro] --> P15[15.2–15.8]
  a128 --> a155[15.5 checkout]
  a75 --> a155
  a122 --> a156[15.6 ingressos]
  a66 --> a156
  a132 --> a154a[15.4a difusão] --> a154b[15.4b chat]
  a43 --> a154a
  a161[16.1 ADR] --> a162[16.2 projeto final]
```

Regras que o grafo impõe:

- **Nada de distribuir antes da escada.** 11.x depende de 6.4–6.6 e 8.5: réplica e partição só
  entram depois de vertical, índice, cache e consultas.
- **Idempotência antes de todo padrão assíncrono do nível 3.** 7.5 vem antes de 12.7, 12.8,
  13.2, 13.5 e de todo o módulo 15.
- **Outbox mora na 12.7.** A 13.5 usa a outbox sem ensiná-la de novo; a 12.8 também.
- **CAP só depois de réplica e quórum.** A 8.5 usa PACELC como um eixo da árvore de decisão
  ("dá para ajustar a consistência?"); a versão completa é da 12.5.
- **CQRS não depende de event sourcing.** 13.6 vem antes de 13.7 e se sustenta sozinha.

### 1.3 Onde o projeto-espinha cresce

O padrão é **a loja do aluno** (app de pedidos de uma loja pequena); quem tem um projeto próprio
usa o dele. A tabela de capacidades por módulo está em
[`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md) ("Fio: o projeto-espinha"). Como
ela entra na aula:

- o **exercício da última aula de cada módulo** é o passo do projeto-espinha daquele módulo;
- o passo é pequeno (30–60 min com IA) e sempre termina com **uma frase de decisão e um número**
  ("o checkout guarda a chave de idempotência por 24 h porque…");
- o aluno guarda tudo num "diário de arquitetura" do projeto, que vira os ADRs da 16.1;
- a régua vale para o projeto também: uma loja pequena **não** ganha réplica, partição nem broker
  só porque o módulo ensinou; nos módulos 11, 13 e 14 o passo é um plano no papel, com o número
  que justificaria a mudança.

### 1.4 O arco dos apps de referência

| Módulos | Apps de referência que carregam o arco | Por quê |
|---|---|---|
| 0–4 | iFood (fio do módulo 0), Instagram, YouTube, Pix, Google Drive | apps que o aluno usa todo dia, para enxergar o sistema por trás |
| 5 | Twitter, WhatsApp, YouTube, encurtador, armazenamento de arquivos | um app por parâmetro de carga; números refeitos por nós |
| 6 | vitrine de e-commerce, Instagram, Netflix/YouTube | o gargalo que anda de peça em peça |
| 7 | Therac-25, Ariane 5, Patriot, Netflix, Stripe, Pix | falhas reais e documentadas; o pagamento que não pode duplicar |
| 8–9 | Mercado Livre (busca), LinkedIn, Shopify, Prime Video | escolher e evoluir sem modismo |
| 10 | iFood (domínio), gateway de pagamento | volta ao fio do módulo 0, agora por dentro |
| 11–12 | Instagram, Discord, Sympla, Pix, checkout de e-commerce | escala e concorrência com dinheiro em jogo |
| 13 | extrato bancário, marketplace, Spotify, placar | o mesmo dado em várias formas |
| 14 | Black Friday, sala de espera, Uber/Netflix | o desenho virando conta de nuvem |
| 15 | encurtador, feed, placar, chat, checkout, ingressos, vídeo, API do GitHub | os casos clássicos, cada um com o roteiro da 15.1 |
| 16 | o projeto-espinha do aluno | o aluno aplica tudo no que é dele |

---

## 2 · Fios que atravessam módulos

Cada fio tem uma aula que **apresenta**, aulas que **reforçam** (uma frase ou um quadro, nunca uma
segunda aula sobre o mesmo assunto) e uma aula que **fecha** (o aluno usa sozinho).

### 2.1 "Todo padrão assíncrono termina com: e quem consome é idempotente"

| Papel | Aulas | O que acontece |
|---|---|---|
| apresenta | 2.2 (idempotência dos métodos HTTP) · 6.8 (a fila promete: o worker pode receber a mesma mensagem duas vezes) | o aluno ouve o termo e a promessa; a 6.8 aponta para a 7.5 |
| ensina | **7.5** | chave de idempotência; consumidor que deduplica pelo id; "exatamente uma vez" é efeito, não entrega |
| reforça | 12.7 (relay da outbox reentrega) · 12.8 (passos e compensações idempotentes) · 13.2 (grupo de consumidores não deduplica) · 13.5 (duplicata é custo da arquitetura de eventos) · 15.4b (mensagem reenviada no reconectar) | uma frase fixa no fim de cada padrão: "e quem consome é idempotente" |
| fecha | **15.5** (checkout Black Friday) · 15.6 (webhook de pagamento atrasado) | o aluno aponta sozinho onde a duplicata entra e como some |

### 2.2 "Escolha pelos números"

| Papel | Aulas | O que acontece |
|---|---|---|
| apresenta | 0.4 (trade-off) · 0.5 (carga real, não imaginada) · 1.7 (conta do piso de latência) | o número aparece como argumento |
| ensina | **5.3–5.5** (perfil de carga, capacidade, guardanapo com pico e tráfego de fundo) | toda estimativa leva fator de pico e fundo; capacidade ≠ prazo |
| reforça | 6.3 (gargalo medido) · 7.3 (noves em minutos) · 8.5 (a contradição sobre banco wide-column vira regra) · 11.1 (até onde vai uma máquina) · 14.2 (pico que dura horas) | cada decisão de peça leva "a que carga, medida, isto responde?" |
| fecha | **15.1** ("estime o que pode te machucar") · 16.1–16.2 (ADR com números) | o aluno justifica cada peça com uma conta |

### 2.3 As escadas

A solução do especialista costuma ser o **último degrau**. A aula sobe a escada inteira com o
padrão P19 e mostra o custo de cada degrau; o aluno para no degrau que a carga medida pede.

| Escada | Degraus | Apresenta | Ensina | Reforça | Fecha |
|---|---|---|---|---|---|
| Busca | LIKE → busca do próprio banco (coluna `tsvector` gerada + GIN + `ts_rank`; `pg_trgm` + `unaccent`) → motor de busca como projeção (por CDC) → busca semântica | 3.4 | **8.2** | 13.1 (o motor é cópia derivada) | 15.6 (o degrau de escala do caso de ingressos) |
| Tempo real | polling → long polling → SSE → WebSocket (por direção e escala); Pub/Sub → log quando cada mensagem importa | 1.6 (resposta em stream, 101) | **15.4a** | 13.2 (Pub/Sub × log) | **15.4b** |
| CQRS | modelos separados no código → tabelas ou visões de leitura no mesmo banco → loja de leitura alimentada por CDC | 0.2 (original × derivado) · 8.4 | **13.6** | 11.2 (réplica não é CQRS) | 15.3 (feed pré-calculado) |
| Escala | vertical → índices → cache → consultas → réplicas → partição | 0.3 (o gargalo muda de peça) | **6.3–6.6** e **11.1** | 11.5, 14.2 | todo o módulo 15 (P1 + P2) |
| Saga | transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8); passos compensável · pivô · reexecutável; 2PC como alternativa rejeitada | 3.3 (onde a transação acaba) | **12.7 → 12.8** | 12.6 (ACID × BASE) · 13.5 | **15.5** |
| Eventos | polling → Observer → despachante de eventos → evento gravado na mesma transação → outbox → broker → log (sete degraus, como no README do Módulo 13) | 6.8 | **13.5** | 12.7 · 13.2 | 15.5 |
| Histórico | tabela de histórico → log de transições → event store | 0.2 (extrato) | **13.7** | 12.1 (tabela de transição com escrita guardada) | 16.1 (ADR: por que não ES) |

### 2.4 Flags de precisão

Onde a fonte simplifica, a aula ensina a versão precisa e diz por quê, em uma ou duas frases,
sem tom de correção pessoal ("é comum ouvir… a versão precisa é…").

| Papel | Aulas | O que acontece |
|---|---|---|
| apresenta | 00.2 (mitos de aprendizagem trocados por prática de recuperação) · 0.1 (origem do SOLID, se citado) | o aluno vê que até boa fonte simplifica |
| reforça | toda aula com `⚠` no mapa de necessidades; as mais recorrentes: rótulos CAP por produto (8.5 → 11.4 → 12.5); "Redis em 100 ns" (1.1 → 6.6); "pelo menos uma vez" (7.5 → 13.2 → 12.7); números de vídeo refeitos (5.5 → 7.3 → 15.x) | o bloco "Da prática" sinaliza a opinião como opinião |
| fecha | 12.5 (classificar configurações, não produtos) · 16.1 (ADR só com números verificados) | o aluno corrige uma afirmação sozinho |

As flags de cada módulo estão na §3; a lista completa por aula, na coluna "Da prática" do mapa.

### 2.5 "A solução do especialista × a alternativa"

Postura da escola (`../../METODOLOGIA.md` §4): o especialista é a primeira fonte, não uma fonte
inquestionável. Em cada solução dele a aula responde: é a melhor opção para **esse** problema
hoje? O veredito é sempre um de três, com a regra que decide:

- **dele** (ex.: pivô da saga, sala de espera, busca no banco antes do motor, 302 para medir
  cliques, modelar o gatilho do evento pela pré-condição);
- **dele + precisão** (ex.: outbox com consumidor idempotente, reserva com `SET NX PX`, multipart
  com o tamanho de parte certo, cache-aside com proteção contra avalanche);
- **alternativa** ou **os dois pela regra** (ex.: sticky session só como ponte; sincronização por
  cursor do servidor; JWT nunca na URL; contador base62 × aleatório pela regra "link privado →
  aleatório").

| Papel | Aulas |
|---|---|
| apresenta | 00.1 (a postura) · 0.5 (YAGNI vale para capacidade especulativa, não para adiar refatoração) |
| reforça | o bloco "Da prática" de toda aula com material dele; as escadas (§2.3) são a forma visual do fio |
| fecha | 15.1 (desenho ingênuo → problemas → correções; a escolha do banco vem **depois** do padrão de acesso, diferente do roteiro dele) · 16.1 (o ADR registra as opções e a rejeitada) |

---

## 3 · Especificação dos módulos 5–16

Legenda: "Da prática" = fonte primária, como `APELIDO [mm:ss]` (apelidos no mapa de
necessidades) ou, sem material dele, o **tipo de fonte substituta** (detalhe na §4). Peças e
variantes pelos nomes da linha v1.4; padrões de tela pelo número P1–P21.

### Módulo 5 — Requisitos e estimativas
**Objetivo:** decidir com números antes de desenhar: perguntar, separar requisitos, nomear a
carga e estimar capacidade, pico, fundo e custo.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 5.1 Perguntas primeiro | perguntar o que falta (entrevista) e esclarecer tudo (cliente real) | URL [11:01]; DRIVE [42:30] | Uber · armazenamento de arquivos | checklist; P16 em embrião | os dois contextos pedem posturas diferentes |
| 5.2 RF × RNF | separar o que faz de como se comporta | SOLUC [06:01–09:01], [23:01–24:01]; TICKET [01:00–06:00] | Uber · ingressos | duas colunas | — |
| 5.3 Escalar o quê? | nomear o parâmetro de carga que importa | CQRS [03:00–07:31] | Twitter · WhatsApp · YouTube | quatro mostradores | — |
| 5.4 Capacity planning | RPS, utilização, saturação, instâncias e amplificação | EDA [11:31–12:30]; TICKET [47:00] (a conta é nossa) | checkout Black Friday | Cliente, Servidor (API), Banco; contadores nas linhas | a amplificação se conta por chamada interna |
| 5.5 Guardanapo | estimar com pico e fundo; capacidade ≠ prazo | URL [12:01–20:01]; DRIVE [05:01–06:01]; YT [04:01–05:00]; PRAZO (contraste) | YouTube · encurtador · armazenamento de arquivos | guardanapo; P5 | ⚠ estimar pela média com fator de pico; contar o tráfego de fundo (sincronização em segundo plano); "toda estimativa erra" vale para prazo, não para capacidade |
| 5.6 Leitura × escrita | decidir onde o trabalho é feito pela proporção | CQRS [03:00–07:31]; URL [09:32]; TICKET | Twitter · encurtador | P10 | ⚠ a maioria dos sistemas para usuário é de leitura pesada; meça |
| 5.7 Custo é requisito | comparar nuvem × próprio, elástico × fixo, gerenciado × próprio | SOLUC [24:30]; YT [45:01], [47:31]; ARQ5 [06:31] | startup (sim) · vídeo com CDN | duas curvas de custo | — |

**Riscos:** números de vídeo entrarem sem conta (regra: todo número é refeito); 5.4 e 5.5 se
sobreporem (5.4 = sistema que já roda; 5.5 = estimar o que ainda não existe).

### Módulo 6 — Desempenho
**Objetivo:** achar o recurso que satura primeiro e aliviá-lo com a peça mais barata que
resolve, na ordem vertical → balanceador → cache → fila.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 6.1 Throughput × latência | separar quanto aguenta de quanto demora | EDA [31:00–31:31] | Pix | estrada | — |
| 6.2 Percentis | ler p50/p95/p99 e nunca tirar média de percentis | — livro + artigo (§4) | app do iFood | histograma com cauda | — |
| 6.3 Gargalos | achar o recurso que satura primeiro | 1M [12:30]; CQRS [07:31]; CACHE [03:30–05:00]; SHARD [01:00–03:00] | clone sob carga · busca com LIKE multiplicada | P1 + P2 | — |
| 6.4 Vertical × horizontal | vertical primeiro; quando a horizontal entra; o banco por último | LB [05:32], [28:30]; CQRS [08:00–09:30] | Instagram | **Balanceador estreia**; P1, P2 | adotar o dele: vertical primeiro |
| 6.5 Balanceador e sem estado | distribuir e tirar o estado do servidor | LB (inteiro); 1M [08:01–11:31] | app com várias instâncias | Balanceador; P3 (cinco algoritmos); P8 | ⚠ sticky session é ponte de legado; L4 balanceia por conexão; TLS fica acima do TCP; o balanceador também é ponto único; global é por DNS |
| 6.6 Cache | cache-aside com invalidação e proteção contra avalanche | CACHE (laboratório); TICKET [19:30–21:01]; URL [43:00]; ponte PROXY | vitrine de e-commerce · perfil de celebridade | Cache; P21; P19 | ⚠ despejo × escrita × invalidação são três famílias; apagar depois do commit; trava de voo único; cache pela rede ≈ 0,1–0,5 ms |
| 6.7 CDN | saber o que vai para a borda | YT [45:01–46:30]; RFC 9111 | Netflix / YouTube | **variante CDN** | — |
| 6.8 Trabalho assíncrono | aceitar agora (202), processar depois; o consumidor é idempotente | 1M [33:00–35:31]; EDA [31:00–31:31]; YT [33:02]; ponte ISP [07:31] | e-mail · PDF · transcodificação | Fila; **variante Worker** | promessa explícita: idempotência na 7.5 |
| 6.9 Anti-padrões | reconhecer seis anti-padrões | CACHE; CQRS [12:01–13:02]; EDA [08:30–09:01]; SSE [17:01], [34:00]; catálogo Azure | painel lento (sim) | P2 em cada cena | — |

**Riscos:** módulo mais longo do nível 2; a 6.6 tende a passar de 850 palavras (o laboratório
de cache vai para o exercício); a 6.5 carrega muitas flags (escolher três para narrar, o resto
no glossário).

### Módulo 7 — Confiabilidade e operação
**Objetivo:** falhar sem cair: entender falhas reais, ter redundância que não falha junto, tentar
de novo sem duplicar efeito, enxergar o sistema e entregar sem parar.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 7.1 Falha × defeito | defeito → erro → falha, com casos reais | THERAC; ARIANE; FLOAT [06:02–07:30] | Therac-25 · Ariane 5 · Patriot | três quadros; P9 | ⚠ números das investigações públicas (Therac: 6 acidentes, 3 mortes; Patriot: ponto fixo de 24 bits; Ariane: política de exceção + interface, não só o estouro) |
| 7.2 Redundância e failover | manter de pé e reconhecer o modo comum | 1M [24:31], [29:00–31:30]; PLACAR [20:31]; LB [04:02]; relatório oficial do Ariane 5 | réplica no clone · Ariane 5 | **variante Réplica**; P7 | ⚠ failover entre data centers é por DNS/GSLB; a primária exige promoção e pode perder as últimas escritas; failover × cluster |
| 7.3 Noves e SLA | converter % em minutos e escrever um SLO | SOLUC [23:01–24:01] | página de status | tabela de noves | ⚠ 99,5% = 7 min 12 s por dia |
| 7.4 Degradação, retry, disjuntor | perder uma parte sem perder tudo | EDA [08:30–10:31] (abertura); núcleo em livro e docs (§4) | Netflix · marketplace com nota fiscal | P14 (✗ voltando pela cadeia); disjuntor | backoff com jitter; orçamento de retry; timeout menor que o de quem chama |
| 7.5 Idempotência | cobrar uma vez com três cliques; consumidor que aguenta duplicata | gancho ISP [07:31]; os furos de DUAL, PLACAR e SAGA; núcleo em docs (§4) | botão "pagar" · webhook do Pix | P13 (três setas, um efeito); P20 (a chave gravada na mesma transação) | ⚠ "exatamente uma vez" é efeito, nunca entrega; a chave é da intenção do cliente; guardar a resposta; prazo de retenção |
| 7.6 Observabilidade | provar que está bem e achar onde não está | EDA [32:00–33:00]; THERAC [10:24]; DUAL [15:00]; correlação por horário só dentro de um servidor (exemplo genérico nosso) | clone · Therac-25 | P9 (o trace) | ⚠ com eventos, rastrear fica mais difícil; id de correlação |
| 7.7 Deploy sem parar | rollout gradual e rollback rápido | — livro + docs (§4) | lançamento gradual | trocar o pneu andando | — |
| 7.8 Chaos engineering | quebrar de propósito para confiar | ESTUDO [17:31]; LIVROS [19:01–19:30]; *Principles of Chaos Engineering* | Chaos Monkey | — | — |

**Riscos:** a 7.5 é nova no módulo e precisa da 6.8 (fila) e da 3.3 (transação); o tom da 7.1
(vítimas reais: respeito, sem dramatização, números das fontes oficiais).

### Módulo 8 — Modelos de dados e armazenamento
**Objetivo:** escolher o modelo e o banco pelo padrão de acesso, pela consistência e pelos
números, nunca pelo rótulo.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 8.1 Relacional × documento | localidade × joins; JSONB como meio-termo | ES [10:00–11:01]; SOLUC [15:30] | LinkedIn · catálogo com atributos variados | ficha × tabelas; P7 | ⚠ frequência de acesso não é motivo para documento |
| 8.2 Chave-valor, wide-column, grafos e busca | o problema de cada tipo; a escada da busca | BUSCA (núcleo); TICKET [24:30–32:31]; CQRS [17:00–18:00]; SOLUC [15:01–16:30] | sessão · PYMK · busca do Mercado Livre · ingressos | Busca; P19 | ⚠ Cassandra é wide-column, não colunar analítico; `@@` filtra, `ts_rank` ordena; nomes com `pg_trgm` + `unaccent` |
| 8.3 Dados no disco | log, árvore B × LSM | — livro + docs + artigo (§4); gancho TICKET [27:05–31:40] (WAL → CDC) | métricas (sim) | caderno × fichário | — |
| 8.4 OLTP × análise | separar o banco que opera do que responde relatórios | CQRS [12:01–13:02] | iFood | P2 no banco | — |
| 8.5 Escolher um banco | árvore: acesso + consistência + operação + eixo PACELC da configuração | BANCO (núcleo); DRIVE [06:01–09:00]; YT e URL (contraexemplo); BUSCA [32:31–34:30] | armazenamento de arquivos · YouTube · encurtador | árvore de decisão | ⚠ rótulo CAP descreve configuração; "banco X é ruim para distribuído" é opinião; a contradição dele (wide-column por padrão em dois casos, descartado por números no terceiro) vira a regra |

**Riscos:** a 8.5 antecipar CAP (fica só o eixo; a versão completa é da 12.5); a 8.2 virar
catálogo de produtos.

### Módulo 9 — Evolução
**Objetivo:** mudar sem quebrar: simplicidade como requisito, compatibilidade nos dois
sentidos, dívida como decisão e monólito modular primeiro.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 9.1 Manutenibilidade | operar, simplificar, evoluir | PODRE; DIP [03:01] | sistema interno (sim) | quatro sintomas | os quatro sintomas são de Robert Martin (2000) |
| 9.2 Formatos e compatibilidade | compatibilidade inclui faixas de valor e premissas | ARIANE [38:00–39:01] | app antigo × API nova · Ariane 5 | P6 (16 bits); P7 | — |
| 9.3 Dívida e legado | dívida intencional × apodrecimento | PODRE (núcleo); 10ANOS [06:30]; PRAZO; ARIANE [13:31–14:30]; COLAPSO | banco antigo + app novo | duas curvas | ⚠ reuso por biblioteca antes de serviço; técnicas com nome (testes de caracterização, seams, strangler, branch by abstraction) |
| 9.4 Monólito → microsserviços | modular primeiro; extrair por motivo | MICRO (núcleo); EDA [15:00], [36:00], [40:01]; PODRE [09:00]; SHARD [40:30] | Shopify · Prime Video · Netflix | P4; P7 | ⚠ o caso Prime Video foi um componente; o mesmo artefato escala por papel; microsserviço = deploy e dono independentes; contraponto de Tilkov |

**Riscos:** sobreposição 9.4 × 14.5 (9.4 decide **se** separa; 14.5 mostra **as peças** quando
separa).

### Módulo 10 — Domínio e fronteiras
**Objetivo:** cortar o sistema pelo domínio e proteger o núcleo com portas e adaptadores.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 10.1 Subdomínios | achar o coração do negócio | MICRO [09:00–11:31]; POS [15:00]; Khononov | iFood | ilhas de tamanhos diferentes | — |
| 10.2 Bounded contexts | a mesma palavra com sentidos diferentes é fronteira | MICRO [05:06–05:12], [09:00]; ponte GETSET [13:00]; Khononov | "pedido" no iFood | três salas | — |
| 10.3 Event Storming | descobrir eventos, comandos e políticas | EDA [37:30–40:30]; QA [24:31]; Brandolini | workshop de delivery (sim) | parede de post-its | — |
| 10.4 Context map e ACL | ligar contextos sem contaminar | DIP [08:00–15:00]; ponte ADAPTER [12:30]; Khononov, Evans | gateway de pagamento | tradutor na fronteira | adaptador ≠ camada anticorrupção |
| 10.5 Limpa e hexagonal | dependência para dentro; a porta é do núcleo | DIP (núcleo); MICRO [14:00–15:00]; pontes ADAPTER, FACADE, DEMETER, LSP (≤ 1 min) | troca de gateway de pagamento · banco trocável | tomada com adaptadores; hexágono | ⚠ `Protocol` + fábrica bastam; abstrair quando embrulha IO que não controlamos **e** já há 2 implementações hoje (o Fake conta); o invariante mora onde todo caminho de escrita passa |

**Riscos:** cobertura leve dele em 10.1–10.4 (o núcleo vem do Khononov); escorregar para SOLID e
padrões (pontes de no máximo 1 minuto).

### Módulo 11 — Replicação e particionamento
**Objetivo:** distribuir dados só depois da escada, sabendo o que cada cópia e cada fatia
custa.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 11.1 Por que distribuir | a escada antes de distribuir, com números | SHARD [04:02–07:01] + números de DDIA cap. 5–6 e blogs públicos | Instagram | P1 + P2 | ele não dá números: os nossos têm fonte |
| 11.2 Réplicas e atraso | réplica para exibir, primária para decidir | CQRS [13:30–16:31]; BANCO [09:31–12:00]; 1M [14:00–18:32]; SHARD [05:01] | perfil do Instagram | variante Réplica; cronômetro do atraso | ⚠ primária/réplica; atraso normal é de ms a s; réplica escala leitura, não escrita |
| 11.3 Síncrona × assíncrona | durabilidade × latência | BANCO [13:01–15:00] | banco × curtidas | P7 | ⚠ síncrona para uma réplica ou um quórum, nunca para todas |
| 11.4 Multi-líder e quórum | conflitos; quórum ajustável | BANCO [28:00–37:31]; multi-líder do DDIA cap. 5 | Google Docs · banco wide-column | P18 | ⚠ RF=3 e QUORUM=2; R + W > RF não dá linearizabilidade; vários bancos ajustam consistência |
| 11.5 Sharding | chave de partição; faixa × hash | SHARD [14:00–29:31]; PLACAR [29:01–34:30]; URL [15:30] | Discord · SaaS multi-tenant | **variante Partição**; P5; P8 | ⚠ faixa é comum (partição por tempo); módulo é resto da divisão; aumentar partições quebra a ordem por chave |
| 11.6 Hot spots | chave quente e rebalanceamento | SHARD [15:30–18:01], [30:31] | usuário-estrela genérico · Black Friday | P8; mod 3 → mod 5 × anel | ⚠ consistent hashing não é o que todo banco faz; sufixo aleatório na chave quente |

**Riscos:** a 11.4 escorregar para rótulos de produto; a 11.5 assumir microsserviços (a chave
natural de um SaaS é o tenant, num monólito modular).

### Módulo 12 — Consistência e transações
**Objetivo:** manter invariantes com concorrência, falhas parciais e mais de um lugar para
escrever.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 12.1 Race conditions | ver a corrida e impedi-la com isolamento + restrição ou escrita atômica | THERAC [20:01–23:01] (abertura); TICKET [11:01], [36:31–42:00]; URL [42:00]; ponte STATE | Therac-25 · Sympla | P9 (dois dedos, a janela em alerta) | ⚠ o mecanismo do Therac pela investigação pública; quem impede a venda dupla não é o "C"; em READ COMMITTED checar-e-atualizar ainda é corrida; trava otimista quase não custa com pouca contenção |
| 12.2 Isolamento | níveis e a anomalia que cada um bloqueia | — livro + docs + artigo (§4); gancho TICKET [11:01] | carteira (sim) · plantão médico (write skew) | escada de níveis | — |
| 12.3 O que dá errado | rede, relógios, pausas, processo que morre | DUAL [07:00–13:01]; DRIVE [38:30]; URL [42:00]; DDIA cap. 8 | sincronização de arquivos · gerador de IDs | P9; relógios descompassados | ⚠ relógio do cliente perde mudanças; ID em cache pode repetir no failover |
| 12.4 Consistência por dado | forte, fraca, eventual; decisão × exibição | ES [24:30–26:00]; BANCO [18:30–21:00], [40:01]; CQRS [27:31–28:30]; CACHE [28:30] | vitrine × saldo | P7 | a decisão lê a fonte da verdade |
| 12.5 CAP e PACELC | a versão precisa, sobre configurações | BANCO [16:00–17:31] (o arco narrativo) | WhatsApp sem rede · saldo bancário | P18; árvore "partição? A ou C : L ou C" | ⚠ CAP só morde durante uma partição; "CA" não é escolha distribuída; prova de Gilbert e Lynch (2002); Spanner é CP; PACELC é framework |
| 12.6 ACID × BASE | o que cada um promete | SAGA [01:30–03:30] | curtidas × transferência | balança | — |
| 12.7 Dual write e outbox | gravar e avisar sem perder nem inventar | DUAL (núcleo) [07:00–13:01], [15:00], [17:30], [20:31–22:00] | checkout publicando "pedido criado" | P3 (quatro destinos); P20 | ⚠ pelo menos uma vez → consumidor idempotente; id serial não dá ordem global; vários relays com `SKIP LOCKED`; outbox genérica sem FK; 2PC é a alternativa rejeitada |
| 12.8 Saga | compensar, pivô e reexecutar | SAGA (núcleo); SHARD [34:30–37:02]; IA [07:01–08:00] | checkout de e-commerce | P11 | ⚠ passos idempotentes; estado "pendente" em vez de criar-e-cancelar; orquestração × coreografia são dois eixos; 2PC existe; compensação é operação nova; orquestrador durável não é ponto único inerente |
| 12.9 Raft | líder, maioria, log | — artigo + docs (§4) | etcd no Kubernetes | eleição de 3 nós | — |

**Riscos:** módulo mais denso do curso; 12.7 × 13.5 (a 12.7 é dona da mecânica da outbox, a
13.5 só a usa); a 12.5 precisa de 11.3–11.4 já escritas.

### Módulo 13 — Dados derivados
**Objetivo:** tratar toda cópia como derivada de uma fonte: log, lote, fluxo, eventos, CQRS e,
onde paga, event sourcing.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 13.1 Original × derivado | fonte da verdade, projeções e CDC | CQRS [21:30–24:30]; ES [32:31]; PLACAR [37:00]; ponte OCP | pedido × relatório · sincronização de arquivos | P17; WAL → CDC → Busca | ⚠ o nome certo é proliferação de cópias derivadas |
| 13.2 Fila × log | apagar × reter e reler | PLACAR [22:00–28:58]; EDA [20:31] | e-mails × histórico · placar | **variante Log**; P12 | ⚠ grupo de consumidores distribui trabalho, não deduplica; o commit do offset registra progresso; SQS × SNS é topologia |
| 13.3 Lote | processar depois, em volume | — livro + artigo + docs (§4); gancho 1M [32:15–33:45] | Retrospectiva do Spotify · fechamento mensal (sim) | Processamento em lote; caminhão | — |
| 13.4 Fluxo | processar na hora; janelas | PLACAR (só consumo do log) + livro e artigo (§4) | antifraude · posição do entregador | esteira cortada em janelas | — |
| 13.5 Orientada a eventos | desacoplar com eventos, sabendo o custo | EDA (núcleo); SAGA [17:30–24:30]; DUAL; ponte OBSERVER | marketplace: pedido → nota → entrega | P4 (espaguete → estrela); P19 | ⚠ EDA ≠ microsserviços com broker; cria duplicata, ordem, DLQ e versão de esquema; broker só quando atravessa processos ou times |
| 13.6 CQRS: a escada | separar escrita e leitura no degrau certo | CQRS (núcleo) | página de produto · painel de BI | P19; duas raias | ⚠ CQRS exige só modelos separados; réplica não é CQRS; o desenho dele é o último degrau |
| 13.7 Event sourcing | só onde paga, sabendo o custo | ES (núcleo); PLACAR [23:01] | extrato bancário | P12 (slots + projeção + snapshot) | ⚠ snapshot é da aplicação; replay não reescreve o passado (evento corretivo); validar exige append com versão esperada; um log de integração não é event store |

**Riscos:** duplicar conteúdo entre 13.6 e 13.7 (a 13.6 não usa ES); 13.3 e 13.4 sem material
dele (tom de livro: segurar com exemplo real e visual forte).

### Módulo 14 — Nuvem, custo e segurança
**Objetivo:** traduzir o desenho em serviços reais, pagar pelo pico só enquanto ele dura e
defender a borda.

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 14.1 Mapa da nuvem | conceito primeiro; equivalências AWS / GCP / Azure | YT [47:31]; SOLUC [20:01] | o clone na nuvem | as caixas viram serviços | rótulos AWS como padrão, sem promover fornecedor |
| 14.2 Auto-scaling | mínimo, pico, margem e atraso | EDA [12:30–15:00]; 1M [26:31–28:01] | Black Friday | sanfona | ⚠ o auto-scaling tem atraso: pré-escalar picos conhecidos e/ou amortecer com fila |
| 14.3 Serverless | quando funções sob demanda são a peça certa | YT [39:30]; docs do AWS Lambda | miniatura de foto · callback de transcodificação | luz com sensor | cold start e limites |
| 14.4 Segurança de infra | rede privada, WAF, DDoS, cifra em repouso, minimização | TICKET [45:01–47:31]; LB [06:31]; SENHA [35:02]; docs públicas de mitigação de DDoS; cópias derivadas: exemplo genérico nosso (conta excluída) | sala de espera · DDoS público | IP público só no Balanceador; P7 | ⚠ minimização = coletar só o necessário (LGPD art. 6º, III) |
| 14.5 Microsserviços na prática | gateway, descoberta, comunicação | SAGA [04:01]; MICRO [03:48–06:31]; TICKET [15:01] | Uber / Netflix | **variante Gateway estreia**; inventário de custo | ⚠ microsserviços não são obrigatórios num caso de entrevista; separar por motivo real (outro datastore, outro time) |

**Riscos:** desatualizar rápido (preços e nomes de serviço ficam em "valores de exemplo" com
data); parecer propaganda de fornecedor.

### Módulo 15 — Projetos de ponta a ponta
**Objetivo:** resolver um problema inteiro no roteiro da 15.1; cada aula é um caso, com
desenho ingênuo primeiro, problemas e correções (P15 + P16 + P1).

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 15.1 Roteiro da entrevista | o passo 0, entidades, um fluxo por requisito, laço ingênuo → correções | YT [01:31–11:31]; DRIVE; URL; DRIVE [42:30]; PLACAR [00:31], [16:01] | qualquer app | P15; P16; P1 | a escolha do banco vem depois do padrão de acesso |
| 15.2 Encurtador | IDs, leitura pesada, cache, 301 × 302 | URL (inteiro) | Bitly | tabela 62ⁿ; contador → base62; P13 | ⚠ aleatório + insert condicional dá ~1,1 tentativa; ofuscar não é proteger; contador em cache pode repetir no failover; o banco se justifica pelo armazenamento |
| 15.3 Feed | fan-out na escrita × na leitura × híbrido | PLACAR [45:00]; SHARD [32:31]; núcleo em livro e palestra (§4) | Twitter · Instagram | fan-out; usuário-estrela genérico | a conta do fan-out é nossa |
| 15.4a Difusão | o mesmo estado para milhões de telas | PLACAR; SSE | placar ao vivo | P13 + P3 (quatro transportes); P12 | ⚠ long polling é legítimo; Pub/Sub perde no reconectar; `Last-Event-ID`; nunca token na URL; conexões por nó contadas |
| 15.4b Chat | bidirecional, entrega, ordem, histórico | — RFC + blog de engenharia + livro (§4) | WhatsApp · Discord | linhas de vida com tiques | enviar por POST e receber por SSE é válido |
| 15.5 Checkout Black Friday | capacidade + fila + idempotência + saga | EDA [11:31]; 1M [35:01]; SAGA | Mercado Livre | fila de entrada; P11 | fecha os fios de idempotência e saga |
| 15.6 Ingressos | reserva em duas camadas; sala de espera | TICKET (inteiro); SOLUC [07:31–08:31] | Sympla | P21 (anel de 7 min); sala de espera admitindo lotes | ⚠ `SET NX PX` + liberar conferindo o dono; corrida TTL × pagamento pede escrita condicional + estorno; failover × cluster; taxa de admissão derivada da capacidade |
| 15.7 Vídeo | upload × reprodução; multipart; CDN; banda | YT (inteiro); DRIVE (multipart, retomada) | YouTube · exercício: armazenamento de arquivos | P14; partes numeradas; escada de resoluções; variante CDN | ⚠ parte ≥ tamanho ÷ 10.000; o cliente conclui o multipart; a banda é hipótese nossa |
| 15.8 Rate limiter | balde de fichas, janela deslizante, 429 | — RFC + docs + blogs (§4) | API do GitHub · o limite do clone | balde de fichas | `Retry-After`; limite distribuído com contador atômico |

**Riscos:** cada caso querer passar de 850 palavras (o roteiro da aula fica no desenho e nas
decisões; a construção vai para a aula prática do clone); repetir a 15.1 em toda aula (o trilho
P15 basta).

### Módulo 16 — Projeto final

| Aula | Objetivo em uma linha | Da prática | App | Peças · padrões | Flags |
|---|---|---|---|---|---|
| 16.1 ADR | contexto, opções, custo e dívida assumida | ARIANE [13:31–14:30]; PRAZO [17:01–19:00]; PODRE [09:32]; ARQ5 [10:31]; Nygard (2011) | o projeto-espinha · o ADR que faltou no Ariane 5 | ficha de ADR | — |
| 16.2 Projeto final | redesenhar o projeto-espinha com números | ESTUDO [14:31–18:30] | o projeto do aluno | P1 do começo ao fim | — |

**Riscos:** o aluno sem projeto próprio (a loja padrão cobre); a prova do nível 3 (entrevista
simulada) usa a rubrica da 15.1.

---

## 4 · Plano de fonte para as lacunas

Livros pela 1ª edição do DDIA (Kleppmann, 2017), que é a numeração usada em todo o curso.
Fontes da web: só o que é público; nada é citado, tudo é paráfrase nossa.

| Aula | Situação | Fontes (núcleo) | Gancho do especialista |
|---|---|---|---|
| **15.8** Rate limiter | vazia | RFC 6585 §4 (429 Too Many Requests); RFC 9110 §10.2.3 (`Retry-After`); rascunho IETF `draft-ietf-httpapi-ratelimit-headers`; docs do GitHub "Rate limits for the REST API"; blog do Stripe "Scaling your API with rate limiters" (2017); blog da Cloudflare sobre rate limiting com janela deslizante (2017); docs do Redis (`INCR` e o padrão de rate limiter); Alex Xu, *System Design Interview* vol. 1, cap. 4 | TICKET [15:01] e LB [24:00] listam limite no gateway sem explicar |
| **12.9** Raft | vazia | Ongaro e Ousterhout, "In Search of an Understandable Consensus Algorithm" (USENIX ATC 2014, versão estendida); raft.github.io (como referência de estudo; a animação não é reproduzida); DDIA cap. 9 ("Fault-Tolerant Consensus"); docs do etcd (FAQ e guia de operação); docs do Kubernetes "Operating etcd clusters" | BANCO [39:00] aponta para uma animação externa |
| **13.3** Lote | vazia | DDIA cap. 10; Dean e Ghemawat, "MapReduce: Simplified Data Processing on Large Clusters" (OSDI 2004); docs do Apache Spark (RDD Programming Guide); o que for público sobre a retrospectiva anual de música | 1M [32:15–33:45] tira o relatório pesado da requisição (contraste lote × fila) |
| **8.3** Dados no disco | vazia | DDIA cap. 3; docs do PostgreSQL ("Index Types: B-Tree", "Reliability and the Write-Ahead Log"); wiki do RocksDB (visão geral e compactação LSM); O'Neil, Cheng, Gawlick e O'Neil, "The Log-Structured Merge-Tree" (Acta Informatica, 1996) | TICKET [27:05–31:40]: o WAL como origem do CDC (liga 8.3 a 13.1) |
| **12.2** Isolamento | vazia | DDIA cap. 7 ("Weak Isolation Levels", "Serializability"); docs do PostgreSQL §13.2 "Transaction Isolation"; Berenson et al., "A Critique of ANSI SQL Isolation Levels" (SIGMOD 1995); Ports e Grittner, "Serializable Snapshot Isolation in PostgreSQL" (VLDB 2012); análises públicas do Jepsen como leitura extra | TICKET [11:01]: a confusão entre o "C" e o "I" abre a aula |
| **7.5** Idempotência (era 12.3) | fina | docs do Stripe "Idempotent requests"; blog do Stripe "Designing robust and predictable APIs with idempotency" (2017); RFC 9110 §9.2.2 (métodos idempotentes); rascunho IETF `draft-ietf-httpapi-idempotency-key-header`; documentação pública do Pix no Banco Central (identificadores da transação); Hohpe e Woolf, *Enterprise Integration Patterns* ("Idempotent Receiver") | ponte ISP [07:31] (webhook que chega duas vezes); os furos em DUAL, PLACAR e SAGA |
| **7.4** Retry e disjuntor | fina | Google, *Site Reliability Engineering* (2016), cap. 21 ("Handling Overload") e cap. 22 ("Addressing Cascading Failures"); AWS Builders' Library, "Timeouts, retries, and backoff with jitter"; AWS Architecture Blog, "Exponential Backoff and Jitter" (2015); Nygard, *Release It!* 2ª ed. (padrões de estabilidade); Azure Architecture Center (padrões Retry e Circuit Breaker) | EDA [08:30–10:31] a cascata de timeouts |
| **15.3** Feed | fina | DDIA cap. 1 ("Describing Load", o caso do Twitter); palestra pública de Raffi Krikorian sobre timelines do Twitter (QCon 2012, publicada em 2013); Alex Xu vol. 1, cap. 11; posts públicos do blog de engenharia do Instagram | PLACAR [45:00] fan-out para milhões (conta nossa); SHARD [32:31] top-N entre shards |
| 15.4b Chat | parcial | RFC 6455 (WebSocket); HTML Living Standard (WHATWG), seção de server-sent events; MDN (SSE e WebSocket API); blog de engenharia do Discord sobre armazenamento de mensagens (2017 e 2023); Alex Xu vol. 1, cap. 12 | o transporte vem da 15.4a (PLACAR, SSE) |
| 13.4 Fluxo | parcial | DDIA cap. 11; Akidau et al., "The Dataflow Model" (VLDB 2015); docs de janelas do Apache Flink e do Kafka Streams | PLACAR: consumo do log em tempo real |
| 12.3 O que dá errado | parcial | DDIA cap. 8 (relógios, pausas, verdade definida pela maioria) | DUAL [07:00–13:01] processo que morre entre dois efeitos |
| 6.2 Percentis · 7.7 Deploy | só livro (nível 2) | 6.2: DDIA cap. 1; SRE book cap. 6; Dean e Barroso, "The Tail at Scale" (CACM 2013) · 7.7: SRE book cap. 8 ("Release Engineering"); Forsgren, Humble e Kim, *Accelerate* (DORA); docs do Kubernetes (rolling update) | — ("Da prática" nosso, marcado como nosso) |

**Regra das lacunas:** a aula sem material dele não ganha "Da prática" inventado. O bloco vira
experiência nossa, marcada como nossa, ou um caso público de engenharia (com fonte na ficha).

---

## 5 · Lotes de escrita dos módulos 5–16

### 5.1 Dependências e ordem

O dono pediu para escrever todos os módulos em paralelo. O paralelismo é seguro se cada módulo
respeitar os **contratos entre módulos** abaixo; a ordem dos lotes vira a **ordem de revisão e de
integração** (quem depende de quem é lido depois).

| Lote | Módulos (em paralelo) | Depende de | Contrato que precisa estar firme |
|---|---|---|---|
| 1 | 5 · 6 · 8 · 9 · 10 (+ 00) | só módulos 0–4 | 6.8 promete a idempotência e aponta para a 7.5; 8.5 usa PACELC só como eixo; 9.4 decide **se** separa |
| 2 | 7 · 11 · 14 | lote 1 (6.4–6.8, 8.5, 9.4) | 7.5 define os termos (chave de idempotência, consumidor idempotente); 11.2 define leitura de decisão × de exibição; 14.5 estreia a variante Gateway |
| 3 | 12 · 13 | lote 2 (7.5, 11.2–11.4) | 12.7 é dona da outbox; 13.5 só a usa; 13.6 não depende de 13.7 |
| 4 | 15 | todos os anteriores | cada caso usa o trilho da 15.1 e os termos já definidos |
| 5 | 16 | 15 | a 16.2 recolhe o diário do projeto-espinha |

**Glossário compartilhado:** os termos que mais de um módulo usa (idempotência, consumidor
idempotente, outbox, leitura de decisão × de exibição, fonte da verdade, derivado, pivô, fator
de pico, tráfego de fundo) são definidos **uma vez**, na aula dona, e os outros módulos usam a
mesma palavra.

### 5.2 Orçamento de palavras de narração

600–850 palavras por aula (≈ 3,5–5 min a ~175 palavras/min), teto de 950.

| Módulo | Aulas | Palavras de narração | Lote |
|---|---:|---|---|
| 5 | 7 | 4.200–5.950 | 1 |
| 6 | 9 | 5.400–7.650 | 1 |
| 7 | 8 | 4.800–6.800 | 2 |
| 8 | 5 | 3.000–4.250 | 1 |
| 9 | 4 | 2.400–3.400 | 1 |
| 10 | 5 | 3.000–4.250 | 1 |
| 11 | 6 | 3.600–5.100 | 2 |
| 12 | 9 | 5.400–7.650 | 3 |
| 13 | 7 | 4.200–5.950 | 3 |
| 14 | 5 | 3.000–4.250 | 2 |
| 15 | 9 | 5.400–7.650 | 4 |
| 16 | 2 | 1.200–1.700 | 5 |
| **Total 5–16** | **76** | **45.600–64.600** | |

O módulo 00 (3 aulas, 1.800–2.550 palavras) vai junto com o lote 1.

---

## 6 · Passo 6: adaptar os módulos 0–4

Lista de trabalho tirada do mapa de necessidades §5, em ordem. Os roteiros v0 existem; a
adaptação é feita por um agente dono das pastas `modulo-0/` a `modulo-4/`.

1. **Alinhamento mecânico com a GRADE v2** (sem mudar a fala):
   - 1.6 renomeada "HTTP: ler uma requisição e uma resposta" (título do roteiro e linha da
     tabela do módulo 1; a pasta pode manter o slug);
   - objetivo da 3.3 com "onde a transação acaba" (G12); objetivos de 1.7, 2.3, 2.4, 4.1 e 4.4
     já batem com os roteiros;
   - referências a aulas renumeradas: `modulo-2/README.md` (decisão da 2.2: "aula 12.3" → 7.5)
     e `modulo-3/README.md` (decisão da 3.3: "C de CAP fica para a 12.6" → 12.5);
   - linha "Aplicação de referência" das fichas conforme `APLICACOES-DE-REFERENCIA.md` v1.
2. **Trocas ⚑ do "Da prática"** (maior mudança de conteúdo): 3.3 (checkout do monólito numa
   transação + o broker fora dela) → 3.4 (EXPLAIN ao vivo, GIN, custo do índice na escrita) →
   1.7 (cadeia síncrona somando latência + quem está perto da fila) → 2.1 (o serviço que conhece
   três contratos; Stripe / Mercado Pago como fecho) → 4.1 (o dono vem do token verificado;
   abertura "segurança de quem constrói ≠ ofensiva").
3. **Reescrever a 4.3 sobre a escada de ataque** (G5 não aplicada: continua uma aula, dentro
   das 850 palavras; OAuth e detalhes de sessão vão para o glossário e o exercício).
4. **Acréscimos do material dele:** 0.1 (crise do software, 4 marcos), 0.2 (o extrato), 0.3 (cada
   passo move o gargalo), 0.4 (triângulo de ferro, hash lento de propósito), 0.5 (YAGNI inteiro,
   8 conectores apagados e 1 aceso, a regra "IO que não controlamos + 2 implementações hoje"),
   1.1 (o número que não cabe, contador de 8 bits), 1.2 (uma conexão por processo), 1.3 (a GPU
   do atacante), 1.5 (L4 e L7 no balanceador), 1.6 (201, 301 × 302, 101, o trio 413/408/504),
   2.2 (endpoints dos casos), 2.3 (sincronização por cursor do servidor), 2.4 (ponte opcional
   GO, na versão precisa), 3.1 (estado derivado, cópias que sobrevivem), 3.2 (dinheiro como tipo
   de coluna), 4.2 (fecho de 30 s com disco cifrado, exemplo genérico nosso).
5. **Passada de flags de precisão** em todas as aulas (lista na coluna "Flags de precisão" do
   mapa §5).
6. **Marcar como nosso** o "Da prática" de 1.4, 2.4, 2.5, 3.5 e 4.4.
7. **TELA na linha v1.4:** peças registradas (Cliente, Servidor (API), DNS, Rede), padrões
   P1–P21 onde o mapa §5 pede (P1+P2 na 0.3; P13 na 1.6; P4+P20 na 3.3; P10 na 3.4; P5+P6 na
   4.3; P7 na 4.2).
8. **Re-produção:** 0.2 v2.1 está fora da linha v1.4 (o ✓ e a borda da pílula usam a cor de
   sucesso). Se a fala da 0.2 mudar no item 4, faz-se uma produção nova (com TTS) e o re-render
   cosmético não é necessário; senão, re-render sem TTS. O mesmo vale para a 0.1 v3 (só muda se
   a fala mudar).

---

## 7 · Impacto na produção

### 7.1 Kit: o que desenhar antes de produzir os módulos 1+

O kit lê `linha-de-design.json` v1.4 (as peças novas já estão no registro com cor e ícone; a cor
de sucesso nova é lida do JSON sem mudar código). Falta **desenhar** os sprites, na ordem da
primeira aula que os usa (um agente só mexe no kit, `../../PRODUCAO.md` §3):

| Antes do módulo | Desenhar no kit |
|---|---|
| 1 | peças Cliente, Servidor (API), DNS; a Rede como linha; P13 (linhas de vida); P6 (estrutura anotada); P14 (marca de falha com nome) |
| 3 | P4 (antes/depois fixo); P5 (tabela que muda por quadro); P10 (altura como custo); P20 (moldura de transação) |
| 4 | P7 (lado a lado de estados); cadeado e atacante como elementos de cena |
| 0.3 / 6 | P1 (quadro que cresce) e P2 (halo de gargalo); peça **Balanceador**; P3 (mesmo molde); P8 (ponto com destino fixo); P21 (anel de contagem regressiva); P19 (escada); variantes **CDN** e **Worker** |
| 7 | P9 (linha do tempo com horários); variante **Réplica** |
| 11 | P18 (régua de consistência); variante **Partição** |
| 12 | P11 (linha com ponto de não retorno) |
| 13 | P12 (fileira de slots); P17 (LOCAL × REMOTO); variante **Log** |
| 14 | variante **Gateway** |
| 15 | P15 (trilho de etapas); P16 (lista de problemas) |

### 7.2 Créditos de voz por lote

Base medida: ~3,5 mil caracteres por aula (a 0.2). Uma aula no teto de 850 palavras fica perto
de 5 mil caracteres (números por extenso aumentam o texto); a faixa abaixo usa 3,5–5 mil.
Re-render de visual não gasta voz (`../../PRODUCAO.md` §4).

| Lote | Aulas | Caracteres (aprox.) |
|---|---:|---|
| Passo 6: módulos 0–4 com fala nova | 26 | 91 mil–130 mil |
| Módulo 00 | 3 | 10,5 mil–15 mil |
| Lote 1 (5, 6, 8, 9, 10) | 30 | 105 mil–150 mil |
| Lote 2 (7, 11, 14) | 19 | 66,5 mil–95 mil |
| Lote 3 (12, 13) | 16 | 56 mil–80 mil |
| Lote 4 (15) | 9 | 31,5 mil–45 mil |
| Lote 5 (16) | 2 | 7 mil–10 mil |
| **Curso inteiro** | **105** | **≈ 368 mil–525 mil** |

Conferir o saldo antes de cada lote (`../../PRODUCAO.md` §3, item 4); uma chamada de TTS por
aula; falhou, parar e relatar.
