# Banco de perguntas — Aula 8.5 — Como escolher um banco

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- A resposta começa com perguntas, não com um nome → §1
- Árvore de quatro perguntas: acesso → consistência por operação → números com pico → quem opera → §2
- Consistência por operação (saldo × curtidas) → §2
- PACELC: na partição, disponibilidade × consistência; sem partição, latência × consistência → §2
- O rótulo descreve a configuração, não o produto; consistência ajustável → §2, A1
- Quórum, fator de replicação N, R e W → A1
- Metadado no banco, arquivo no armazenamento de arquivos → §3
- Volume em disco = dado + índices, × cópias → §3, A2
- Registro de decisão → exercício; aula 0.5

### Números e contas
- Média = por dia ÷ 86.400; pico = média × fator → §3, A2; aula 5.5
- Arquivos: 3 mi/dia ≈ 35/s, pico ≈ 105/s → §3
- Vídeo: 500 mi/dia ≈ 5.800/s, pico ≈ 17.000/s → §3
- Encurtador: 365 bi linhas ≈ 36,5 TB → +40% índices × 3 cópias ≈ 150 TB → §3
- R + W > N → A1
- Conferência "÷ 100.000" contra o erro de dez vezes → §7, A2

### Como fazer
- Percorrer a árvore e escrever onde mora cada dado → §2, exercício
- Fazer o guardanapo do banco em quatro linhas → A2
- Escolher o nível de consistência por consulta (`CONSISTENCY QUORUM`; primário × réplica) → A1
- Proteger a regra de unicidade no banco (`UNIQUE`) e tratar o erro `23505` → A3; aula 3.2
- Pedir à IA as quatro perguntas antes do nome, e conferir as contas → §7

### Julgamento
- Começar relacional cobre documento, busca e transação; o preço vem quando a escrita não cabe numa máquina → §4
- Distribuído desde o dia 1 compra escala antes da hora → §4
- Leitura repetida de itens populares se resolve com cache e réplicas → §3
- O encurtador pode pedir particionamento pelo volume guardado, não pela vazão → §3, §5
- Desempate: o mais provado e o que o time já opera (opinião) → §5
- "Decida por números, seja quem for que fala" → §5

### Crenças erradas (com o caso que refuta)
- "NoSQL porque escala" → arquivos a 35 escritas/s cabem em qualquer relacional (§3)
- "Relacional porque os dados se relacionam" → a pergunta é de acesso, consistência e números, não o rótulo (§1, §2)
- "O banco X é AP/CP" → o mesmo Cassandra muda com R e W (§2, A1)
- "Ler da maioria sempre dá o dado atual" → só se a escrita também foi para a maioria, R + W > N (A1)
- "Postgres não serve para distribuído" → Instagram, Notion e Figma rodam Postgres particionado (§5)
- "36 TB de dado = 36 TB de disco" → com índices e cópias, ~150 TB (§3)
- "Conferir no código se o horário está livre basta" → entre conferir e inserir, outro reserva (A3)

### Casos reais
- Armazenamento de arquivos (estilo Google Drive), vídeo (estilo YouTube), encurtador → §3
- A contradição do especialista: conta certa nos arquivos, Cassandra por padrão no vídeo e no encurtador → §5
- Instagram, Notion e Figma com Postgres particionado → §5

### Ligações
- Vem de: aulas 8.1–8.4 (modelos, busca, disco, OLTP × análise), aula 5.5 (guardanapo), aula 3.2 (restrições), aula 0.5 (registro de decisão; não construir o que não precisa)
- Vai para: módulo 9 (evolução), módulo 11 (particionar quando a escrita não cabe)
- Confunde-se com: CAP × PACELC; "consistência" de ACID × consistência entre réplicas

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que a escolha de banco começa pelo padrão de acesso, pela consistência por operação e pelos números, não por um nome.
- **O2** calcular média, pico, volume guardado e volume em disco de um caso, e conferir a ordem de grandeza.
- **O3** diferenciar classificar o produto de classificar a configuração, usando R + W > N.
- **O4** encontrar, num caso, qual operação precisa do dado atual e onde a garantia dela deve morar.
- **O5** decidir entre relacional de uma máquina, relacional com cache e réplicas, e particionamento, pelos números.
- **O6** criticar escolhas de banco feitas por moda, por autoridade ou por rótulo de CAP.

## Banco de perguntas

