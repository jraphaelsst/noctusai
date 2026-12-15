# Módulo 6 — Desempenho

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam |
| Objetivo do módulo | Ao final, o aluno mede desempenho do jeito certo (vazão, latência em percentis, taxa de erro), acha o recurso que satura primeiro e escolhe a correção na ordem certa: máquina maior antes de mais máquinas, servidor sem estado atrás de um balanceador, cache com contrato, CDN para o que é igual para todo mundo, fila com worker idempotente para o que é lento, e a revisão dos anti-padrões antes de comprar máquina. |
| Pré-requisito | Módulo 5 (perfil de carga, capacity planning, estimativas) · Aulas 1.6 e 1.7 (HTTP, latência) · Aulas 3.1, 3.4 e 3.5 (estado, índices, N+1) · Aula 4.3 (sessão e token) |
| Aulas | 9 |
| Duração total de narração | ≈ 98,2 min de roteiro, sem teto de tempo por aula (soma das fichas: 1.832 + 1.826 + 1.746 + 2.088 + 1.788 + 2.034 + 1.889 + 2.137 + 1.843 = 17.183 palavras a ~175 palavras/min, depois de o "Com a IA" virar demonstração em duas partes, 2026-12-15), mais as pausas de interação. Antes disso: ≈ 87,7 min de roteiro, sem teto de tempo por aula (soma das fichas: 1.594 + 1.609 + 1.557 + 1.891 + 1.608 + 1.824 + 1.696 + 1.916 + 1.656 = 15.351 palavras a ~175 palavras/min, depois de o "Para aprofundar" virar a seção narrada "Aprofundando", 2026-12-15), mais as pausas de interação. Antes disso (revisão 2): ≈ 45,1 min (7.910 palavras). Antes da revisão de conteúdo de 2026-12-05: ≈ 33,1 min |
| Aplicações de referência | Pix (6.1) · app do iFood (6.2) · o clone sob carga (6.3) · Instagram nos primeiros anos (6.4) · app com várias instâncias (6.5) · vitrine na Black Friday e perfil muito seguido (6.6) · Netflix e YouTube (6.7) · e-mail do pedido, relatório, vídeo em processamento (6.8) · painel administrativo lento (6.9, simulado) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | E1 (vídeos lista abaixo) como primeira fonte do "Da prática" · DDIA cap. 1 (S1) · S2 K3, K5 · S3 (S3 L04, L05; lacunas G6, G7, G17; insights I1-78 a I1-85, I2-41 a I2-50) · fontes substitutas onde ele não cobre: Google SRE book e Dean e Barroso, "The Tail at Scale" (6.2); RFC 9111 e RFC 8246 (6.7); RFC 9110 (6.8); catálogo de anti-padrões do Azure Architecture Center (6.9); docs do nginx, HAProxy e Redis |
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
| [6.1](aula-6.1-throughput-e-latencia/roteiro.md) | Throughput e latência | vazão × latência; Lei de Little nos dois sentidos (teto de vazão de um pool); taxa de erro sempre ao lado, incluindo a resposta tarde demais | ~10,5 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.2](aula-6.2-percentis/roteiro.md) | Por que a média mente: percentis (p50, p95, p99) | percentis; medir no cliente; a cauda se multiplica; nunca média de percentis; omissão coordenada no gerador de carga; meta como contagem | ~10,4 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.3](aula-6.3-gargalos-e-saturacao/roteiro.md) | Gargalos e saturação | utilização, saturação e erros por recurso; média da máquina esconde o núcleo a 100%; a espera cresce antes de 100%; conexões: subir o limite piora; cada correção move o gargalo | ~10,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.4](aula-6.4-escalar-vertical-vs-horizontal/roteiro.md) | Escalar vertical vs horizontal | vertical primeiro (com os processos ajustados); horizontal como complemento (teto, queda, pico curto); o banco por último, porque é o estado (G9); recurso finito: sirva o recurso escasso (controle de admissão) | ~11,9 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.5](aula-6.5-balanceador-e-servicos-sem-estado/roteiro.md) | Balanceador de carga e serviços sem estado | cinco algoritmos no mesmo molde; camada 4 × 7; sem estado é o alvo, afinidade é ponte; conexões longas e tempo ocioso | ~10,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.6](aula-6.6-cache/roteiro.md) | Cache: o que guardar e como invalidar | cache-aside; contrato por entrada (atraso aceito + evento que invalida); avalanche; tenant na chave; cache de negativos; perder o cache custa experiência, nunca correção | ~11,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.7](aula-6.7-cdn/roteiro.md) | CDN | o que é igual para todo mundo vai para a borda; cabeçalhos de cache; nome versionado e página de entrada em `no-cache`; endereço assinado por pedido derrota a borda | ~10,8 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.8](aula-6.8-trabalho-assincrono/roteiro.md) | Trabalho assíncrono: aceitar agora, processar depois | 202 + recibo; fila como amortecedor; escalar workers pela profundidade da fila, uma fila por tipo; fila de falhas; quando não usar; quem consome é idempotente | ~12,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [6.9](aula-6.9-anti-padroes-de-desempenho/roteiro.md) | Anti-padrões de desempenho | seis anti-padrões (de dez do catálogo), uma cena cada; tentativas que se multiplicam na cadeia; tempo-limite; a lista como revisão; projeto-espinha: orçamento de desempenho | ~10,5 min | v0 | não produzida (fase de conteúdo, sem mídia) |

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
de desempenho. Acrescentados na revisão de 2026-12-05: omissão coordenada · gerador de
ritmo fixo · intermediário de conexões · controle de admissão · sala de espera · conexão
longa · tempo ocioso · cache de negativos · `no-cache` · endereço assinado · idade da
mensagem mais antiga · fila de falhas · tempo-limite. O grupo de conexões passa a estrear
na 6.1. A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o especialista é a primeira fonte do "Da prática" em 8 das 9 aulas; ele não é citado, só parafraseado, e o crédito fica na linha "Fontes" de cada ficha. A 6.2 não tem material dele: o "Da prática" dela é marcado na narração como experiência nossa (mapa §1).
- 2026-12-04: **6.4 segue o objetivo novo (G9)** e a decisão #22 do mapa: vertical primeiro, horizontal como complemento (manter o nó grande e somar cópias menores com peso), e o banco por último, com a escada própria (máquina maior → índices e consultas → cache → réplicas → partições).
- 2026-12-04: **6.5 ensina os dois (decisão #23):** serviço sem estado é o alvo; afinidade de sessão é ponte de legado, com as três falhas mostradas. Algoritmo pela regra "custo parecido → rodízio; custo desigual → menos conexões ou fila" (alternativa ao rodízio/pesos do vídeo).
- 2026-12-04: **6.6 mantém o nosso + laboratório dele (decisão #24):** cache-aside, write-through e TTL; contrato por entrada (atraso aceito + evento que invalida, apagando depois do commit); avalanche e voo único; os três testes dele (muito pedido, aceita atraso, muda pouco); "perder uma chave custa experiência, nunca correção" (mapa §6, regra 4); `org_id`/tenant em toda chave (a ponte do proxy de relatório mostra a chave sem tenant como risco de vazamento). O vídeo de cache-aside dele vira o exercício-laboratório.
- 2026-12-04: precisões ensinadas onde ele simplifica (⚠): o ganho do cache é ~10× (o cache fica do outro lado da rede, 0,1–0,5 ms), não "milhares de vezes"; LRU/LFU é despejo e write-through é escrita, nenhum dos dois é invalidação; o balanceador de camada 4 distribui por conexão (por isso "não balanceou" no navegador); o balanceador é ponto único de falha; `least_time` não existe no nginx aberto; na nuvem, o preço por vCPU dentro de uma família é quase linear, então o argumento forte contra a vertical é teto + ponto único de falha, não custo; escalar automático reage atrasado (a fila segura o pico).
- 2026-12-04: **6.8 fecha com a regra do curso** "todo padrão assíncrono termina com quem consome é idempotente" (mapa §6, regra 3), que o material dele omite; a idempotência é só apresentada e aponta para a 7.5.
- 2026-12-05: **bloco "Com a IA" em todas as 9 aulas** (aplicada por recomendação, dono avalia): logo antes do "Fechamento" (depois de "Da prática"; na 6.7 e na 6.9, cuja ordem já era "Da prática" → "O que você abre mão", depois deste último), ≈ 30–35 s, com o cartão "peça à IA" e o cartão "confira" no formato da aula 1.1. Os erros típicos escolhidos: script de carga que conta erro como sucesso e sem rampa (6.1); média de p99 por servidor e gerador que espera a resposta (6.2); receita pronta "aumente o limite" e CPU média (6.3); horizontal/orquestrador no primeiro passo e máquina maior sem ajustar processos (6.4); rota de saúde que consulta o banco e estado escondido (6.5); chave sem tenant e apagar antes do commit (6.6); `index.html` com validade longa e API pessoal marcada como pública (6.7); confirmar a mensagem antes do trabalho e tentar para sempre (6.8); chamada sem tempo-limite com tentativas em laço e N+1 escondido pelo ORM (6.9).
- 2026-12-05: revisão de conteúdo e enriquecimento (aplicada por recomendação, dono avalia). Precisões novas: a purga das CDNs hoje leva segundos, e o argumento do nome versionado passa a ser o cache do navegador, que a purga não alcança (6.7); a Lei de Little vale para médias com o sistema estável (6.1); o catálogo de anti-padrões tem dez, a aula escolhe seis (6.9). Profundidade nova vinda da caixa de ferramentas do especialista: `least_conn` e tempo ocioso para conexões longas (6.5), profundidade da fila por tipo de job como sinal de escala (6.8), endereço assinado por pedido derrota a CDN (6.7), "sirva o recurso escasso" (6.4). Testes trocados por cenários de decisão.
- 2026-12-04: nomes dos anti-padrões ficam em inglês na 6.9 (é como aparecem no catálogo público, em revisões e em entrevistas), cada um com uma tradução curta na narração.
- 2026-12-04: os números das contas da narração são escritos por extenso; nas TELAs ficam em algarismos com "valores de exemplo". A conta de banda da 6.7 (1,7 milhão × 3 Mbps ≈ 5 Tbps) é hipótese nossa, refeita a partir da flag do mapa, e é dita como "valores de exemplo".
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 6.4 passa a mostrar a escada do banco com os seis degraus da 11.1 (… réplicas → partição na mesma máquina → sharding); 6.5 cita a sessão em memória da 3.1; 6.9 lembra a conta de retentativas da 5.4.

- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`): as 9 aulas ganharam `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, 15–16 perguntas com gabarito, erro típico e ponteiro; 140 no módulo) e a seção "Para aprofundar" (31 A-itens), quase todos para ensinar o **como fazer** que os exercícios já pediam: ler a saída de um teste de carga e achar o tamanho do pool (6.1), percentil com a mão e ritmo fixo (6.2), comandos por recurso (6.3), processos × núcleos e preço na nuvem (6.4), configuração do nginx/HAProxy e checagem de saúde (6.5), comandos do Redis e taxa de acerto (6.6), cabeçalhos de cache e chave de cache (6.7), confirmação, `202` e contas da fila (6.8), orçamento de tentativas e tempo-limite em cadeia (6.9). Precisões corrigidas: TELA da 6.2 ("três" → "quatro" cartões); glossário da 6.6 (LFU); 6.8 §4 (o registro na mesma transação só vale quando o efeito é gravar no banco); 6.9 (a conta das 27 tentativas e "até 3 vezes" = 4 tentativas; conexões "no pico, milhares"). O A2 da 6.3 reconcilia o "50% → 2×" da 5.4 com o "50% → 1×" da 6.3 (espera na fila × tempo de resposta). Narração: só 6.8 (892 → 897) e 6.9 (798 → 806) mudaram. Objetivos das aulas sem mudança. Ponteiros de cobrança só para aulas anteriores.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono: a aula tem o conteúdo inteiro, básico e depois aprofundamento, tudo narrado; sem teto de tempo; nada de leitura complementar fora do vídeo). Nas 9 aulas, os 31 itens A viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo, logo antes de "Da prática"; ponteiros `→ An` dos bancos continuam válidos. Narração do módulo: 7.910 → 15.351 palavras (≈ 45,1 → 87,7 min). Produção: nenhuma mídia nesta fase.

- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono, METODOLOGIA §3): nas 9 aulas, a seção passou de ≈ 30–35 s de dicas para duas partes com TELA e NARRAÇÃO, IA1 (o básico pedido à IA, com a resposta conferida contra a aula) e IA2 (partes do Aprofundando feitas com a IA, com os erros típicos dela nesse nível); os erros típicos de 2026-12-05 foram mantidos, cada um dentro da IA2, e cada IA2 ganhou erros novos tirados do Aprofundando (unidade na conta de Little, `health_check` do NGINX Plus, `set` sem TTL, `no-cache` lido como "não guarde", prazo de invisibilidade menor que o trabalho, tempo-limite maior que o de quem espera, entre outros). A 6.8 A1 deixou de citar "as regras do bloco Com a IA" como já vistas. Bancos: +1 pergunta de interpretar a saída da IA por aula (149 no módulo). Narração do módulo: 15.355 → 17.183 palavras (≈ 87,7 → 98,2 min).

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

## Fontes do especialista (E1)

Vídeos usados (ids do YouTube; crédito por aula na linha "Fontes" de cada ficha):
`E1:V21` · `E1:V33` · `E1:V32` · `E1:V04` · `E1:V26` ·
`E1:V13` · `E1:V44` · `E1:V48` · `E1:V17` · `E1:V27` ·
`E1:V49` · `E1:V20` · `E1:V53` · `E1:V11`.
