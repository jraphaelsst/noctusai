# Banco de perguntas — Aula 11.3 — Replicação síncrona vs assíncrona

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("escolher entre segurança e velocidade") e com a ficha do módulo 11.

**1. Conceitos**
- replicação síncrona × assíncrona → §2
- durabilidade; failover → §2, §3
- RPO e RTO → §3 (vem da aula 7.8)
- semissíncrona; síncrona para uma ou um quórum → §3, §4
- "gravou no disco" × "aplicou e já mostra" → §4, A1
- escolher por dado e por transação → §5
- descarte de escritas na troca de primária → A4

**2. Números e contas**
- custo de uma ida e volta: < 1 ms no mesmo data center, 1–2 ms na zona vizinha, dezenas a centenas noutra região → §2
- timeout de 10 s do semissíncrono do MySQL → §3, A2
- latência com réplica síncrona = local + ida e volta; escritas em sequência por conexão = 1.000 ÷ latência (ms) → A3
- perda na assíncrona ≈ atraso × taxa de escrita → A3

**3. Como fazer**
- `synchronous_standby_names`: fixo, `FIRST n (…)`, `ANY n (…)` → A1
- níveis de `synchronous_commit` e `SET LOCAL` por transação → A1
- conferir com `sync_state` em `pg_stat_replication` → A1
- MySQL: `rpl_semi_sync_source_wait_for_replica_count`, `rpl_semi_sync_source_timeout`, alarmar `Rpl_semi_sync_source_status = OFF` → A2
- pedir à IA a configuração com o link da documentação da versão → §8

**4. Julgamento**
- custo de perder × custo de esperar, por dado → §5, §6
- síncrona para todas é espantalho → §4
- síncrona longe custa latência em toda escrita → §2
- não existe configuração perfeita → §6

**5. Crenças erradas (e o que as refuta)**
- "síncrona para todas as réplicas = tudo consistente" → refuta: espera a mais lenta; qualquer queda trava (§4)
- "síncrona = todas as réplicas já mostram o dado" → refuta: o padrão confirma ao gravar no disco, não ao aplicar; as assíncronas seguem atrasadas (§4)
- "semissíncrona garante RPO zero sempre" → refuta: depois do timeout, vira assíncrona em silêncio (§3, A2)
- "replicação síncrona dispensa conferir saldo na primária" → refuta: §4
- "`synchronous_commit = off` só afeta réplica" → refuta: pode perder as últimas transações da própria primária (A1)

**6. Casos reais**
- transferência bancária (síncrona) × curtida (assíncrona) → §5
- GitHub, 2012 (contado no DDIA cap. 5): réplica atrasada promovida, ids reutilizados → A4

**7. Ligações**
- vem de: 11.2 (réplicas e atraso), 7.2 (failover), 7.8 (RPO e RTO cronometrados), 1.7 (latência)
- vai para: 11.4 (quórum), 11.5 (identificadores sem contador), módulo 12 (consenso, cérebro dividido)
- confunde-se com: síncrona × consistente; gravou × aplicou; RPO × RTO

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a troca entre síncrona e assíncrona e como cada uma falha.
- **O2** diferenciar RPO de RTO, "gravou" de "aplicou", e síncrona fixa de síncrona por quórum.
- **O3** decidir a configuração de replicação por dado.
- **O4** calcular a latência e a vazão de escrita com uma réplica síncrona, e a perda possível na assíncrona.
- **O5** configurar e conferir a replicação no PostgreSQL e no MySQL.
- **O6** criticar configurações (de colegas ou da IA) que travam escritas ou prometem o que a síncrona não dá.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2, §3**
Explique, com a comparação da carta, por que a replicação síncrona protege o dado e por que ela pode parar o sistema.
- *Gabarito:* como a carta registrada, a primária só diz "pronto" depois que a réplica confirma o recebimento: o dado existe em duas máquinas. Mas, se a réplica (o balcão) não responde, a primária fica esperando um comprovante que não chega, e toda escrita trava.
- *Erro típico:* "ela só é mais lenta". Além da latência, ela troca perda de dado por risco de parada.

**P2 · O2 · diferenciar · → §3**
Qual a diferença entre RPO e RTO? Dê um exemplo de número para cada num app de agendamento.
- *Gabarito:* RPO é quanto dado se aceita perder, medido em tempo ("no máximo os últimos 5 segundos de agendamentos"). RTO é quanto tempo o sistema pode ficar fora ("volta em até 15 minutos"). Assíncrona dá RPO do tamanho do atraso; síncrona dá RPO zero para o confirmado.
- *Erro típico:* trocar os dois, ou medir o RPO em registros sem dizer o tempo. Os dois se medem em tempo.

