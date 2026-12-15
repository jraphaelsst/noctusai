# Aula 13.7 — Event sourcing: quando paga

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~11,1 min de narração (≈ 1.950 palavras a ~175 palavras/min, das quais 843 na seção "Aprofundando" e 254 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno guarda o histórico como eventos só onde dinheiro, passado ou contenção pagam, sabendo o custo: sobe a escada status em enum → tabela de transições com escrita condicional (comparar e trocar) → um evento por transição → event sourcing; e conhece os três cuidados do último degrau (concorrência otimista com versão esperada, snapshot como cache da aplicação, evento corretivo em vez de reescrever o passado); sabe tratar os dois custos que mais pesam (formato que muda: leitor tolerante e conversão na leitura; dado pessoal fora dos eventos, numa tabela que pode ser apagada) e reconcilia projeções refazendo-as do zero. |
| Pré-requisito | Aulas 12.1 (condições de corrida), 13.1, 13.2, 13.5 e 13.6 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V03` [05:00–08:31] (sobrescrever status perde a linha do tempo; o extrato: o saldo é reflexo dos fatos), [17:00–23:31] (stream por conta; projeção que muda a cada evento; leitura num banco separado), [24:30–29:00] (o "Pix infinito" lendo a projeção; a decisão lê a fonte; snapshot a cada N eventos), [30:01–33:00] (replay e a tarifa cobrada indevidamente; várias projeções dos mesmos eventos) · `E1:V12` [23:01–24:01] (consumidor novo reprocessando desde o primeiro evento) · ponte `E1:V61` [01:00–03:00] (status controlado por texto solto; transições que respeitam regras) · S3-P2 §2 #5, §8; insights I2-21, I2-58 · DDIA cap. 11 (event sourcing, imutabilidade, estado derivado do log) · documentação do EventStoreDB/KurrentDB (streams, `expectedRevision`) · documentação do PostgreSQL (`UPDATE … WHERE` como comparar e trocar; contagem de linhas afetadas) · Microsoft, padrão *Event Sourcing* (estratégias de versão: leitor tolerante, campo de versão, conversão na leitura) · Mathias Verraes, *Forgettable Payloads* e *Crypto-Shredding* (2019) · padrão de arquitetura orientada a eventos da casa §5.6 (dados pessoais por id; a suficiência jurídica do *crypto-shredding* não é consenso e a ANPD não se pronunciou) |
| Flags de precisão ensinadas | validar o comando lendo os eventos só é seguro com **concorrência otimista** (gravar com versão esperada); sem ela, dois Pix leem o mesmo saldo e os dois passam · o snapshot é feito **pela aplicação** e é cache, nunca verdade (não é uma opção de configuração do banco) · replay **não reescreve o passado**: grava-se um evento corretivo, ou reconstrói-se a projeção com a regra nova · um log de integração não é automaticamente um event store: o event store precisa ler por stream e gravar com versão esperada · a tabela de histórico só de inserções, indexada por entidade e data, é barata; o motivo para subir ao event sourcing é o estado **nascer** dos fatos, não "as junções não escalam" · event sourcing e CQRS são independentes · o especialista apresenta ES sem "quando não usar"; a aula ensina o custo e a regra |
| Aplicação de referência | extrato bancário (o saldo é o resultado dos lançamentos), real · status de um pedido na loja do aluno (a escada do histórico), simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Projeto-espinha | o exercício desta aula fecha o módulo 13 com a capacidade nova: **linha do tempo do pedido** (transições guardadas, evento por transição na mesma transação, uma projeção e um consumidor idempotente) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (17 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 16 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A6 (degraus dois e três do pedido em SQL, versão esperada com chave primária `(conta_id, versao)`, conta do snapshot, estado em qualquer data, conversão na leitura com exemplo, reconciliação com `EXCEPT` nos dois sentidos), que ensina o "como fazer" do exercício; ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um extrato bancário genérico, linha a linha: "abertura 0", "depósito +1.000", "saque −250", "Pix −300", "compra no débito −150" (valores de exemplo). Embaixo, o saldo "300", e setas finas ligam o saldo a cada linha. Depois, alguém tenta mudar só o saldo para "800", sem linha nova; o número fica na cor de alerta.

**NARRAÇÃO:**
Olhe o extrato da sua conta. Abertura, depósito de mil reais, saque de duzentos e cinquenta, Pix de trezentos, compra de cento e cinquenta.
E o saldo, trezentos reais, é o quê? É o resultado dessas linhas. Se alguém mudasse só o saldo, sem uma linha que explique, o banco estaria errado.
Essa é a ideia do **event sourcing**: guardar os fatos, e calcular o estado a partir deles.

### 2. A escada do histórico (≈ 1 min 35 s)

**TELA:** a escada de quatro degraus, com um pedido da loja. Degrau 1, "status em enum": uma coluna "status" que só aceita "pendente, pago, enviado, entregue, cancelado"; a escrita troca "pendente" por "pago" e o valor antigo some. Degrau 2, "tabela de transições + escrita condicional": uma tabela "de → para" com "pendente → pago" aceso e "entregue → pendente" riscado; duas escritas simultâneas "mudar para pago só se ainda está pendente"; a primeira volta "1 linha", a segunda "0 linhas". Degrau 3, "um evento por transição": dentro da moldura de transação, a linha do pedido muda e uma linha nova entra numa tabela tracejada "eventos do pedido": "pedido pago · 14:02 · por: caixa 3". Degrau 4, "event sourcing": a variante log da peça Fila como fileira de slots numerados com o rótulo "conta 123": 0 "conta aberta", 1 "depósito", 2 "saque"...; o saldo aparece como um cartão calculado a partir da fileira.

**NARRAÇÃO:**
Antes do event sourcing existe uma escada, e a maioria dos sistemas para no meio dela.
**Degrau um: o status num enum.** O banco só aceita valores conhecidos: pendente, pago, enviado, entregue, cancelado. Mas cada mudança apaga a anterior.
**Degrau dois: uma tabela de transições e uma escrita condicional.** Você declara quais saltos valem: de pendente para pago, sim; de entregue para pendente, não. E a escrita diz: "mude para pago **só se** ainda estiver pendente". Se dois processos tentam ao mesmo tempo, um muda a linha e o outro recebe "zero linhas afetadas". Isso se chama **comparar e trocar**.
**Degrau três: um evento por transição.** Na mesma transação da mudança, você grava uma linha numa tabela que só recebe inserções: "pedido pago, às catorze e dois, pelo caixa três". Agora você tem a linha do tempo. O status na coluna continua sendo o que vale.
**Degrau quatro: event sourcing.** Aqui inverte: **os eventos são a fonte da verdade**. Não existe uma coluna de saldo que vale; o saldo é calculado lendo, em ordem, os eventos daquela conta. Qualquer tela é uma projeção desses eventos.

### 3. Os três cuidados do último degrau (≈ 1 min 20 s)

**TELA:** a fileira "conta 123" na versão 7. Dois Pix de "R$ 1.000" (valores de exemplo) leem o saldo "1.000" ao mesmo tempo. O primeiro grava com "versão esperada: 7" e vira o slot 8. O segundo tenta "versão esperada: 7" e recebe ✗ "conflito: a conta já está na versão 8"; relê, vê o saldo "0" e é recusado. Depois, um cartão "snapshot: saldo até o evento 100" aparece embaixo do slot 100, com o rótulo "cache, não verdade". Por fim, um slot novo "tarifa estornada +2,50" entra no fim da fileira; nenhum slot antigo muda.

**NARRAÇÃO:**
Três cuidados fazem o último degrau funcionar.
O primeiro é a **concorrência**. Dois Pix de mil reais leem o mesmo saldo de mil e os dois passam? Não, se cada gravação disser qual versão leu: "acrescente este Pix, desde que a conta ainda esteja na versão sete". O primeiro grava, e a conta vai para a versão oito. O segundo recebe um conflito, relê o saldo e é recusado. Isso é a **concorrência otimista com versão esperada**. Sem ela, ler os eventos antes de decidir não protege nada.
O segundo é o **snapshot**. Reler dez mil eventos a cada Pix sai caro. Então, de tempos em tempos, a aplicação grava uma foto: "até o evento cem, o saldo era tanto". Depois, só lê os eventos seguintes. O snapshot é cache: se sumir, você recalcula.
O terceiro: **o passado não se reescreve**. Se uma tarifa foi cobrada errada, você não edita o evento antigo. Você acrescenta um evento novo, "tarifa estornada". E, se a regra de uma tela mudou, você reconstrói a projeção relendo tudo com a regra nova.

### 4. O que você abre mão (≈ 1 min 15 s)

**TELA:** uma balança. No prato "o que eu ganho": "auditoria completa", "o estado em qualquer data", "projeções novas a qualquer hora". No prato "o que eu pago": "eventos versionados para sempre", "telas leem projeções que atrasam", "apagar dado pessoal fica difícil", "o time precisa pensar diferente". Depois, dois detalhes saem do prato "o que eu pago". Primeiro, um evento antigo "depósito · versão 1" passa por um conversor na leitura e chega à projeção como "depósito · versão 2"; o slot original não muda. Segundo, um evento "conta aberta · cliente: 77" com uma seta fina até uma tabela à parte, "dados pessoais", que é apagada sem que nenhum slot mude. Embaixo, três selos acendem: "dinheiro", "o passado importa", "muita gente mexendo na mesma coisa".

**NARRAÇÃO:**
O custo é real. Os eventos ficam para sempre, então todo formato antigo continua precisando ser lido. As telas leem projeções, que atrasam. Apagar o dado pessoal de alguém, quando a lei pede, fica difícil num histórico que não se apaga. E o time precisa aprender a pensar diferente.
Para os dois primeiros custos, existem saídas conhecidas. Formato que muda: campo novo, o leitor antigo ignora; mudança que quebra, você converte o evento antigo na hora de ler. Nunca reescreve o evento guardado.
Dado pessoal: o evento leva o id do cliente, e o nome, o CPF e o e-mail ficam numa tabela à parte, que pode ser apagada. Existe também a técnica de cifrar o dado e jogar a chave fora, mas não há consenso de que isso basta para a lei; essa decisão é do jurídico.
Por isso a regra: **event sourcing só onde paga**. Onde há dinheiro; onde a pergunta "como estava na data tal?" vale muito; ou onde muita gente mexe na mesma coisa e você precisa saber exatamente quem fez o quê, em que ordem. Para o resto, o degrau três já te dá a linha do tempo.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** da mesma fileira de eventos saem três projeções tracejadas: "tela do internet banking", "time de dados" e a peça Busca. Depois, a cena dos dois Pix volta, agora lendo a projeção, que ainda mostra "1.000": um ✗ na cor de alerta, "Pix infinito"; a seta é refeita indo à fileira de eventos. Por fim, duas etiquetas lado a lado: "log de integração" e "event store", com as perguntas "lê os eventos de uma conta só?" e "grava com versão esperada?"; só o event store responde "sim" às duas. Por fim, uma projeção é refeita do zero ao lado da que está no ar; as duas são comparadas linha a linha, e uma diferença ganha o halo de alerta, "defeito".

**NARRAÇÃO:**
Quem constrói sistemas bancários mostra o maior ganho assim: os mesmos eventos alimentam a tela do cliente, o time de dados e a busca, cada um com a sua projeção. E se, um ano depois, uma tarifa for considerada indevida, dá para achar cada cobrança e devolver com eventos corretivos.
O mesmo especialista lembra o perigo: se a decisão de um Pix lê a projeção, que atrasa, o cliente faz Pix enquanto ela não atualiza. A decisão lê os eventos, com versão esperada.
E duas correções comuns. Um log que integra serviços não é automaticamente um event store: o event store precisa ler os eventos de uma conta específica e gravar com versão esperada. E a tabela do degrau três não deixa de escalar por causa das junções; indexada por pedido e data, ela é barata. Você sobe ao degrau quatro quando o estado precisa **nascer** dos fatos.
E um hábito que paga sozinho: de tempos em tempos, refaça uma projeção do zero e compare com a que está no ar. Se elas discordam, é defeito, não detalhe.

### 6. Aprofundando (≈ 4 min 50 s)

**TELA:** a escada do histórico da seção 2 volta: "enum" → "transições com comparar e trocar" → "evento por transição" → "event sourcing". Seis etiquetas se acendem: "A1 degraus dois e três em SQL", "A2 versão esperada", "A3 snapshot", "A4 estado em qualquer data", "A5 conversão na leitura", "A6 reconciliar". No canto: "escrita condicional e teste de corrida: aula 12.1, A2 e A4; aula 7.5, A2".

**NARRAÇÃO:**
Até aqui, o básico: a escada do histórico e quando o event sourcing paga. Agora, cada degrau escrito de verdade, e as contas de quem opera. A escrita condicional e o teste de corrida você já viu nas aulas doze ponto um e sete ponto cinco; aqui eles aparecem montados no pedido.

#### A1 — Os degraus dois e três do pedido, em SQL

**TELA:** primeiro bloco do código, as duas tabelas:
```sql
CREATE TABLE transicoes (de text, para text, PRIMARY KEY (de, para));
INSERT INTO transicoes VALUES ('pendente','pago'), ('pago','enviado'),
  ('enviado','entregue'), ('pendente','cancelado'), ('pago','cancelado');

CREATE TABLE eventos_pedido (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  pedido_id bigint NOT NULL, tipo text NOT NULL,
  de text, para text, quando timestamptz NOT NULL DEFAULT now(), quem text NOT NULL);
CREATE INDEX ON eventos_pedido (pedido_id, quando);
```

**NARRAÇÃO:**
Primeiro, as tabelas.
A tabela de transições é a lista dos saltos permitidos: de pendente para pago, de pago para enviado, e assim por diante. O código consulta essa lista antes de tentar. Uma restrição ou um gatilho no banco pode reforçar.
A tabela de eventos do pedido guarda cada transição: qual pedido, o tipo, de onde, para onde, quando e quem.
E o índice por pedido e data deixa barato montar a linha do tempo de um pedido: todos os eventos dele, em ordem.

**TELA:** segundo bloco do código, a transição:
```sql
BEGIN;
UPDATE pedidos SET status = 'pago' WHERE id = 42 AND status = 'pendente';
-- 1 linha afetada: grava o evento. 0 linhas: alguém mudou antes (ROLLBACK e responde "já não está pendente").
INSERT INTO eventos_pedido (pedido_id, tipo, de, para, quem) VALUES (42, 'pedido pago', 'pendente', 'pago', 'caixa 3');
COMMIT;
```
Dois caminhos saem do `UPDATE`: "1 linha → INSERT → COMMIT" e "0 linhas → ROLLBACK → 'já não está pendente'".

**NARRAÇÃO:**
Agora, a transição.
O update com a condição "onde o status é pendente" é o comparar e trocar: a condição e a mudança acontecem numa operação só.
Se ele afetou uma linha, o insert grava o evento. Se afetou zero, alguém mudou o pedido antes: desfaz a transação e responde "já não está pendente".
E os dois, a mudança e o evento, estão na mesma transação. Ou os dois ficam, ou nenhum.

#### A2 — Versão esperada num event store feito no PostgreSQL

**TELA:** a tabela:
```sql
CREATE TABLE eventos_conta (
  conta_id bigint, versao int, tipo text, dados jsonb, quando timestamptz DEFAULT now(),
  PRIMARY KEY (conta_id, versao));
```
A `PRIMARY KEY (conta_id, versao)` é destacada com o rótulo "a versão esperada". Depois, dois Pix em raias paralelas: os dois leem a conta "até a versão 7"; o primeiro grava `versao = 8` ✓; o segundo tenta `versao = 8` e recebe "erro 23505 · violação de unicidade" → "relê e decide de novo". No canto: "EventStoreDB (hoje KurrentDB): `expectedRevision`".

**NARRAÇÃO:**
Não é preciso um banco especial para o degrau quatro. Uma tabela basta, se tiver a regra certa.
A regra é a chave primária: conta e versão, juntas. Ela é a versão esperada.
Para gravar um Pix, a aplicação lê os eventos da conta, digamos até a versão sete. Decide. E grava com a versão oito.
Se outro Pix gravou a versão oito antes, o insert bate na chave primária. O banco recusa com o erro de violação de unicidade, o vinte e três mil quinhentos e cinco, da aula doze ponto um. A aplicação trata como conflito: relê e decide de novo.
Nos bancos feitos para isso, como o EventStoreDB, hoje chamado KurrentDB, a mesma ideia é um parâmetro da gravação.

**TELA:** o erro clássico: o segundo Pix grava com `versao = (SELECT max(versao) + 1 …)` calculado na hora. Os dois leram "saldo R$ 1.000 · versão 7"; o primeiro grava a 8; o segundo calcula `max + 1 = 9` e grava sem conflito. O segundo Pix ganha o halo de alerta: "decidiu sobre um saldo que já não existia". Uma regra aparece: "versão gravada = versão que você leu + 1; nunca recalculada na gravação".

**NARRAÇÃO:**
Agora, o erro clássico, que aparece muito em código escrito às pressas.
Ler a versão, e depois gravar com "o maior número que existe, mais um", calculado **no momento da gravação**.
Os dois Pix leram o saldo de mil reais na versão sete. O primeiro grava a versão oito. O segundo calcula "maior mais um", dá nove, e também grava. Sem conflito nenhum. Só que ele decidiu sobre um saldo que já não existia.
A versão gravada tem de ser **a que você leu, mais um**. Nunca recalculada na hora de gravar.

#### A3 — A conta do snapshot

**TELA:** uma fita com 12.400 eventos de uma conta. Sem snapshot, um cursor percorre os 12.400. Com snapshot a cada 500, aparecem fotos nos eventos 500, 1.000 … 12.000; o cursor parte da foto 12.000 e lê só os 400 eventos seguintes. A conta: `snapshot + no máximo S − 1 eventos`. Um controle deslizante "S" mostra a troca: S menor → leitura mais barata, escrita mais cara. Um selo: "snapshot é cache: pode ser apagado e refeito".

**NARRAÇÃO:**
Sem snapshot, calcular o saldo de uma conta com N eventos lê N eventos.
Com snapshot a cada S eventos, lê-se o snapshot, mais no máximo S menos um eventos.
Exemplo: uma conta com doze mil e quatrocentos eventos, snapshot a cada quinhentos. Em vez de doze mil e quatrocentos, lê-se uma foto e quatrocentos eventos.
Snapshots mais frequentes deixam a leitura mais barata e a escrita mais cara, porque é preciso gravar a foto. Por isso o intervalo costuma ser escolhido medindo o tempo da leitura.
E lembre: o snapshot é cache. Pode ser apagado e refeito. Se a regra de cálculo mudar, os snapshots antigos são descartados.

#### A4 — O estado em qualquer data

**TELA:** a consulta:
```sql
SELECT sum((dados->>'valor')::numeric) FROM eventos_conta
WHERE conta_id = 123 AND quando < TIMESTAMPTZ '2026-07-01 00:00 America/Sao_Paulo';
```
O fuso no corte é destacado com a nota "aula 13.3, A2". Ao lado, o degrau três: a linha do tempo de um pedido com o corte "30/06"; o último evento antes do corte é circulado e o seu `para` vira "status em 30/06". Por fim, um contraste: "degrau 3: o status naquela data" × "degrau 4: o estado inteiro (saldo, limites, tudo), nascido dos fatos".

**NARRAÇÃO:**
Com eventos, "como estava em trinta de junho?" é só ler até a data. Some os eventos da conta antes do primeiro instante de julho. E repare no fuso escrito no corte, como na aula treze ponto três.
No degrau três a pergunta também tem resposta. Cada transição tem de onde, para onde e quando. O status em trinta de junho é o "para" do último evento antes do corte.
O que só o degrau quatro dá é o estado **inteiro** nascido dos fatos: saldo, limites, tudo. Sem depender de uma coluna que alguém possa ter mudado sem evento.

#### A5 — Conversão na leitura, com um exemplo

**TELA:** dois eventos de depósito na fita. Um antigo, "versão 1": `{"valor": 10.50}` (reais). Um novo, "versão 2": `{"valor_centavos": 1050}`. Os dois passam por uma peça "leitor de eventos" com a regra:
```
se evento.versao == 1: evento.dados = {"valor_centavos": round(evento.dados.valor * 100)}; evento.versao = 2
```
Do outro lado saem só eventos "versão 2" rumo às projeções. Um selo sobre a fita: "eventos antigos não são reescritos".

**NARRAÇÃO:**
Um exemplo de conversão na leitura. Na versão um do formato, o depósito guardava o valor em reais: dez e cinquenta. Na versão dois, passou a guardar em centavos: mil e cinquenta.
Os eventos antigos não são reescritos. A função que lê os eventos converte na hora: se é versão um, multiplica por cem, arredonda, e passa a tratar como versão dois.
Toda projeção passa a receber só a versão dois.
E mudança que não quebra, como um campo opcional novo, "canal", nem precisa de conversão. O leitor tolerante ignora o que não conhece. E o código novo trata a ausência do campo nos eventos antigos.

#### A6 — Como reconciliar uma projeção

**TELA:** a projeção no ar, "saldo_projecao", ao lado de uma nova, "saldo_projecao_nova", sendo montada a partir da fita de eventos. As duas consultas:
```sql
SELECT * FROM saldo_projecao_nova EXCEPT SELECT * FROM saldo_projecao;   -- o que falta na do ar
SELECT * FROM saldo_projecao EXCEPT SELECT * FROM saldo_projecao_nova;   -- o que sobra na do ar
```
Primeiro as duas voltam vazias, com ✓. Depois, num segundo cenário, uma linha aparece, com três possíveis causas em cartões: "evento pulado", "regra diferente", "edição à mão". Por fim, um marcador "comparar até a mesma versão" sobre as duas.

**NARRAÇÃO:**
Por fim: como saber se uma projeção está certa? Reconciliando.
Refaça a projeção numa tabela nova, relendo todos os eventos, ou a partir de um snapshot confiável. E compare com a que está no ar, **nos dois sentidos**. Uma consulta mostra o que falta na do ar. A outra mostra o que sobra nela.
As duas vazias querem dizer que as projeções concordam. Qualquer linha que apareça é defeito: um evento que o consumidor pulou, uma regra aplicada diferente, uma edição à mão.
Um cuidado: se a projeção no ar continua recebendo eventos enquanto você compara, compare as duas até a mesma versão, os mesmos eventos.

### 7. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Para o status do pedido de uma loja e para o saldo de uma conta digital: qual degrau da escada do histórico cada um precisa? Event sourcing nos dois?" A resposta (exemplo plausível): "Pedido: degrau três, um evento por transição ao lado do status. Conta: degrau quatro, event sourcing; o saldo é calculado dos eventos. Recomendo event sourcing nos dois, por consistência." Cartão "confira": "pedido → degrau três ✓" · "conta → degrau quatro ✓ (dinheiro)" · "nos dois, por consistência ✗ → só onde paga: dinheiro, passado, contenção (§4)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Peça o degrau da escada para dois casos: o status do pedido de uma loja e o saldo de uma conta digital.
A resposta acerta o principal. Pedido: degrau três, um evento por transição, com a coluna valendo. Conta: degrau quatro, porque há dinheiro, e a pergunta "como estava na data tal?" vale muito.
Mas leia a recomendação final: event sourcing nos dois, "por consistência". Uniformidade não é critério. O custo é real, e a regra é só onde paga. Para o pedido, o degrau três já dá a linha do tempo.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Implemente num PostgreSQL a gravação dos eventos da conta, com versão esperada, a projeção do saldo e um snapshot a cada 500 eventos. Mostre como corrigir uma tarifa cobrada errado." Três marcas se acendem: `INSERT INTO eventos (conta, versao, …) VALUES (:conta, (SELECT max(versao) + 1 …), …)`: "versão recalculada na gravação ✗ → a que você leu, mais um (A2)"; `UPDATE eventos SET valor = 0 WHERE id = …`: "corrige evento antigo ✗ → evento novo 'tarifa estornada' (§3)"; a conta do snapshot "12.400 eventos → 1 foto + 400 ✓ (A3)". Embaixo, um cartão "peça também: a reconciliação nos dois sentidos (A6)".

**NARRAÇÃO:**
Agora, aprofundando. Peça a gravação com versão esperada, a projeção do saldo e o snapshot. E pergunte como corrigir uma tarifa cobrada errado.
Confira primeiro se a versão é conferida de verdade, na gravação. É comum o código ler a versão e depois acrescentar o evento sem condição, ou com "o maior número que existe, mais um", calculado na hora de gravar. Os dois Pix passam. A versão gravada é a que você leu, mais um, e a chave primária de conta e versão recusa a segunda.
Segundo, como ele corrige erros. Se a sugestão for alterar um evento antigo, recuse: corrige-se com um evento novo.
A conta do snapshot, refaça com a A3. E peça a consulta de reconciliação, nos dois sentidos, mas rode você, e leia o resultado.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha, com a fileira de slots ao fundo e o saldo calculado a partir dela.

**NARRAÇÃO:**
Resumindo: event sourcing guarda os fatos e calcula o estado. Use onde dinheiro, passado ou disputa pagam o custo; no resto, um evento por transição já te dá a linha do tempo.
Este é o fim do módulo treze. No próximo, a nuvem, o custo e a segurança da arquitetura.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O time quer usar event sourcing no cadastro de categorias de produto, "para ter histórico". Você recomenda? O que dá a mesma linha do tempo por menos? (→ §2, §4)
2. Dois Pix leem o mesmo saldo nos eventos ao mesmo tempo. O que impede os dois de passarem? (→ §3, A2)
3. Uma tarifa foi cobrada errada há seis meses. Como corrigir, sem editar o passado? (→ §3)

<details><summary>Respostas</summary>

1. Não. Categorias não envolvem dinheiro, o estado numa data antiga raramente importa e quase ninguém disputa a mesma categoria. O degrau três dá a linha do tempo: o estado continua na coluna, que é o que vale, e cada mudança grava um evento ao lado, na mesma transação. No degrau quatro, os eventos seriam a fonte da verdade, com todo o custo (§2, §4).
2. A concorrência otimista: cada gravação informa a versão que leu; a segunda encontra a versão já avançada, recebe um conflito, relê e é recusada (§3; em SQL, a chave primária `(conta_id, versao)` de A2).
3. Acrescentando um evento corretivo (por exemplo, "tarifa estornada"); se for uma regra de tela que mudou, reconstrói-se a projeção relendo os eventos com a regra nova (§3).
</details>

---

## Exercício: fechamento do módulo no projeto-espinha (≈ 30–40 min, fora do vídeo)

**Capacidade nova do módulo 13: a linha do tempo do pedido.** Use o seu projeto do curso. Se não tem um, use o padrão, a loja do aluno. O passo é feito **no papel** (esquema, regras e decisões); o código do item 6 é opcional. Opcional também: um relatório em lote (aula 13.3) sobre os eventos do pedido.

1. **Degrau dois.** Liste os status do pedido e a tabela de transições permitidas (de → para). Escreva a escrita condicional da transição "pendente → pago" e o que o código faz quando ela afeta zero linhas (modelo em A1 da seção "Aprofundando"; aula 12.1, A2).
2. **Degrau três.** Crie a tabela de eventos do pedido, só de inserções (id do evento, id do pedido, tipo, de, para, quando, quem). Garanta que cada transição grava o evento **na mesma transação** da mudança de status.
3. **Uma projeção** (aula 13.6): o painel "pedidos do dia por status", lido de uma tabela de leitura ou de uma visão materializada. Diga quanto atraso ela pode ter.
4. **Um consumidor idempotente** (aulas 13.2 e 13.5): o envio do e-mail "pedido pago" lendo os eventos gravados, sem mandar duas vezes. Diga o que ele guarda para saber que já enviou.
5. **A decisão com números.** Alguma parte do seu projeto precisa do degrau quatro? (Créditos ou saldo do cliente, por exemplo.) Responda com o critério da aula: dinheiro, passado ou disputa. Se a resposta for não, registre o porquê num registro de decisão. Feche com uma frase e um número: quantos eventos um pedido gera, ou quanto atraso a projeção do item 3 tolera.
6. Opcional, fora do papel: peça à IA que você usa (no curso, o Claude Code serve de exemplo) para implementar os itens 1 e 2. Antes de aceitar, explique com as suas palavras: o que acontece se dois pagamentos confirmarem o mesmo pedido ao mesmo tempo? Escreva um teste que prove a sua resposta (o teste de corrida é o da aula 12.1, A4, e da aula 7.5, A4).

## Frase-resumo

> **Event sourcing guarda os fatos e calcula o estado. Use onde dinheiro, passado ou disputa pagam o custo; no resto, um evento por transição já te dá a linha do tempo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Event sourcing | guardar os eventos como fonte da verdade e calcular o estado a partir deles |
| Tabela de transições | lista dos saltos de status permitidos (de → para) |
| Comparar e trocar | escrita que só muda o valor se ele ainda for o esperado ("só se ainda está pendente") |
| Evento por transição | linha gravada, na mesma transação, a cada mudança de status |
| Stream | a sequência de eventos de uma entidade (por exemplo, de uma conta) |
| Concorrência otimista (versão esperada) | gravar só se a entidade ainda está na versão lida; senão, conflito e nova leitura |
| Snapshot | foto do estado até um evento, feita pela aplicação para não reler tudo; é cache |
| Evento corretivo | evento novo que compensa um anterior, sem apagar o passado |
| Event store | banco que lê eventos por stream e grava com versão esperada |
| Conversão na leitura (*upcasting*) | transformar um evento de formato antigo no formato novo ao ler, sem reescrever o guardado |
| Reconciliação da projeção | refazer uma projeção do zero e comparar com a que está no ar; diferença é defeito |
| Código 23505 | código do PostgreSQL para violação de unicidade; num event store em tabela, é o conflito de versão esperada (A2) |
