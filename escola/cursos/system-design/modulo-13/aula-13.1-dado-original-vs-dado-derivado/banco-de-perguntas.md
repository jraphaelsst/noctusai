# Banco de perguntas — Aula 13.1 — Dado original vs dado derivado

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- fonte da verdade (sistema de registro) → §2
- dado derivado e projeção → §2
- o teste "se eu apagar, consigo reconstruir?" → §2, §3
- CDC, WAL, replicação lógica → §2
- o quê (CDC) × por quê (evento gravado pelo código) → §2
- leitura de decisão × leitura de exibição → §4
- idade da cópia → §4, A1
- marca de exclusão (*tombstone*) e retenção do backup → §5, A6
- slot de replicação → A3

**2. Números e contas**
- idade = agora − hora da última mudança aplicada → A1
- tempo de reconstrução ≈ linhas ÷ vazão → A2
- WAL retido por um slot (bytes) → A3

**3. Como fazer**
- medir a idade (campo com a hora da fonte; `pg_last_xact_replay_timestamp()` numa réplica; batida periódica) → A1
- ver se um consumidor de CDC parou (`pg_replication_slots`: `active`, WAL retido) → A3
- inventariar as cópias de um dado e dizer de onde cada uma se reconstrói → §2, exercício
- fazer a exclusão viajar até as cópias; reaplicar exclusões depois de restaurar backup → §5, A6

**4. Julgamento**
- decisão lê a fonte; tela pode ler cópia → §4
- CDC quando não se pode mexer em quem escreve ou para copiar tabelas inteiras; evento quando a intenção importa → §2
- cópia dispensa backup, mas precisa de procedimento de reconstrução testado → A2
- reconstruir ao lado e trocar quando a cópia não pode ficar fora → A2 (aprofunda na 13.3)

**5. Crenças erradas (e o que as refuta)**
- "o índice/cache tem tudo, então serve de backup" → refuta: o índice não guarda tudo nem o estado exato, e quem se reconstrói a partir da fonte não pode ser a fonte (§2, §3)
- "o CDC me dá o motivo da mudança" → refuta: ele entrega "pago → cancelado", nunca "por fraude" (§2)
- "cópia parada dá erro" → refuta: ela só fica velha em silêncio (§4, A1)
- "apaguei no banco, apaguei de tudo" → refuta: backup, índice e log continuam com o dado (§5)
- "fonte é o banco; o resto é cópia" → refuta: arquivo enviado pelo cliente que só existe no armazenamento é fonte (A4)
- "tenho backup, logo estou protegido" → refuta: GitLab 2017, nenhum mecanismo funcionava de forma confiável (A5)
- "slot de CDC não custa nada" → refuta: consumidor parado faz o WAL encher o disco do banco principal (A3)

**6. Casos reais**
- pasta sincronizada com a nuvem (LOCAL × REMOTO) → §3
- loja: índice e relatório reconstruídos a partir do banco → §3
- GitLab.com, 31/01/2017: banco apagado, ~6 h de escritas perdidas → A5

