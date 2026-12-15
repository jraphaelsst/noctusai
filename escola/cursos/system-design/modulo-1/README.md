# Módulo 1 — Como o computador e a rede funcionam

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno sabe o que acontece por baixo de um clique: onde o dado mora na máquina (memória × disco), como o sistema operacional reparte a máquina (processos, threads, conexões), como um servidor atende muita gente (concorrência × paralelismo), o caminho cliente → servidor → banco, a rede (IP, DNS, TCP, UDP), a língua da web (HTTP) e por que a distância custa tempo. |
| Pré-requisito | Módulo 0 |
| Aulas | 7 |
| Duração total de narração | ≈ 78,9 min de roteiro, sem teto por aula (soma das fichas: 2.098 + 1.947 + 1.758 + 1.622 + 2.364 + 2.048 + 1.972 = 13.809 palavras a ~175 palavras/min), mais as pausas de interação; nenhuma aula produzida nesta fase (só conteúdo, decisão do dono 2026-12-15) |
| Aplicações de referência | buscador do Google · servidor web local (simulado) · WhatsApp · quebra de senhas (simulada) · Instagram ("curtir") · YouTube (abrir o site, API de vídeos) · encurtador e upload grande (simulados) · chamada de vídeo · marketplace com nota fiscal e fila de ingressos (simulados) · Netflix e YouTube servindo do Brasil — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | S3 L03 e L04 (fase 1 do roadmap; lacuna G5) e insights I1-17, I1-18, I1-20, I1-21, I1-22, I1-26, I1-30 a I1-33, I1-39, I1-45, I1-110 · DDIA cap. 1 (S1: latência × tempo de resposta, medir do lado do cliente) · fontes primárias onde S1–S3 não cobrem: RFCs 768, 791, 1034/1035, 5737, 6585, 8446, 9000, 9110, 9111, 9114, 9293; MDN; documentação do PostgreSQL e do Linux; relato público da equipe do WhatsApp (2012); páginas públicas do Netflix Open Connect e do Google Global Cache |
| Fio condutor | o caminho de um clique: da máquina (1.1–1.3) ao caminho cliente → servidor → banco (1.4), à rede por baixo dele (1.5–1.6) e ao custo de cada viagem (1.7). As peças Cache e Banco de dados do módulo 0 reaparecem como consequência da física (1.1, 1.7). |
| Projeto-espinha | o exercício da 1.7 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **o caminho da requisição "ver produto"** (DNS → TCP/TLS → HTTP → servidor → banco) com orçamento de latência; fecha com uma frase de decisão e a ida e volta em ms. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 2 · APIs: o contrato do sistema |
| Status | roteiros v1 das 7 aulas (2026-12-04): v0 adaptado com o material do especialista (E1) (passo 6); revisão de conteúdo e enriquecimento em 2026-12-05 (aplicada por recomendação); aguardando o primeiro aluno e a revisão do dono |
| Fontes do especialista (E1) | YouTube `E1:V35` · `E1:V30` · `E1:V22` (1.1) · `E1:V11` (1.2, 1.6) · `E1:V19` (1.3) · `E1:V15` (1.4, 1.6) · `E1:V13` (1.5) · `E1:V27` · `E1:V20` (1.6) · `E1:V21` · `E1:V17` (1.7). Crédito só aqui e nas fichas, com timestamp; nada narrado, nada citado. |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [1.1](aula-1.1-computador-memoria-e-processador/roteiro.md) | Computador, memória e processador | memória rápida e volátil × disco lento e persistente; por que o cache existe (em cada nível); todo número tem tamanho (16 bits, 8 bits, 32 × 64 bits) | ~12,0 min | v1 | não produzida |
| [1.2](aula-1.2-sistema-operacional-processos-e-threads/roteiro.md) | Sistema operacional, processos e threads | processo × thread; por que conexões têm limite; a conta do pool (e cada cópia traz o seu); uma conexão por processo, não por cliente | ~11,1 min | v1 | não produzida |
| [1.3](aula-1.3-concorrencia-vs-paralelismo/roteiro.md) | Concorrência vs paralelismo | organizar × executar ao mesmo tempo; nunca segurar o laço de eventos; corrida corrigida em um passo; Amdahl com número; o paralelismo do atacante | ~10,0 min | v1 | não produzida |
| [1.4](aula-1.4-cliente-e-servidor/roteiro.md) | Cliente e servidor | o caminho da curtida em 5 passos; papéis, não máquinas; quem pediu vem da credencial; quando usar atualização otimista; três resultados de uma chamada (certo, erro, não sei) | ~9,3 min | v1 | não produzida |
| [1.5](aula-1.5-internet-ip-dns-tcp-e-udp/roteiro.md) | Internet: IP, DNS, TCP e UDP | o que acontece depois do Enter; validade do DNS na migração; TCP × UDP; HTTP/3 sobre QUIC; balanceador de camada 4 × 7 | ~13,5 min | v1 | não produzida |
| [1.6](aula-1.6-http-em-10-minutos/roteiro.md) | HTTP: ler uma requisição e uma resposta | métodos, status, cabeçalhos, cache HTTP; 201 + Location, 301 × 302, 101, 413/408/504; cache compartilhado e `private` | ~11,7 min | v1 | não produzida |
| [1.7](aula-1.7-latencia-e-fisica/roteiro.md) | Latência é física | piso físico da ida e volta; banda ≠ latência; as duas saídas: aproximar o dado e cortar viagens (cadeia síncrona, fila de ingressos); não aproximar só metade | ~11,3 min | v1 | não produzida |

