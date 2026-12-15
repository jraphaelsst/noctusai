# Banco de perguntas — Aula 16.2 — Projeto final

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula. Última aula do curso: o banco cobra de propósito o curso inteiro, e cada ponteiro externo foi aberto e conferido.

## Mapa do assunto

Comparado com a linha 16.2 da `GRADE.md` ("redesenhar o projeto-espinha com perfil de carga, desenho, trade-offs, pré-mortem e ADRs") e com a ficha do Módulo 16.

**1. Conceitos**
- o roteiro de oito estações (o que testa → perguntas → estimativa → entidades → API → fluxos → problemas e correções → trade-offs) → §2; aula 15.1 §2–§4
- "o que o problema testa" → §3; aula 15.1 §2
- desenho ingênuo e a lista numerada de problemas → §4, A5; aula 15.1 §3
- os fios do curso (checklist) → §5, A2
- "não entrou, e por quê" com gatilho → §5, A3
- a entrega (documento de design, desenho em camadas, ADRs, apresentação) → §6
- pré-mortem e retrospectiva antecipada → §7, A4
- publicar o raciocínio, não só o código (posição nossa) → §7

**2. Números e contas**
- por dia → por segundo no horário real; fator de pico; leituras; armazenamento por ano → §3, A1; aula 5.5 §2 e §4
- Lei de Little para pedidos em andamento e teto do pool → A1; aula 6.1 §3
- números de bolso (banco comum: milhares de escritas simples/s) → A1; aula 15.1 §2
- 86.400 s por dia; trocar dia por segundo erra 86.400× → §9; aula 5.5 §2
- custo por mês, por peça; custo por unidade do negócio → §5; aula 5.7 §2
- atraso de uma fila = profundidade ÷ vazão → aula 6.8 §3

**3. Como fazer**
- fazer a estimativa só do que machuca → §2, §3, A1
- achar os problemas do desenho ingênuo (seis perguntas por fluxo) → A5
- conferir cada fio contra a aula de origem → A2
- escrever a linha de "não entrou" (peça, o que resolveria, número de hoje, gatilho, primeiro degrau) → A3
- conduzir o pré-mortem (sozinho ou em grupo) → §7, A4
- montar a entrega (sete itens) → §6 e exercício
- usar a IA como entrevistador; conferir tamanho e unidades → §9

**4. Julgamento**
- volume pequeno: o problema mora na disputa e nas chamadas externas → §3
- a correção mora na fonte da verdade (unicidade no banco); fila, busca e tabela de leitura são experiência → §4
- antes do pivô, desfaz; depois, só tenta de novo → §4; aula 12.8 §3
- telas podem atrasar, decisões não → §4; aula 12.4 §3
- peça sem número vai para "não entrou" → §5, §9
- o que fica de fora é metade do projeto → §5

**5. Crenças erradas** (crença — caso que refuta)
- "projeto bom começa pelo sharding" — a clínica tem ≈ 12 escritas/s no pico → §3, A1
- "arquitetura escalável = broker + microsserviços" — três pedidos por segundo não justificam nenhuma → §9
- "3 milhões por dia é muito" — dá ≈ 35 por segundo → §9; aula 5.5 §2; aula 0.5 §4
- "checar se o horário está livre no código resolve a disputa" — dois pedidos passam juntos; a barreira é o banco → §4; aula 12.1 §4
- "fila resolve, a entrega é única" — a entrega é pelo menos uma vez → §4; aula 7.5 §4
- "a média do painel basta" — a média esconde a cauda → aula 6.2 §3
- "repositório cheio de código prova competência" — código gerado por IA prova pouco; publique o raciocínio → §7

**6. Casos reais**
- Gary Klein, "Performing a Project Premortem", *Harvard Business Review*, 2007 → §7, A4
- o projeto-espinha do próprio aluno (real, do aluno) → §1, exercício
- a agenda de clínicas é exemplo **simulado**, com valores de exemplo → §3

