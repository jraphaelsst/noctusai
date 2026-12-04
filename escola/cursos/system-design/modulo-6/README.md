# Módulo 6 — Desempenho

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam |
| Objetivo do módulo | Ao final, o aluno mede desempenho do jeito certo (vazão, latência em percentis, taxa de erro), acha o recurso que satura primeiro e escolhe a correção na ordem certa: máquina maior antes de mais máquinas, servidor sem estado atrás de um balanceador, cache com contrato, CDN para o que é igual para todo mundo, fila com worker idempotente para o que é lento, e a revisão dos anti-padrões antes de comprar máquina. |
| Pré-requisito | Módulo 5 (perfil de carga, capacity planning, estimativas) · Aulas 1.6 e 1.7 (HTTP, latência) · Aulas 3.1, 3.4 e 3.5 (estado, índices, N+1) · Aula 4.3 (sessão e token) |
| Aulas | 9 |
| Duração total de narração | ≈ 33,1 min de roteiro (soma das fichas: 673 + 629 + 617 + 665 + 646 + 705 + 616 + 636 + 612 = 5.799 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | Pix (6.1) · app do iFood (6.2) · o clone sob carga (6.3) · Instagram nos primeiros anos (6.4) · app com várias instâncias (6.5) · vitrine na Black Friday e perfil muito seguido (6.6) · Netflix e YouTube (6.7) · e-mail do pedido, relatório, vídeo em processamento (6.8) · painel administrativo lento (6.9, simulado) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Renato Augusto (YouTube; lista abaixo) como primeira fonte do "Da prática" · DDIA cap. 1 (S1) · S2 K3, K5 · Mapa do Arquiteto (S3 L04, L05; lacunas G6, G7, G17; insights I1-78 a I1-85, I2-41 a I2-50) · fontes substitutas onde ele não cobre: Google SRE book e Dean e Barroso, "The Tail at Scale" (6.2); RFC 9111 e RFC 8246 (6.7); RFC 9110 (6.8); catálogo de anti-padrões do Azure Architecture Center (6.9); docs do nginx, HAProxy e Redis |
| Fio condutor | "um quadro que cresce" (P1): a "arquitetura atual" do clone, com o halo de gargalo (P2) mudando de peça a cada aula; a escada de escalar (vertical → horizontal → o banco por último, com a sua própria escada) |
| Fios que atravessam o curso | **escolher por números** (6.1–6.3 medem antes de mexer) · **escada de escalar** (6.4) · **todo padrão assíncrono termina com "quem consome é idempotente"** (6.8, ponte para a 7.5) · **correção mora na fonte da verdade; cache é experiência** (6.6) · **projeto-espinha** (G14): o exercício da 6.9 dá ao projeto do aluno um orçamento de desempenho |
| Próximo módulo | 7 · Confiabilidade e operação |
| Status | roteiros v0 das 9 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

Numeração final: **6.1 a 6.9, sem mudança**. Nenhuma das mudanças G1–G15 renumera este
módulo; a G9 só troca o objetivo da 6.4. As referências para fora do módulo já usam a
numeração nova: idempotência é a **7.5** (G4), retry e disjuntor a **7.4**, SLO a **7.3**.

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [6.1](aula-6.1-throughput-e-latencia/roteiro.md) | Throughput e latência | vazão × latência; Lei de Little; taxa de erro sempre ao lado | ~3,8 min | v0 | não produzida |
| [6.2](aula-6.2-percentis/roteiro.md) | Por que a média mente: percentis (p50, p95, p99) | percentis; medir no cliente; a cauda se multiplica; nunca média de percentis | ~3,6 min | v0 | não produzida |
| [6.3](aula-6.3-gargalos-e-saturacao/roteiro.md) | Gargalos e saturação | utilização, saturação e erros por recurso; a espera cresce antes de 100%; cada correção move o gargalo | ~3,5 min | v0 | não produzida |
| [6.4](aula-6.4-escalar-vertical-vs-horizontal/roteiro.md) | Escalar vertical vs horizontal | vertical primeiro; horizontal como complemento (teto, queda, pico curto); o banco por último, porque é o estado (G9) | ~3,8 min | v0 | não produzida |
| [6.5](aula-6.5-balanceador-e-servicos-sem-estado/roteiro.md) | Balanceador de carga e serviços sem estado | cinco algoritmos no mesmo molde; camada 4 × 7; sem estado é o alvo, afinidade é ponte | ~3,7 min | v0 | não produzida |
| [6.6](aula-6.6-cache/roteiro.md) | Cache: o que guardar e como invalidar | cache-aside; contrato por entrada (atraso aceito + evento que invalida); avalanche; tenant na chave; perder o cache custa experiência, nunca correção | ~4,0 min | v0 | não produzida |
| [6.7](aula-6.7-cdn/roteiro.md) | CDN | o que é igual para todo mundo vai para a borda; cabeçalhos de cache; nome versionado | ~3,5 min | v0 | não produzida |
| [6.8](aula-6.8-trabalho-assincrono/roteiro.md) | Trabalho assíncrono: aceitar agora, processar depois | 202 + recibo; fila como amortecedor; quando não usar; quem consome é idempotente | ~3,6 min | v0 | não produzida |
| [6.9](aula-6.9-anti-padroes-de-desempenho/roteiro.md) | Anti-padrões de desempenho | seis anti-padrões, uma cena cada; a lista como revisão; projeto-espinha: orçamento de desempenho | ~3,5 min | v0 | não produzida |

## Termos que o módulo introduz

throughput (vazão) · latência · tempo de resposta · Lei de Little · taxa de erro ·
percentil · p50 (mediana) · p95 · p99 · cauda (latência de cauda) · histograma ·
amplificação da cauda · meta de desempenho (SLO) · gargalo · utilização · saturação ·
método USE · limite de conexões · teste de carga · escalar na vertical · escalar na
horizontal · ponto único de falha · balanceador de carga · peso · réplica de leitura ·
partição (*sharding*) · escalar automático · checagem de saúde · camada 4 × camada 7 ·
rodízio · rodízio com peso · menos conexões · menor tempo de resposta · afinidade de
sessão · serviço sem estado · cache · cache-aside · hit/miss · TTL · invalidação ·
write-through · despejo (LRU, LFU) · avalanche (*stampede*) · voo único · contrato da
entrada · fonte da verdade · CDN · borda · origem · `Cache-Control` · `private`/`no-store` ·
nome versionado · purga · DNS geográfico / *anycast* · trabalho assíncrono · `202 Accepted` ·
worker · amortecedor · profundidade da fila · entrega pelo menos uma vez · idempotente ·
anti-padrão · Busy Database · No Caching · Chatty I/O · Improper Instantiation · grupo
de conexões (*pool*) · Noisy Neighbor · Retry Storm · *backoff* com *jitter* · orçamento
de desempenho. A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o Renato é a primeira fonte do "Da prática" em 8 das 9 aulas; ele não é citado, só parafraseado, e o crédito fica na linha "Fontes" de cada ficha. A 6.2 não tem material dele: o "Da prática" dela é marcado na narração como experiência nossa (mapa §1).
- 2026-12-04: **6.4 segue o objetivo novo (G9)** e a decisão #22 do mapa: vertical primeiro, horizontal como complemento (manter o nó grande e somar cópias menores com peso), e o banco por último, com a escada própria (máquina maior → índices e consultas → cache → réplicas → partições).
- 2026-12-04: **6.5 ensina os dois (decisão #23):** serviço sem estado é o alvo; afinidade de sessão é ponte de legado, com as três falhas mostradas. Algoritmo pela regra "custo parecido → rodízio; custo desigual → menos conexões ou fila" (alternativa ao rodízio/pesos do vídeo).
- 2026-12-04: **6.6 mantém o nosso + laboratório dele (decisão #24):** cache-aside, write-through e TTL; contrato por entrada (atraso aceito + evento que invalida, apagando depois do commit); avalanche e voo único; os três testes dele (muito pedido, aceita atraso, muda pouco); "perder uma chave custa experiência, nunca correção" (mapa §6, regra 4); `org_id`/tenant em toda chave (a ponte do proxy de relatório mostra a chave sem tenant como risco de vazamento). O vídeo de cache-aside dele vira o exercício-laboratório.
- 2026-12-04: precisões ensinadas onde ele simplifica (⚠): o ganho do cache é ~10× (o cache fica do outro lado da rede, 0,1–0,5 ms), não "milhares de vezes"; LRU/LFU é despejo e write-through é escrita, nenhum dos dois é invalidação; o balanceador de camada 4 distribui por conexão (por isso "não balanceou" no navegador); o balanceador é ponto único de falha; `least_time` não existe no nginx aberto; na nuvem, o preço por vCPU dentro de uma família é quase linear, então o argumento forte contra a vertical é teto + ponto único de falha, não custo; escalar automático reage atrasado (a fila segura o pico).
- 2026-12-04: **6.8 fecha com a regra do curso** "todo padrão assíncrono termina com quem consome é idempotente" (mapa §6, regra 3), que o material dele omite; a idempotência é só apresentada e aponta para a 7.5.
- 2026-12-04: nomes dos anti-padrões ficam em inglês na 6.9 (é como aparecem no catálogo público, em revisões e em entrevistas), cada um com uma tradução curta na narração.
- 2026-12-04: os números das contas da narração são escritos por extenso; nas TELAs ficam em algarismos com "valores de exemplo". A conta de banda da 6.7 (1,7 milhão × 3 Mbps ≈ 5 Tbps) é hipótese nossa, refeita a partir da flag do mapa, e é dita como "valores de exemplo".

## Peças novas propostas

Nenhuma peça nova além do **Balanceador**, que já está previsto na linha de design v1.4
(mapa §4.2; garfo de setas, cor a validar no kit). Ele **estreia no fim da 6.4** (entra na
frente das cópias com o rótulo "estreia") e é aprofundado na 6.5.

Variantes usadas (mesma cor da peça-mãe, já previstas na v1.4):
- **worker** (Servidor com engrenagem): 6.1, 6.8;
- **réplica** (Banco tracejado): 6.4, 6.9;
- **partição** (Banco com P0/P1): 6.4;
- **CDN** (Armazenamento de arquivos tracejado): 6.7.

Elementos de cena que **não** são peças: estrada com faixas (6.1), ampulheta (6.3),
histograma e fileira de cem pontos (6.2), cartão de contrato da entrada do cache (6.6),
mapa-múndi em traço simples (6.7), painel administrativo genérico (6.9). Padrões de tela
usados: P1, P2, P3, P7, P8, P14, P19, P20, P21.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 6.1 | Pix | real | "quantas por segundo" (quem opera) × "quanto demora a minha" (quem usa); nenhum número oficial é citado, só valores de exemplo |
| 6.2 | app do iFood | real | tempo de abertura do app: a média boa e as reclamações; o aluno mede o p95 no clone |
| 6.3 | o clone sob teste de carga | real (clone) | o halo descendo do servidor para o banco; a busca com `LIKE '%…%'` multiplicada |
| 6.4 | Instagram nos primeiros anos | real | app em muitas máquinas iguais; o Postgres por último, primeiro com réplicas e depois particionado |
| 6.5 | qualquer app com várias instâncias | real | o clone com três cópias atrás de um nginx ou HAProxy, trocando o algoritmo |
| 6.6 | vitrine de e-commerce na Black Friday · perfil muito seguido | real | as "categorias em destaque" repetidas milhares de vezes; o dado velho; a avalanche quando a chave vence no pico |
| 6.7 | Netflix · YouTube | real | a borda na frente do armazenamento de vídeo; servidores da Netflix dentro dos provedores |
| 6.8 | e-mail do pedido · relatório em PDF · vídeo em processamento | real | o recibo `202`; a fila como amortecedor; o e-mail duplicado e o aviso de pagamento repetido |
| 6.9 | painel administrativo lento de um sistema interno | simulado | um anti-padrão por cena |

Nenhuma marca, logo ou tela real é desenhada: os apps são nomeados só na narração.

## Fontes do Renato

Vídeos usados (ids do YouTube; crédito por aula na linha "Fontes" de cada ficha):
`8xFBQc1A4B8` · `vRO0UfvsbDw` · `9g7twJrXqoY` · `8Z8JAtEEan0` · `xJllDyCIyws` ·
`hhy6EDDjy-o` · `JXeJUfBCg4U` · `mKIltWid_L0` · `3XSijmIZxXU` · `m_anIoKW7Jg` ·
`el1MtIPXTqo` · `JBivKeZVex0` · `jHbI9ej5O1Y` · `uiT4oK19hu4`.
