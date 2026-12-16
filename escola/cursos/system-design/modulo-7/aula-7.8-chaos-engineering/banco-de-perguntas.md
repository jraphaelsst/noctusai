# Banco de perguntas — Aula 7.8 — Chaos engineering

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Confiança na recuperação vem de prova, não de desenho → §1, §8
- Chaos engineering: método científico (estado normal, hipótese, injetar, observar, corrigir e repetir) → §2
- Defeito injetado é sempre um do mundo real → §2
- Falha cinza: a peça lenta engana mais que a morta → §2
- Raio de impacto, condição de parada, pré-requisitos (observabilidade, rollback, time) → §3
- Grupo de controle → §2, A3
- Game day; restaurar o backup; RTO e RPO medidos → §3
- Réplica não é backup; PITR → A2
- Caderno de experimentos → §3, A4

### Números e contas
- RTO medido × orçamento de erro do SLO → §3; aula 7.3 §2
- RPO por degrau: diário (até 24 h) · contínuo com log (minutos) → A2
- Condição de parada como regra numérica (X% por Y min) → A3

### Como fazer
- Injetar queda (`docker stop`, desligar instância) → A1
- Injetar lentidão (Toxiproxy; `tc … netem delay`, e como desfazer) → A1
- Comparar experimento × controle no mesmo período → A3
- Automatizar a parada → A3
- Restaurar o backup e cronometrar → §3, A2
- Ficha do experimento → A4

### Julgamento
- Começar em teste, depois fatia pequena da produção → §3
- Não é coisa do primeiro dia do projeto; exige maturidade → §4
- Ferramenta sem método é só causar queda → §4
- Desconfiar de "hipótese confirmada" sem controle → §7, A3

### Crenças erradas (com o caso que a refuta)
- "Caos é derrubar coisas ao acaso em produção" → é experimento com hipótese, controle e parada (§2, §3)
- "Desligar a peça e passar prova que aguenta" → a peça lenta passa na checagem e causa cascata (§2)
- "Tenho réplica, então tenho backup" → um `DELETE` errado é copiado para a réplica (A2)
- "Backup feito é backup que funciona" → backup nunca restaurado é esperança (§3)
- "Redundância sempre aumenta a resistência" → redundância igual duplica o problema (modo comum) (§5; aula 7.2 §4)
- "Testes automatizados verdes bastam" → comportamento emergente só aparece com as peças conversando sob carga (§5)
- "Preciso de milhões de usuários para aprender isso" → o próprio projeto, com carga artificial, é laboratório (§5)

### Casos reais
- Netflix, Chaos Monkey (migração para a nuvem de ago/2008 a jan/2016; Chaos Monkey público em dez/2010; Simian Army, 2011) → §1
- Falha cinza: Huang et al., "Gray Failure" (HotOS 2017) → §2 (narrado sem a citação)

### Ligações
- Vem de: aula 7.1 §4 (lista do que se tolera), 7.2 §4 (modo comum), 7.3 (SLO e orçamento), 7.4 (timeout e disjuntor), 7.6 (observabilidade), 7.7 (rollback) → §2, §3, §5
- Vai para: módulo 8 (onde guardar os dados) e o redesenho do projeto final — só citados
- Confunde-se com: teste de carga (mede capacidade) × caos (prova recuperação); backup × réplica

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o método do chaos engineering e por que ele não é bagunça.
- **O2** diferenciar queda de lentidão (falha cinza), e réplica de backup.
- **O3** calcular e comparar RTO e RPO medidos com o SLO e com a necessidade do negócio.
- **O4** decidir o desenho de um experimento: hipótese, defeito, raio de impacto, condição de parada, controle.
- **O5** encontrar o jeito de injetar o defeito e de desfazê-lo, e registrar o experimento.
- **O6** interpretar o resultado de um experimento contra o grupo de controle.
- **O7** criticar propostas de caos sem método (de colega ou de IA).

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique os cinco passos de um experimento de caos usando um exemplo seu diferente do cache (por exemplo, o worker da fila).
- *Gabarito:* estado normal: idade da mensagem mais velha < 30 s; hipótese: se um dos dois workers cair, a idade continua < 30 s; injetar: parar um worker; observar: comparar com o período/grupo de controle; corrigir e repetir: se a idade disparou, falta capacidade ou reinício automático; corrige e roda de novo, depois automatiza.
- *Erro típico:* pular a hipótese ("vamos derrubar e ver"). Sem hipótese, não há o que confirmar ou refutar.

