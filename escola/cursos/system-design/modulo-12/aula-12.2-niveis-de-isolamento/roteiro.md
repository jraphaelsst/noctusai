# Aula 12.2 — Níveis de isolamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~11,2 min de narração (≈ 1964 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe o isolamento certo para cada caso: sabe o que o nível padrão deixa passar (leitura torta, atualização perdida, *write skew*) e quando subir o nível de uma transação, aceitando refazê-la. |
| Pré-requisito | Aula 12.1 (condição de corrida) · Aula 3.3 (transações e ACID) |
| Fontes (internas, não narradas) | **Lacuna do especialista** (ele só nomeia as letras do ACID); gancho: E1, vídeo `E1:V17` [11:01] (a confusão entre o "C" e o "I"). Núcleo: DDIA cap. 7 (read committed, snapshot isolation, atualização perdida, *write skew*, o caso dos médicos de plantão, fantasmas e materializar o conflito, SSI vs. 2PL) · docs do Postgres, *Transaction Isolation* (padrão READ COMMITTED; REPEATABLE READ implementado como snapshot; SERIALIZABLE com SSI e erro de serialização) · Berenson et al., *A Critique of ANSI SQL Isolation Levels*, 1995 (os nomes do padrão são ambíguos) · docs do Postgres, *Appendix A. PostgreSQL Error Codes* (40001 serialization_failure, 40P01 deadlock_detected) e a recomendação de refazer a transação inteira |
| Precisão ensinada (⚠) | o nome do nível não diz o comportamento: o mesmo nome significa coisas diferentes em bancos diferentes (o REPEATABLE READ do Postgres é snapshot; o "serializable" de alguns bancos também é); o *write skew* passa até pelo snapshot, porque cada transação escreve numa linha diferente |
| Aplicação de referência | carteira digital com duas contas (simulada) · escala de plantão médico, o *write skew* (simulada) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o laço de nova tentativa com regras (transação inteira, poucas tentativas, só erro de serialização ou impasse, nada externo dentro); bloco novo "Com a IA"; teste 3 vira cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (descobrir e mudar o nível; leitura suja), A2 (mesmo nome, comportamentos diferentes: Postgres, MySQL, Oracle), A3 (o plantão em duas sessões, com as mensagens do erro `40001`), A4 (linhas que ainda não existem: contador com escrita atômica), A5 (o laço em pseudocódigo e a conta p^N); glossário + 2 termos; teste 1 trocado por um de interpretar; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o "I" que todo mundo pula (≈ 30 s)

**TELA:** as quatro letras A, C, I, D em fila. O "C" está aceso por engano; uma mão risca e acende o "I". Embaixo do "I": "o que uma transação enxerga das outras que estão rodando ao mesmo tempo".

**NARRAÇÃO:**
Na aula anterior, a venda dupla foi impedida pelo **isolamento**, a letra "I" do ACID. É a letra que mais gente pula.
Isolamento responde a uma pergunta: **enquanto a minha transação roda, o quanto ela enxerga das outras que estão rodando ao mesmo tempo?**
O ideal seria cada transação rodar como se estivesse sozinha. Isso existe e se chama **serializável**. Só que custa caro. Por isso os bancos oferecem níveis mais fracos, e, nos bancos tradicionais, o padrão quase nunca é o mais forte.

### 2. A escada de níveis (≈ 1 min 15 s)

**TELA:** uma escada de três degraus (padrão P19). Cada degrau tem o nome do nível e, ao lado, a anomalia que ele bloqueia, com um ✓.
- Degrau 1, "read committed (padrão no Postgres)": ✓ "não lê o que ainda não foi confirmado".
- Degrau 2, "snapshot (no Postgres: repeatable read)": ✓ "lê uma foto tirada no começo".
- Degrau 3, "serializável": ✓ "como se fosse uma de cada vez".
Ao lado da escada, uma seta "mais forte = mais transações refeitas".