**7. Ligações**
- vem de: o curso todo; em especial 00.1 §4 (projeto-espinha), 0.5 §4, 5.5, 5.7, 6.1, 6.2, 6.4, 6.5, 6.6, 6.8, 7.5, 7.6, 12.1, 12.4, 12.8, 13.1, 13.5, 13.6, 15.1, 15.4a, 16.1
- vai para: a prova do Nível 3 (entrevista simulada com a rubrica do Módulo 15)
- confunde-se com: ADR (uma decisão) × documento de design (o sistema inteiro) · pré-mortem × análise de riscos genérica ("o que pode dar errado?") · desenho ingênuo × desenho errado (o ingênuo é ponto de partida de propósito)

**Lacunas encontradas e o que foi feito:**
- os números da clínica apareciam prontos, sem a conta → A1 (inclui Little e o armazenamento por ano, que justifica o gatilho de 1 TB);
- o checklist dos fios não dizia onde cada fio foi ensinado → A2;
- "não entrou, e por quê" sem formato → A3;
- o pré-mortem só era nomeado → A4;
- o desenho ingênuo dizia "liste os problemas" sem dizer como achá-los → A5.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar por que o projeto começa por "o que este problema testa" e segue o roteiro da 15.1.
- **O2** · calcular a estimativa do que pode machucar (por segundo no horário real, pico, armazenamento, pedidos em andamento) e concluir se o volume é o problema.
- **O3** · encontrar os problemas do desenho ingênuo e decidir a correção certa para cada um.
- **O4** · conferir os fios do curso no próprio desenho e diferenciar os que se confundem.
- **O5** · decidir o que não entra e escrever o gatilho de cada peça ausente.
- **O6** · conduzir um pré-mortem e transformar cada causa numa correção ou num gatilho.
- **O7** · criticar uma proposta superdimensionada ou com unidades trocadas.

## Banco de perguntas

**P1 · O1 · explicar · → §2, §3; aula 15.1 §2**
Por que o roteiro começa por "o que este problema testa?", antes mesmo das perguntas e da estimativa?
- *Gabarito:* porque todo sistema tem um ponto que dói mais, e saber qual é diz onde gastar o esforço e quais números importam. Na clínica, a resposta (disputa pelo mesmo horário e chamadas externas) mostra que a estimativa serve para confirmar que o volume é pequeno, e que o trabalho vai para a restrição no banco, a fila e a saga da cobrança.
- *Erro típico:* "para ganhar tempo na entrevista". Ganha tempo, mas o motivo é de desenho: sem o ponto que dói, você distribui esforço por igual e costuma gastá-lo em escala que ninguém pediu.

**P2 · O2 · calcular · → §3, A1**
Uma rede de 800 academias abre reservas de aulas com vagas limitadas: cada academia recebe umas 120 reservas por dia, num horário de funcionamento de 12 horas, e o pico é de umas 5 vezes a média. Faça a conta por segundo. O que este problema testa, e que peça você não coloca no primeiro desenho?
- *Gabarito:* 800 × 120 = 96 mil por dia; ÷ 43.200 s ≈ **2,2 por segundo**; pico ≈ **11 por segundo**. Volume pequeno para um banco comum (milhares de escritas simples por segundo). O problema testa a disputa pela última vaga da turma: restrição ou escrita condicional no banco. Sharding (e broker, e microsserviços) fica em "não entrou", com gatilho.
- *Erro típico:* dividir pelo dia inteiro (96.000 ÷ 86.400 ≈ 1,1/s) e concluir que o pico é 1,1. O horário real e o fator de pico mudam o número; aqui, a conclusão ainda é "volume pequeno", mas em outro sistema o erro esconderia o pico.

