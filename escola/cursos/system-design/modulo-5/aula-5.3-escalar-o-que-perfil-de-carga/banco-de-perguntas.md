# Banco de perguntas — Aula 5.3 — "Escalar o quê?": o perfil de carga

> Documentação interna. Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 5.3 da `GRADE.md` ("nomear o parâmetro de carga que importa (usuários, requisições por segundo, volume, conexões)") e com a ficha do módulo 5. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro.

## Mapa do assunto

### 1. Conceitos
- escalabilidade = lidar com **uma carga específica**, não uma ferramenta → §2
- parâmetro de carga; os 4 mostradores (req/s com leitura e escrita, conexões abertas, volume guardado, banda) → §2
- forma da carga: média × extremos → §2
- usuário cadastrado × usuário ativo → §2, A1
- o parâmetro que manda → §2, §3
- perfil de carga (parâmetro que manda: hoje, pico, daqui a um ano; os outros embaixo) → §4
- custo por requisição; quantidade × custo → §6
- gargalo → §6, glossário
- bit × byte → A2
- log de acesso → A3

### 2. Números e contas
- ativos × ações por dia ÷ 86.400 = req/s média (1 milhão × 20 ≈ 230 req/s) → §2, A1
- cadastrados × fração ativa → ativos → A1
- separar leitura e escrita pela fração das ações → A1
- conexões = conectados no mesmo instante × conexões por pessoa → A2
- volume = itens/dia × tamanho × dias → A2
- banda = recebendo ao mesmo tempo × taxa; 8 bits = 1 byte → A2
- Twitter 2012: ~4,6 mil postagens/s (média), >12 mil (pico), ~300 mil leituras/s → §3

### 3. Como fazer
- preencher a ficha do perfil de carga (hoje, pico, um ano; medido ou suposição) → §4, A3
- medir req/s no log de acesso, separando por método → A3 (método: aula 1.6)
- ler conexões, volume e banda nos painéis; tamanho do banco no PostgreSQL → A3
- ler o gráfico por minuto, não o total do dia → A3
- pedir à IA qual mostrador manda e o que cada solução move → §8

### 4. Julgamento
- escolher o parâmetro que manda é escolher onde **não** otimizar → §5
- uma solução move um mostrador e não outro (cache × conexões) → §5
- mesma quantidade, custo diferente: leitura cara disputa o banco com as escritas → §6
- descrever a carga dá trabalho: alguém mede em produção → §5, A3

### 5. Crenças erradas (com o caso que refuta)
- "escalar é instalar uma ferramenta" → §2
- "1 milhão de usuários é a carga" → §2, A1 (cadastro não faz requisição)
- "cache resolve escala" → §5 (não mexe em conexões do mensageiro)
- "mesma req/s, mesmo sofrimento" → §6 (página de produto do marketplace)
- "postagens são a carga do Twitter" → §3 (leituras ~65× as postagens)
- "Mb/s e MB/s são a mesma coisa" → A2

### 6. Casos reais
- Twitter, nov. 2012: ~4,6 mil postagens/s, >12 mil no pico, ~300 mil leituras de timeline/s (DDIA cap. 1) → §3
- WhatsApp, jan. 2012: mais de 2 milhões de conexões num único servidor (blog de engenharia) → §3
- YouTube: um play, megabytes por segundo durante minutos (sem número) → §3
- página de produto de marketplace (como o Mercado Livre): leitura que junta muitas tabelas → §6

### 7. Ligações
- vem de: aula 5.1 (perguntas 1, 3 e 4 da prancheta), aula 5.2 (o não funcional "aguenta muita gente" vira número), aula 1.6 (métodos HTTP)
- vai para: 5.4 (quantas máquinas o pico pede), 5.5 (fator de pico, volume e banda no guardanapo), 5.6 (distribuição: os extremos), módulo 6 (cache, gargalos)
- confunde-se com: escalabilidade × desempenho (aguentar mais carga × responder mais rápido; a aula 6.1 separa vazão de latência) → §2

### Lacunas que ficaram
- YouTube segue sem número público na aula (só a forma da carga).
- Proporção de ativos/cadastrados é sempre suposição nos exemplos; não há caso real datado com essa fração.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que "escalar" sem dizer o quê não é requisito, e o que é um parâmetro de carga;
- **O2** calcular req/s média a partir de cadastrados, fração ativa e ações por dia, separando leitura e escrita;
- **O3** calcular conexões abertas, volume guardado e banda, sem confundir bit e byte;
- **O4** diferenciar os mostradores e dizer qual manda num sistema dado;
- **O5** decidir se uma solução proposta move o mostrador que manda;
- **O6** encontrar onde medir cada mostrador em produção e ler o número certo;
- **O7** explicar por que o custo por requisição também é carga.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que "nosso sistema é escalável" não diz nada sem uma carga ao lado.
- *Gabarito:* escalabilidade é a capacidade de lidar com **uma carga específica**. Sem dizer qual parâmetro (req/s, conexões, volume, banda) e qual número, não dá para saber se o sistema aguenta nem testar.
- *Erro típico:* "escalável é o que roda na nuvem / em Kubernetes". Ferramenta não é propriedade; o mesmo sistema na nuvem pode não aguentar a carga certa.