**P2 · O2 · diferenciar · → §2** *(teste da aula, 2)*
O experimento de desligar o cache passou. Por que isso não prova que o sistema aguenta um cache com problema, e qual o próximo experimento?
- *Gabarito:* desligado é o caso fácil: a checagem de saúde percebe e o tráfego desvia. O cache lento passa na checagem e segura as linhas de execução de quem chama. Próximo: injetar latência (+2 s) no cache e conferir se o timeout e o disjuntor seguram.
- *Erro típico:* "se aguenta o pior, aguenta o menos pior". A peça morta não é o pior caso; a lenta é.

**P3 · O2 · diferenciar · → A2**
Diferencie réplica de backup com um caso em que só um deles salva o dado.
- *Gabarito:* a réplica copia tudo em segundos, inclusive o erro. Se alguém roda `DELETE FROM pedidos` sem `WHERE`, a réplica apaga junto; só um backup (de preferência com PITR, voltando a um instante antes do erro) devolve os pedidos. Já se a máquina do primário morre, a réplica salva o serviço muito mais rápido que restaurar.
- *Erro típico:* "a réplica é um backup em tempo real". É uma cópia em tempo real, inclusive dos estragos.

**P4 · O3 · calcular · → §3; aula 7.3 §2**
O SLO aceita 99,9% ao mês (≈ 43 min fora). A restauração do backup, cronometrada, levou 2 h 10 min. Quantas vezes o orçamento do mês uma restauração consome?
- *Gabarito:* 130 min ÷ 43 min ≈ 3 vezes. Um único incidente com restauração estoura o mês três vezes; ou o RTO cai (réplica, restauração ensaiada), ou o SLO prometido está errado.
- *Erro típico:* comparar com o orçamento do ano (~8,8 h) e concluir que "cabe".

**P5 · O3 · interpretar · → §3, A2** *(teste da aula, 3)*
A restauração levou 3 h e o dado mais recente era de 24 h antes. O SLO aceita 1 h fora por mês e o negócio diz que perder um dia de pedidos é inaceitável. O que esses números dizem e o que muda no desenho?
- *Gabarito:* RTO de 3 h = três vezes o orçamento do mês. RPO de 24 h, contra "um dia é inaceitável". Mudar para backup contínuo (log de escritas arquivado, PITR) para o RPO cair a minutos, réplica para falha de máquina, e uma restauração ensaiada até caber.
- *Erro típico:* "fazer backup duas vezes por dia". Baixa o RPO para 12 h, ainda longe, e não mexe no RTO.

**P6 · O4 · decidir · → §2, §3** *(teste da aula, 1)*
Um colega propõe, para sexta à tarde, desligar o banco principal de produção "para ver o que acontece". Não há painel com os sinais de ouro e o rollback é manual. Reescreva a proposta.
- *Gabarito:* antes, os pré-requisitos (painel, rollback rápido). Depois: estado normal medido, hipótese ("se o primário cair, a réplica é promovida em < X min e os pedidos voltam"), começar em ambiente de teste, condição de parada ligada ao SLO, time presente, horário com gente disponível.
- *Erro típico:* só trocar o dia para segunda de manhã. O problema não é o dia, é a falta de método e de pré-requisitos.