**P3 · O2 · calcular · → A1; aula 6.1 §3**
No pico, a sua loja recebe 40 finalizações de compra por segundo, cada uma levando 0,35 s, e cada finalização faz 6 consultas ao banco. O grupo de conexões tem 10 conexões, e cada consulta leva 25 ms. Quantas finalizações estão em andamento ao mesmo tempo? O grupo de conexões é o gargalo?
- *Gabarito:* Little: 40 × 0,35 = **14 em andamento**. Teto do grupo: 10 ÷ 0,025 = **400 consultas por segundo**. Demanda: 40 × 6 = **240 consultas por segundo**, 60% do teto: ainda não é o gargalo, mas se as consultas passarem a 42 ms (10 ÷ 0,042 ≈ 238/s), ele vira. Vale um gatilho no p95 da consulta.
- *Erro típico:* comparar 14 com 10 e dizer "faltam conexões". Cada finalização não segura uma conexão o tempo todo; o que conta é a vazão de consultas contra o teto do grupo (conexões ÷ latência da consulta).

**P4 · O2 · calcular · → A1; §2; aula 15.1 §2**
A loja recebe 3 mil pedidos por dia, com uns 4 KB por pedido (com os itens). Todo mês entram 2 mil produtos novos, cada um com 5 fotos de 300 KB. Quanto cresce cada coisa por ano, e onde cada uma mora?
- *Gabarito:* pedidos: 3.000 × 4 KB = 12 MB/dia → ≈ **4,4 GB por ano**, no banco. Fotos: 2.000 × 5 × 300 KB = 3 GB/mês → ≈ **36 GB por ano**, no armazenamento de arquivos; no banco fica só o metadado (dono, nome, tamanho, endereço do arquivo). O peso está nas fotos, não no banco.
- *Erro típico:* somar tudo como "dados do banco" (≈ 40 GB/ano) e concluir que o banco precisa crescer. Metadado e arquivo são duas entidades com dois destinos.

**P5 · O3 · decidir · → §4, A5; aula 12.1 §4**
A loja tem cupons de uso único. Dois pedidos com o mesmo cupom chegam no mesmo segundo, e os dois passam pelo "se o cupom ainda não foi usado" do código. Qual é a correção e onde ela mora?
- *Gabarito:* no banco, a fonte da verdade: uma restrição de unicidade (um uso por cupom) ou uma escrita condicional ("marque como usado se ainda não estiver usado", e confira se mudou 1 linha). O segundo pedido falha de forma limpa e recebe uma resposta clara. Checar no código e depois gravar deixa a janela aberta.
- *Erro típico:* uma trava na memória do servidor. Com duas instâncias atrás do balanceador, cada uma tem a sua trava, e a corrida continua.

**P6 · O3 · refutar · → §4; aula 12.4 §3; aula 6.6 §3**
Um colega propõe: "para aguentar as 200 leituras por segundo, vamos pôr os horários livres no cache com validade de 5 minutos, e a reserva confere no cache". Responda.
- *Gabarito:* duas coisas erradas. A reserva é **decisão**: confere na fonte, com a restrição de unicidade; nunca no cache. E 200 leituras por segundo um banco comum aguenta. Se mesmo assim a tela de horários for para o cache, ela precisa de contrato: atraso aceito curto e o evento que invalida (a reserva apaga a chave depois do commit), senão o paciente vê como livre, por até 5 minutos, um horário já tomado.
- *Erro típico:* aceitar porque "cache deixa rápido". Cache é experiência, não correção; um horário velho na tela é chato, um horário vendido duas vezes é defeito.

**P7 · O3 · interpretar · → §4; aula 6.8 §3**
O painel da fila de lembretes, às 7h40, mostra: profundidade 18.000 mensagens; os workers consomem 30 por segundo; processador dos workers em 4%; o escalar automático, configurado pelo processador, não disparou. Os lembretes avisam consultas a partir das 8h. O que os números dizem e o que você muda?
- *Gabarito:* atraso ≈ 18.000 ÷ 30 = 600 s = **10 minutos**: o lembrete das 8h pode sair às 7h50 ou depois, perto demais da consulta. O processador em 4% é normal num worker que espera o provedor de mensagens; por isso o escalar automático pelo processador nunca dispara. Escale os workers pela profundidade da fila (ou pela idade da mensagem mais antiga), só desta fila.
- *Erro típico:* "o processador está folgado, então está tudo bem". Worker de chamada externa satura em espera, não em processador.

