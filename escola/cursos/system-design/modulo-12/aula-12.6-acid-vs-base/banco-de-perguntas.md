# Banco de perguntas — Aula 12.6 — ACID vs BASE

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("saber o que cada modelo promete") e com a ficha do módulo ("C" é da aplicação, BASE é postura; o tudo ou nada acaba entre bancos).

**1. Conceitos**
- ACID como lista de promessas, não time → §1
- A (tudo ou nada), C (regra da aplicação; o banco garante só as restrições escritas), I (o nível importa), D (confirmado sobrevive à queda) → §2 · aula 3.3 §3
- as quatro letras valem dentro de um banco → §2, §4
- BASE: basicamente disponível, estado flexível, eventualmente consistente; postura de projeto → §3
- operação comutativa; convergir com mensagem repetida (parcela por cópia) → §4, A3
- moldura de transação; chamada externa fica fora dela → §2, §8, A4
- ACID/BASE ≠ relacional/NoSQL → A5

**2. Números e contas**
- contador "lê o total, soma, grava" perde incrementos (N leituras iguais → N − 1 perdidos) → §4 · aula 12.1 A3
- `synchronous_commit = off`: janela até 3 × `wal_writer_delay` (≈ 600 ms com o padrão); perda = confirmações/s × janela → A2
- junção do contador por parcela: maior valor de cada parcela, total = soma → A3

**3. Como fazer**
- ver o isolamento padrão (`SHOW default_transaction_isolation`) → A1
- ver a durabilidade (`SHOW synchronous_commit`) e relaxá-la só numa transação (`SET LOCAL`) → A1, A2
- ver quais regras são restrição (`\d tabela`: `Indexes`, `Check constraints`, `Foreign-key constraints`) → A1
- transformar regra de código em restrição (`CHECK`, `UNIQUE`, chave estrangeira; exercício) → §2, A1 · aula 12.1 A2
- tirar a chamada externa da transação → §8, A4

**4. Julgamento**
- escolher por operação, não por empresa nem por produto → §4
- ACID: garantias fortes, presas a um banco, custo de coordenação; BASE: escala, complexidade no código → §5
- manter no mesmo banco o que precisa mudar junto, enquanto der (opinião marcada) → §6
- medir antes de trocar de banco "para escalar" → §8

**5. Crenças erradas (e o que as refuta)**
- "ACID e BASE são times rivais" → listas de promessas, convivem no mesmo sistema → §1, §4
- "tem ACID, então as regras do negócio estão garantidas" → só as escritas como restrição → §2
- "tem ACID, então não tem anomalia" → o I padrão não é serializável → §2 · aula 12.2 §2
- "confirmado é para sempre" → o D depende da configuração → §2, A2
- "BASE é um padrão técnico com garantias" → é postura; quase nada é garantido → §3
- "qualquer contador BASE converge" → precisa ser comutativo e contar cada "mais um" uma vez → §4, A3
- "a chamada ao pagamento dentro da transação é desfeita no rollback" → a moldura só cobre o banco → §8, A4
- "NoSQL não tem transação; relacional é sempre forte" → A5
- "para escalar dinheiro, troque de banco" → meça antes → §8

**6. Casos reais**
- contador de curtidas (BASE serve) × transferência (ACID) → §4
- checkout do monólito numa transação × dividido em três serviços → §4, §6
- origem do nome BASE (Fox et al., 1997; Pritchett, 2008) e transações ACID em bancos não relacionais (MongoDB 4.0 e DynamoDB, 2018) → A5

**7. Ligações**
- vem de: 3.3 (transação e as quatro letras), 12.1 (atualização perdida, restrições), 12.2 (níveis), 12.4 (eventual), 12.5 (troca assíncrona perde confirmados), 7.5 (pelo menos uma vez) → §2, §4, A3
- vai para: 12.7 (gravar e avisar outro sistema) e 12.8 (desfazer o checkout pela metade) → §4, §9, A4
- confunde-se com: o "C" do CAP e a consistência das cópias (12.4, 12.5) → §2

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que cada letra do ACID promete e os seus limites (C da aplicação, I não serializável por padrão, D que depende da configuração, tudo só dentro de um banco);
- **O2** explicar o que o BASE promete e diferenciá-lo do ACID e dos outros "C";
- **O3** decidir, operação por operação, se precisa de ACID ou se BASE serve;
- **O4** calcular perdas: o contador que lê e grava o total, e a janela do `synchronous_commit = off`;
- **O5** encontrar no banco o isolamento padrão, a durabilidade configurada e as restrições existentes;
- **O6** criticar código e propostas: chamada externa dentro da transação, contador que não converge, troca de banco "para escalar".

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §2**
Uma transação cria a reserva de um quarto de hotel e baixa a disponibilidade da data. A segunda escrita falha por queda de conexão. Explique, com a letra certa do ACID, o que fica no banco.
- *Gabarito:* nada fica. Pela atomicidade, as duas escritas acontecem inteiras ou são descartadas inteiras; como a segunda falhou antes da confirmação, o banco desfaz a primeira. Não sobra reserva sem baixa de disponibilidade.
- *Erro típico:* "a reserva fica, e a disponibilidade fica errada". Isso só acontece se as duas escritas estiverem em transações separadas (ou em bancos diferentes).