**NARRAÇÃO:**
Pense numa escada de três degraus.
**Degrau um, read committed**, o padrão no Postgres. A sua transação nunca lê um dado que outra ainda não confirmou. Parece suficiente, mas deixa passar duas anomalias que você vai ver já já.
**Degrau dois, snapshot.** A sua transação lê o banco como numa **foto tirada no começo dela**. O que os outros confirmarem depois não aparece. No Postgres, esse nível se chama *repeatable read*.
**Degrau três, serializável.** O banco garante que o resultado é o mesmo de rodar as transações uma de cada vez. Quando ele percebe que isso não vai dar, cancela uma delas ou faz uma esperar, e a cancelada **tenta de novo**.
Quanto mais alto o degrau, menos anomalias e mais transações refeitas.

### 3. O que o padrão deixa passar: a carteira (≈ 1 min)

**TELA:** uma carteira digital simulada com duas contas: "corrente R$ 500" e "poupança R$ 500" (valores de exemplo). Linha do tempo: um relatório lê a corrente (500). Uma transferência de R$ 100 da poupança para a corrente é confirmada (corrente 600, poupança 400). O relatório lê a poupança (400). Total no relatório: "R$ 900", em alerta. Ao lado, um segundo quadro: duas transações leem o saldo 500, cada uma soma 50 e grava 550; resultado 550 em vez de 600, em alerta.

**NARRAÇÃO:**
Uma carteira digital com duas contas, quinhentos reais em cada.
Um relatório começa e lê a conta corrente: quinhentos. Nesse instante, uma transferência de cem reais da poupança para a corrente é confirmada. O relatório segue e lê a poupança: quatrocentos. Total no relatório: novecentos reais. Cem reais sumiram.
Isso é a **leitura torta**. No read committed ela passa, porque cada leitura viu um dado confirmado, só que de momentos diferentes. O snapshot resolve: o relatório inteiro lê a mesma foto.
A outra anomalia você já conhece: dois depósitos leem o mesmo saldo e cada um grava a sua soma. Um apaga o outro. É a **atualização perdida**. Em bancos como o Postgres, o snapshot detecta e cancela uma das duas. Mas nem todo banco faz isso, mesmo com o mesmo nome de nível.

### 4. O caso que passa até pelo snapshot: o plantão (≈ 1 min)

**TELA:** uma escala de plantão simulada: "Dra. Carla: de plantão" e "Dr. Davi: de plantão". Regra no topo: "pelo menos 1 de plantão". Duas linhas do tempo paralelas: cada um checa "quantos de plantão? 2" e grava "eu saio". Cada um muda uma linha diferente. Resultado: "0 de plantão", em alerta. No fim, só o degrau "serializável" da escada acende.

**NARRAÇÃO:**
Agora um hospital. A regra é: **pelo menos um médico de plantão**. Dois estão escalados, a doutora Carla e o doutor Davi. Os dois passam mal e clicam em "sair do plantão" ao mesmo tempo.
Cada transação pergunta: quantos estão de plantão? Dois. Então posso sair. Cada uma grava a própria saída. Resultado: **ninguém de plantão**.
Repare que nenhuma linha foi escrita duas vezes. Cada um mudou a própria linha. Por isso o snapshot não percebe nada. Isso se chama ***write skew***: duas transações leem a mesma situação e escrevem em lugares diferentes, quebrando juntas uma regra que vale para o conjunto.
Só o **serializável** pega esse caso. A alternativa é travar de propósito as linhas que você leu antes de decidir. Mas isso só funciona se as linhas já existem: se a regra conta linhas que ainda vão nascer, trave uma linha de contador criada para isso, ou use uma restrição.

### 5. O que você abre mão (≈ 50 s)

**TELA:** a balança. Prato "nível mais alto": "menos anomalias". Prato oposto: "transações canceladas, laço de nova tentativa, mais espera na disputa". Depois, o laço desenhado como um anel com três etiquetas: "refaz a transação inteira" · "até 3 vezes, com espera curta e sorteada" (valores de exemplo) · "só para erro de serialização (no Postgres, código 40001) ou impasse". Um envelope "e-mail" tenta sair de dentro do anel e é barrado: "efeito externo só depois do commit".