**P8 · O3 · decidir · → §4; aula 12.8 §3**
Depois que a cobrança do sinal foi feita (o pivô), a confirmação do agendamento falha. O que o sistema pode fazer?
- *Gabarito:* só tentar de novo, com a mesma chave de idempotência, até confirmar (se não der, fila manual). Depois do pivô, não se desfaz; antes dele, dava para liberar o horário. E a confirmação é condicional: "confirmado, se a reserva ainda for deste paciente"; se o prazo da reserva venceu, segue o caminho escrito de antemão (outro horário ou estorno automático).
- *Erro típico:* "cancelar o agendamento e liberar o horário". O dinheiro já saiu; desfazer depois do pivô exige estorno, que é outro fluxo, e não um "voltar atrás".

**P9 · O4 · diferenciar · → §5, A2; aula 13.1 §2; aula 13.5 §2**
No checklist há dois fios parecidos: "cada cópia sabe a sua fonte e a sua idade" e "cada mudança de estado grava um evento com nome de intenção". Diferencie os dois com um exemplo da clínica.
- *Gabarito:* o primeiro é sobre **cópias** (cache da agenda, índice de busca, tabela do painel do dono): cada uma sabe de onde vem e mostra há quantos segundos está atrás da fonte. O segundo é sobre **fatos**: quando um agendamento muda, o código grava "agendamento cancelado pelo paciente" ou "cancelado pela clínica". O CDC só veria "status: confirmado → cancelado", o quê sem o porquê.
- *Erro típico:* "são a mesma coisa, o evento alimenta a cópia". O evento pode alimentar cópias, mas a pergunta de cada fio é outra: a idade mede o atraso de quem lê; o nome de intenção guarda o motivo de quem escreveu.

**P10 · O4 · interpretar · → §5, A2; aula 6.2 §3; aula 7.6 §2**
O painel do seu projeto mostra, para a rota de agendamento: "latência média 180 ms · 40 pedidos/s · 0 erros (HTTP 5xx)". O fio "o sistema mede o que faz" está cumprido? O que falta?
- *Gabarito:* não. Faltam os percentis (p95 e p99), porque a média esconde a cauda; falta contar como erro também a resposta que chegou depois de o cliente desistir (aula 6.1 §4), que não aparece como 5xx; e falta a saturação (grupo de conexões, profundidade da fila), o quarto sinal de ouro.
- *Erro típico:* "zero erros e 180 ms de média, está ótimo". Com p99 de 3 s, um em cada cem agendamentos espera muito, e a média não mostra.

**P11 · O4 · calcular · → §5; aula 5.7 §2**
As peças do seu projeto custam por mês: 2 instâncias do app a R$ 180 cada, banco gerenciado a R$ 600, fila no próprio banco (sem custo extra), armazenamento de arquivos a R$ 45. A clínica faz 100 mil agendamentos por dia. Qual é o custo por mês e o custo por mil agendamentos?
- *Gabarito:* 2 × 180 + 600 + 0 + 45 = **R$ 1.005 por mês**. Agendamentos por mês: 100 mil × 30 = 3 milhões. Por mil: 1.005 ÷ 3.000 ≈ **R$ 0,34**. O primeiro número abre o resumo de três linhas; o segundo mostra se o custo cresce mais rápido que o negócio.
- *Erro típico:* dividir pelos agendamentos de um dia (1.005 ÷ 100 = R$ 10 por mil), misturando custo mensal com volume diário.

**P12 · O5 · decidir · → §5, §9, A3**
A IA sugeriu um broker de eventos e sharding para a sua loja, que recebe vinte pedidos por hora. O que você faz com essas duas sugestões no documento de design?
- *Gabarito:* vão para "não entrou, e por quê", cada uma com o número de hoje e o gatilho: vinte por hora ≈ 0,006 por segundo; broker só quando outro time precisar consumir os eventos; sharding só com dados acima de 1 TB ou escritas acima de alguns milhares por segundo (valores de exemplo). O primeiro degrau, se disparar: outbox (aula 12.7) e partição na mesma máquina (aula 6.4 §4).
- *Erro típico:* apagar as sugestões sem registro. Sem a linha e o gatilho, a próxima pessoa (ou a próxima IA) propõe de novo, e ninguém sabe por que foi recusado.