**P2 · O1 · refutar · → §2, A1**
"O e-mail é único no nosso sistema: o cadastro confere com um `SELECT` antes de inserir, e o banco tem ACID." Responda.
- *Gabarito:* o "C" é da aplicação: o banco só garante o que está escrito como restrição. Um `SELECT` antes do `INSERT` é ler, checar e escrever; dois cadastros simultâneos passam (aula 12.1). Com `UNIQUE (email)`, o banco recusa o segundo, venha de onde vier. Para ver se a restrição existe: `\d usuarios`, seção `Indexes`.
- *Erro típico:* "ACID inclui consistência, então a regra vale". A letra fala de regras; quem as escreve é você.

**P3 · O1 · diferenciar · → §2 · aula 12.2 §2**
"Este banco tem ACID" e "esta transação é serializável": qual a diferença?
- *Gabarito:* ter ACID diz que existe isolamento, não qual. O nível padrão dos bancos tradicionais quase nunca é serializável (no Postgres é read committed), e os níveis mais fracos deixam passar anomalias (aula 12.2). Serializável é o degrau mais alto: cada transação roda como se estivesse sozinha.
- *Erro típico:* tratar o "I" como "serializável sempre". "Tem ACID" não quer dizer "não tem anomalia".

**P4 · O2 · diferenciar · → §2 · aula 12.4 §2 · aula 12.5 §2**
Três "C" apareceram no módulo: o do ACID, a consistência das cópias (12.4) e o do CAP (12.5). Diferencie-os em uma linha cada.
- *Gabarito:* C do ACID: as regras do negócio continuam valendo depois da transação (as que estão escritas como restrição). Consistência das cópias: se quem lê numa cópia vê a última escrita (forte, fraca, eventual). C do CAP: a consistência forte (linearizabilidade) das cópias, escolhida durante uma partição. Os dois últimos falam de cópias; o primeiro, de regras.
- *Erro típico:* juntar os três num "o dado está certo". Um banco ACID com réplicas assíncronas cumpre o primeiro e não o segundo.

**P5 · O2 · explicar · → §3**
Explique o "estado flexível" do BASE com um exemplo, e por que ele exige mais do código.
- *Gabarito:* o valor de uma cópia pode mudar sem ninguém escrever, enquanto as cópias se acertam: o contador mostra 1.310 numa cópia e, segundos depois, 1.313, sem nova curtida, porque recebeu as que faltavam. O código precisa lidar com estado intermediário, conflito e nova tentativa, porque o banco quase não garante nada.
- *Erro típico:* "estado flexível é o banco corrigir dado errado". Ninguém corrigiu: a cópia só recebeu escritas que já existiam.

**P6 · O2 · refutar · → §3, A5**
Um colega diz: "BASE é o padrão dos bancos NoSQL, e ACID é o dos relacionais". Responda.
- *Gabarito:* BASE não é um padrão técnico, é uma postura de projeto: aceitar promessas fracas para ganhar disponibilidade e escala. E a fronteira não é relacional × NoSQL: vários bancos não relacionais oferecem transações ACID (MongoDB desde a 4.0, DynamoDB com transações, ambos em 2018), e um Postgres com réplicas assíncronas entrega leituras eventuais nas réplicas. A pergunta é por operação.
- *Erro típico:* escolher o banco pela sigla. O que importa é a configuração e a operação.