**NARRAÇÃO:**
A troca: subir de nível compra correção e cobra em transações canceladas. Com serializável, a sua aplicação **precisa** de um laço que refaz a transação quando o banco a recusa. Sem esse laço, o usuário vê um erro que não é dele.
E o laço tem regras. Ele refaz a transação **inteira**, desde a primeira leitura, porque a decisão foi tomada sobre dados que mudaram. Tenta poucas vezes, com uma espera curta e sorteada entre as tentativas. E só reage ao erro de serialização ou de impasse, que o banco sinaliza com um código próprio, não a qualquer erro.
Um cuidado extra: nada que saia do banco, como um e-mail ou uma chamada a outro serviço, pode acontecer dentro de uma transação que pode ser refeita. Senão o e-mail sai duas vezes. Esse problema volta inteiro na aula sete deste módulo.

### 6. Da prática (≈ 40 s)

**TELA:** uma etiqueta "nome do nível" com um ponto de interrogação, e embaixo dois bancos genéricos com a mesma etiqueta e comportamentos diferentes. Depois, uma lista curta: "1. padrão + escrita atômica ou restrição · 2. subir o nível só na transação que precisa · 3. testar com duas sessões".

**NARRAÇÃO:**
Aqui o conselho é nosso, vindo da literatura e de quem opera banco. Primeiro: **o nome do nível não garante o comportamento**. O mesmo nome significa coisas diferentes em bancos diferentes. Leia a documentação do seu banco e teste.
Segundo, na nossa opinião: fique no padrão e feche os pontos críticos com escrita atômica ou restrição, como na aula anterior. Suba o nível só na transação que tem uma regra sobre o conjunto, como o plantão, e já com o laço de nova tentativa.

### 7. Aprofundando (≈ 4 min 50 s)

**TELA:** o título "Aprofundando" e os cinco rótulos que vêm a seguir: A1 descobrir e escolher o nível · A2 o mesmo nome, comportamentos diferentes · A3 o plantão em dois terminais · A4 a regra que conta linhas que não existem · A5 o laço de nova tentativa.

**NARRAÇÃO:**
Até aqui, o básico. Agora, o que você precisa para mexer nisso no seu banco: como ver e mudar o nível, por que o nome engana, como reproduzir o plantão, o que fazer quando a regra conta linhas novas e como escrever o laço de nova tentativa.

#### A1 — Como descobrir e escolher o nível no seu banco

**TELA:** dois terminais lado a lado.
- "Postgres": `SHOW default_transaction_isolation;` → `read committed` (o padrão do servidor) · `SHOW transaction_isolation;` → o nível da transação atual.
- "MySQL (InnoDB)": `SELECT @@transaction_isolation;` → `REPEATABLE-READ`.
Embaixo, um cartão "subir o nível só numa transação": `BEGIN ISOLATION LEVEL SERIALIZABLE;` no lugar de `BEGIN;` — ou `SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;` como primeiro comando. O resto do sistema fica no padrão (desenhado em cinza).
Por último, a escada da §2 ganha um degrau abaixo do primeiro: "read uncommitted: leitura suja". Uma transação lê um valor ainda não confirmado; a outra cancela, e o valor some. Etiqueta: "Postgres aceita o nome e se comporta como read committed".

**NARRAÇÃO:**
Primeiro, saber onde você está. No Postgres, um comando mostra o nível padrão do servidor, que em geral é o *read committed*, e outro mostra o nível da transação em que você está agora. No MySQL, com o motor InnoDB, o padrão é outro: *repeatable read*.
Para subir o nível, faça o que a aula recomenda: suba **só na transação** que precisa. No Postgres, você abre a transação já dizendo "nível serializável", ou dá esse comando logo no começo dela. O resto do sistema continua no padrão.
E existe um degrau abaixo do primeiro, o *read uncommitted*. Ele permite a **leitura suja**: ler o que outra transação gravou e ainda não confirmou, e que pode sumir se ela for cancelada. O Postgres aceita o nome, mas se comporta como read committed. Na prática, ninguém precisa dele.