**P3 · O2 · diferenciar · → §4, A1**
No PostgreSQL, qual a diferença entre `synchronous_commit = on` e `remote_apply`? Quando o segundo vale o custo?
- *Gabarito:* `on` (padrão) confirma quando a réplica síncrona gravou a mudança no disco; `remote_apply` espera a réplica aplicar, e só então quem lê dela vê o dado. Vale quando uma leitura logo em seguida precisa ver a escrita naquela réplica síncrona; custa mais latência em toda escrita.
- *Erro típico:* achar que `on` já faz a réplica mostrar o dado. Gravado no disco ainda não é aplicado.

**P4 · O3 · decidir · → §5, §6**
Escolha síncrona ou assíncrona e justifique pelo custo de perder × custo de esperar: (a) emissão de nota fiscal; (b) "visto por último" num chat; (c) registro de consentimento de uso de dados; (d) contagem de visualizações de um vídeo.
- *Gabarito:* (a) síncrona: perder uma nota emitida tem custo fiscal; (b) assíncrona: perder alguns segundos não faz mal; (c) síncrona: a prova do consentimento não pode sumir; (d) assíncrona: dá para recontar e perder algumas é aceitável.
- *Erro típico:* escolher pelo volume ("tem muita escrita, então assíncrona"). O critério é o custo de perder aquela escrita.

**P5 · O3 · decidir · → §4, A1**
A primária tem quatro réplicas: `a1` e `a2` na mesma zona, `b1` e `b2` em outra zona. O pagamento exige que o dado sobreviva à perda da zona da primária, sem travar se uma réplica cair. Escreva o `synchronous_standby_names`.
- *Gabarito:* `ANY 1 (b1, b2)`: qualquer uma das réplicas da outra zona confirma. Se `b1` cair, `b2` segue confirmando. `a1` e `a2` ficam assíncronas.
- *Erro típico:* `'b1'` (fixa: se cair, trava) ou `ANY 1 (a1, a2, b1, b2)` (pode confirmar só na mesma zona, e a zona inteira cair junto).

**P6 · O4 · calcular · → A3**
A escrita local leva 3 ms. Uma réplica síncrona noutra região tem ida e volta de 60 ms. Quantas escritas em sequência por segundo uma conexão consegue com e sem essa réplica síncrona?
- *Gabarito:* sem: 1.000 ÷ 3 ≈ **333 por segundo**. Com: 3 + 60 = 63 ms → 1.000 ÷ 63 ≈ **16 por segundo**, cerca de 20 vezes menos.
- *Erro típico:* somar só metade da ida e volta (30 ms). A primária espera o envio **e** a confirmação: a viagem inteira.

**P7 · O4 · calcular · → A3**
Com replicação assíncrona, o atraso médio é de 150 ms e o pico de escrita é de 4.000 escritas por segundo. Quantas escritas confirmadas podem se perder se a primária cair no pico? Isso cabe num RPO de "zero para pedidos"?
- *Gabarito:* 0,15 × 4.000 = **600 escritas**. Não cabe num RPO zero: os pedidos precisam de confirmação síncrona (ao menos para uma réplica ou um quórum).
- *Erro típico:* "150 ms é pouco, não perde nada". Pouco tempo vezes muita escrita é muita escrita.

**P8 · O5 · achar · → A1**
Como você confere, no PostgreSQL, quais réplicas estão de fato contando como síncronas agora?
- *Gabarito:* `SELECT application_name, sync_state FROM pg_stat_replication;` — `sync` (síncrona), `quorum` (faz parte de um `ANY`), `potential` (reserva de um `FIRST`), `async` (assíncrona).
- *Erro típico:* olhar só o arquivo de configuração. A configuração diz o que você pediu; a visão diz o que está acontecendo (uma réplica fora do ar não aparece).

**P9 · O5 · interpretar · → A2**
Num MySQL semissíncrono, o painel mostra há três horas `Rpl_semi_sync_source_status = OFF`, e ninguém foi avisado. Explique o que aconteceu e qual o risco.
- *Gabarito:* a primária esperou a confirmação além do `rpl_semi_sync_source_timeout` (padrão 10 s) e voltou a ser assíncrona. Há três horas o sistema está com RPO do tamanho do atraso, achando que tem RPO zero. Uma queda agora perde escritas confirmadas. Precisa de alarme nesse `OFF`.
- *Erro típico:* "OFF quer dizer que o plugin está desligado, sem efeito". O efeito é a garantia ter sumido em silêncio.

**P10 · O5 · decidir · → A1, §5**
No mesmo PostgreSQL, com `synchronous_standby_names = 'ANY 1 (r1, r2)'`, você quer que a gravação de curtidas não espere réplica nenhuma, e o pagamento continue esperando. Como faz, sem mudar a configuração geral?
- *Gabarito:* na transação da curtida, `SET LOCAL synchronous_commit = local;` (ou `off`, aceitando perder as últimas curtidas até da primária). O pagamento fica no padrão (`on`) e espera uma das duas.
- *Erro típico:* criar um segundo banco só para curtidas. O PostgreSQL deixa escolher por transação.