**P7 · O4 · decidir · → §3, A3**
Escreva a condição de parada de um experimento que atrasa a API de frete em 1,5 s para 5% dos pedidos, sabendo que o SLO de erros do checkout é 0,5%.
- *Gabarito:* exemplo: "se a taxa de erros do grupo do experimento passar de 0,5% por mais de 2 minutos, ou o p99 do checkout passar de X s, remover o atraso automaticamente". A regra é numérica, escrita antes, e automática (alerta ligado ao comando de desfazer).
- *Erro típico:* "o time fica olhando e para se ficar ruim". Depende de atenção na hora certa e de um "ruim" que ninguém definiu.

**P8 · O4 · decidir · → §3, §4**
Um projeto de dois meses, sem métricas, sem rollback e com um servidor só, quer "fazer chaos engineering como a Netflix". Por onde você começa?
- *Gabarito:* pelos pré-requisitos: métricas e trace (aula 7.6), rollback (aula 7.7), redundância mínima. E o primeiro experimento mais útil é restaurar o backup num ambiente de teste e cronometrar RTO e RPO. Ferramenta de caos em produção vem muito depois.
- *Erro típico:* instalar um Chaos Monkey já. Sem observar, é só causar quedas.

**P9 · O5 · achar · → A1**
Você quer atrasar em 2 s as respostas do cache para um único serviço, num ambiente de teste. Que ferramenta usa, e o que escreve antes de rodar?
- *Gabarito:* um proxy de falhas (como o Toxiproxy) entre o serviço e o cache, com o atraso só nessa conexão; alternativa, `tc … netem delay 2000ms` numa máquina de teste (afeta toda a interface). Antes de rodar, escreve o comando de desfazer (remover o atraso no proxy, ou `tc qdisc del dev eth0 root`).
- *Erro típico:* usar `tc netem` na máquina compartilhada, atrasando todos os serviços dela, e sem saber como desfazer.

**P10 · O5 · achar · → A4; aula 7.1 §4**
Que campos a ficha de um experimento precisa ter, e qual lista da aula 7.1 o caderno de experimentos completa?
- *Gabarito:* data · estado normal (métrica e valor) · hipótese · defeito e como desfazer · raio de impacto · condição de parada · resultado com número · correção · quando repetir. Completa a lista "toleramos / não toleramos" da 7.1, agora com prova.
- *Erro típico:* anotar só "passou / não passou", sem o número nem quando repetir.

**P11 · O6 · interpretar · → A3, §2**
Experimento: cache do servidor A atrasado em 2 s; servidor B normal (controle). Pedidos concluídos/min: antes, A 600 e B 610; durante, A 590 e B 605; o p99 de A foi de 400 ms para 2.600 ms. A IA diz: "hipótese confirmada, pedidos/min estáveis". Você concorda?
- *Gabarito:* em parte. Os pedidos concluídos quase não caíram, mas o p99 de A subiu de 400 ms para 2.600 ms e o de B não: o timeout está longo demais ou o disjuntor não abriu, e o usuário sente. Se a hipótese incluía latência dentro do SLO, ela caiu. Corrigir o timeout/disjuntor e repetir.
- *Erro típico:* olhar só a métrica de estado normal escolhida e ignorar o sinal que o usuário sente.

**P12 · O7 · refutar · → §2, §3, §4**
"Chaos engineering é derrubar servidores ao acaso em produção; muito arriscado para nós." O que está errado nessa descrição?
- *Gabarito:* o método é o oposto de bagunça: hipótese, defeito real escolhido, grupo de controle, raio de impacto pequeno, condição de parada, começando fora da produção. O Chaos Monkey da Netflix era um passo maduro, com as defesas já construídas. Para um time pequeno, o primeiro experimento pode ser restaurar o backup.
- *Erro típico:* aceitar a descrição e só discordar do risco.

**P13 · O7 · refutar · → §7**
A IA gerou um script de caos com o alvo "qualquer servidor com o rótulo app=api". O que você confere antes de rodar?
- *Gabarito:* se o alvo trava o ambiente (um seletor genérico pode achar a produção): restringir a "ambiente: teste" e a um servidor. Se há hipótese, raio de impacto e condição de parada escritos por você. E, quando ela disser que confirmou, pedir a comparação com o grupo de controle.
- *Erro típico:* rodar "só para ver", confiando que o ambiente atual do terminal é o de teste.