#### A2 — O mesmo nome, comportamentos diferentes

**TELA:** uma tabela de três linhas, que acendem uma de cada vez.

| Banco | Nível padrão | O que o nome esconde |
|---|---|---|
| Postgres | read committed | o *repeatable read* é snapshot e **detecta** a atualização perdida (cancela uma das duas com erro `40001`) |
| MySQL (InnoDB) | repeatable read | também lê de uma foto, mas **não detecta** a atualização perdida da forma ler-modificar-gravar |
| Oracle | read committed | o nível chamado *serializable* é, na verdade, snapshot: o *write skew* passa |

Rodapé: "padrão SQL ambíguo (Berenson et al., 1995) · DDIA cap. 7". No fim, a etiqueta "copiar o nome ≠ copiar o comportamento → teste com duas sessões (A3)".

**NARRAÇÃO:**
Agora uma armadilha. O padrão SQL define os níveis por nome, mas a definição é ambígua, e cada banco implementou do seu jeito. Veja três exemplos documentados.
No Postgres, o *repeatable read* é um snapshot, a foto que você viu há pouco, e **detecta** a atualização perdida: quando duas transações mudam a mesma linha, uma é cancelada com o erro quarenta mil e um.
No MySQL, o *repeatable read* também lê de uma foto, mas **não detecta** a atualização perdida no formato ler, modificar e gravar. Mesmo nome, resultado diferente.
E no Oracle, o nível chamado *serializable* é, na verdade, snapshot. O caso do plantão, o *write skew*, passa.
Por isso: leia a documentação do **seu** banco e teste com duas sessões. Copiar o nome de um banco para outro não copia o comportamento.

#### A3 — Como reproduzir o plantão com duas sessões

**TELA:** dois terminais `psql`, "sessão 1" e "sessão 2", no mesmo banco. Tabela `plantao(medico text, de_plantao bool)` com Carla e Davi de plantão. Os passos acendem alternando entre os terminais:
1. Sessão 1: `BEGIN ISOLATION LEVEL REPEATABLE READ;` · `SELECT count(*) FROM plantao WHERE de_plantao;` → `2`
2. Sessão 2: o mesmo `BEGIN` e o mesmo `SELECT` → `2`
3. Sessão 1: `UPDATE plantao SET de_plantao = false WHERE medico = 'carla';` · `COMMIT;`
4. Sessão 2: `UPDATE plantao SET de_plantao = false WHERE medico = 'davi';` · `COMMIT;`
5. Qualquer sessão: `SELECT count(*) …` → `0`, na cor de alerta: "o snapshot deixou passar".
Depois, a mesma sequência com `BEGIN ISOLATION LEVEL SERIALIZABLE;`: a sessão que confirma por último recebe `ERROR: could not serialize access due to read/write dependencies among transactions` · `SQLSTATE 40001`. Seta: "esta é a transação que o laço (A5) refaz → conta 1 → recusa a saída".
Num canto, a comparação: mesma linha mudada pelas duas no *repeatable read* → `could not serialize access due to concurrent update` · `40001`.

**NARRAÇÃO:**
Você pode ver o plantão quebrar com os próprios olhos. Abra dois terminais no mesmo banco: sessão um e sessão dois. A tabela tem a Carla e o Davi de plantão.
Na sessão um, abra a transação em *repeatable read* e conte quem está de plantão: dois. Na sessão dois, a mesma coisa: dois. A sessão um tira a Carla e confirma. A sessão dois tira o Davi e confirma. Agora conte de novo: zero. O snapshot deixou passar.
Refaça com as duas transações em serializável. Agora uma delas, em geral a que tenta confirmar por último, recebe um erro: "não foi possível serializar o acesso". O código é o quarenta mil e um. Essa é a transação que o laço de nova tentativa refaz. Na segunda tentativa, ela conta um e recusa a saída do médico.
Para comparar com a atualização perdida: no *repeatable read* do Postgres, quando as duas sessões mudam a **mesma** linha, a segunda também recebe o quarenta mil e um, com a mensagem "atualização concorrente".