**P2 · O2 · calcular · → §2, A1**
Um app de receitas tem 2.000.000 de cadastrados; 10% entram por dia; cada pessoa faz 12 ações, das quais 11 são de leitura. Quantas req/s em média? Quantas leituras e quantas escritas?
- *Gabarito:* 200.000 ativos × 12 = 2.400.000 por dia ÷ 86.400 ≈ **28 req/s**; leituras ≈ 25,5/s, escritas ≈ 2,3/s.
- *Erro típico:* usar os 2 milhões de cadastrados como ativos (≈ 278 req/s, 10× mais). O cadastro não faz requisição.

**P3 · O2 · calcular · → §2, A1**
Um jogo diz ter "5 milhões de usuários". Você descobre que 600.000 jogam por dia, com 200 ações por pessoa. Quantas req/s em média? O que você escreveria na linha "no pico" da ficha?
- *Gabarito:* 600.000 × 200 = 120.000.000 ÷ 86.400 ≈ **1.390 req/s** em média. Na linha do pico: "medir" ou "suposição", porque a média não diz o pico (a 5.5 ensina o fator).
- *Erro típico:* escrever a média na linha do pico. A A1 avisa que o pico costuma ser várias vezes maior.

**P4 · O3 · calcular · → A2**
Uma plataforma de aulas ao vivo terá, no pico, 3.000 alunos assistindo a 2,5 Mb/s cada. Qual a banda de saída, em Gb/s e em GB/s?
- *Gabarito:* 3.000 × 2,5 = 7.500 Mb/s = **7,5 Gb/s**; ÷ 8 ≈ **0,94 GB/s**.
- *Erro típico:* escrever 7,5 GB/s, tratando bit como byte (8 vezes mais).

**P5 · O3 · calcular · → A2**
Um app de notas fiscais guarda 80.000 notas por dia, de 40 KB cada, por 5 anos. Qual o volume ao fim dos 5 anos (aproxime 1 GB = 1.000.000 KB)?
- *Gabarito:* 80.000 × 40 KB = 3.200.000 KB = 3,2 GB por dia; × 365 × 5 ≈ **5,8 TB**.
- *Erro típico:* esquecer os dias guardados e responder "3,2 GB". O volume multiplica pela retenção, porque só cresce.

**P6 · O4 · diferenciar · → §2, §3**
Diga qual mostrador provavelmente manda em cada um: (a) um placar de futebol ao vivo que milhões abrem durante o jogo; (b) um app de chat de suporte em que cada cliente fica conectado esperando o atendente; (c) um arquivo de exames de imagem de hospitais.
- *Gabarito:* (a) req/s de leitura (todo mundo lê o mesmo placar); (b) conexões abertas (ficam ligadas mesmo sem mensagem); (c) volume guardado (exames grandes, guardados por anos; banda também pesa ao abrir).
- *Erro típico:* responder "req/s" para os três. Cada um tem uma forma diferente, como Twitter, WhatsApp e YouTube no §3.

**P7 · O5 · decidir · → §5**
No app de chat de suporte da P6(b), alguém propõe pôr um cache na frente do banco "para escalar". O mostrador que manda desce? O que você responde?
- *Gabarito:* não. O cache alivia leituras repetidas, mas cada cliente continua com a conexão aberta; o número de conexões não muda. A solução precisa mexer no mostrador de conexões.
- *Erro típico:* "cache sempre ajuda a escalar". Ajuda o mostrador de leituras, não os outros.

**P8 · O5 · decidir · → §5, §2**
O placar da P6(a) ficou lento no último jogo. Você tem verba para uma mudança só: (1) cache do placar, (2) disco maior para o banco. Qual escolhe e por quê?
- *Gabarito:* o cache. O mostrador que manda é leitura repetida do mesmo dado, que o cache alivia. Disco maior mexe no volume, que não é o problema.
- *Erro típico:* escolher o disco "porque o banco está lento". Lento por leituras não é lento por falta de espaço.

**P9 · O7 · explicar · → §6**
Dois sistemas recebem 500 req/s. No A, cada requisição lê uma linha. No B, cada requisição junta preço, vendedor, estoque, frete e avaliações. Explique por que o B pode derrubar o banco e o A não.
- *Gabarito:* o parâmetro é quantas por segundo **vezes quanto custa cada uma**. No B, cada leitura toca muitas tabelas e disputa memória, processador e conexões do banco com as escritas; o banco vira o gargalo.
- *Erro típico:* "500 é 500, a carga é a mesma". Conta só a quantidade.

**P10 · O6 · achar · → A3**
Você precisa saber quantas leituras e quantas escritas por segundo seu sistema recebe hoje. Onde procura e o que separa?
- *Gabarito:* no log de acesso do servidor ou do balanceador (ou no painel de métricas): conta as requisições por segundo e separa pelo método HTTP; GET em geral lê, POST, PUT, PATCH e DELETE em geral escrevem. Olha o gráfico por minuto para ver o pico.
- *Erro típico:* olhar só o total do dia e dividir por 86.400. Isso dá a média, não o pico.

