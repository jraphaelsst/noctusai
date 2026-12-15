# Banco de perguntas — Aula 11.1 — Por que distribuir: quando uma máquina não basta

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("saber o momento em que uma máquina não basta e subir a escada: vertical → índices → cache → ajuste de consulta → réplicas → partição na mesma máquina → sharding") e com a ficha do módulo 11.

**1. Conceitos**
- escala vertical × horizontal → §2
- a escada em seis degraus, do barato e reversível ao caro → §2
- réplica de leitura (alivia só a leitura) → §2
- partição na mesma máquina × sharding → §2, A3
- os três sinais: escrita, tamanho, disponibilidade e distância → §3
- replicar × particionar → §3
- shard lógico → §4, A4
- ponto único de falha → §3

**2. Números e contas**
- ordens de grandeza típicas (centenas de núcleos, terabytes; milhares a dezenas de milhares de escritas simples/s; alguns TB) → §2
- linhas alteradas por segundo a partir de dois contadores → A1
- meses até encher; tempo de restaurar = tamanho ÷ velocidade; escritas/s no pico = por dia ÷ 86.400 × fator de pico → A2; aula 0.5 §4

**3. Como fazer**
- achar as piores consultas (`pg_stat_statements`) e conferir o plano (`EXPLAIN ANALYZE`) → A1; aula 3.4 §5
- medir escritas por segundo e tamanho no PostgreSQL → A1
- criar a partição por mês, soltar um mês antigo, conferir com `EXPLAIN` → A3
- pedir à IA o próximo degrau com o número que o justifica → §8

**4. Julgamento**
- só subir quando o degrau de baixo acabou → §2, §6
- qual sinal pede qual ferramenta → §3
- distribuir é a última ferramenta → §5
- réplica é escala horizontal só para leitura → §6

**5. Crenças erradas (e o que as refuta)**
- "réplica resolve limite de escrita" → refuta: cada réplica aplica todas as escritas (§3)
- "réplica não é escalar na horizontal" → refuta: é, só para leitura (§6)
- "sharding é a solução padrão de escala" → refuta: é o degrau mais caro; números que cabem numa máquina com o índice certo (§2, §8)
- "tabela grande exige sharding" → refuta: partição na mesma máquina resolve a tabela que só cresce (§2, §3)
- "particionar não muda nada no esquema" → refuta: a chave primária precisa incluir a coluna da partição; consulta sem filtro olha todas (A3)

**6. Casos reais**
- Instagram (post público de 2012): PostgreSQL, milhares de pedaços lógicos (esquemas) em poucas máquinas → §4, A4

**7. Ligações**
- vem de: 6.4 (vertical primeiro), 3.4 (índices, `EXPLAIN`), 3.5 (N+1), 6.6 (cache), 7.2 (redundância), 0.5 §4 (conta por segundo e fator de pico)
- vai para: 11.2 (réplicas e atraso), 11.5 (sharding), 11.6 (rebalancear com pedaços lógicos), módulo 12 (transação entre máquinas)
- confunde-se com: partição na mesma máquina × sharding; replicar × particionar

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a escada antes de distribuir e por que a ordem vai do barato e reversível ao caro.
- **O2** diferenciar replicar de particionar, e partição na mesma máquina de sharding.
- **O3** decidir o próximo degrau a partir dos três sinais e dos números.
- **O4** calcular ordens de grandeza: meses até encher, tempo de restaurar, escritas por segundo no pico.
- **O5** encontrar e medir os números no banco, e montar uma partição na mesma máquina.
- **O6** criticar propostas (de colegas ou da IA) que pulam degraus ou usam a ferramenta errada para o sinal.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §1, §2**
Você pôs cinco servidores de aplicação atrás de um balanceador e o site ficou mais lento no pico. Explique o que provavelmente aconteceu.
- *Gabarito:* os cinco servidores conversam com o mesmo banco: a carga foi empurrada uma camada para baixo, e o banco virou a peça que sofre. Escalar a aplicação não escala o banco.
- *Erro típico:* "faltou mais servidor". Mais servidor de aplicação aumenta a pressão sobre o mesmo banco.

**P2 · O1 · explicar · → §2**
Por que a escada vai de "máquina maior" até "sharding", e não ao contrário?
- *Gabarito:* dos degraus baratos e reversíveis para o caro e difícil de desfazer. Máquina maior, índice e cache não mudam o código (ou quase); o sharding muda o modelo de dados, as consultas e as transações, e é muito difícil voltar atrás.
- *Erro típico:* "porque sharding é mais moderno e vem por último". A ordem é de custo e reversibilidade, não de moda.