#### A4 — Quando a regra conta linhas que ainda não existem

**TELA:** um horário de retirada com 10 vagas cheias e um 11º pedido chegando como uma linha tracejada: "linha nova → nada para `FOR UPDATE` travar". Duas saídas em cartões:
1. "linha de contador + escrita atômica (aula 12.1)": tabela `horarios(id, reservados)` e, na mesma transação do `INSERT` do pedido, `UPDATE horarios SET reservados = reservados + 1 WHERE id = 7 AND reservados < 10;` → `UPDATE 0` = "horário cheio → cancela a transação". Rótulo: "regra de conjunto virou disputa por uma linha".
2. "serializável na transação do pedido + laço (A5)".

**NARRAÇÃO:**
Às vezes a regra conta linhas que ainda não existem. Por exemplo: no máximo dez pedidos por horário de retirada. O décimo primeiro pedido é uma linha **nova**, então não existe linha para travar com `FOR UPDATE`.
Duas saídas práticas. A primeira: uma linha de contador. Uma tabela de horários guarda quantos já foram reservados. Todo pedido, na mesma transação em que grava o pedido, faz a escrita atômica da aula doze ponto um: some um, **se** ainda for menos de dez. Se vier zero linhas, o horário está cheio, e a transação é cancelada. A regra sobre um conjunto virou disputa por uma linha só, e isso o nível padrão já resolve.
A segunda saída: serializável na transação do pedido, com o laço de nova tentativa.

#### A5 — O laço de nova tentativa, em forma de código, e a conta das tentativas

**TELA:** o laço em pseudocódigo, linha a linha:
```
para tentativa de 1 até 3:
    abra a transação (nível serializável)
    leia, decida, escreva          ← tudo de novo, desde a primeira leitura
    tente confirmar
    deu certo? saia do laço
    erro 40001 ou 40P01? cancele, espere um tempo curto e sorteado (ex.: 10 a 50 ms), repita
    outro erro? cancele e devolva o erro (não repita)
esgotou as tentativas? devolva "tente de novo em instantes"
depois do laço, e só se confirmou: e-mail, chamada a outro serviço
```
Ao lado, a conta: "chance de as N tentativas falharem ≈ p^N" · "p = 10%, N = 3 → 0,1 × 0,1 × 0,1 = 0,001 (1 em mil)". Embaixo, um alerta: "conflito > ~30% das tentativas → disputa alta demais → escrita atômica ou linha de contador". Por último, duas transações que brigaram, cada uma voltando num instante sorteado diferente.

**NARRAÇÃO:**
Por último, o laço de nova tentativa escrito passo a passo. Para cada tentativa, até três: abra a transação em serializável. Leia, decida e escreva, tudo de novo, desde a primeira leitura. Tente confirmar. Deu certo? Saia do laço.
Se o erro for de serialização, o quarenta mil e um, ou de impasse, que no Postgres é o quarenta P zero um: cancele, espere um tempo curto e sorteado, de dez a cinquenta milissegundos por exemplo, e repita. Qualquer **outro** erro: cancele e devolva o erro, sem repetir. Se as tentativas acabarem, responda "tente de novo em instantes". E só depois do laço, e só se confirmou, mande o e-mail ou chame o outro serviço.
Por que poucas tentativas bastam? Se a chance de conflito numa tentativa é **p**, e as tentativas são mais ou menos independentes, a chance de **todas as N** falharem é mais ou menos p multiplicado por ele mesmo N vezes. Com dez por cento e três tentativas: zero vírgula um, vezes zero vírgula um, vezes zero vírgula um. Uma em mil.
Mas, se o conflito passa de uns trinta por cento das tentativas, o problema não é o número de tentativas. A disputa está alta demais, e vale trocar por uma escrita atômica ou por uma linha de contador.
E a espera é **sorteada** por um motivo: para que as duas transações que brigaram não voltem no mesmo instante e briguem de novo.