## Termos que o módulo introduz

processador (CPU) · memória (RAM) · disco (SSD, HD) · volátil × persistente · leitura
sequencial · bit · estouro (*overflow*) · sistema operacional · processo · thread · escalonador · troca de contexto ·
descritor (arquivo aberto) · pool de conexões · instância única · container · concorrência · paralelismo ·
núcleo · laço de eventos · condição de corrida · placa de vídeo (GPU) · cliente · servidor · requisição ·
resposta · API · credencial · atualização otimista · ponto a ponto · endereço IP ·
pacote · roteador · DNS · resolvedor · TCP · UDP · aperto de mão · porta · TLS ·
QUIC e HTTP/3 · balanceador · camada 4 × camada 7 · HTTP · método · idempotente · método seguro · cabeçalho · corpo ·
código de status · JSON · `Cache-Control` · ETag e 304 · `Location` · 301 × 302 · 101 · 413/408/504 · sem estado · latência ·
ida e volta (RTT) · tempo de resposta · banda · fibra óptica · CDN · cadeia síncrona · fila virtual · medir do lado do
cliente · cache do processador · inteiro de 32 e de 64 bits · ponto flutuante (1.1) · intermediário de conexões (1.2) ·
lei de Amdahl · chamada bloqueante (1.3) · resultado desconhecido (1.4) · validade do DNS (TTL) · bloqueio de cabeça de
fila (1.5) · cache compartilhado · `private` e `no-store` (1.6) · consulta dentro de um laço (N+1, apresentada; aula
própria em 3.5) (1.7). A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: ritmo dinâmico. Todas as aulas foram escritas para ~175 palavras/min (alvo
  de 600 a 850 palavras de narração); as estimativas de tempo de cada seção foram
  calculadas a partir da contagem real de palavras.
- 2026-12-04: números na NARRAÇÃO por extenso; na TELA, em dígitos e com a nota
  "valores de exemplo" (ou "ordens de grandeza") quando ilustrativos. Endereços IP na
  tela saem das faixas reservadas para documentação (RFC 5737), nunca de um serviço real.