**P3 · O2 · diferenciar · → §2, §3**
Qual a diferença entre a partição na mesma máquina e o sharding? Que problema só o sharding resolve?
- *Gabarito:* na mesma máquina, a tabela vira tabelas menores por baixo, no mesmo banco; no sharding, cada pedaço mora numa máquina diferente. Só o sharding divide a **escrita** e o **tamanho total** entre máquinas.
- *Erro típico:* "os dois dividem a carga". A partição na mesma máquina divide a tabela, não a máquina: a escrita continua toda no mesmo servidor.

**P4 · O3 · decidir · → §3**
Um app de rastreamento recebe 8.000 escritas por segundo no pico, a maior máquina disponível já está em uso, as consultas foram ajustadas, e a CPU do banco fica em 95% durante o pico (valores de exemplo). O tamanho é de 300 GB. Qual sinal acendeu e qual ferramenta ele pede?
- *Gabarito:* o sinal da escrita: a maior máquina, com as consultas ajustadas, não aguenta as escritas. Réplica não ajuda (cada uma aplica todas as escritas). O sinal pede sharding. O tamanho (300 GB) não é o problema.
- *Erro típico:* "réplicas, para dividir a carga". Réplica divide leitura, não escrita.

**P5 · O3 · decidir · → §3**
Um app de notícias tem leitores no Brasil e em Portugal; o banco fica em São Paulo, e uma queda dele em 2025 deixou o site fora do ar por duas horas (valores de exemplo). Escrita e tamanho estão folgados. Qual sinal acendeu e o que você propõe?
- *Gabarito:* o terceiro sinal, disponibilidade e distância: uma máquina só é ponto único de falha e fica longe de parte dos leitores. Pede réplicas: uma pronta para assumir e uma perto dos leitores de Portugal.
- *Erro típico:* "sharding por país". O problema não é escrita nem tamanho; dividir o dado não resolve a queda de um banco só.

**P6 · O4 · calcular · → A2**
O banco tem 1,5 TB usados num disco de 4 TB e cresce 50 GB por mês. Em quantos meses enche? E quanto tempo leva para copiar o banco inteiro numa restauração, a 250 MB/s?
- *Gabarito:* (4.000 − 1.500) ÷ 50 = **50 meses**. Cópia: 1.500.000 MB ÷ 250 = 6.000 s = **1 h 40 min**, só para copiar, sem contar reaplicar o log.
- *Erro típico:* usar 4 TB no lugar do que falta (4.000 ÷ 50 = 80 meses), ou esquecer de converter TB em MB (1,5 TB = 1.500.000 MB).

**P7 · O4 · calcular · → A2; aula 0.5 §4**
Um sistema de pedidos grava 4,3 milhões de linhas por dia. Com um fator de pico de 4, quantas escritas por segundo o banco precisa aguentar no pico? Isso já pede sharding, pelo valor típico da aula?
- *Gabarito:* 4.300.000 ÷ 86.400 ≈ **50 por segundo** na média; × 4 ≈ **200 por segundo** no pico. Bem abaixo de milhares por segundo: não pede sharding. Antes de concluir, meça o que o seu banco aguenta (A1).
- *Erro típico:* dividir por 3.600 (horas) ou esquecer o fator de pico. Ou tratar o valor típico como garantia: ele é ordem de grandeza.

**P8 · O5 · achar · → A1**
O time diz que "o banco está lento". Onde, no PostgreSQL, você olha primeiro para saber se o problema é de consulta (degrau 2) antes de pensar em máquina maior ou réplica?
- *Gabarito:* na extensão `pg_stat_statements`, ordenando por `total_exec_time`: as dez consultas que mais pesam. Para cada uma, `EXPLAIN ANALYZE` (aula 3.4 §5) mostra varredura completa ou índice faltando.
- *Erro típico:* olhar só a CPU da máquina. CPU alta não diz qual consulta a consome.

**P9 · O5 · interpretar · → A1**
Você leu `tup_inserted + tup_updated + tup_deleted` em `pg_stat_database` duas vezes, no pico: 9.184.300 às 20:00:00 e 9.208.900 às 20:01:00. Quantas linhas por segundo estão sendo alteradas? E o que esse número ainda não diz?
- *Gabarito:* (9.208.900 − 9.184.300) ÷ 60 = 24.600 ÷ 60 = **410 linhas por segundo**. Ele não diz quanto o banco aguenta: para isso, compare com a CPU e o disco no mesmo minuto, e com a série de semanas.
- *Erro típico:* ler o contador como "escritas por segundo" direto. Ele é um total acumulado desde o início; só a diferença no tempo vira taxa.

**P10 · O5 · achar · → A3**
Você particionou `logs` por mês, com `PRIMARY KEY (id)`. O PostgreSQL recusou. Por quê, e como fica?
- *Gabarito:* numa tabela particionada, a chave primária (e todo `UNIQUE`) precisa incluir a coluna da partição. Fica `PRIMARY KEY (id, criado_em)`.
- *Erro típico:* "falta índice". Não é índice; é a regra de unicidade de tabela particionada.