**P7 · O3 · decidir · → §4**
Classifique, com o motivo, como "precisa de ACID" ou "BASE serve": (a) o número de visualizações de um vídeo; (b) o "visto por último" de um contato; (c) o estorno de uma compra para o cartão do cliente; (d) a reserva do último horário de uma consulta.
- *Gabarito:* (a) BASE serve, com incremento comutativo; atrasar alguns segundos não prejudica ninguém. (b) BASE serve: um horário um pouco velho não causa dano. (c) ACID: dinheiro sai e entra, ou nada acontece. (d) ACID, com restrição ou escrita condicional: duas pessoas não podem ficar com o mesmo horário.
- *Erro típico:* marcar tudo como ACID "por segurança". Funciona, mas paga coordenação onde não precisa, e o (a) vira gargalo em pico.

**P8 · O4 · calcular · → §4 · aula 12.1 A3**
Um contador de visualizações vale 2.400 em quatro réplicas. Cada réplica recebe uma visualização ao mesmo tempo, lê o total que conhece (2.400), soma um e grava o total de volta. Qual o valor final, quanto se perdeu, e como seria no espírito do BASE?
- *Gabarito:* todas gravam 2.401: valor final **2.401**, **3** visualizações perdidas. No BASE, cada réplica aplica "mais um" (comutativo), contando cada um uma vez só, e as cópias convergem para **2.404**.
- *Erro típico:* responder 2.404 para o código original. Somas feitas sobre a mesma leitura se apagam.

**P9 · O4 · calcular · → A2**
Um sistema confirma 2.500 transações por segundo com `synchronous_commit = off` e o `wal_writer_delay` padrão de 200 ms. No pior caso, quantas transações confirmadas uma queda da máquina pode apagar? O que você faria se metade delas fossem pagamentos?
- *Gabarito:* janela de até 3 × 200 ms = 0,6 s; 2.500 × 0,6 = **1.500** transações. Com pagamentos no meio, deixar `on` como padrão e usar `SET LOCAL synchronous_commit = off` só nas transações que podem perder (curtidas, registros de visita).
- *Erro típico:* usar 200 ms (500 transações). A documentação dá a janela de até três vezes o ajuste.

**P10 · O5 · achar · → A1**
Você entrou num projeto com Postgres. Que três comandos respondem "qual o isolamento padrão?", "confirmado sobrevive a uma queda?" e "quais regras da tabela `pedidos` estão no banco?"
- *Gabarito:* `SHOW default_transaction_isolation;` (espera-se `read committed`); `SHOW synchronous_commit;` (`on` = espera o disco); `\d pedidos` no `psql` (seções `Indexes`, `Check constraints`, `Foreign-key constraints`).
- *Erro típico:* procurar as regras no código do ORM. O que está no código não é restrição do banco; só o que o `\d` mostra é.

**P11 · O5 · interpretar · → §2, A1**
O `\d produtos` mostra:
```
Indexes:
    "produtos_pkey" PRIMARY KEY, btree (id)
    "produtos_sku_key" UNIQUE CONSTRAINT, btree (sku)
Check constraints:
    "preco_positivo" CHECK (preco > 0)
```
O código também confere "estoque nunca negativo" e "toda venda aponta um produto existente". Quais regras o banco garante, e quais dependem só do código?
- *Gabarito:* o banco garante: id único, SKU único e preço positivo. Dependem só do código: estoque nunca negativo (falta `CHECK (estoque >= 0)`) e a venda apontar um produto existente (falta chave estrangeira em `vendas`; ela apareceria no `\d vendas`, em `Foreign-key constraints`). Essas duas podem ser furadas por concorrência ou por outro caminho de escrita.
- *Erro típico:* "o banco é ACID, então as cinco estão garantidas". Só as três que aparecem na saída.

**P12 · O6 · decidir · → §8, A4**
A IA escreveu: `BEGIN; INSERT pedido; chamar gateway (cobra R$ 300); enviar e-mail; UPDATE estoque …; COMMIT;`. O `UPDATE` do estoque falha por uma restrição. O que acontece com cada passo, e o que você pede para mudar?
- *Gabarito:* o banco desfaz o pedido e o estoque, mas o cartão foi cobrado e o e-mail saiu: a moldura só cobre o banco. Além disso, a transação segurou travas durante as chamadas de rede. Pedir: chamadas externas fora da transação; o "gravar e avisar outro sistema" sem perder nem inventar mensagem é o problema da próxima aula.
- *Erro típico:* "o rollback desfaz tudo". Desfaz só o que está dentro do banco.