**7. Ligações**
- vem de: 0.2 (original × derivado), 3.4 (índices), 6.6 (cache), 11.2 (réplicas e "decisões leem a fonte"), 12.7 (escrita dupla e outbox)
- vai para: 13.2 (fila e log como transporte de mudanças), 13.3 (reconstruir em lote e trocar), 13.5 (evento com nome de intenção), 13.6 (feed de mudanças, loja de leitura por CDC), 14.4 (inventário de cópias por categoria de dado)
- confunde-se com: réplica de leitura (é derivada, mas tem o mesmo modelo; 11.2) e backup (cópia da fonte para restaurar a fonte, não uma projeção)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a diferença entre fonte da verdade e dado derivado e aplicar o teste "se eu apagar, consigo reconstruir?" a qualquer item, inclusive fora do banco.
- **O2** diferenciar o que o CDC entrega (o quê) do que só um evento gravado pelo código entrega (por quê), e decidir qual usar.
- **O3** decidir quais leituras vão à fonte e quais podem ir a uma cópia.
- **O4** medir a idade de uma cópia e calcular o custo de reconstruí-la.
- **O5** fazer uma exclusão chegar a todas as cópias, inclusive depois de restaurar um backup.
- **O6** criticar correções e consumidores (escritos por gente ou por IA) que mexem na cópia em vez da fonte ou ignoram exclusões.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2, §3**
Explique, com suas palavras, por que um índice de busca corrompido não é uma emergência, mas uma tabela de pedidos corrompida é.
- *Gabarito:* o índice é derivado: dá para apagá-lo e reconstruí-lo lendo o banco; custa tempo, não perde nada. A tabela de pedidos é a fonte: não existe outro lugar de onde refazê-la, então só o backup a salva.
- *Erro típico:* "os dois são graves porque o cliente fica sem busca". Confunde indisponibilidade (incômodo) com perda de dado (irreversível).

**P2 · O1 · decidir · → §2, A4**
O app de uma clínica guarda os exames em PDF que o paciente envia no armazenamento de arquivos, e o banco guarda só o caminho do arquivo. Um colega quer tirar o armazenamento do plano de backup "porque o banco é a fonte da verdade". O que você responde?
- *Gabarito:* recusa. Aplicado o teste, o PDF não se reconstrói a partir de lugar nenhum: o banco só tem o caminho. O arquivo é fonte e precisa de backup próprio.
- *Erro típico:* aceitar porque "fonte é o banco". O teste vale item a item, não por tipo de peça.

**P3 · O2 · diferenciar · → §2**
Qual a diferença entre o que chega a uma cópia via CDC e via evento gravado pelo código? Dê um exemplo de dado que só o segundo entrega.
- *Gabarito:* o CDC entrega a mudança da linha ("assinatura 88: ativa → cancelada"); o evento gravado pelo código entrega a intenção ("assinatura cancelada por falta de pagamento"). O motivo, quando não está numa coluna, só o código que fez a mudança conhece.
- *Erro típico:* "os dois entregam a mesma coisa, só muda a ferramenta". O CDC lê o log do banco, que não sabe por quê.

**P4 · O2 · decidir · → §2**
Você precisa manter uma busca em dia a partir de um sistema antigo de outro time, que você não pode alterar. A busca precisa só do estado atual de cada produto. CDC ou evento gravado pelo código?
- *Gabarito:* CDC: você não pode mexer em quem escreve e só precisa do estado (o quê), não da intenção. É exatamente o caso da regra prática da §2.
- *Erro típico:* "evento, porque evento é melhor". Exige alterar o sistema que você não controla, e a intenção nem é necessária.

**P5 · O3 · decidir · → §4**
Um app de ingressos mostra "restam 3 lugares" lendo um cache de 30 segundos. O botão "comprar" também consulta esse cache para decidir se ainda há lugar. O que está certo e o que está errado?
- *Gabarito:* a vitrine pode ler o cache (exibição tolera atraso). O botão comprar é uma decisão: precisa ler a fonte, senão vende um lugar que já acabou há 20 segundos.
- *Erro típico:* "os dois podem ler o cache, 30 segundos é pouco". Em decisão, qualquer atraso é suficiente para vender o mesmo lugar duas vezes.

**P6 · O4 · calcular · → A1**
São 09:12:40. A última mudança da fonte que o relatório de estoque aplicou tem `fonte_atualizada_em = 09:10:10`. O atraso aceitável desse relatório é 1 minuto. Qual a idade, e o alarme deve tocar?
- *Gabarito:* 09:12:40 − 09:10:10 = 2 min 30 s. Passa de 1 minuto: o alarme toca.
- *Erro típico:* esperar uma mensagem de erro para alarmar. Cópia parada não dá erro; só a idade mostra (§4).