**P1 · O1 · explicar · → §1, §2**
Explique por que "NoSQL, porque escala" e "relacional, porque os dados se relacionam" são respostas igualmente fracas para "qual banco você usaria?".
- *Gabarito:* as duas começam por um rótulo, sem olhar o caso. A escolha sai de quatro perguntas: como o dado é lido, que operação precisa do dado atual, quantos (com pico) e quem opera. Só depois disso um nome faz sentido.
- *Erro típico:* achar que a segunda é certa porque "quase sempre é relacional". Pode ser a conclusão, mas tem de vir das perguntas.

**P2 · O2 · calcular · → §3, A2; aula 5.5**
Um app de pesquisas de opinião recebe 9 milhões de respostas por dia, com pico de 6 vezes a média. Calcule as escritas por segundo na média e no pico, e confira a ordem de grandeza.
- *Gabarito:* 9.000.000 ÷ 86.400 ≈ 104/s; pico ≈ 625/s. Conferência: 9.000.000 ÷ 100.000 = 90/s, mesma ordem de 104. Cabe num relacional de uma máquina.
- *Erro típico:* dividir por 8.640 (esquecendo um zero) e achar 1.040/s. A conferência ÷ 100.000 pega o erro.

**P3 · O2 · calcular · → §3, A2**
Um sistema de logs guarda 400 milhões de registros por dia, ~250 bytes cada, por 2 anos. Os índices somam ~30% e há 3 cópias. Qual o volume guardado e o volume em disco?
- *Gabarito:* 400 mi × 730 dias ≈ 292 bilhões de registros × 250 B ≈ 73 TB guardados. Em disco: 73 × 1,3 ≈ 95 TB × 3 ≈ 285 TB. É o volume, não a vazão (~4.600/s de média), que põe o particionamento na mesa.
- *Erro típico:* parar em 73 TB e escolher a máquina por esse número.

**P4 · O3 · calcular · → A1**
Um banco guarda 5 cópias de cada dado (N = 5). Para cada configuração, diga se a leitura vê a última escrita confirmada: (a) W = 3, R = 3; (b) W = 2, R = 3; (c) W = 5, R = 1.
- *Gabarito:* (a) 3 + 3 = 6 > 5: sim. (b) 2 + 3 = 5, não é maior que 5: não garante. (c) 5 + 1 = 6 > 5: sim, mas a escrita falha se qualquer réplica estiver fora.
- *Erro típico:* aceitar (b) porque "a leitura é em maioria". A maioria de leitura sem a maioria de escrita pode não se cruzar.

**P5 · O4 · achar · → §2, A3**
Num app de venda de ingressos com lugar marcado, liste três operações e diga qual precisa do dado atual. Onde mora a garantia dessa operação?
- *Gabarito:* (a) reservar um lugar: precisa do dado atual; a garantia mora no banco, numa restrição de unicidade em (sessão, lugar), com o erro de duplicidade tratado como "lugar acabou de ser ocupado". (b) mostrar quantos ingressos foram vendidos no painel: pode atrasar. (c) listar sessões em cartaz: pode atrasar (cache).
- *Erro típico:* pôr a garantia no código ("confere se está livre, depois insere"). Entre a conferência e a inserção, outro compra o lugar.

**P6 · O3 · diferenciar · → §2, A1**
Qual a diferença entre dizer "o Cassandra é AP" e dizer "esta leitura, com R = 1 e W = 1 em N = 3, prefere disponibilidade"?
- *Gabarito:* a primeira classifica o produto, como se ele tivesse um comportamento só. A segunda classifica a configuração daquela operação: a mesma base, com leitura e escrita em quórum, passaria a garantir a última escrita. O rótulo útil é o da configuração.
- *Erro típico:* "dá no mesmo, porque o padrão do Cassandra é AP". O padrão é só o ponto de partida; muda por consulta.

**P7 · O3 · diferenciar · → §2**
Diferencie as duas metades do PACELC com um exemplo de cada no app de clínicas.
- *Gabarito:* "PA/C" (com partição): se a rede separa as máquinas, o sistema responde com o que tem (disponível, talvez velho) ou recusa até ter certeza (consistente)? Ex.: aceitar uma reserva sem conseguir falar com a outra metade. "EL/C" (sem partição, *else*): mesmo com a rede bem, ler de uma réplica perto é mais rápido, e esperar a confirmação de mais réplicas é mais lento e mais atual. Ex.: a tela "meus agendamentos" lida de uma réplica.
- *Erro típico:* achar que o PACELC só importa quando a rede cai. A segunda metade vale o tempo todo.