- 2026-12-04: latências de hardware e de rede são ensinadas como **ordem de grandeza**
  (memória ~100 ns, SSD ~100 µs, HD ~10 ms; ida e volta São Paulo → EUA ~120 ms), não
  como valores exatos, porque mudam com o equipamento e o caminho.
- 2026-12-04: versões precisas onde a fonte (S3) simplifica: o limite de conexões não é
  o número de portas (1.2); HTTP/3 roda sobre QUIC/UDP e é usado amplamente na web, não
  "principalmente em IoT e VR", como afirma a fonte (I1-45, marcada como opinião dela)
  (1.5); 4xx não se repete igual, com a exceção do 429 (1.6); latência ≠ tempo de
  resposta (1.7, DDIA).
- 2026-12-04: apps reais são citados na narração; na tela, só formas genéricas, sem
  marca nem layout do original.
- 2026-12-04: a aula 1.6 foi renomeada para "HTTP: ler uma requisição e uma resposta",
  como na GRADE v2. A pasta continua `aula-1.6-http-em-10-minutos` **de propósito**: a
  GRADE e outros arquivos apontam para ela, e trocar o slug quebraria esses links.
- 2026-12-04 (passo 6, adaptação com o especialista (E1)): os "Da prática" de 1.2, 1.3, 1.5
  e 1.7 usam casos dele, em nossas palavras; 1.1 ganha a seção "Todo número tem
  tamanho"; 1.4 ganha a ponte "quem pediu vem da credencial, não do corpo"; 1.6 ganha
  a seção "Três respostas que mudam o desenho". Versões precisas ensinadas: escada de
  latências pela tabela padrão e cache pela rede em 0,1–0,5 ms (1.1); Ariane e Therac
  pelos relatórios oficiais (1.1); instância única criada na partida e sem estado por
  requisição é certa, o acesso global é o problema (1.2); a conta de GPU do vídeo é
  ilustrativa e a proteção contra corrida quase não custa com pouca disputa (1.3); TLS
  fica acima do TCP (1.5); 302 vence por medição e controle, `Cache-Control` ajusta,
  307/308 existem, 504 vem do intermediário (1.6); a cadeia síncrona soma 3,3 s, não
  3,5 s (1.7).