**P7 · O4 · calcular · → A2**
Um índice tem 12 milhões de documentos e a reconstrução processa 4 mil por segundo. Quanto tempo leva? A busca pode ficar fora no máximo 15 minutos: o que você faz?
- *Gabarito:* 12.000.000 ÷ 4.000 = 3.000 s = 50 min. Passa de 15 min, então monta o índice novo ao lado do antigo, lendo uma réplica, e troca no fim.
- *Erro típico:* "como é derivado, reconstruir é instantâneo". Derivado não precisa de backup, mas reconstruir tem custo medido.

**P8 · O4 · interpretar · → A1**
Às 4 h da manhã, `SELECT now() - pg_last_xact_replay_timestamp();` numa réplica devolve `00:47:12`. O dashboard mostra a réplica sem atraso de bytes. O que provavelmente está acontecendo, e como medir melhor?
- *Gabarito:* às 4 h quase ninguém escreve: a última transação foi há 47 min e a réplica já a aplicou. A consulta cresce sem atraso real. Medir melhor com uma batida: uma linha atualizada na fonte a cada poucos segundos, cuja idade se mede na cópia.
- *Erro típico:* "a réplica está 47 minutos atrasada". Lê o número sem saber o que ele mede.

**P9 · O4 · interpretar · → A3**
Saída de `pg_replication_slots`: `slot busca_cdc | active f | retido 180 GB`; `slot relatorio_cdc | active t | retido 12 MB`. O disco do banco tem 200 GB livres e cai cerca de 15 GB por hora. O que você faz e em que ordem?
- *Gabarito:* `busca_cdc` está sem consumidor e prende 180 GB de WAL, e no ritmo atual o disco acaba em cerca de 13 h. Primeiro religar o consumidor da busca (ou, se não houver como, remover o slot e reconstruir a busca do zero). O `relatorio_cdc` está saudável. Depois, alarme de slot inativo e um teto `max_slot_wal_keep_size`.
- *Erro típico:* aumentar o disco e seguir em frente. Adia o problema e esconde que a busca parou de ser atualizada.

**P10 · O5 · decidir · → §5**
O consumidor que alimenta a busca trata só inserções e atualizações. Um produto foi apagado no banco há uma semana e continua na busca. Qual a correção de fundo?
- *Gabarito:* a exclusão precisa viajar como mudança (marca de exclusão) e o consumidor precisa tratá-la, apagando o item da busca. Apagar o item à mão resolve só este caso.
- *Erro típico:* apagar à mão na busca. Corrige a cópia e não a regra: a próxima exclusão repete o erro.

**P11 · O5 · decidir · → A6, §5**
Um banco foi restaurado a partir do backup de 10 dias atrás depois de uma falha. Nesse intervalo, 40 clientes pediram exclusão da conta. O que precisa acontecer antes de liberar o sistema?
- *Gabarito:* reaplicar a lista de exclusões feitas depois do backup (guardada fora dele). Senão os 40 clientes voltam a existir na fonte e, a partir dela, em todas as cópias.
- *Erro típico:* "o backup é anterior, então está tudo certo". O backup é anterior justamente às exclusões.

**P12 · O1 · refutar · → A5**
Um colega diz: "temos três tipos de backup do banco, nunca vamos perder dados". Responda com um caso real.
- *Gabarito:* em 31/01/2017 o GitLab.com apagou o diretório do banco principal e descobriu que nenhum dos seus mecanismos de backup e replicação funcionava de forma confiável; perdeu cerca de 6 h de escritas. Backup só conta depois de restaurado em teste.
- *Erro típico:* "mais tipos de backup = mais segurança". Quantidade não substitui restauração testada.

