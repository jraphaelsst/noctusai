# Banco de perguntas — Aula 12.2 — Níveis de isolamento

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("escolher o isolamento certo para cada caso") e com a ficha do módulo (o que cada nível deixa passar).

**1. Conceitos**
- isolamento: o que a transação enxerga das outras → §1
- serializável, read committed, snapshot (*repeatable read* no Postgres) → §2
- leitura suja e *read uncommitted* → A1
- leitura torta → §3
- atualização perdida → §3 · aula 12.1 A3
- *write skew* (regra do conjunto, linhas diferentes) → §4
- linhas que ainda não existem; linha de contador → §4, A4
- erro de serialização (`40001`) e impasse (`40P01`) → §5, A3, A5 (glossário)
- laço de nova tentativa → §5, A5

**2. Números e contas**
- o total da leitura torta (soma de momentos diferentes) → §3
- a atualização perdida (soma sobre a mesma leitura) → §3
- chance de esgotar N tentativas ≈ p^N; sinal de disputa alta → A5
- espera curta e sorteada (valores de exemplo 10–50 ms) → §5, A5

**3. Como fazer**
- descobrir o nível padrão (`SHOW default_transaction_isolation`, `@@transaction_isolation`) → A1
- subir o nível só numa transação (`BEGIN ISOLATION LEVEL SERIALIZABLE`) → A1
- reproduzir uma anomalia com duas sessões e ler as mensagens do banco → A3
- escrever o laço de nova tentativa → A5
- transformar regra de conjunto em linha de contador com escrita atômica → A4

**4. Julgamento**
- padrão + escrita atômica/restrição; subir só onde há regra do conjunto (opinião marcada) → §6
- quanto mais alto, mais transações refeitas → §2, §5
- `FOR UPDATE` só serve quando as linhas lidas existem → §4, A4
- efeito externo só depois do commit → §5, A5
- conflito acima de ~30% das tentativas: trocar a técnica, não aumentar tentativas → A5

**5. Crenças erradas (e o que as refuta)**
- "o nome do nível garante o comportamento" → Postgres × MySQL × Oracle → §6, A2
- "snapshot resolve tudo" → o plantão → §4
- "read committed basta, só leio dado confirmado" → a leitura torta → §3
- "ligue serializável no banco inteiro e pronto" → custo em toda transação; nível alto só na transação da regra → §8
- "o laço pode refazer só o último comando / tentar para sempre / pegar qualquer erro" → §5, §8
- "pode mandar o e-mail dentro da transação" → sai duas vezes quando ela é refeita → §5
- "`FOR UPDATE` resolve o 'no máximo 10'" → a 11ª linha não existe → §4, A4

**6. Casos reais**
- comportamentos documentados de Postgres, MySQL/InnoDB e Oracle (docs oficiais; DDIA cap. 7; Berenson et al., 1995) → A2
- carteira com duas contas e plantão médico (simulados, do DDIA) → §3, §4

**7. Ligações**
- vem de: 12.1 (corrida, escrita atômica, restrição, trava), 3.3 (ACID) → §1, A4
- vai para: 12.3 (várias máquinas) → §9; 12.7 (o e-mail que sai duas vezes; escrita dupla) → §5
- confunde-se com: o "C" do ACID → §1; consistência de réplicas (12.4) — não cobrado aqui

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que o isolamento responde e o que cada degrau da escada garante;
- **O2** diferenciar leitura suja, leitura torta, atualização perdida e *write skew* num caso dado;
- **O3** encontrar o nível do seu banco e reproduzir uma anomalia com duas sessões;
- **O4** decidir, por caso, entre ficar no padrão com escrita atômica/restrição, travar, usar linha de contador ou subir para serializável;
- **O5** calcular o efeito de uma anomalia e a chance de o laço esgotar as tentativas;
- **O6** interpretar a saída de duas sessões e as mensagens de erro do banco;
- **O7** criticar um laço de nova tentativa ou uma configuração de isolamento mal feitos.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §1, §2**
Explique com suas palavras por que os bancos não usam o serializável como padrão, se ele é o único que garante "como se cada transação estivesse sozinha".
- *Gabarito:* porque custa caro: para garantir o resultado de uma de cada vez, o banco precisa cancelar ou fazer esperar transações que se cruzam, e a aplicação precisa refazê-las. Os níveis mais fracos deixam passar algumas anomalias em troca de menos cancelamento e espera.
- *Erro típico:* "porque o serializável é mais lento para ler". O custo principal não é a leitura em si, é o cancelamento e a nova tentativa na disputa.