**P13 · O5 · achar · → A3; aula 7.6 §2; aula 16.1 A5**
Para preencher o "número de hoje" das linhas de "não entrou" do seu projeto, onde você acha: (a) as escritas por segundo no pico; (b) há quantos segundos o índice de busca está atrás do banco; (c) quanto uma peça nova custaria por mês?
- *Gabarito:* (a) no painel de métricas, o tráfego da rota no horário de pico (um dos quatro sinais de ouro); (b) na idade da cópia: a hora da última mudança da fonte já aplicada, comparada com agora (aula 13.1 A1); (c) na fatura da nuvem, nas linhas de uma peça parecida, somadas por mês (aula 16.1 A5).
- *Erro típico:* estimar de cabeça o número de hoje. Na estimativa inicial (§3) isso é o certo; depois que o sistema roda, o número de hoje vem da medida, e é ele que o gatilho compara.

**P14 · O6 · decidir · → §7, A4; aula 7.5 §4; aula 5.5 §4; aula 12.4 §3**
No pré-mortem da sua loja ("daqui a 6 meses, o sistema falhou"), saíram três causas: (a) "o e-mail de confirmação saiu duplicado para milhares de clientes"; (b) "na Black Friday o tráfego foi 30 vezes o normal e o checkout caiu"; (c) "a busca mostrou como disponível um produto esgotado, e o cliente pagou". Transforme cada uma numa correção ou num gatilho.
- *Gabarito:* (a) correção: consumidor idempotente, com o id do pedido gravado na mesma transação do envio, porque a entrega é pelo menos uma vez. (b) refazer a estimativa com um fator de pico da data (30×, não 3×) e, se a conta passar da capacidade, correção (fila amortecendo a parte lenta, capacidade testada antes) ou gatilho com data ("teste de carga a 30× até 1º de novembro"). (c) correção: a busca é cópia e pode atrasar, mas o checkout confere o estoque na fonte, com escrita condicional; e a idade do índice vira métrica com alarme.
- *Erro típico:* responder "monitorar melhor" para as três. Pré-mortem que não vira peça, restrição, teste ou gatilho com número não muda o desenho.

**P15 · O6 · explicar · → A4**
No pré-mortem, por que se diz "o sistema **já falhou**" em vez de "o que pode dar errado?", e por que cada pessoa escreve sozinha antes de falar?
- *Gabarito:* imaginar que o fracasso já aconteceu (retrospectiva antecipada) faz as pessoas acharem mais causas, e mais específicas, do que a pergunta aberta, que convida ao otimismo. Escrever sozinho evita que a primeira ideia dita em voz alta, muitas vezes a de quem tem mais autoridade, puxe todas as outras.
- *Erro típico:* "é só um jeito mais dramático de fazer a lista de riscos". A troca do tempo verbal muda o resultado, e o silêncio inicial protege as ideias de quem fala menos.

**P16 · O7 · refutar · → §9; aula 5.5 §2; aula 15.1 §2**
A IA escreveu no seu documento: "3 milhões de pedidos por dia exigem um banco distribuído com sharding desde o início, porque são 3 milhões de escritas por segundo". Responda com a conta.
- *Gabarito:* a IA trocou dia por segundo, um erro de 86.400 vezes. 3.000.000 ÷ 86.400 ≈ **35 escritas por segundo**; com um pico de 10×, ≈ 350. Um banco relacional comum, bem indexado, faz milhares de escritas simples por segundo. Sharding vai para "não entrou", com gatilho.
- *Erro típico:* corrigir só a unidade e manter o sharding "por segurança". Sem número que o justifique, ele só soma custo e operação (aula 0.5 §4).