**P8 · O5 · decidir · → §3, §4**
Um app de receitas tem 30 milhões de visualizações de receita por dia, 99% de leitura, concentradas nas 1.000 receitas mais populares, e 2.000 receitas novas por dia. Que desenho de dados você propõe?
- *Gabarito:* 30 mi ÷ 86.400 ≈ 350 leituras/s de média; com pico de, por exemplo, 3×, ~1.000/s, quase todas nas mesmas receitas: relacional com cache (e réplica, se preciso). Escrita de 2.000/dia é desprezível. Sem banco distribuído: nenhum número pede.
- *Erro típico:* "muita leitura, então Cassandra". Leitura repetida dos mesmos itens é o caso clássico de cache.

**P9 · O5 · decidir · → §3, §4, A2**
Um serviço de mensagens guarda 2 bilhões de mensagens por dia, ~200 bytes, para sempre. A equipe já opera PostgreSQL. A partir de quando o volume pede particionar, e o que você registra na decisão?
- *Gabarito:* 2 bi × 200 B = 400 GB por dia ≈ 146 TB por ano de dado; com índices e cópias, várias centenas de TB por ano. Isso não cabe numa máquina por muito tempo: o particionamento é pergunta real desde o primeiro ano. Registro: "escolhemos X porque estes números; mudaremos quando o disco passar de Y". O time já operar PostgreSQL pesa (quarta pergunta): Postgres particionado é um caminho, com o trabalho que o módulo 11 detalha.
- *Erro típico:* olhar só a vazão (~23.000/s de média) e esquecer que o volume para sempre é o número que decide.

**P10 · O6 · refutar · → §5**
Um colega cita um arquiteto famoso: "para vídeo, use Cassandra". Responda com os números da aula.
- *Gabarito:* 500 milhões de visualizações por dia dão ~5.800 acessos aos metadados por segundo, ~17.000 no pico, e é leitura repetida dos vídeos populares: cache e réplicas resolvem num relacional. O peso está nos arquivos de vídeo. A regra vale para todo mundo, inclusive para quem ensina: decida por números.
- *Erro típico:* aceitar pela autoridade.

**P11 · O6 · refutar · → §5**
Alguém afirma: "Postgres não serve para sistemas distribuídos em escala". Responda com casos.
- *Gabarito:* Instagram, Notion e Figma rodam Postgres particionado em escala grande. Escalar a escrita além de uma máquina dá trabalho (particionar), mas é feito em produção. A frase é opinião, não fato.
- *Erro típico:* responder "Postgres escala sozinho". Também é falso: o particionamento é trabalho do time.

**P12 · O6 · refutar · → A1, §2**
Num banco com N = 3, o time configurou leituras em `QUORUM` e escritas em `ONE`, e diz: "lemos da maioria, então sempre vemos o dado atual". Está certo?
- *Gabarito:* não. R + W = 2 + 1 = 3, que não é maior que 3: a escrita pode estar numa réplica só, e as duas réplicas lidas podem ser as outras. Para garantir, a escrita também vai em quórum (2 + 2 > 3), ou a leitura em todas.
- *Erro típico:* olhar só o lado da leitura.

**P13 · O2 · interpretar · → §3, §7, A2**
Uma IA entregou este guardanapo: "8 milhões de pedidos/dia ÷ 86.400 ≈ 926 pedidos/s; pico ×4 ≈ 3.700/s; guardados 5 anos × 1 kB ≈ 14,6 TB; precisamos de banco distribuído". Confira as contas e a conclusão.
- *Gabarito:* 8.000.000 ÷ 86.400 ≈ 93/s, não 926: erro de dez vezes (a conferência ÷ 100.000 dá 80/s). Pico ×4 ≈ 370/s. Volume: 8 mi × 1.825 dias × 1 kB ≈ 14,6 TB de dado, certo, mas falta índices e cópias (ex.: ×1,4 × 3 ≈ 61 TB). Conclusão: a vazão cabe num relacional; o volume em 5 anos é o número que pode pedir particionar, e é ele que vai no registro de decisão com o gatilho.
- *Erro típico:* aceitar o 926/s porque "a IA fez a conta".

