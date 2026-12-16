# Banco de perguntas — Aula 12.4 — Consistência forte, fraca e eventual

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("escolher a consistência por tipo de dado: vitrine pode atrasar, saldo não") e com a ficha do módulo (fio "decisões leem a fonte da verdade, telas leem cópias", retomando a 11.2).

**1. Conceitos**
- cópia e a pergunta "quem lê depois de uma escrita vê o valor novo?" → §2
- consistência forte (linearizabilidade), fraca, eventual (fraca com convergência, sem prazo) → §2
- garantias do meio: ler o que eu escrevi, leituras monotônicas → §2 · aula 11.2 §4
- consistência das cópias ≠ "C" do ACID → §2
- fonte da verdade; leitura de decisão × leitura de exibição → §3 · aula 11.2 §3
- escrita condicional na fonte → §3, A4
- posição no log (LSN) → A2 · aula 11.2 §4
- leitura forte por operação → §5, A3

**2. Números e contas**
- atraso normal (milissegundos) × em falha (minutos) → §2 · aula 11.2 §2
- estrago de uma decisão sobre cópia = decisões por segundo × pior janela → A1
- leitura forte no DynamoDB custa o dobro da eventual → A3
- comparação de posições no log (`>=`) → A2

**3. Como fazer**
- medir o atraso: `pg_stat_replication.replay_lag` na principal; `now() - pg_last_xact_replay_timestamp()` na réplica, com a ressalva → A2
- ler o que eu escrevi pela posição no log (`pg_current_wal_lsn` / `pg_last_wal_replay_lsn`) → A2
- pedir leitura forte por operação (conexão da principal, `ConsistentRead`, nível de consistência) → A3 · aula 11.4 §4
- escrever a decisão como `UPDATE … WHERE saldo >= X` e ler `UPDATE 0/1` → A4 · aula 12.1 §4
- truque de "alguns segundos na fonte" para quem acabou de editar → §5
- inventário "quanto pode atrasar" por dado (exercício) e o teste "se esta cópia sumir agora" → §5

**4. Julgamento**
- escolher por tipo de dado e por tipo de leitura, não por sistema → §3
- três perguntas antes de pôr em cache/réplica (muito lido? muda pouco? pode atrasar?) → §5
- forte custa espera, carga na fonte e recusa quando a fonte some; eventual é rápida e pode mostrar o passado → §4
- perder uma cópia pode piorar a experiência, nunca quebrar a regra → §5
- separar por leitura, não por configuração geral → §7 · aula 11.2 §6

**5. Crenças erradas (e o que as refuta)**
- "o problema é ter cópia" → o problema é a decisão ler a cópia → §1
- "eventual = em milissegundos" → sem prazo; em falha, minutos → §2, A1
- "eventual = pode ficar errado para sempre" → converge se as escritas pararem → §2
- "consistência aqui é o C do ACID" → é a das cópias → §2
- "ler a fonte já fecha tudo" → ler, conferir e debitar é a corrida da 12.1; use escrita condicional → §3, A4
- "cache de poucos segundos é seguro para decidir" → taxa × janela → A1
- "mandar todas as leituras para a réplica é só otimização" → leva junto a leitura do checkout → §7
- "o sistema inteiro tem que ser forte ou eventual" → o mesmo dado tem leituras diferentes → §3, A3

**6. Casos reais**
- o Pix gasto duas vezes lendo uma cópia (genérico) → §1
- vitrine de loja virtual: produto novo aparece segundos depois → §3
- perfil editado que some ao recarregar → §2, §5 · aula 11.2 §4