**P14 · O1 · refutar · → §5; aula 7.2 §4**
"Colocamos dois servidores iguais em tudo; com redundância, o sistema ficou duas vezes mais resistente." Responda com o que os experimentos de caos costumam mostrar.
- *Gabarito:* redundância igual duplica o problema: um defeito de software, de configuração ou de versão está nos dois, e os dois caem juntos (modo comum). Os experimentos mostram isso, junto com cascatas de latência e comportamentos que os testes automatizados não pegam.
- *Erro típico:* "duas cópias, metade da chance de cair". Vale só para defeitos independentes, como hardware.

**P15 · O6 · interpretar · → §7, A3**
Você rodou um experimento de 20 minutos (atraso de 2 s no cache, em um servidor) e pediu à IA para ler o resultado. Ela respondeu: "Hipótese confirmada. Os pedidos concluídos por minuto ficaram em 1.180 durante o experimento, contra 1.200 ontem no mesmo horário: queda de menos de 2%, dentro do limite de 5%." Você aceita a conclusão? O que pede?
- *Gabarito:* não ainda. A comparação é com "ontem", e o tráfego de ontem era outro: uma queda real no servidor do experimento pode ficar escondida (ou aparecer à toa) pela diferença de tráfego entre os dias. E o número é do sistema inteiro, enquanto o defeito estava em um servidor só: a média dilui o efeito. O que pedir: a mesma métrica, no mesmo horário, separada em grupo de controle (servidores sem o atraso) e grupo do experimento (o servidor com o atraso). A hipótese se confirma se o experimento ficar perto do controle.
- *Erro típico:* aceitar porque "menos de 2% está dentro do limite". O limite só vale contra o controle, no mesmo período.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P14 · O2: P2, P3 · O3: P4, P5 · O4: P6, P7, P8 · O5: P9, P10 · O6: P11, P15 · O7: P12, P13.
- **Toda pergunta aponta seção que existe e ensina aquilo:** injetar lentidão e desfazer → A1; réplica × backup e PITR → A2 (a resposta 3 do teste cobrava "backup contínuo" sem ensinar); controle e parada automática → A3; ficha → A4; orçamento em minutos → aula 7.3 §2; modo comum → aula 7.2 §4; lista "toleramos" → aula 7.1 §4.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 1 (P4) · achar 2 (P9, P10) · diferenciar 2 (P2, P3) · decidir 3 (P6, P7, P8) · refutar 3 (P12, P13, P14) · interpretar 3 (P5, P11, P15). **Total: 15.**

## Revisão

- 2026-12-15 (revisão 2): mapa em 7 camadas, objetivos O1–O7 e banco de 14 perguntas. Lacunas viraram leitura: A1 (como injetar queda e lentidão: `docker stop`, Toxiproxy, `tc netem`, e o comando de desfazer; o exercício pedia "atrasar a dependência em 2 s" sem ensinar como), A2 (réplica não é backup; degraus de RPO; PITR), A3 (grupo de controle e parada automática), A4 (ficha do experimento, ligada à lista da 7.1 §4). Narração sem mudança (814 palavras). Lacunas que ficaram: ferramentas gerenciadas de caos (AWS FIS, Gremlin, Chaos Mesh) não são ensinadas nem cobradas; cálculo estatístico de significância do experimento fica de fora.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§6), com A1–A4 narrados em TELA/NARRAÇÃO (645 palavras, ≈ 3 min 40 s); sem teto de tempo; narração total 1459 palavras (~8,3 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 1 confirmado (Chaos Monkey desliga instâncias de produção ao acaso), 1 corrigido ("por volta de 2010" → migração que começou em 2008), 1 sem fonte primária aberta ("em horário comercial": tirado da narração e do glossário; registrado como [não verificado] na ficha)
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P15 (interpretar a leitura do resultado que a IA fez, sem controle, → §7, A3). Total 15.
