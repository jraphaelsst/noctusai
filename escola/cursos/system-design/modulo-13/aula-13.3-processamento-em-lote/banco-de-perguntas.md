# Banco de perguntas — Aula 13.3 — Processamento em lote

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- job de lote: entrada limitada e imutável, saída derivada nova, vazão acima de latência → §2
- rodar de novo; erro humano vira custo de máquina → §2
- saída substituída × saída que só acrescenta → §2, A1
- mapear, agrupar por chave, reduzir (MapReduce, 2004); Spark em memória → §3
- chave quente → §3, A3, A4
- lote × trabalho assíncrono por pedido (fila) → §4
- fuso do corte, UTC, `timestamptz` → §5, A2

**2. Números e contas**
- tempo ≈ volume ÷ (vazão por máquina × máquinas) → A3
- tempo do job = tempo da máquina mais carregada (chave quente) → A3
- deslocamento de fuso (São Paulo = UTC − 3 desde 2019) → §5, A2
- janela disponível × duração × crescimento mensal → A5

**3. Como fazer**
- fechamento em SQL: `CREATE TABLE … AS`, troca de nome na mesma transação; ou `DELETE` + `INSERT` na mesma transação → A1
- conferir idempotência: rodar duas vezes e comparar o total → A1
- agrupar por dia no fuso do negócio (`AT TIME ZONE 'America/Sao_Paulo'`) → A2
- dividir a chave quente (*salting*) e somar os pedaços → A4
- medir com `EXPLAIN ANALYZE` antes de trocar de ferramenta → A5 (vem da 3.4)
- rodar contra réplica ou fora do pico; dividir por período → §5

**4. Julgamento**
- lote quando o volume é grande e o atraso é aceitável → §4, §8
- relatório começa como consulta agendada, sem cluster → §5
- cluster só com volume medido que não cabe → §5, A5
- *salting* serve para contas que se somam em partes, não para mediana → A4

**5. Crenças erradas (e o que as refuta)**
- "relatório pedido pelo usuário é lote" → refuta: é trabalho por pedido, com alguém esperando (§4)
- "rodar de novo é sempre seguro" → refuta: saída que só acrescenta dobra o total (§2)
- "mais máquinas sempre encurtam o job" → refuta: a chave quente prende o job na máquina mais carregada (§3, A3)
- "data é data, fuso não importa" → refuta: a venda das 22:30 de 31/10 em São Paulo cai em novembro em UTC (§5)
- "−3 fixo resolve o fuso" → refuta: horário de verão até 2019 (A2)
- "lote precisa de Spark/cluster" → refuta: o primeiro lote é uma consulta agendada (§5)

**6. Casos reais**
- retrospectiva anual de um app de música (resultado calculado antes, para todos) → §1
- artigo do MapReduce, Google, 2004 → §3
- fim do horário de verão no Brasil (Decreto 9.772/2019) → A2
- fechamento mensal de uma loja (simulado) → §5

**7. Ligações**
- vem de: 6.8 (trabalho assíncrono), 8.4 (OLTP × análise; tabela de resumo), 3.4 (`EXPLAIN ANALYZE`), 11.2 (réplica), 13.1 (derivado e reconstrução), 13.2 (fila)
- vai para: 13.4 (fluxo: o oposto, na hora), 13.6 (tabela de resumo como degrau do CQRS)
- confunde-se com: trabalho assíncrono por pedido (fila); chave quente × partição quente (aula 11.6)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar as três marcas de um job de lote e por que "rodar de novo" é a propriedade mais valiosa.
- **O2** diferenciar lote de trabalho assíncrono por pedido e decidir quando o lote é a ferramenta.
- **O3** escrever (ou revisar) um fechamento que roda duas vezes com o mesmo resultado, e conferir isso.
- **O4** calcular o tempo de um lote e reconhecer o efeito de uma chave quente, propondo a divisão.
- **O5** aplicar o fuso do negócio no corte e no agendamento.
- **O6** criticar um job gerado pela IA (inserção que duplica, data em UTC, cluster sem medida).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Explique por que, num lote bem desenhado, um erro no código "vira custo de máquina, não desastre".
- *Gabarito:* a entrada não muda e a saída é substituída inteira. Corrigido o código, roda-se de novo e a saída errada vai fora; ninguém conserta linha por linha. O custo é só o tempo de máquina da nova rodada.
- *Erro típico:* "porque o lote tem backup". Não é backup: é a entrada imutável mais a saída substituída.

**P2 · O2 · diferenciar · → §4**
Qual a diferença entre "um usuário pede o extrato anual em PDF" e "todo dia 1.º, o sistema gera o extrato anual de todos os clientes"? Nomeie cada um.
- *Gabarito:* o primeiro é trabalho assíncrono por pedido: um usuário, uma mensagem na fila, alguém esperando. O segundo é lote: agendado, passa por todos os dados do período, ninguém esperando na frente.
- *Erro típico:* chamar os dois de lote "porque os dois são pesados". O critério é quem espera e o que é percorrido, não o peso.