- 2026-12-04: referências cruzadas conferidas com a GRADE v2 (G1–G4): este módulo não
  cita aulas renumeradas (idempotência de negócio agora é a 7.5; módulo 12 com 12.7
  dual write, 12.8 saga, 12.9 Raft).
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura, B1): a 1.7 ganha o bloco "Exercício: fechamento do módulo no projeto-espinha" (30 a 60 min, fecha com uma frase de decisão e um número). É só exercício: a narração não mudou. A escada completa está em `../APLICACOES-DE-REFERENCIA.md`.
- 2026-12-05: **revisão de conteúdo e enriquecimento** (aplicada por recomendação, dono avalia). As 7 aulas cresceram de ~600–850 para ~890–1.040 palavras (teto de ~6 min por aula). Por aula: caches dentro do processador e identificadores/contadores em 64 bits, com o caso público do contador de visualizações (1.1); a conta do pool e a armadilha "cada cópia do servidor traz o seu pool" (1.2); nunca segurar o laço de eventos, corrida corrigida com gravação condicional e Amdahl com número (1.3); quando usar atualização otimista e os três resultados de uma chamada pela rede (1.4); validade do DNS na migração e QUIC sem bloqueio de cabeça de fila (1.5); idempotência é sobre o estado, não a resposta, e o cache compartilhado que serve dado de outra pessoa, com o caso público da Steam, 2015 (1.6); não aproximar só metade, servidor perto e banco longe (1.7). Os testes passaram de perguntas de memória para cenários de decisão.
- 2026-12-05: **bloco "Com a IA"** (≈ 25–35 s, entre "Da prática" e "Fechamento") em todas as 7 aulas: o que pedir à IA sobre o tema e os 2–3 erros típicos de um assistente que o aluno precisa pegar (cache "em nanossegundos", 32 bits e ponto flutuante; conexão por requisição e transação aberta durante chamada externa; chamada bloqueante, corrida em três passos e teste em sequência; dono lido do corpo, otimismo em pagamento, repetição sem idempotência; desligar a verificação do TLS; 200 com erro, dado pessoal sem `private`, credencial no endereço; apertos de mão esquecidos, chamadas paralelas somadas, consulta dentro de laço). Aplicado por recomendação (dono avalia); nenhuma aula foi pulada, porque nenhuma é só conceitual.
- 2026-12-05: precisões: "um processador comum tem 16 núcleos" virou "de 8 a 16" (1.3); "quem começa a conversa é sempre o cliente" ganhou a ressalva da conexão aberta e da notificação (1.4); a dica de DNS foi para a seção de conceito, para o "Da prática" da 1.5 ficar no limite de 60 s.
- 2026-12-15: **revisão 2 (destrinchar antes de perguntar)**, as 7 aulas (skill `escola-conteudo-e-perguntas`, aplicada por recomendação, dono avalia): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos O1–O7, banco com gabarito comentado e erro típico, conferência nos dois sentidos) — 14/14/14/13/14/15/14 perguntas — e a seção "Para aprofundar (leitura, fora do vídeo)" no roteiro: 1.1 A1–A4 (medir sem o cache do sistema, a conta dos bits e `smallint`/`integer`/`bigint`, 0,1 + 0,2 e dinheiro, memória × armazenamento); 1.2 A1–A4 (pool com pico, folga e conexões reservadas; `ulimit -n`, `max_connections`, `pg_stat_activity`; container × máquina virtual; o limite de portas de quem conecta); 1.3 A1–A4 (a conta da espera, Amdahl com N núcleos, gravação condicional e `UPDATE 0`, conta pesada fora do laço e GIL); 1.4 A1–A3 (achar a requisição no navegador, definir × somar e o "não sei", quando a tela se adianta); 1.5 A1–A6 (IPv6 e portas, ler `dig` e `curl -v`, erro por etapa, conta da migração de DNS, idas e voltas por etapa); 1.6 A1–A5 (aba Rede, texto × binário, 401/403/404, `no-cache` × `no-store` × `private`, repetir ou não); 1.7 A1–A4 (conta do piso, `ping` e `curl -w` acumulado, banda × latência, sequência × paralelo). Testes com ponteiros (`→ §n`, `→ An`). Narração sem mudança de tamanho em nenhuma aula. Correções de precisão: exercício da 1.1 (o arquivo recém-gerado já estava no cache do sistema; agora esvazia o cache antes de medir); teste 3 da 1.5 (o `curl` mostra `Trying …`/`timed out`, não "conectando…"); abertura da 1.6 ("um pedido", não "um texto", porque HTTP/2 e /3 são binários); resposta do teste da 1.6 que cobrava o 404 que esconde a existência agora aponta para A3, que o ensina. Objetivos e resumos da tabela de aulas não mudaram.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): nada de leitura fora do vídeo; a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado, sem teto de 6 min (aula longa ganha capítulos e checagens). Cada roteiro ganhou a seção "Aprofundando" logo antes do Da prática, com as mesmas partes A1, A2… (os ponteiros `→ An` dos testes e bancos continuam valendo), em TELA + NARRAÇÃO; marcas [não verificado] viraram notas internas não narradas. Narração por aula, em palavras: 1.1 1.922 (Aprofundando A1–A4, 887); 1.2 1.776 (Aprofundando A1–A4, 814); 1.3 1.580 (Aprofundando A1–A4, 689); 1.4 1.477 (Aprofundando A1–A3, 574); 1.5 2.192 (Aprofundando A1–A6, 1.166); 1.6 1.894 (Aprofundando A1–A5, 895); 1.7 1.831 (Aprofundando A1–A4, 884). Total do módulo: 12.672 palavras (~72,4 min). Produção de mídia fica para depois: nesta fase, só esqueleto e conteúdo.
- 2026-12-15: **ordem Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3). O "Com a IA" de cada aula, por último antes do fechamento, demonstra a aula com uma IA (o Claude Code como exemplo, "ou a IA que você usa") em duas partes com TELA e NARRAÇÃO: **IA1, o básico com a IA** (o pedido, uma resposta plausível e o que conferir) e **IA2, aprofundando com a IA** (1 a 3 partes do Aprofundando aplicadas, com os erros típicos da IA que o aluno pega na revisão; os erros da versão anterior foram todos mantidos). Dependência corrigida: 1.2 A2 (a transação aberta esperando um serviço externo, que só o Com a IA explicava, entra no próprio A2). Bancos: 1.3, 1.4 e 1.5 ganharam uma pergunta de interpretar a saída da IA (P15, P14, P15); as outras já tinham. Narração por aula, em palavras: 1.1 2.098; 1.2 1.947; 1.3 1.758; 1.4 1.622; 1.5 2.364; 1.6 2.048; 1.7 1.972. Total do módulo: 13.809 palavras (~78,9 min).