### 8. Com a IA (≈ 2 min)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Uso Postgres. Qual o nível de isolamento padrão, e o que cada nível deixa passar? Use o exemplo do plantão: pelo menos um médico de plantão." Embaixo, uma resposta plausível em três linhas: "padrão: read committed (deixa passar leitura torta e atualização perdida)" · "repeatable read (snapshot): segura essas; o plantão (*write skew*) passa" · "serializable: segura o plantão; cancela transações, que precisam ser refeitas". Ao lado, o cartão "confira": "padrão do **seu** banco? ✓" · "plantão só no serializável? ✓" · "'repeatable read é igual em todo banco'? (se aparecer, ✗)".

**NARRAÇÃO:**
Primeiro o básico. Você diz qual é o seu banco e pede a escada: qual o nível padrão e o que cada degrau deixa passar, usando o plantão como exemplo.
Uma resposta boa diz: no Postgres, o padrão é read committed; o snapshot segura a leitura torta, mas o plantão passa; e o plantão só para no serializável, que pode cancelar transações e pede nova tentativa.
Confira com a aula. Ela falou do **seu** banco, ou de um banco genérico? Ela disse que o plantão passa pelo snapshot? E, se a resposta disser que o repeatable read é igual em qualquer banco, desconfie: o nome não garante o comportamento. É o conselho do Da prática.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Escreva o roteiro de duas sessões `psql` que reproduz o plantão, e o laço de nova tentativa em Python para a transação de sair do plantão." Dois terminais rodam o roteiro: "repeatable read → 0 de plantão" e "serializable → `40001`" (✓, A3). Depois, o código devolvido, com quatro trechos em alerta: `ALTER DATABASE app SET default_transaction_isolation = 'serializable';` · `while True:` · `except Exception:` · o laço refazendo só o `UPDATE`. Quatro cartões "pegue na revisão": "serializável no banco inteiro? ✗ só na transação da regra (A1)" · "refaz só o último comando? ✗ a transação inteira (A5)" · "tenta para sempre? ✗ poucas vezes, espera sorteada (A5)" · "pega qualquer erro? ✗ só `40001` ou `40P01` (A5)". Por último, um envelope "e-mail" dentro do laço, barrado: "só depois do commit".

**NARRAÇÃO:**
Agora o aprofundando. Peça o roteiro das duas sessões da parte A3, e o laço de nova tentativa da parte A5 para a transação de sair do plantão.
Primeiro, rode o roteiro. Ele precisa mostrar o zero de plantão no repeatable read e o erro quarenta mil e um no serializável. Se não mostrar, ou o roteiro está errado, ou o seu banco se comporta diferente, e isso você só descobre rodando.
Depois, leia o código. Quatro erros típicos.
Um: ela sobe o isolamento do banco inteiro para serializável, numa configuração global. A regra pede o nível alto só na transação que protege o conjunto.
Dois: o laço refaz só o último comando. O certo é refazer a transação inteira, desde a primeira leitura, porque a decisão foi tomada sobre dados que mudaram.
Três: o laço tenta para sempre. O certo é poucas vezes, com uma espera curta e sorteada.
Quatro: o laço captura qualquer erro. O certo é repetir só no erro de serialização ou de impasse, e devolver os outros.
E, se o e-mail de aviso estiver dentro do laço, ele pode sair duas vezes. Peça para mandar só depois da confirmação.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cada nível de isolamento bloqueia algumas anomalias e deixa outras passar. Saiba o que o seu padrão deixa passar e suba só onde a regra pede.
Na próxima aula: saímos de uma máquina só. O que dá errado quando o sistema vira vários computadores.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Duas sessões do `psql`, as duas em `BEGIN ISOLATION LEVEL REPEATABLE READ`, contam `2` médicos de plantão, cada uma tira um médico diferente e as duas dão `COMMIT` sem erro; no fim, a contagem dá `0`. Que anomalia é essa, por que o snapshot não pegou, e o que você muda para que uma das duas receba o erro `40001`? *(→ §4, A3)*
2. Um relatório soma as duas contas de um cliente e, às vezes, mostra cem reais a menos. Que anomalia é essa e qual nível a resolve? *(→ §3)*
3. Você subiu a transação "sair do plantão" para serializável. Agora, de vez em quando, um médico vê a mensagem "erro de serialização" na tela. O que falta no código, e que cuidados esse código precisa ter? *(→ §5, A5)*