**P3 · O2 · decidir · → §4, §8**
Um time quer mostrar "clientes em risco de cancelar" ao atendente durante a ligação, e a lista muda a cada compra. Outro quer a lista semanal de clientes em risco para uma campanha de e-mail. Lote serve para qual?
- *Gabarito:* para a campanha semanal: atraso de dias é aceitável. Para o atendente, o atraso faz a lista perder valor; é caso para a próxima aula (fluxo) ou para consulta na hora.
- *Erro típico:* lote para os dois "porque é o mesmo cálculo". O que decide é quanto o atraso custa.

**P4 · O3 · interpretar · → §2, A1**
O job abaixo roda todo dia às 03:00. O que acontece se ele cair depois do `INSERT` e alguém rodá-lo de novo? Corrija.
```sql
INSERT INTO comissoes_mes (vendedor_id, mes, valor)
SELECT vendedor_id, '2026-11', sum(total) * 0.05 FROM pedidos WHERE … GROUP BY vendedor_id;
```
- *Gabarito:* a saída só acrescenta: a segunda rodada insere as mesmas linhas de novo e a comissão de novembro dobra. Correção: `DELETE` das linhas de `mes = '2026-11'` e o `INSERT`, na mesma transação; ou tabela nova e troca de nome no fim.
- *Erro típico:* "basta não rodar duas vezes". Jobs caem e são reexecutados; o desenho tem de aguentar.

**P5 · O3 · achar · → A1**
Como você confere, na prática, que o seu fechamento é seguro de rodar de novo?
- *Gabarito:* roda duas vezes seguidas e compara o total do mês (`SELECT sum(...)`) depois de cada rodada; os números têm de ser iguais.
- *Erro típico:* ler o código e "achar que está certo". A conferência é medida, não leitura.

**P6 · O4 · calcular · → A3**
Um lote processa 900 milhões de registros; cada máquina faz 30 mil por segundo; há 25 máquinas. Quanto tempo, se o trabalho se divide por igual? E se uma chave tiver 40% dos registros?
- *Gabarito:* 900.000.000 ÷ (30.000 × 25) = 1.200 s = 20 min. Com 40% numa chave, a máquina dela processa 360 milhões: 360.000.000 ÷ 30.000 = 12.000 s ≈ 3 h 20 min, e o job inteiro espera por ela.
- *Erro típico:* responder 20 minutos nos dois casos. O tempo do job é o da máquina mais carregada.

**P7 · O4 · decidir · → A4**
Você conta escutas por artista e um artista tem 35% de tudo. Proponha a divisão e diga se ela serve também para calcular a duração mediana das escutas por artista.
- *Gabarito:* emitir a chave do artista em pedaços ("artista #0" … "#9", pelo resto do id da escuta por 10), contar cada pedaço e somar os pedaços no fim. Serve para contagem; para mediana, não direto: a mediana dos pedaços não é a mediana do todo.
- *Erro típico:* "pôr mais máquinas". Uma chave vai para uma máquina só; mais máquinas não dividem a chave.

**P8 · O5 · calcular · → §5, A2**
Uma venda foi registrada em 30/11/2026 às 21:40 em São Paulo. Em UTC, que dia e hora é? Em que mês ela cai num relatório agrupado pela data em UTC?
- *Gabarito:* 21:40 + 3 h = 00:40 de 01/12/2026 em UTC. Agrupada por data em UTC, cai em dezembro, embora tenha sido feita em novembro.
- *Erro típico:* subtrair 3 h (18:40 de 30/11). São Paulo está atrás de UTC: para ir a UTC, soma.

**P9 · O5 · interpretar · → A2**
O relatório de vendas de janeiro de 2018 foi refeito com a regra "hora local = UTC − 3". O financeiro diz que vendas da última hora de alguns dias foram parar no dia seguinte. Por quê?
- *Gabarito:* em janeiro de 2018 São Paulo estava no horário de verão (UTC − 2); o horário de verão só acabou em 2019. Com "−3 fixo", o corte do dia fica uma hora errado. A correção é usar o nome da região (`America/Sao_Paulo`), que carrega as regras de cada época.
- *Erro típico:* "o relatório está certo, o financeiro errou". Deslocamento fixo ignora a história do fuso.

**P10 · O5 · decidir · → A2**
O agendador do servidor em nuvem está configurado para rodar o fechamento diário "às 01:00". O servidor está em UTC. A loja fecha às 23:00 de São Paulo. Há problema?
- *Gabarito:* 01:00 UTC são 22:00 em São Paulo: o job roda com a loja aberta e o dia ainda não acabou. Ou se agenda às 01:00 do fuso de São Paulo (04:00 UTC), ou se escreve o horário com o fuso explícito.
- *Erro típico:* supor que o horário do agendador está no fuso do negócio.