**P11 · O5 · interpretar · → A3**
Depois de particionar `pedidos` por mês, a consulta "pedidos do cliente 42" continua lenta, e o `EXPLAIN` mostra que ela visitou as 36 partições. Por que, e o que fazer?
- *Gabarito:* a consulta não filtra pela coluna da partição (`criado_em`), então não há poda: olha todas. Saídas: acrescentar o período ao filtro quando o caso de uso permite ("últimos 90 dias"), e um índice por `cliente_id` em cada partição.
- *Erro típico:* "a partição não funciona". Ela funciona para quem filtra pela coluna da partição.

**P12 · O2 · refutar · → §6**
Um colega diz: "réplica de leitura não é escalar na horizontal; horizontal é só sharding". Responda.
- *Gabarito:* réplica é escala horizontal, só que para a leitura: mais máquinas dividindo as leituras. Ela não divide a escrita nem o espaço, e é por isso que a partição existe.
- *Erro típico:* concordar porque "a réplica tem os mesmos dados". Ter os mesmos dados não impede de dividir o trabalho de leitura.

**P13 · O6 · interpretar · → §8, §2**
A IA recebeu estas métricas: 1.200 leituras/s, 60 escritas/s, 120 GB, CPU 90% no pico, consulta "histórico do cliente" com 1,4 s por varredura completa, sem cache. Ela respondeu: "migre para um banco distribuído com sharding". O que você responde?
- *Gabarito:* os números cabem folgados numa máquina; a varredura completa indica o degrau 2: criar o índice que falta e medir de novo. Depois, cache para o que é lido muito e muda pouco. Sharding pula quatro degraus.
- *Erro típico:* aceitar por causa da CPU em 90%. CPU alta com varredura completa é sintoma de consulta, não de máquina pequena.

**P14 · O6 · refutar · → §4, A4**
Um colega diz: "se um dia precisarmos particionar, cortamos em quatro pedaços e pronto; milhares de pedaços é exagero". Responda com o caso do Instagram.
- *Gabarito:* com poucos pedaços grandes, mudar o número de pedaços obriga a recalcular onde mora cada linha. O Instagram cortou em milhares de pedaços lógicos e pôs vários por máquina: quando uma máquina enche, move-se um pedaço inteiro, sem recalcular linha nenhuma.
- *Erro típico:* "milhares de pedaços são milhares de máquinas". Os pedaços lógicos moram juntos em poucas máquinas físicas.

**P15 · O6 · interpretar · → §8, A2, §2**
A IA analisou o banco e respondeu:

```
disco 2.000 GB, 1.200 GB usados, cresce 40 GB/mês → 2.000 ÷ 40 = 50 meses até encher
3.000.000 escritas por dia → 35 escritas/s
conclusão: a escrita vai ser o gargalo; adicione réplicas
```

O fator de pico medido é 4. Refaça as contas e diga o que muda na conclusão.
- *Gabarito:* meses até encher = (2.000 − 1.200) ÷ 40 = **20 meses**; escritas no pico = 3.000.000 ÷ 86.400 ≈ 35/s × 4 ≈ **140/s** (A2). 140 escritas por segundo cabem folgadas numa máquina bem ajustada, que costuma aguentar milhares (§2). E réplica não alivia escrita: toda escrita continua indo para um banco só (§2). O sinal mais perto é o tamanho, com 20 meses de folga: acompanhe a série e planeje o degrau antes.
- *Erro típico:* corrigir só os 50 meses e aceitar as réplicas. A ferramenta errada para o sinal é o erro maior.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§1–§8, A1–A4) ou aulas anteriores (0.5 §4, 3.4 §5); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P2), O2 (P3, P12), O3 (P4, P5), O4 (P6, P7), O5 (P8, P9, P10, P11), O6 (P13, P14, P15).
- Tipos: explicar (P1, P2), calcular (P6, P7), achar (P8, P10), diferenciar (P3), decidir (P4, P5), refutar (P12, P14), interpretar (P9, P11, P13, P15).
- Exercício: os passos 1 a 3 usam §2–§3; quem quiser os números do próprio banco tem o "como" em A1.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (onde olhar os números no PostgreSQL: `pg_stat_statements`, escritas por segundo pela diferença de contadores de `pg_stat_database`, tamanho), A2 (contas de bolso: meses até encher, tempo de restaurar, escritas no pico), A3 (partição declarativa no PostgreSQL: criar, soltar um mês, chave primária com a coluna da partição, poda, partição do mês seguinte) e A4 (Instagram: pedaços lógicos como esquemas). Glossário: poda de partição. Teste com ponteiros. Narração sem mudança (983 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** os valores de A2 são de exemplo. Os detalhes do Instagram em A4 foram conferidos nos slides da própria empresa (SFPUG, abril de 2012; fonte na ficha).
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — milhares de pedaços lógicos, um esquema do PostgreSQL por pedaço, poucas máquinas físicas
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