**P17 · O5, O7 · interpretar · → §9**
A IA, revisando o seu projeto da clínica, escreveu: "Estimativa: 100 mil agendamentos/dia ÷ 86.400 = 1,2 por segundo, que é o pico. Lembretes: Kafka com microsserviço de notificações. Não entrou: cache, talvez no futuro." Aponte os três problemas.
- *Gabarito:* (1) dividir pelo dia inteiro esconde a noite vazia e o pico: no horário comercial são uns 2,8 por segundo, e às 8 h uns 12 (A1); (2) Kafka e um microsserviço novo sem número que os justifique: com um time só, o primeiro degrau é uma fila no próprio banco, com consumidor idempotente; o broker vai para "não entrou", com gatilho (A3); (3) "cache, talvez no futuro" não tem número de hoje nem gatilho: é lista de desejos (A3).
- *Erro típico:* corrigir só a conta. As outras duas falhas são o mesmo erro da aula: peça sem número.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2 · O2: P2, P3, P4 · O3: P5, P6, P7, P8 · O4: P9, P10, P11 · O5: P12, P13, P17 · O6: P14, P15 · O7: P16, P17.
- Tipo → perguntas: explicar P1, P15 · calcular P2, P3, P4, P11 · achar P13 · diferenciar P9 · decidir P5, P8, P12, P14 · refutar P6, P16 · interpretar P7, P10, P17 · **Total: 17**.
- Integração do curso (cada uma com ponteiro para a aula de origem): perfil de carga e estimativa (P2, P4, P16 → 5.5, 15.1), Lei de Little (P3 → 6.1 §3), percentis e medição (P10 → 6.2 §3, 7.6 §2), cache (P6 → 6.6 §3), fila e idempotência (P7, P14 → 6.8 §3, 7.5 §4), consistência (P6, P14 → 12.4 §3), disputa (P5 → 12.1 §4), saga (P8 → 12.8 §3), cópia e evento (P9 → 13.1 §2, 13.5 §2), custo (P11 → 5.7 §2).
- Ponteiros externos: todos para aulas anteriores (a mais recente é 16.1, A5 e §7); cada seção citada foi aberta e ensina aquilo. P10 usa também a regra "conte como erro a resposta que chegou tarde demais", da aula 6.1 §4.
- Releitura como aluno: P3 pede separar "pedidos em andamento" de "teto do grupo de conexões", as duas direções da Lei de Little, ensinadas juntas na aula 6.1 §3. P13 (b) depende do A1 da aula 13.1, que já está escrito.
- Teste da aula = P2, P8, P12.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa do assunto em 7 camadas; objetivos O1–O7; banco de 16 perguntas, a maioria integrando o curso com ponteiro para a aula de origem; "Para aprofundar" A1 (a conta da clínica passo a passo: horário comercial, fator de pico ≈ 4, leituras, ≈ 36 GB/ano, Little, números de bolso), A2 (tabela fio → aula de origem → como conferir), A3 (formato da linha de "não entrou"), A4 (pré-mortem passo a passo, Klein 2007), A5 (seis perguntas por fluxo para achar os problemas do desenho ingênuo). Teste: pergunta 1 (memória sobre a clínica) trocada por P2 (conta com dado novo, academias); ponteiros nas três. Glossário + 3 termos. Narração inalterada (883 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- Lacunas que ficaram: a "prova do Nível 3" e a rubrica do Módulo 15 não são cobradas aqui (destino: a própria prova). O A4 diz que a retrospectiva antecipada faz achar "mais causas"; o tamanho do efeito citado por Klein (pesquisa de 1989) foi conferido em 2026-12-15 no texto do artigo e entrou na narração do A4, atribuído a Klein.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 2 confirmados (Klein, HBR 2007; pesquisa de 1989 com +30%), 0 corrigidos, 0 sem fonte. Narração do A4 ganhou uma frase com o número, atribuído a Klein.
- **2026-12-15 (ordem nova da aula):** o Com a IA (§9) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §9 continuam válidos. Pergunta nova P17 (interpretar a saída da IA no IA2, → §9). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