**P2 · O2 · diferenciar · → §3, §4**
Qual a diferença entre a atualização perdida e o *write skew*? Dê um exemplo de cada que não seja a carteira nem o plantão.
- *Gabarito:* na atualização perdida, duas transações leem o **mesmo** valor e escrevem na **mesma** linha; uma apaga a outra (ex.: dois pedidos somando pontos de fidelidade no mesmo cliente). No *write skew*, as duas leem a mesma situação e escrevem em linhas **diferentes**, quebrando juntas uma regra do conjunto (ex.: "uma sala de reunião não pode ter duas reservas no mesmo horário", com cada reserva sendo uma linha nova; ou "pelo menos um administrador por loja", com dois administradores se removendo).
- *Erro típico:* chamar o *write skew* de atualização perdida. Nada foi sobrescrito; cada um mudou a própria linha.

**P3 · O2 · diferenciar · → §2, A1**
Qual a diferença entre a leitura suja e a leitura torta? Qual nível impede cada uma?
- *Gabarito:* leitura suja é ler o que outra transação gravou e **ainda não confirmou** (pode desaparecer num cancelamento); o read committed já impede. Leitura torta é ler dados **confirmados**, só que de momentos diferentes, e montar um total que nunca existiu; o read committed deixa passar e o snapshot impede.
- *Erro típico:* "o read committed impede as duas, porque só lê confirmado". Ler só confirmado não garante ler tudo do mesmo momento.

**P4 · O5 · calcular · → §3**
Um cliente tem R$ 1.200 no investimento e R$ 300 na conta. No read committed, um relatório lê o investimento (1.200); em seguida, um resgate de R$ 400 do investimento para a conta é confirmado; depois o relatório lê a conta. Que total o relatório mostra, qual é o total real e qual nível evitaria o erro?
- *Gabarito:* o relatório lê a conta já com 700: total **R$ 1.900**, contra **R$ 1.500** reais (antes e depois do resgate). Ele "criou" R$ 400. É leitura torta; o snapshot evita, porque o relatório inteiro lê a mesma foto.
- *Erro típico:* responder R$ 1.100 (sumiu dinheiro). Depende da ordem: aqui o dinheiro foi contado duas vezes, porque o relatório leu a origem antes e o destino depois.

**P5 · O3 · achar · → A1**
Você entrou num projeto novo em Postgres e precisa saber, sem perguntar a ninguém, em que nível de isolamento as transações rodam. Que comando roda, e como subiria o nível só na transação "fechar caixa"?
- *Gabarito:* `SHOW default_transaction_isolation;` (padrão do servidor) ou, dentro de uma transação, `SHOW transaction_isolation;`. Para subir só uma: começar essa transação com `BEGIN ISOLATION LEVEL SERIALIZABLE;` (ou `SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;` como primeiro comando), deixando o resto no padrão.
- *Erro típico:* mudar a configuração global do servidor para serializável. Funciona, mas cobra o custo de todas as transações para proteger uma.

**P6 · O6 · interpretar · → A3**
Você rodou o plantão em duas sessões, ambas com `BEGIN ISOLATION LEVEL SERIALIZABLE;`. A sessão 1 deu `COMMIT` normalmente. A sessão 2 mostrou:
```
ERROR:  could not serialize access due to read/write dependencies among transactions
```
O que isso quer dizer, o banco errou, e o que a aplicação deve fazer?
- *Gabarito:* é o serializável funcionando: o banco viu que as duas, juntas, não davam o mesmo resultado de uma de cada vez e cancelou a segunda (código `40001`). Não é defeito. A aplicação refaz a transação inteira: na nova tentativa, a contagem dá 1 e a saída é recusada pela regra.
- *Erro típico:* "o serializável está instável, vamos voltar para o padrão". Voltar é deixar o *write skew* passar de novo.