**P11 · O6 · achar · → A3**
Seu banco é PostgreSQL. Como você descobre quanto ele ocupa hoje, e o que mais precisa anotar para a linha "daqui a um ano"?
- *Gabarito:* `SELECT pg_size_pretty(pg_database_size(current_database()));` dá o tamanho do banco atual. Para o ano: quanto ele cresceu no último mês (repita a consulta e compare), e projete.
- *Erro típico:* anotar só o tamanho de hoje. O volume é uma tendência; sem o crescimento, a linha "um ano" vira chute.

**P12 · O3 · refutar · → A2**
Um colega diz: "nosso link é de 1 Gb/s e cada vídeo tem 1 GB, então dá para mandar um vídeo por segundo". Responda.
- *Gabarito:* 1 Gb/s são **bits**; 1 GB são **bytes**. 1 GB = 8 Gb, então o link manda um vídeo a cada ~8 segundos, no melhor caso.
- *Erro típico:* aceitar porque "giga é giga". A letra b minúscula muda a conta em 8 vezes.

**P13 · O1 · refutar · → §2, §3**
Um colega diz: "no Twitter de 2012 o problema era a quantidade de postagens; 12 mil por segundo no pico é muita coisa". Responda com os números da aula.
- *Gabarito:* as leituras da linha do tempo eram ~300 mil por segundo, umas 65 vezes as postagens em média (300.000 ÷ 4.600). O mostrador que mandava era o de leitura.
- *Erro típico:* olhar só o número que "parece grande". Sem comparar os mostradores, não se acha o que manda.

**P14 · O4 · interpretar · → §4, A3**
Ficha de perfil de carga de um colega: "parâmetro que manda: usuários · hoje: 1 milhão · no pico: 1 milhão · daqui a um ano: escalável". Aponte o que está errado em cada linha.
- *Gabarito:* "usuários" não é parâmetro de carga (precisa virar req/s, conexões, volume ou banda); "hoje" sem dizer se é medido; "pico" igual a "hoje" mostra que não foi medido nem suposto; "escalável" é adjetivo, não número.
- *Erro típico:* corrigir só o "escalável". O erro de base está na primeira linha: o parâmetro escolhido não é carga.

**P15 · O3, O5 · interpretar · → §8**
A IA respondeu sobre o seu app de vídeo: "Com 1 milhão de cadastrados, são 1 milhão de requisições por segundo. Com 3.000 pessoas vendo a 5 Mb/s, a banda é de 15 GB/s. Solução: use microsserviços." O que você aponta?
- *Gabarito:* (1) cadastrado não é requisição por segundo: falta passar pela fração de ativos e pelas ações por dia, e dividir por 86.400 (A1); (2) bit trocado por byte: 3.000 × 5 Mb/s = 15.000 Mb/s = 15 Gb/s, uns 1,9 GB/s (A2); (3) "microsserviços" não diz qual mostrador desce; aqui o que manda é a banda, e a solução precisa dizer como ela a move.
- *Erro típico:* corrigir as contas e aceitar a solução. Toda solução da IA precisa vir com o mostrador que ela faz descer.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P2, P3 · O3: P4, P5, P12, P15 · O4: P6, P14 · O5: P7, P8, P15 · O6: P10, P11 · O7: P9.
- **Contagem por tipo:** explicar 2 (P1, P9) · calcular 4 (P2, P3, P4, P5) · achar 2 (P10, P11) · diferenciar 1 (P6) · decidir 2 (P7, P8) · refutar 2 (P12, P13) · interpretar 2 (P14, P15). **Total: 15.**
- **Ponteiros:** só §2–§8 e A1–A3 desta aula; o "método HTTP" de P10 está explicado em A3 (com ligação à aula 1.6, anterior).
- **Números das perguntas ≠ exemplos:** frações, ações e tamanhos diferentes dos da aula; P13 retoma o Twitter de propósito, para refutar.
- **Releitura como aluno:** P5 pede conversão KB → GB com a aproximação dada no enunciado; P11 depende do comando, que está escrito em A3.
- **Teste da aula (roteiro):** mantidas as 3 perguntas (decidir · explicar · explicar), com ponteiros §2/§5, §3/§5 e §6.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto em 7 camadas; objetivos O1–O7; banco de 14 perguntas com os 7 tipos. "Para aprofundar": A1 (cadastro → ativos → ações → req/s, leitura × escrita), A2 (contas de conexões, volume e banda; bit × byte), A3 (onde medir cada mostrador em produção; tamanho do banco no PostgreSQL; gráfico por minuto). Exercício passa a apontar A1–A3. Glossário: bit e byte, log de acesso. Narração sem mudança (747 palavras). Números do Twitter (2012) e do WhatsApp (2012) conferidos contra as fontes da ficha (DDIA cap. 1; blog do WhatsApp). Nenhum erro de precisão encontrado.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 1 confirmado (WhatsApp, mais de 2 milhões de conexões num servidor, jan/2012), 0 corrigidos, 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