**P13 · O6 · refutar · → §3, §7**
O relatório mensal mostra faturamento errado. A IA propõe um `UPDATE` direto na tabela do relatório com o valor certo. Por que recusar, e qual é a correção?
- *Gabarito:* o relatório é derivado: corrigir nele faz o erro voltar na próxima geração. A correção vai na fonte (se o dado está errado) ou na fórmula que gera o relatório, que então é recalculado.
- *Erro típico:* aceitar porque "o número fica certo agora". Fica certo até a próxima execução.

**P14 · O3 · interpretar · → §4, A1**
Mostradores de idade: cache da vitrine 2 s; busca 40 s; relatório financeiro 6 h. Atrasos aceitáveis: vitrine 10 s; busca 1 min; relatório 24 h. Algum está fora? E alguma decisão pode usar alguma destas cópias?
- *Gabarito:* os três estão dentro do aceitável. Mesmo assim nenhuma decisão (cobrar, estornar, liberar) deve ler essas cópias: idade baixa não as torna fonte.
- *Erro típico:* "o cache com 2 s é praticamente a fonte, pode decidir". Dois segundos bastam para decidir com dado velho.

**P15 · O4 · achar · → A3**
O time desconfia que o consumidor de CDC da busca parou durante a noite. Onde, no PostgreSQL, você olha, e quais campos lê para confirmar?
- *Gabarito:* na visão `pg_replication_slots`: `active` (falso = ninguém consumindo) e o WAL retido, calculado com `pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)`. Slot inativo com retenção crescendo confirma.
- *Erro típico:* procurar erro no log do banco. O consumidor parado não gera erro no banco; só o slot mostra.

**P16 · O6 · interpretar · → §7, §5, A1**
A IA devolveu o consumidor de CDC que alimenta o índice de busca. Ele tem um ramo para "linha inserida" e outro para "linha atualizada", e um alarme que dispara quando `now() - pg_last_xact_replay_timestamp()` passa de 1 minuto. O que falta, e qual alarme vai tocar à toa? Por quê?
- *Gabarito:* falta o ramo de exclusão: a marca de exclusão chega e é ignorada, e o cliente apagado continua na busca (§5). O alarme toca de madrugada, quando a fonte fica sem escrita: o número cresce sem atraso nenhum; a idade se mede pela batida (A1). Revisar a saída da IA é o passo da §7.
- *Erro típico:* aprovar porque "trata todas as mudanças". Exclusão também é mudança, e é a que a cópia mais esquece.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P12 · O2: P3, P4 · O3: P5, P14 · O4: P6, P7, P8, P9, P15 · O5: P10, P11 · O6: P13, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** a consulta de idade e a batida estão em A1; a leitura de `pg_replication_slots` e o `max_slot_wal_keep_size` estão em A3; "montar ao lado e trocar" é citado em A2 (com a 13.3 como aprofundamento, sem ser cobrado além do que A2 diz).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P6, P7) · achar 1 (P15) · diferenciar 1 (P3) · decidir 5 (P2, P4, P5, P10, P11) · refutar 2 (P12, P13) · interpretar 4 (P8, P9, P14, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. A aula ganhou a seção "Para aprofundar" com A1 (medir a idade, com a armadilha da consulta em horário sem escrita), A2 (custo de reconstruir), A3 (slot de replicação e o disco que enche), A4 (arquivo enviado é fonte), A5 (caso GitLab 2017) e A6 (exclusão × backup × LGPD). Glossário: slot de replicação e batida. Teste da aula com ponteiros. Narração inalterada (881 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** nenhum caso real datado de "cópia derivada que ficou com dado excluído" (o exemplo segue genérico, por decisão do dono de 2026-12-04 sobre casos sensíveis).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1811 palavras, 930 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 5 confirmados (data, primário apagado por engano, cinco mecanismos sem funcionar, restauração de ~6 h, transmissão ao vivo), 0 corrigidos, 0 sem fonte. Fontes na ficha do roteiro.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §7 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §7, §5, A1); total 16. Ponteiros `→ §7` existentes continuam válidos. Narração: 2.024 palavras (299 no Com a IA, antes 86).