**P7 · O6 · interpretar · → A2, A3**
Duas sessões no MySQL (InnoDB), no padrão *repeatable read*, leem o mesmo estoque (8), cada uma calcula 8 − 1 no código e grava 7. As duas confirmam sem erro. A mesma sequência no *repeatable read* do Postgres dá erro na segunda. Por quê, se o nome do nível é o mesmo?
- *Gabarito:* o nome é igual, o comportamento não. O *repeatable read* do Postgres é snapshot com detecção de atualização perdida: a segunda escrita na mesma linha recebe `could not serialize access due to concurrent update` (`40001`). O do InnoDB lê de uma foto, mas não detecta essa atualização perdida. Lição: leia a documentação do seu banco e teste.
- *Erro típico:* "um dos dois bancos está com defeito". Os dois estão seguindo a própria documentação.

**P8 · O4 · decidir · → §4, A4**
Uma escola aceita no máximo 30 matrículas por turma, e cada matrícula é uma linha nova. Na abertura das inscrições, a turma passou de 30. O código faz `SELECT count(*) … FOR UPDATE` e, se der menos de 30, insere. Por que não funcionou, e qual saída você escolhe?
- *Gabarito:* `FOR UPDATE` trava as linhas que existem; a 31ª matrícula é uma linha nova, que ninguém travou, então duas transações contam 29 e as duas inserem. Saída: uma linha de contador por turma com escrita atômica na mesma transação do `INSERT` (`UPDATE turmas SET matriculas = matriculas + 1 WHERE id = … AND matriculas < 30`, `UPDATE 0` = cheia), ou a transação em serializável com o laço.
- *Erro típico:* "faltou travar a tabela inteira". Funciona, mas enfileira todas as turmas da escola por causa de uma.

**P9 · O4 · decidir · → §6, aula 12.1 §5**
Para cada caso, diga se fica no padrão (com que ferramenta) ou sobe o nível: (a) baixar o estoque de um produto; (b) um relatório de fim de mês que soma centenas de contas; (c) "cada loja precisa de pelo menos um administrador ativo", com dois administradores podendo se remover ao mesmo tempo.
- *Gabarito:* (a) padrão + escrita atômica com condição (12.1). (b) snapshot (repeatable read no Postgres) só para essa transação, para ler tudo da mesma foto. (c) regra do conjunto com linhas diferentes = *write skew*: serializável nessa transação, com laço, ou travar as linhas dos administradores da loja antes de decidir (elas existem).
- *Erro típico:* subir tudo para serializável. A opinião da aula é ficar no padrão e subir só onde há regra do conjunto.

**P10 · O7 · refutar · → §4**
Um colega diz: "nosso banco roda em snapshot, então não temos anomalias de concorrência". Responda com um caso.
- *Gabarito:* o snapshot impede a leitura torta e, no Postgres, a atualização perdida, mas deixa passar o *write skew*: no plantão, cada médico lê "2 de plantão" na mesma foto e muda a própria linha; nenhuma linha é escrita duas vezes, e o resultado é ninguém de plantão.
- *Erro típico:* responder com a leitura torta. Esse caso o snapshot resolve; o contraexemplo precisa ser um que passa por ele.

**P11 · O7 · refutar · → §5, §8**
A IA entregou este laço: "em qualquer erro, refaça o último `UPDATE`, até dar certo". Aponte os três problemas.
- *Gabarito:* (1) refaz só o último comando, mas a decisão foi tomada sobre leituras que mudaram: tem de refazer a transação inteira, desde a primeira leitura; (2) "até dar certo" pode girar para sempre: poucas tentativas, com espera curta e sorteada; (3) "qualquer erro" repete também erros que não vão sumir (dado inválido, restrição violada): só erro de serialização ou impasse.
- *Erro típico:* apontar só o "para sempre". Refazer só o último comando é o erro que corrompe o dado.

**P12 · O7 · decidir · → §5, A5**
A transação "confirmar matrícula" roda em serializável, com laço, e dentro dela chama o serviço de e-mail para mandar a confirmação. Alguns alunos receberam dois e-mails. Por quê, e o que muda?
- *Gabarito:* a transação foi cancelada por erro de serialização e refeita; o e-mail da primeira tentativa já tinha saído, e o da segunda saiu também. Efeito fora do banco não volta atrás. O envio vai para depois do laço, só quando a transação confirmou (ou, melhor, gravado como pendente na mesma transação, assunto da aula sete deste módulo).
- *Erro típico:* "o serviço de e-mail duplicou". O serviço fez o que foi pedido duas vezes.