<details><summary>Respostas</summary>

1. *Write skew* (§4): cada transação escreveu numa linha diferente, então nenhuma linha foi escrita duas vezes e o snapshot não vê conflito; a regra quebrada vale para o conjunto ("pelo menos um de plantão"). Trocando para `BEGIN ISOLATION LEVEL SERIALIZABLE` nas duas, uma delas recebe `could not serialize access…` com o código `40001` (A3). A outra saída é travar as linhas lidas (`FOR UPDATE`), que aqui existem; se a regra contasse linhas ainda por inserir, seria uma linha de contador ou uma restrição (A4).
2. Leitura torta (*read skew*): o relatório leu cada conta em um momento diferente. O snapshot resolve, porque o relatório inteiro lê a mesma foto (§3).
3. Falta o laço de nova tentativa: quando não consegue garantir a ordem, o banco cancela uma transação (ou, em bancos que travam, faz uma esperar e às vezes cancela por impasse), e a aplicação precisa refazê-la. Cuidados: refazer a transação inteira, desde a primeira leitura; poucas tentativas, com espera curta e sorteada; reagir só ao erro de serialização ou de impasse; e não disparar nada fora do banco (e-mail, chamada a outro serviço) dentro da transação que pode ser refeita (§5; o laço em pseudocódigo, A5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Descubra o nível de isolamento padrão do banco do seu projeto-espinha (ou da loja do aluno). Escreva o nome **e** o que ele significa naquele banco, pela documentação oficial.
2. Ache no seu projeto uma regra que vale para um **conjunto** de linhas ("no máximo 10 pedidos por horário de retirada", "pelo menos um administrador por loja"). Ela corre risco de *write skew*? Atenção ao "no máximo 10 pedidos": o 11º pedido é uma linha que ainda não existe, então travar as linhas lidas (`FOR UPDATE`) não adianta. Escolha uma saída: uma linha de contador por horário que toda transação trava, o nível serializável ou uma restrição no banco.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um roteiro com **duas sessões de banco abertas ao mesmo tempo** que reproduza o caso do plantão no seu banco. Rode no padrão e no serializável. Antes de rodar, escreva o que você espera ver; depois, compare.

## Frase-resumo

> **Cada nível de isolamento bloqueia algumas anomalias e deixa outras passar. Saiba o que o seu padrão deixa passar e suba só onde a regra pede.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Isolamento | o quanto uma transação enxerga das outras que rodam ao mesmo tempo |
| Serializável | o resultado é o mesmo de rodar as transações uma de cada vez |
| Read committed | nunca lê dado ainda não confirmado; é o padrão do Postgres |
| Snapshot (*snapshot isolation*) | a transação lê o banco como uma foto tirada no começo dela; no Postgres, chama-se *repeatable read* |
| Leitura torta (*read skew*) | ler partes de um conjunto em momentos diferentes e ver um total que nunca existiu |
| Atualização perdida (*lost update*) | duas escritas sobre a mesma leitura; uma apaga a outra |
| *Write skew* | duas transações leem a mesma situação e escrevem em linhas diferentes, quebrando juntas uma regra do conjunto |
| Laço de nova tentativa | código que refaz a transação inteira quando o banco a cancela por conflito; poucas tentativas, só para erro de serialização ou impasse |
| Erro de serialização | aviso do banco de que não conseguiu garantir o resultado serializável e cancelou a transação (no Postgres, código `40001`) |
| Impasse (*deadlock*) | duas transações esperando uma pela outra; o banco cancela uma delas |
| Leitura suja (*dirty read*) | ler um dado que outra transação gravou mas ainda não confirmou (e que pode desaparecer num cancelamento); o read committed já impede |
| Linha de contador | linha criada só para ser travada ou atualizada por todas as transações de um mesmo conjunto (ex.: `reservados` por horário), para transformar uma regra de conjunto numa disputa por uma linha |