**7. Ligações**
- vem de: 11.2 (réplicas, decisão × exibição, ler o que eu escrevi), 6.6 (cache), 12.1 (corrida e escrita atômica), 11.4 (níveis por consulta) → §2, §3, §5, A2, A3
- vai para: 12.5 (o C do CAP é a consistência forte desta aula) → §8
- confunde-se com: "C" do ACID → §2; cache como fonte da verdade → §5

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar consistência forte, fraca e eventual e as garantias do meio, sem confundir com o "C" do ACID;
- **O2** diferenciar leitura de decisão e leitura de exibição e classificar os dados de um sistema;
- **O3** decidir a forma de uma decisão: na fonte, como escrita condicional;
- **O4** calcular o estrago de uma decisão que lê uma cópia (taxa × pior janela);
- **O5** encontrar e medir o atraso de uma réplica, aplicar "ler o que eu escrevi" e pedir leitura forte por operação;
- **O6** criticar cópias que decidem (o teste "se sumir agora") e o código "mais rápido" da IA.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §1, §2**
Explique por que o segundo Pix da abertura foi aprovado, mesmo com a conta principal mostrando saldo zero.
- *Gabarito:* o saldo novo (zero) tinha sido gravado na fonte, mas a cópia (réplica, cache ou tabela de leitura) ainda não tinha recebido a mudança. O segundo Pix decidiu olhando a cópia, viu o valor velho e passou. A cópia era eventual; a decisão precisava ler a fonte.
- *Erro típico:* "o banco perdeu a escrita". Nada foi perdido: a escrita estava na fonte; a decisão olhou para o lugar errado.

**P2 · O1 · diferenciar · → §2**
Diferencie consistência forte, fraca e eventual com um exemplo de cada num app de mensagens.
- *Gabarito:* forte: logo depois do ✓ da escrita, qualquer leitura de qualquer pessoa vê a mensagem (como se houvesse uma cópia só). Fraca: nenhuma promessa; a mensagem pode aparecer ou não numa leitura. Eventual: por um tempo alguns veem e outros não, mas, se as escritas pararem, todas as cópias acabam iguais, sem prazo definido.
- *Erro típico:* "eventual é uma consistência forte um pouco mais lenta". Ela não promete prazo nem ordem; só a convergência.

**P3 · O1 · diferenciar · → §2 · aula 11.2 §4**
"Ler o que eu escrevi" e "leituras monotônicas": o que cada uma garante? Dê um defeito que cada uma evita.
- *Gabarito:* ler o que eu escrevi: quem escreveu sempre vê a própria escrita (evita "editei o nome, recarreguei e voltou o antigo"). Leituras monotônicas: quem viu um valor novo não volta a ver um mais velho (evita o comentário que aparece, some ao recarregar e aparece de novo, ao cair numa réplica mais atrasada).
- *Erro típico:* achar que uma implica a outra. Ler o que eu escrevi só fala das **suas** escritas; monotônica fala de qualquer valor que você já viu.

**P4 · O1 · refutar · → §2**
Um colega diz: "nosso banco é ACID, então a consistência das réplicas está garantida". Responda.
- *Gabarito:* são duas coisas diferentes. O "C" do ACID é a regra da aplicação dentro de uma transação. A consistência desta aula é a das **cópias**: se quem lê numa réplica vê a última escrita. Um banco ACID com réplicas assíncronas entrega leituras eventuais nas réplicas.
- *Erro típico:* aceitar porque "consistência é consistência". A palavra é a mesma; a promessa não.

**P5 · O1 · refutar · → §2, A1**
"Consistência eventual não é problema: a réplica sempre alcança em milissegundos." Responda com o que a aula ensina.
- *Gabarito:* eventual não promete prazo. Normalmente são milissegundos; numa falha, podem ser minutos. E a conta do estrago usa a pior janela: com 10 decisões por segundo e 2 minutos de atraso, são 1.200 decisões sobre dado velho.
- *Erro típico:* responder com a média. O defeito aparece justo no dia em que o atraso é grande.

**P6 · O2 · decidir · → §3**
Classifique como exibição ou decisão, numa plataforma de cursos: (a) o número de alunos matriculados mostrado na página; (b) a checagem "o aluno pagou?" antes de liberar a aula; (c) a lista "cursos mais vistos da semana"; (d) o número de vagas restantes conferido ao confirmar a matrícula numa turma limitada. De onde cada uma lê?
- *Gabarito:* (a) exibição: cópia; (b) decisão: fonte; (c) exibição: cópia (até horas de atraso); (d) decisão: fonte, de preferência como escrita condicional ("ocupe uma vaga se ainda houver").
- *Erro típico:* classificar pelo **dado** e não pela **leitura**. "Vagas" aparece em exibição (contador na página) e em decisão (confirmar matrícula).