**P11 · O6 · refutar · → §4**
Um colega diz: "para não perder nada, vamos deixar síncrona para as 12 réplicas". Responda.
- *Gabarito:* cada escrita passa a esperar a mais lenta das 12, e qualquer uma que caia trava todas as escritas. A configuração usada na prática é síncrona para uma réplica ou um quórum (`ANY 1 (…)`), assíncrona para o resto.
- *Erro típico:* aceitar porque "mais cópias confirmadas é mais seguro". Mais seguro contra perda, muito pior em disponibilidade e latência.

**P12 · O6 · refutar · → §4**
A IA afirma: "com replicação síncrona, todas as réplicas ficam sempre atualizadas; pode ler o saldo de qualquer uma". O que está errado?
- *Gabarito:* síncrona garante que o dado existe em (ao menos) duas máquinas, não que todas as réplicas o mostram: o padrão confirma ao gravar no disco, não ao aplicar, e as assíncronas seguem atrasadas. Saldo é leitura de decisão: primária, dentro da transação.
- *Erro típico:* corrigir só o "todas" e manter "pode ler da síncrona". Mesmo na síncrona, `on` não garante que ela já aplicou.

**P13 · O1 · interpretar · → §3, A4**
Uma réplica assíncrona com 2 s de atraso foi promovida. A primária antiga voltou com 900 pedidos que a nova não tem. Os ids desses pedidos já foram reusados pela nova primária para pedidos diferentes. O que aconteceu, e que decisão de projeto teria evitado a colisão?
- *Gabarito:* a troca de primária assíncrona perdeu a última janela (os 900 pedidos ficaram só na antiga), e o contador automático da nova primária voltou a entregar números já usados: dois pedidos diferentes com o mesmo id. Identificadores gerados fora do contador do banco (o assunto da 11.5) evitam a colisão; e os 900 pedidos precisam de tratamento manual, não de descarte cego.
- *Erro típico:* "basta copiar os 900 de volta". Os ids colidem com pedidos novos; copiar sobrescreve outros clientes.

**P14 · O2 · explicar · → §2**
Por que o custo da réplica síncrona é quase invisível numa zona vizinha e enorme noutra região?
- *Gabarito:* o custo é uma ida e volta por escrita: menos de 1 ms no mesmo data center, uns 1–2 ms numa zona vizinha, dezenas a centenas de ms noutra região. Somado a toda escrita, o último multiplica a latência.
- *Erro típico:* "porque a outra região tem máquinas mais lentas". O tempo é da distância (a viagem na rede), não da máquina.

**P15 · O6 · interpretar · → §8, A1, A2**
A IA propôs: (1) no PostgreSQL, com três réplicas, `synchronous_standby_names = 'replica_sp'`; (2) no MySQL, o semissíncrono com `rpl_semi_sync_source_timeout = 10000`, com a frase "RPO zero garantido". O que você corrige em cada uma?
- *Gabarito:* (1) uma réplica fixa: se `replica_sp` cair, todas as escritas travam. Use o quórum, `ANY 1 (r1, r2, r3)`: a primeira que confirmar libera (A1). (2) depois de 10 s sem confirmação, o MySQL passa a assíncrono sem parar e sem alarme; aí o RPO é o tamanho do atraso, não zero. Monitore `Rpl_semi_sync_source_status` e avise quando ele virar `OFF` (A2).
- *Erro típico:* aceitar o "RPO zero" porque o nome tem "síncrono".

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§6, A1–A4); nenhuma aponta aula posterior. P13 cita a 11.5 só como "onde se aprofunda"; a resposta se apoia em §3 e A4.
- Objetivos cobertos: O1 (P1, P13), O2 (P2, P3, P14), O3 (P4, P5), O4 (P6, P7), O5 (P8, P9, P10), O6 (P11, P12, P15).
- Tipos: explicar (P1, P14), calcular (P6, P7), achar (P8), diferenciar (P2, P3), decidir (P4, P5, P10), refutar (P11, P12), interpretar (P9, P13, P15).
- Exercício: o passo 2 (conta de guardanapo) agora tem a fórmula ensinada em A3; o passo 3 tem o "como" do PostgreSQL em A1.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (PostgreSQL: `synchronous_standby_names` fixo, `FIRST` e `ANY`; os cinco níveis de `synchronous_commit`; `SET LOCAL` por transação; `sync_state`), A2 (MySQL semissíncrono: contagem de réplicas, timeout de 10 s e o `Rpl_semi_sync_source_status` que cai para `OFF`), A3 (latência, escritas por segundo por conexão, perda ≈ atraso × taxa) e A4 (descarte na troca de primária; o caso do GitHub de 2012 contado no DDIA). Teste com ponteiros. Narração sem mudança (836 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhuma. O caso do GitHub (A4) foi conferido no post do próprio GitHub de 14/09/2012, que o DDIA cita (fonte na ficha).
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — caso do GitHub de 2012, timeout semissíncrono de 10 s, contagem padrão de 1 réplica
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