**P13 · O5 · calcular · → A5**
Numa transação serializável, cerca de 20% das tentativas são canceladas por conflito. Com 3 tentativas, qual a chance aproximada de o usuário ver "tente de novo"? E se a taxa de conflito fosse 60%, o que você faria?
- *Gabarito:* 0,2 × 0,2 × 0,2 = **0,008**, cerca de 8 em mil (aproximação supondo tentativas independentes). Com 60%: 0,6³ ≈ **0,22**, mais de 1 em 5; aumentar tentativas só empurra o problema. A disputa está alta demais: trocar a técnica, por exemplo uma linha de contador com escrita atômica, ou rever o desenho.
- *Erro típico:* subir para 10 tentativas. Com conflito alto, cada tentativa extra também briga, e a latência cresce sem resolver.

**P14 · O3 · achar · → A3**
Descreva, passo a passo, como provar com duas sessões que o seu banco deixa passar a leitura torta no nível padrão e que o snapshot a impede.
- *Gabarito:* tabela com duas contas (ex.: 300 e 300). Sessão 1: `BEGIN;` (padrão) e lê a conta A. Sessão 2: transfere 100 de B para A e dá `COMMIT`. Sessão 1: lê a conta B (200) e soma 300 + 200 = 500 ≠ 600: leitura torta. Repetir com `BEGIN ISOLATION LEVEL REPEATABLE READ;` na sessão 1: ela lê B = 300 (a foto do começo), total 600.
- *Erro típico:* rodar tudo numa sessão só, um comando depois do outro. Sem duas transações abertas ao mesmo tempo, não há anomalia de isolamento para ver.

**P15 · O7 · interpretar · → §8, A5**
Você pediu à IA o laço de nova tentativa para "sair do plantão" em serializável. Ela devolveu:
```
while True:
    try:
        cur.execute("UPDATE plantao SET de_plantao = false WHERE medico = %s", (m,))
        conn.commit()
        break
    except Exception:
        conn.rollback()
```
Liste o que está errado e diga como fica o laço certo.
- *Gabarito:* (1) tenta para sempre: o certo é poucas tentativas (ex.: 3) e depois "tente de novo em instantes"; (2) captura qualquer erro: só `40001` (serialização) ou `40P01` (impasse) se repetem, o resto é devolvido; (3) refaz só o `UPDATE`: a transação inteira precisa ser refeita, abrindo em serializável, contando quem está de plantão e decidindo de novo, porque a decisão foi tomada sobre dados que mudaram; (4) não há espera curta e sorteada entre as tentativas. E-mail ou aviso, só depois do laço e se confirmou.
- *Erro típico:* trocar só o `while True` por "até 3 vezes". O laço continua repetindo uma escrita sem a leitura que a justificava, e continua engolindo qualquer erro.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; narração sem mudança (859 palavras). Lacunas fechadas na leitura: A1 (descobrir e mudar o nível, leitura suja e *read uncommitted*), A2 (mesmo nome, comportamentos diferentes, com Postgres, MySQL/InnoDB e Oracle), A3 (o plantão em duas sessões e as mensagens `40001`; o exercício pedia isso sem ensinar), A4 (linhas que não existem: contador com escrita atômica), A5 (o laço em pseudocódigo; a conta p^N). Glossário: "leitura suja" e "linha de contador". Teste: a pergunta 2 (memória: "por que passa pelo snapshot") virou interpretar (saída de duas sessões) e foi para o topo; ponteiros em todas.
- **Lacunas que ficaram:** SQL Server e o *read committed snapshot* não entram (comportamento depende da instalação). Restrições de exclusão do Postgres (`EXCLUDE`, para horários sobrepostos) ficam fora; podem entrar se um aluno pedir. A taxa "~30% de conflito" de A5 é regra de bolso nossa, não número de fonte.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 4 min 50 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P15 (interpretar a saída da IA, → §8).