**P7 · O3 · refutar · → §3, A4 · aula 12.1 §4**
"O Pix agora lê o saldo na fonte da verdade, confere no código se dá e depois debita. Está resolvido." Está?
- *Gabarito:* não totalmente. Ler na fonte, conferir no código e só depois debitar é ler, checar e escrever: dois Pix simultâneos leem o mesmo saldo e passam (corrida da 12.1). A forma segura é a escrita condicional na fonte: `UPDATE contas SET saldo = saldo - 1000 WHERE id = … AND saldo >= 1000`, aprovando só com `UPDATE 1`, com `CHECK (saldo >= 0)` como segunda barreira.
- *Erro típico:* achar que "ler a fonte" resolve a corrida. A fonte resolve o dado velho; a corrida pede que a conferência e a mudança aconteçam juntas.

**P8 · O4 · calcular · → A1**
Os ingressos restantes de um evento ficam num cache de 45 segundos, e a compra confere o cache. Chegam 6 tentativas de compra por segundo. No pior caso, quantos ingressos podem ser vendidos depois de esgotar? E se o cache fosse de 5 segundos?
- *Gabarito:* 6 × 45 = **270** vendas além do estoque, no pior caso. Com 5 s: 6 × 5 = **30**. Diminuir o prazo reduz o estrago, mas não o zera: a decisão continua lendo a cópia. A correção é decidir na fonte.
- *Erro típico:* concluir que "5 segundos é seguro". 30 vendas sem estoque continuam sendo 30 clientes sem ingresso.

**P9 · O4 · calcular · → A1**
Uma réplica tem atraso médio de 30 ms, mas, numa falha de rede, ficou 4 minutos atrás. As aprovações de crédito leem essa réplica, à taxa de 3 por segundo. Quantas aprovações podem ter sido feitas com dado velho no incidente? Que número você usa na conta, e por quê?
- *Gabarito:* 3 × 240 = **720** aprovações. Usa-se a pior janela (4 min), não a média (30 ms), porque o estrago acontece no incidente. Com a média, a conta dá ~0,09 e esconde o risco.
- *Erro típico:* usar 30 ms e concluir "risco desprezível".

**P10 · O5 · achar · → A2**
Você quer saber quanto cada réplica do Postgres está atrasada. Em que máquina você consulta, em que visão e em que coluna? E por que a medida feita na réplica pode enganar de madrugada?
- *Gabarito:* na principal, `pg_stat_replication`, coluna `replay_lag` (uma linha por réplica). Na réplica, `now() - pg_last_xact_replay_timestamp()` mede o tempo desde a última transação aplicada: de madrugada, sem escritas, esse número cresce mesmo com a réplica em dia.
- *Erro típico:* disparar alarme de atraso só pela medida da réplica e acordar alguém sem motivo numa madrugada sem escritas.

**P11 · O5 · interpretar · → A2 · aula 11.2 §5**
A consulta na principal devolve:
```
 application_name |   replay_lag
------------------+-----------------
 replica_a        | 00:00:00.021
 replica_b        | 00:00:00.034
 replica_c        | 00:02:41.507
```
O que esta saída diz, e o que você faz com cada réplica?
- *Gabarito:* a e b estão a ~20–35 ms: normais, continuam servindo telas. c está 2 min 41 s atrás: deve sair do rodízio de leitura e alguém precisa investigar (sobrecarga, rede). Nenhuma das três serve leitura de decisão, qualquer que seja o atraso.
- *Erro típico:* "a e b estão em dia, então podem conferir saldo". 30 ms ainda é cópia; decisão lê a fonte.

**P12 · O5 · interpretar · → A2 · aula 11.2 §4**
A Bia acabou de editar o perfil, e a principal devolveu a posição `0/7C41A10`. Antes de ler o perfil dela numa réplica, o app pergunta `SELECT pg_last_wal_replay_lsn() >= '0/7C41A10';` a duas réplicas: a réplica 1 responde `false`, a réplica 2 responde `true`. De onde vem a leitura, e o que acontece se as duas responderem `false`?
- *Gabarito:* da réplica 2, que já aplicou a escrita da Bia. Se as duas responderem `false`, nenhuma tem a escrita ainda: a leitura da Bia vai para a principal. Os outros usuários continuam lendo qualquer réplica.
- *Erro típico:* mandar para a réplica 1 "porque o atraso é pequeno". `false` quer dizer que a escrita da Bia ainda não está lá; ela veria o perfil antigo.