**P13 · O6 · refutar · → §6, §8**
"A transferência entre contas está lenta; vamos migrar para um banco distribuído BASE para escalar." Responda como alguém que acabou de ver esta aula.
- *Gabarito:* antes de abrir mão do ACID numa operação de dinheiro, meça se o banco atual realmente não aguenta (consulta, índice, máquina). A transferência precisa de tudo ou nada; no BASE, essa garantia vai para o seu código, com estado intermediário e compensação. E manter no mesmo banco o que precisa mudar junto, enquanto der, é a opção mais simples (opinião da aula).
- *Erro típico:* aceitar porque "BASE escala mais". Escala, e manda a complexidade da transferência para o código.

**P14 · O6 · interpretar · → A3**
Um contador de curtidas usa uma parcela por cópia. A cópia X tem `{X: 9, Y: 4, Z: 2}` e a cópia Y tem `{X: 7, Y: 6, Z: 2}`. Qual o estado depois da junção, qual o total, e o que acontece se a mesma junção for aplicada de novo?
- *Gabarito:* maior de cada parcela: `{X: 9, Y: 6, Z: 2}`, total **17**. Aplicar a junção de novo dá o mesmo estado (idempotente), então mensagens repetidas não inflam o total.
- *Erro típico:* somar as parcelas das duas cópias (9+7, 4+6, 2+2 = total 30). Isso contaria duas vezes as curtidas que as duas cópias já tinham em comum.

**P15 · O1 · explicar · → §2, §4, §6**
Por que dividir o checkout em três serviços, cada um com o próprio banco, faz perder a atomicidade que o monólito tinha de graça?
- *Gabarito:* as letras do ACID valem dentro de um banco. No monólito, criar pedido, baixar estoque e registrar pagamento cabem na mesma moldura. Com três bancos, cada um confirma a sua parte sozinho; se o terceiro falhar, os dois primeiros já confirmaram, e nada os desfaz automaticamente. Recuperar o tudo ou nada exige um protocolo que coordene os três (as próximas aulas).
- *Erro típico:* "basta abrir uma transação em cada serviço". Três transações independentes não fazem um tudo ou nada.

**P16 · O4 · interpretar · → §8, A2**
Para "acelerar as curtidas", a IA sugere rodar `ALTER SYSTEM SET synchronous_commit = off;`. O banco confirma, ao todo, 1.500 transações por segundo, entre curtidas e transferências. Com a janela de até ~600 ms da documentação, o que uma queda da máquina pode apagar, e o que você pede no lugar?
- *Gabarito:* o ajuste vale para o servidor inteiro, inclusive as transferências: uma queda pode apagar até 1.500 × 0,6 = **900** transações que o usuário viu como "pronto" (o banco não corrompe, só perde o fim). No lugar: `SET LOCAL synchronous_commit = off;` só dentro da transação das curtidas; as transferências ficam no padrão `on`. E nunca `fsync = off`.
- *Erro típico:* "o banco não corrompe, então tudo bem". Não corromper não é o mesmo que não perder: transferências confirmadas sumiriam.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** ⚠ **precisão corrigida na narração do §4**: "cada cópia recebe mais um converge" estava incompleto; com entrega pelo menos uma vez, a mesma mensagem soma duas vezes. A frase ganhou "desde que cada 'mais um' seja contado uma vez só, mesmo se a mensagem chegar repetida" (828 → 844 palavras); resposta 2 do teste ajustada. Lacunas fechadas na leitura: A1 (onde ver isolamento, durabilidade e restrições no Postgres, o "como fazer" que o §5 e o exercício pedem), A2 (`synchronous_commit = off`: janela, conta e `SET LOCAL` por operação), A3 (contador por parcela, comutativo e idempotente), A4 (chamada externa e rollback), A5 (ACID/BASE ≠ relacional/NoSQL; origem do nome). Glossário + 2 termos; fontes na ficha. Teste mantido, com ponteiros.
- **Lacunas que ficaram:** nenhuma de fato: a origem de BASE (Fox et al., SOSP 1997) e as datas de transações no MongoDB 4.0 e no DynamoDB (2018) foram conferidas em 2026-12-15 (fontes na ficha). 2PC (o "protocolo que coordena os três") só é nomeado aqui; a decisão de rejeitá-lo é das aulas 12.7 e 12.8.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 4 min 10 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 5 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — BASE em 1997, MongoDB 4.0 (2018), DynamoDB (nov. 2018), 3 × `wal_writer_delay`, padrão de 200 ms
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P16 (interpretar a saída da IA, → §8).