**P14 · O4 · interpretar · → A3; aula 3.2**
No log do app de clínicas aparece, às 8h00min01, duas vezes no mesmo segundo: uma reserva confirmada e um `ERROR: duplicate key value violates unique constraint "reservas_medico_id_horario_key"` (23505) para o mesmo médico e horário. O sistema está com defeito?
- *Gabarito:* não: é a garantia funcionando. Duas pessoas tentaram o mesmo horário; a restrição deixou uma passar e recusou a outra. O que falta conferir é o app: ele deve tratar o 23505 como "horário acabou de ser ocupado, escolha outro", não como erro genérico 500.
- *Erro típico:* "remover a restrição porque gera erro". Sem ela, os dois agendamentos entrariam.

**P15 · O3 · interpretar · → §7, A1**
Para o estoque de um e-commerce num Cassandra com 3 réplicas, a IA propôs: "Grave com `CONSISTENCY ONE` para a escrita ser rápida e leia com `CONSISTENCY QUORUM`: assim a leitura é sempre atual." A afirmação está certa? Qual configuração garante a leitura atual, e o que ela custa?
- *Gabarito:* não. Com N = 3, W = 1 e R = 2, R + W = 3, que não é maior que 3: a leitura pode cair em duas réplicas que ainda não receberam a escrita. "Ler da maioria" só garante o atual se a escrita também foi para a maioria. Configurações que garantem (R + W > N): W = 2 e R = 2 (cada operação espera duas réplicas), ou W = 3 e R = 1 (leitura barata, mas a escrita falha com uma réplica fora). Para o estoque, que precisa do dado atual, QUORUM nas duas pontas é o caminho comum.
- *Erro típico:* olhar só a palavra "QUORUM" na leitura. A garantia é da configuração inteira, escrita e leitura juntas.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P13 · O3: P4, P6, P7, P15 · O4: P5, P14 · O5: P8, P9 · O6: P10, P11, P12.
- **Toda pergunta aponta seção que existe e ensina aquilo:** R + W > N e `CONSISTENCY` → A1; as quatro linhas do guardanapo e a conferência ÷ 100.000 → A2; `UNIQUE` e o erro 23505 → A3 (todos criados nesta revisão); pico e guardanapo → aula 5.5; restrições → aula 3.2. P7 usa as duas metades do PACELC exatamente como o §2 as narra. P9 cita o módulo 11 apenas como destino ("o trabalho que o módulo 11 detalha"), sem cobrar conteúdo dele.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P2, P3, P4) · achar 1 (P5) · diferenciar 2 (P6, P7) · decidir 2 (P8, P9) · refutar 3 (P10, P11, P12) · interpretar 3 (P13, P14, P15). **Total: 15.**

## Revisão
- 2026-12-15 (revisão 2): mapa do assunto em 7 camadas; objetivos O1–O6; "Para aprofundar" A1 (quórum, R + W > N, nível de consistência por consulta, primário × réplica no PostgreSQL), A2 (o guardanapo do banco em quatro linhas e a conferência ÷ 100.000), A3 (`UNIQUE (medico_id, horario)`, o erro 23505 e por que conferir no código não basta); glossário ganhou fator de replicação, R e W, restrição de unicidade. A resposta 1 do teste afirmava "restrição de unicidade numa transação" sem a aula mostrar como: agora ensinado em A3 (com ponteiro para a aula 3.2). A resposta 2 falava em "ler da maioria" sem a regra que a torna verdadeira: agora em A1. Narração sem mudança (816 palavras). Nenhum erro de precisão no conteúdo existente; a frase narrada "lendo da maioria fica mais consistente" é verdadeira como comparação, e A1 diz a condição completa. Lacuna que fica: CAP × PACELC (a origem do PACELC) e a diferença entre a "consistência" do ACID e a consistência entre réplicas são só listadas no mapa como confusão, não ensinadas nem cobradas.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§6), com A1–A3 narrados em TELA/NARRAÇÃO (615 palavras, ≈ 3 min 30 s); sem teto de tempo; narração total 1431 palavras (~8,2 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 3 confirmados (23505 = unique_violation; Notion e Figma rodam Postgres particionado), 0 corrigidos, 0 sem fonte nova (Instagram segue pela ficha; o blog não abriu nesta rodada)
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P15 (interpretar a configuração de quórum que a IA propôs, → §7, A1). Total 15.