## Peças novas propostas

Conceitos que aparecem na TELA deste módulo e ainda não estão no registro da
`../LINHA-DE-DESIGN.md` §3. Os roteiros usam sempre estes nomes; **nenhuma cor foi
escolhida**: cor e ícone ficam para quem mantém a linha de design.

| Peça proposta | Nome usado na TELA | Estreia | Recorrência esperada |
|---|---|---|---|
| Cliente | **Cliente** (celular e navegador) | 1.4 | todo desenho de caminho de requisição (módulos 2, 4, 6, 15) |
| Servidor / API | **Servidor (API)** | 1.4 (citado em 1.2) | quase todas as aulas a partir daqui; a linha já a lista como "provável" |
| Rede | **Rede** | 1.4 | 1.5, 1.7, módulos 6, 11 e 12 |
| DNS | **DNS** | 1.5 | 6.7 (CDN), 14 (nuvem) |

Atualização 2026-12-04 (linha de design v1.4): Cliente, Servidor (API), DNS e Rede já
estão registrados, e o **Balanceador** entrou como peça nova (aparece aqui na 1.5 e
na 1.6, antes da estreia no módulo 6). Este módulo não propõe peça nova.

Elementos de apoio deste módulo, que talvez não precisem virar peça recorrente (decisão
da linha de design): **Processador (CPU)**, **Memória (RAM)** e **Disco (SSD ou HD)**
(1.1, 1.2, 1.7). Voltam como referência em cache (6.6) e em armazenamento (8.3).
Peças já registradas usadas aqui, com os mesmos nomes: Banco de dados, Cache, Busca.

## Aplicações de referência

| Aula | Aplicação | Tipo |
|---|---|---|
| 1.1 | buscador do Google (respostas vindas da memória) · script que lê um CSV grande · Ariane 5 e Therac-25 (número que não cabe) | real · simulada · real (histórico) |
| 1.2 | servidor web local recebendo muitas conexões; o aluno mede no próprio computador · tela de tempo real com uma conexão ao cache por usuário | simulada |
| 1.3 | WhatsApp (milhões de conexões abertas por servidor) · quebra de uma base de senhas vazada, sem marca | real · simulada |
| 1.4 | o toque em "curtir" no Instagram | real |
| 1.5 | abrir youtube.com · uma chamada de vídeo (UDP) · balanceador de camada 4 × 7 | real · simulada |
| 1.6 | a API de um app de vídeos (lista de vídeos de um canal), desenhada com domínio de exemplo · encurtador de links (301 × 302) · upload de arquivo grande (413/408/504) | real · simulada |
| 1.7 | Netflix e YouTube servindo do Brasil × dos EUA (cache dentro dos provedores) · marketplace fechando pedido com nota fiscal · abertura de venda de ingressos | real · simulada |