**P13 · O5 · decidir · → §5, A3**
Um app guarda saldo e extrato na mesma tabela do DynamoDB. O time quer pôr leitura forte em tudo "por segurança". O que você propõe, e por quê?
- *Gabarito:* leitura forte (`ConsistentRead: true`) só na leitura que decide: o saldo antes de aprovar um pagamento. O extrato do mês é exibição e aceita a leitura eventual, que consome metade da capacidade de leitura. A escolha é por operação, não por tabela.
- *Erro típico:* forte em tudo. Funciona, mas paga o dobro em toda leitura de tela e concentra carga sem ganho.

**P14 · O6 · decidir · → §5**
Aplique o teste "se esta cópia sumir agora, o que acontece?" a três cópias de uma loja: (a) o cache da página do produto; (b) uma tabela de leitura com o estoque, consultada no checkout; (c) uma réplica que alimenta o painel de vendas do dono. Qual está errada, e por quê?
- *Gabarito:* (a) a página fica mais lenta, lendo do banco: certo. (c) o painel atrasa ou fica fora: certo. (b) se a tabela de leitura sumir, o checkout não consegue decidir, e se ela atrasar, vende sem estoque: essa cópia está **decidindo**. O checkout precisa decidir na fonte, com escrita condicional.
- *Erro típico:* apontar (c) "porque é do dono". Importância para o negócio não muda o tipo da leitura; painel é exibição.

**P15 · O6 · decidir · → §7 · aula 11.2 §6**
Você pediu à IA "deixe o sistema mais rápido". Ela ligou uma opção do framework que manda **todas** as leituras para a réplica, e a página de produto ficou 40% mais rápida. O que você confere antes de aceitar, e o que pede para mudar?
- *Gabarito:* conferir as leituras de decisão (estoque no checkout, saldo, permissão) e as leituras logo depois de uma escrita na mesma requisição: com a configuração geral, todas foram para a réplica. Pedir a separação por leitura: telas na réplica; decisões, e o resto da requisição que já escreveu, na principal.
- *Erro típico:* aceitar porque o ganho é real. O ganho é real nas telas; o risco está nas decisões que foram junto.

**P16 · O4 · interpretar · → §7, A1, A4**
Você pediu à IA para acelerar o checkout. A proposta dela: "guardar o estoque num cache com prazo de 60 s e conferir o cache antes de cobrar". A loja recebe 3 tentativas de compra por segundo no produto mais vendido. No pior caso, quantas vendas sem estoque essa proposta permite quando o produto esgota, e o que você pede no lugar?
- *Gabarito:* 3 × 60 = até **180** vendas de um produto que já acabou (a conta usa a pior janela). No lugar: o cache fica para a vitrine; a decisão é uma escrita condicional na fonte, `UPDATE produtos SET estoque = estoque - 1 WHERE id = … AND estoque >= 1`, com `UPDATE 0` = esgotado.
- *Erro típico:* baixar o prazo do cache para 5 s. Ainda são até 15 vendas sem estoque, e a cópia continua decidindo.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; lacunas fechadas na leitura (narração sem mudança, 860 palavras): A1 (a conta taxa × pior janela, que faltava para "quanto pode atrasar"), A2 (o "como medir" do atraso e de "ler o que eu escrevi" pela posição no log no Postgres, que o exercício e o §5 supõem), A3 (como pedir leitura forte por operação em três bancos), A4 (a escrita condicional em SQL). Glossário + "posição no log (LSN)" e "leitura forte por operação". Teste da aula mantido (cenário, classificação e garantia do meio), com ponteiros.
- **Lacunas que ficaram:** não há caso real datado e público nesta aula (os casos são genéricos); um incidente público de decisão sobre réplica atrasada seria bom, se o dono quiser [não verificado: nenhum caso escolhido]. O "custo em dobro" da leitura forte do DynamoDB foi conferido na documentação da AWS em 2026-12-15 (1 unidade × meia unidade por leitura de até 4 KB; fonte na ficha).
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§6, ≈ 3 min 20 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 1 sem fonte (mantidos marcados) — leitura forte do DynamoDB custa o dobro; segue sem caso real datado (nenhum escolhido, mantido marcado)
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§7) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §7` continuam valendo. Nova P16 (interpretar a saída da IA, → §7).