**P11 · O6 · refutar · → §5, A5**
Um colega diz: "para o fechamento mensal, vamos subir um cluster Spark". O banco tem 3 milhões de pedidos por mês e a consulta leva 6 minutos. Responda.
- *Gabarito:* o volume medido cabe numa máquina: 6 minutos numa janela de horas. O primeiro lote é uma consulta agendada; cluster entra quando o volume medido não cabe. Antes, `EXPLAIN ANALYZE` e talvez um índice ou tabela de resumo diária.
- *Erro típico:* "Spark é o padrão para lote". Ferramenta antes de medida.

**P12 · O6 · interpretar · → §7, A2**
A IA escreveu `GROUP BY date(criado_em)` para o fechamento. O que você pergunta antes de aceitar, e qual a forma certa?
- *Gabarito:* em que fuso a sessão do banco converte `criado_em`. Se for UTC, as vendas da noite mudam de dia e de mês. Forma certa: `date(criado_em AT TIME ZONE 'America/Sao_Paulo')`, ou o corte escrito com o fuso.
- *Erro típico:* aceitar porque "a data está certa no banco". O instante está certo; o dia depende do fuso.

**P13 · O1 · refutar · → §2**
"Se a saída do lote ficou errada, é só corrigir as linhas erradas na tabela de resumo." Responda.
- *Gabarito:* a saída é derivada: corrige-se o código e roda-se de novo, substituindo a saída inteira. Consertar à mão faz o erro voltar na próxima rodada e deixa a saída sem regra que a explique (aula 13.1).
- *Erro típico:* aceitar porque "é mais rápido". Rápido uma vez, errado em toda rodada seguinte.

**P14 · O3 · decidir · → §5**
O fechamento lê o banco principal às 14:00 e as compras ficam lentas nesse horário. Ele grava atualizando a tabela de resumo linha por linha, e hoje caiu no meio, deixando meio relatório. O que você muda?
- *Gabarito:* rodar contra uma réplica ou fora do pico; gravar numa tabela nova e trocar o nome no fim (ou `DELETE` + `INSERT` numa transação), para que uma queda não deixe meio relatório; e dividir por período.
- *Erro típico:* só mudar o horário. Resolve a disputa com as compras, mas a queda no meio continua deixando meio relatório.

**P15 · O6 · interpretar · → §7, A1, A2**
O fechamento que a IA escreveu tem `INSERT INTO resumo_mensal SELECT …` e o filtro `data_venda::date BETWEEN '2026-10-01' AND '2026-10-31'`, rodando numa sessão em UTC. O que acontece se o job rodar duas vezes? E em que mês cai uma venda das 22h30 de 31/10 em São Paulo?
- *Gabarito:* rodar duas vezes duplica outubro, porque a inserção só acrescenta; a correção é gravar numa tabela nova e trocar, ou apagar o mês e inserir na mesma transação (A1). A venda das 22h30 de 31/10 em São Paulo é 1h30 de 1/11 em UTC: sai de outubro e vai para novembro; o corte se escreve com o fuso do negócio, pelo nome da região (A2). Revisar a saída da IA é o passo da §7.
- *Erro típico:* achar que o `::date` "resolve o fuso". Ele tira a data no fuso da sessão, que aqui é UTC.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P2, P3 · O3: P4, P5, P14 · O4: P6, P7 · O5: P8, P9, P10 · O6: P11, P12, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** o SQL do fechamento e a conferência em A1; o fuso, o agendador e o fim do horário de verão em A2; contas em A3; *salting* em A4; `EXPLAIN ANALYZE` é da 3.4 e é retomado em A5.
- **Exercício:** o passo 2 pede o SQL com tabela nova e troca de nome; agora ensinado em A1 (antes só a ideia estava na §5).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P6, P8) · achar 1 (P5) · diferenciar 1 (P2) · decidir 4 (P3, P7, P10, P14) · refutar 2 (P11, P13) · interpretar 4 (P4, P9, P12, P15). **Total: 15.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. "Para aprofundar" novo: A1 (o fechamento em SQL, com transação e conferência), A2 (o fuso no código e no agendador; fim do horário de verão em 2019), A3 (tempo do lote e a máquina mais carregada), A4 (dividir a chave quente; não serve para mediana), A5 (medir antes de trocar de ferramenta). O exercício passa a apontar para A1 e A2. Glossário: *salting* e `timestamptz`. Narração inalterada (842 palavras). Nenhum erro de precisão encontrado (a frase do glossário "São Paulo fica três horas atrás" vale desde 2019; A2 explica a exceção histórica).
- **Lacunas que ficaram:** processamento incremental (só o que mudou) não é ensinado nem cobrado; fica como extensão natural da 13.4.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1578 palavras, 736 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 1 confirmado (horário de verão extinto em 2019, Decreto 9.772), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §7 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P15 acrescentada (interpretar a saída da IA, → §7, A1, A2); total 15. Ponteiros `→ §7` existentes continuam válidos. Referências de seção corrigidas à ordem nova (Da prática é a §5): TELA e narração da A1 e narração da A5 diziam "seção seis". Narração: 1.782 palavras (284 no Com a IA, antes 80).
