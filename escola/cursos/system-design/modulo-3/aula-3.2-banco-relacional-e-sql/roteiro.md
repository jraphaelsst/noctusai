# Aula 3.2 — Banco relacional e SQL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~12,2 min de narração (≈ 2131 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando tabelas e relações são a escolha certa: dados ligados entre si, regras que o banco precisa garantir e perguntas que ainda não se conhecem; e escolhe o tipo de coluna certo para dinheiro (centavos inteiros ou decimal, nunca ponto flutuante). Declara restrições (`NOT NULL`, `UNIQUE`, `CHECK`) e guarda identificadores (CPF, telefone) como texto numa forma canônica. |
| Pré-requisito | Aula 3.1 |
| Fontes (internas, não narradas) | S3 L03 (bancos relacionais: CRUD, relacionamentos e cardinalidade; insights I1-26, I1-28, I1-46, I1-47) · DDIA cap. 2 (modelo relacional, SQL declarativo, joins, relacional vs documento) · conhecimento de livro-texto: chaves primária e estrangeira, normalização, migrações de esquema · IEEE 754 (0,1 sem representação binária exata) · documentação do PostgreSQL (`numeric`; tipos inteiros de 8 bytes; o tipo `money` depende da configuração de localidade e não guarda a moeda) · E1, vídeo `E1:V35` [00:01–01:31], [05:01–05:30], [08:31–11:30] (float × dinheiro; centavos inteiros; bibliotecas decimais; precisão × velocidade). Versões precisas ensinadas: decimal é inteiro + escala em base 10, não texto; float64 e int64 têm os mesmos 8 bytes (o ganho do float é velocidade de hardware); construir decimal a partir de texto; arredondamento definido; moeda junto; `numeric` ou centavos `bigint`, nunca `money`; dinheiro em JSON como texto ou centavos · documentação do PostgreSQL (restrições `NOT NULL`, `UNIQUE`, `CHECK`) · ITU-T E.164 (telefone com código do país) · E1, caixa de ferramentas (privada): tipos de identificador (vídeo de primitivos [07:30–12:31]) · checagem de fatos 2026-12-15: SQLite: tabelas STRICT desde a 3.37.0 (2021-11-27), https://www.sqlite.org/stricttables.html (lido 2026-12-15) · Bolsa de Vancouver: índice começou em 1.000 em jan./1982, truncado na 3ª casa, corrigido no fim de semana de 25–28/11/1983 de 524,811 para 1.098,892, https://en.wikipedia.org/wiki/Vancouver_Stock_Exchange (lido 2026-12-15; cita *WSJ* 8/11/1983 e *Toronto Star* 29/11/1983, sem acesso aberto) e R. W. Floyd (1985), citando o *Toronto Star*: "fell short by 574.081 points from the 1098.892", https://www.saildart.org/A112.TEX[106,RWF]1 (lido 2026-12-15) |
| Aplicação de referência | pedidos do iFood (cliente, restaurante, itens), real (ver `../../APLICACOES-DE-REFERENCIA.md`). A consulta mostrada é ilustrativa; não afirma nada sobre o banco interno do app. Dinheiro: R$ 10,99 → 1099 centavos, genérico. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (16 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo tipo da coluna do dinheiro (ponto flutuante × centavos × decimal, com a versão precisa); o conselho do ORM e do SQLite foi para o exercício. · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): restrições no esquema (`NOT NULL`, `UNIQUE`, `CHECK`) valem para todo código; identificadores (CPF, CEP, telefone) como texto numa forma canônica, convertidos num lugar só; bloco novo "Com a IA" (float no dinheiro, identificador como número, regra só no código); teste reescrito com cenários (cópia do nome × fato do passado, telefone duplicado, soma em float) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1 (SQL por partes: `CREATE TABLE` com restrições, mensagens de erro, JOIN de muitos para muitos, `GROUP BY`; SQLite com `PRAGMA` e `STRICT`; normalização) e A2 (dinheiro: limite de 32 bits em centavos, `numeric(p,s)`, dividir sem perder centavo, regra de arredondamento, `Decimal` de float, índice de Vancouver 1982–83); correção de precisão: "um texto não entra" vale para o PostgreSQL, não para o SQLite sem `STRICT` (exercício avisado); 3 termos no glossário; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um pedido de delivery na tela: cliente "Ana", restaurante "Cantina Exemplo", itens "2 × pizza" e "1 × refrigerante". O pedido vira uma planilha única; novas linhas de pedidos entram e a coluna "restaurante" se enche de "Cantina Exemplo" repetido. As repetições ganham um contorno amarelo, uma de cada vez.

**NARRAÇÃO:**
Um pedido de delivery parece uma coisa só. Mas olhe de perto: tem um cliente, um restaurante e vários pratos, cada um com quantidade e preço.
Se você guardar tudo isso numa planilha só, o nome do restaurante se repete em cada linha de cada pedido. E no dia em que o restaurante mudar de nome, você vai ter que caçar todas as cópias.
O banco relacional nasceu para resolver exatamente isso.

### 2. O conceito: tabelas, chaves e relações (≈ 1 min 10 s)

**TELA:** a planilha se desmonta em quatro tabelas: clientes, restaurantes, pedidos e itens_do_pedido, todas presas à peça Banco de dados. Cada tabela mostra suas colunas e duas ou três linhas. A coluna id de cada tabela ganha um ícone de chave (chave primária). Setas saem de pedidos.cliente_id para clientes.id e de pedidos.restaurante_id para restaurantes.id (chaves estrangeiras), com o rótulo "1 → N". Por fim, a tabela pratos entra, e itens_do_pedido aparece no meio, ligando pedidos e pratos, com o rótulo "N ↔ N" e a coluna quantidade.

**NARRAÇÃO:**
Num banco relacional, os dados ficam em **tabelas**. Cada tabela guarda um tipo de coisa: clientes, restaurantes, pedidos. Cada linha é um registro, e cada coluna é um atributo, com um tipo definido, como texto, número ou data.
Toda linha tem uma **chave primária**, um identificador único. O cliente quarenta e dois é sempre o cliente quarenta e dois.
E as tabelas se ligam por **chaves estrangeiras**. O pedido não copia o nome do restaurante: ele guarda só o identificador do restaurante. O nome mora num lugar só. Mudou o nome? Muda numa linha, e todos os pedidos já mostram o certo.
Essas ligações têm uma **cardinalidade**. Um cliente faz muitos pedidos: é uma relação de um para muitos. Um pedido tem vários pratos, e o mesmo prato aparece em vários pedidos: é de muitos para muitos. Esse caso pede uma tabela no meio, a de itens do pedido, que liga os dois e guarda a quantidade.
Para perguntar coisas ao banco, você usa **SQL**. E o SQL tem uma característica importante: ele é **declarativo**. Você diz **o que** quer, por exemplo "os pedidos da Ana, com o nome do restaurante", e o próprio banco decide **como** buscar. Juntar duas tabelas pela chave tem nome: **JOIN**.

### 3. Exemplo real: os pedidos de um app de delivery (≈ 1 min 30 s)

**TELA:** uma consulta SQL aparece linha por linha:

```sql
SELECT pedidos.id, restaurantes.nome, pedidos.total
FROM pedidos
JOIN restaurantes ON restaurantes.id = pedidos.restaurante_id
WHERE pedidos.cliente_id = 42;
```

Ao lado, o resultado: três linhas com número do pedido, nome do restaurante e total (valores de exemplo). Depois, uma tentativa de inserir um pedido com `restaurante_id = 999` desce em direção à tabela e é barrada por um "X", com o rótulo "restaurante 999 não existe". Em seguida, três regras aparecem presas às colunas: `NOT NULL` em "pedidos.cliente_id", `UNIQUE` em "clientes.email" e `CHECK (quantidade > 0)` em "itens_do_pedido.quantidade". Depois, a coluna "clientes.telefone" recebe três escritas diferentes do mesmo número ("11987654321", "(11) 98765-4321", "+55 11 98765-4321", valores de exemplo), que passam por um funil com o rótulo "normalizar na entrada" e saem como uma só: "+5511987654321". Ao lado, um CPF inventado começando com zero, "012…", vira número e perde o zero (✗). Por fim, uma nova consulta aparece sem esforço ao lado da primeira: "os 10 restaurantes com mais pedidos no bairro".

**NARRAÇÃO:**
Num app de delivery como o iFood, a tela "meus pedidos" precisa de uma pergunta como esta: os pedidos do cliente quarenta e dois, cada um com o nome do restaurante.
E o banco relacional faz mais do que responder. Ele **protege os dados**. Se um defeito no código tentar criar um pedido para um restaurante que não existe, a chave estrangeira recusa. Se a coluna do total exige um número, um texto não entra. Dá para declarar mais: esta coluna nunca fica vazia; este e-mail só existe uma vez; esta quantidade é maior que zero. São as **restrições**. Essas regras, guardadas junto com as tabelas, formam o **esquema**. E elas valem para qualquer código que escreva no banco, inclusive o que ainda nem existe.
O tipo da coluna também é uma regra. CPF, CEP e telefone parecem números, mas não são: ninguém soma CPFs, e um CPF que começa com zero perde o zero se for guardado como número. Guarde como texto, sempre na mesma forma, por exemplo o telefone com o código do país na frente. E faça essa conversão num lugar só do código, na entrada. Senão, o mesmo cliente aparece duas vezes, com o telefone escrito de dois jeitos.
Por isso, tabelas e relações são a escolha certa quando os dados são **ligados entre si**, quando você precisa de **regras garantidas pelo próprio banco**, e quando ainda não sabe todas as perguntas que vai fazer. Amanhã alguém pede "os dez restaurantes com mais pedidos no bairro". Com tabelas e SQL, é só mais uma consulta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. No prato "o que eu ganho": "cada dado num lugar só", "regras garantidas", "perguntas novas". No prato "o que eu pago": "esquema para manter", "JOIN a cada leitura", "mudança com migração". Ao fundo, apagada, a silhueta de um documento único com todos os dados do pedido dentro, com o rótulo "módulo 8".

**NARRAÇÃO:**
O preço vem junto.
O esquema é rígido de propósito. Para acrescentar um campo, você muda a tabela com uma **migração**, e numa tabela enorme isso exige cuidado.
Juntar muitas tabelas a cada leitura também tem custo. Se a sua tela sempre lê um bloco inteiro de dados que quase não se liga a nada, um modelo de **documento** pode servir melhor. Esse é o assunto do módulo oito.
E quando uma máquina só não aguenta mais, espalhar um banco relacional por várias dá mais trabalho do que em alguns outros tipos de banco. Mas, para a grande maioria dos sistemas, esse dia demora muito a chegar.

### 5. Da prática: o tipo da coluna do dinheiro (≈ 1 min 25 s)

**TELA:** uma conta aparece: "0,1 + 0,2 = 0,30000000000000004", com o último 4 em amarelo. Ao lado, a fração 1/3 virando "0,3333…" sem fim, com o rótulo "assim como 1/3 não cabe em decimal, 0,1 não cabe em binário". Depois, duas saídas lado a lado: "centavos inteiros: R$ 10,99 → 1099"; e "decimal: 1099 com escala 2", com as partes anotadas em cores ("número inteiro" · "casas depois da vírgula"). Embaixo, dois cartões do mesmo tamanho: "ponto flutuante: 8 bytes, rápido" e "inteiro: 8 bytes". Por fim, uma lista de três itens que se marcam um a um: "criar a partir de texto", "regra de arredondamento", "moeda junto do valor"; e um ✗ sobre a etiqueta "tipo money".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o tipo da coluna também protege o dado. E o caso clássico é dinheiro.
Some zero vírgula um com zero vírgula dois num número de **ponto flutuante**, o tipo que as linguagens usam para números quebrados. Não dá zero vírgula três exato: lá na décima sétima casa aparece um quatro. Não é defeito da linguagem. Zero vírgula um não cabe exato em binário, assim como um terço não cabe exato em decimal. Num sistema que soma milhões de pagamentos, esses restos viram diferença no caixa.
Tem duas saídas. A primeira: guardar **centavos em inteiro**. Dez reais e noventa e nove viram mil e noventa e nove. A segunda: o tipo **decimal**, que no PostgreSQL se chama numeric. Ele guarda um número inteiro e quantas casas ficam depois da vírgula, em base dez. Por isso é exato.
E o preço? Não é espaço: um inteiro e um ponto flutuante comuns ocupam os mesmos oito bytes. O ponto flutuante ganha em velocidade, porque o processador faz a conta direto. O decimal é mais lento. Para dinheiro, exatidão vence.
Três cuidados que costumam faltar. Crie o decimal a partir de texto, nunca de um ponto flutuante, que já chega errado. Defina a regra de arredondamento, porque cem reais divididos por três não fecham. E guarde a moeda junto do valor. Evite o tipo money do PostgreSQL, que depende da configuração do servidor; e, na API, mande o valor como texto ou em centavos.

### 6. Aprofundando (≈ 5 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Dois cartões: "A1 · o SQL da aula, por partes, rodando no SQLite" e "A2 · dinheiro: as contas".

**NARRAÇÃO:**
Até aqui, o básico: tabelas, chaves, relações e as regras que o banco garante. Agora, vamos aprofundar em duas partes. Primeiro, o SQL da aula, por partes, rodando de verdade num banco que cabe num arquivo. Depois, as contas do dinheiro.

#### A1 — O SQL da aula, por partes, e como rodar no SQLite

**TELA:** um terminal. `sqlite3 delivery.db` abre o arquivo; `.tables` lista as tabelas; `.schema pedidos` mostra a criação da tabela, com as regras. Depois, `PRAGMA foreign_keys = ON;` em destaque, com o rótulo "no SQLite vem desligada · vale para esta conexão", e `PRAGMA foreign_keys;` respondendo `1` (ligada) ou `0` (desligada).

**NARRAÇÃO:**
O **SQLite** é um banco que mora num único arquivo e não precisa de servidor. Bom para treinar.
No terminal, "sqlite3 delivery ponto db" abre o arquivo, ou cria, se ele não existe. Dentro dele, "ponto tables" lista as tabelas. E "ponto schema pedidos" mostra como a tabela de pedidos foi criada de verdade, com as regras.
Um cuidado logo ao abrir. No SQLite, a checagem de chave estrangeira vem **desligada**. Rode o comando da tela, "pragma foreign keys igual a on", para ligar. E ele vale só para aquela conexão: cada vez que você abre o banco, liga de novo. Para conferir, o mesmo comando sem o "igual a on" responde um, se está ligada, e zero, se não está.

**TELA:** a criação das duas tabelas, com cada regra acendendo conforme a narração:

```sql
CREATE TABLE clientes (
  id       INTEGER PRIMARY KEY,
  nome     TEXT NOT NULL,
  email    TEXT NOT NULL UNIQUE,
  telefone TEXT NOT NULL            -- texto, na forma canônica: '+5511987654321'
) STRICT;

CREATE TABLE pedidos (
  id             INTEGER PRIMARY KEY,
  cliente_id     INTEGER NOT NULL REFERENCES clientes(id),
  restaurante_id INTEGER NOT NULL REFERENCES restaurantes(id),
  total_centavos INTEGER NOT NULL CHECK (total_centavos >= 0)
) STRICT;
```

Ao lado de `STRICT`, dois cartões: "SQLite sem STRICT: texto entra numa coluna INTEGER ✗" e "SQLite 3.37 (2021)+ com STRICT, e PostgreSQL sempre: o tipo é conferido ✓".

**NARRAÇÃO:**
Agora, criar as tabelas com as regras da aula. Na tela, a tabela de clientes: nome que nunca fica vazio, e-mail único, e telefone como texto, na forma com o código do país. E a tabela de pedidos, com duas chaves estrangeiras e um total em centavos que nunca é negativo.
A palavra "references" declara a chave estrangeira: esta coluna aponta para o identificador de outra tabela.
E o "strict" no fim é do SQLite, da versão três ponto trinta e sete, de 2021, em diante. Sem ele, o SQLite **aceita** um texto numa coluna de número inteiro. No PostgreSQL, o tipo é sempre conferido, e o texto não entra.

**TELA:** quatro mensagens de erro do SQLite, cada uma com a regra que disparou:
- `FOREIGN KEY constraint failed` → "apontou para o que não existe"
- `UNIQUE constraint failed: clientes.email` → "o e-mail já existe"
- `NOT NULL constraint failed: pedidos.cliente_id` → "faltou o valor"
- `CHECK constraint failed: ...` → "a condição deu falso"

**NARRAÇÃO:**
Quando uma regra é violada, o banco recusa e diz qual. No SQLite, as mensagens têm esta cara. Chave estrangeira falhou: apontou para o que não existe. Único falhou, no e-mail dos clientes: o e-mail já existe. Não nulo falhou: faltou o valor. E checagem falhou: a condição deu falso.
Ler a mensagem é saber qual regra o código tentou quebrar.

**TELA:** a consulta dos itens de um pedido, com a tabela do meio desenhada entre "pedidos" e "pratos":

```sql
SELECT pratos.nome, itens_do_pedido.quantidade
FROM itens_do_pedido
JOIN pratos ON pratos.id = itens_do_pedido.prato_id
WHERE itens_do_pedido.pedido_id = 7;
```

**NARRAÇÃO:**
A relação de muitos para muitos, entre pedidos e pratos, passa pela tabela do meio, os itens do pedido. Ela tem um lado para cada tabela. Para listar os pratos do pedido sete, você parte dos itens, filtra pelo pedido sete e junta com os pratos para pegar o nome. Se quisesse também os dados do pedido, seria um segundo JOIN, do outro lado. São dois JOINs, um de cada lado da tabela do meio.

**TELA:** a consulta "os restaurantes com mais pedidos", com as quatro peças novas numeradas:

```sql
SELECT restaurantes.nome, COUNT(*) AS qtd_pedidos
FROM pedidos
JOIN restaurantes ON restaurantes.id = pedidos.restaurante_id
GROUP BY restaurantes.id
ORDER BY qtd_pedidos DESC
LIMIT 10;
```

Depois, a ordem de leitura em setas: "de onde vêm as linhas → como se agrupam → o que se conta → em que ordem → quantas".

**NARRAÇÃO:**
E a pergunta "os restaurantes com mais pedidos" usa quatro peças novas.
"Group by" junta as linhas do mesmo restaurante num grupo. "Count" conta as linhas de cada grupo. "Order by", com "desc", ordena do maior para o menor. E "limit dez" fica com os dez primeiros.
Leia sempre nessa ordem: de onde vêm as linhas, como se agrupam, o que se conta, em que ordem, e quantas.

**TELA:** as tabelas da aula ligadas por chaves, com o rótulo "**normalização**: cada dado num lugar só". Num canto, o preço e o endereço "daquele momento" copiados para dentro do pedido, com o rótulo "exceção consciente (aula 3.1 §3)".

**NARRAÇÃO:**
Por fim, o nome da ideia central da aula. Guardar cada dado num lugar só, ligado por chaves, chama-se **normalização**. A cópia de propósito, como o preço ou o endereço daquele momento, que você viu na aula 3.1, é a exceção consciente.

#### A2 — Dinheiro: as contas

**TELA:** uma ponte: "dinheiro = centavos num inteiro, ou tipo decimal exato · por que não ponto flutuante: o 'Da prática', que você acabou de ver". Depois, o cartão "o tamanho do inteiro": "32 bits com sinal: até 2.147.483.647 (aula 1.1 §5) → em centavos: R$ 21.474.836,47". Ao lado, o faturamento do mês de uma loja média passa da linha. Selo: "dinheiro em centavos nasce com 64 bits: `BIGINT` no PostgreSQL; no SQLite, `INTEGER` já vai até 64 bits".

**NARRAÇÃO:**
Agora, o dinheiro. Ele se guarda em centavos, num número inteiro, ou num tipo decimal exato. O porquê, e por que não usar o número quebrado comum, você viu no "Da prática". Aqui ficam as contas.
Primeira: **o tamanho do inteiro**. A aula 1.1 mostrou que um inteiro de trinta e dois bits, com sinal, vai até pouco mais de dois bilhões. Em centavos, isso dá uns vinte e um milhões de reais. Parece muito para um pedido. Mas o faturamento do mês de uma loja média passa disso. Coluna de dinheiro em centavos nasce com sessenta e quatro bits.

**TELA:** o cartão "a precisão do decimal": "`numeric(12,2)` = até 12 dígitos no total, 2 depois da vírgula · maior valor: 9.999.999.999,99 · R$ 10,99 por dentro = inteiro 1099, escala 2 (não é texto)".

**NARRAÇÃO:**
Segunda: **a precisão do decimal**. No PostgreSQL, o decimal se escreve com dois números. "Numeric doze, dois" quer dizer: até doze dígitos no total, dois depois da vírgula. O maior valor fica pouco abaixo de dez bilhões. E, por dentro, dez reais e noventa e nove é o inteiro mil e noventa e nove, com escala dois. Não é texto.

**TELA:** o cartão "dividir sem perder centavo": "R$ 100,00 em 3 parcelas → 10.000 ÷ 3 = 3.333, resto 1". Três parcelas de 3.333 somam 9.999, e um centavo some com um ✗. Depois, "3.333 + 3.333 + 3.334 = 10.000" ✓, com a regra: "a soma das partes tem de dar o total".

**NARRAÇÃO:**
Terceira: **dividir sem perder centavo**. Cem reais em três parcelas. Dez mil centavos divididos por três dá três mil trezentos e trinta e três, com resto um. Se cada parcela for três mil trezentos e trinta e três, a soma dá nove mil novecentos e noventa e nove. Sumiu um centavo.
A regra: calcule em centavos, e o resto vai para uma das parcelas. Duas de três mil trezentos e trinta e três, e uma de três mil trezentos e trinta e quatro. **A soma das partes tem de dar o total.**

**TELA:** o cartão "qual arredondamento": "meio para cima: 2,5 → 3 (o da escola)" e "meio para o par: 2,5 → 2 · 3,5 → 4 (padrão de várias linguagens)", com `round(2.5)` → `2` em Python. Selo: "errado é não escolher".

**NARRAÇÃO:**
Quarta: **qual arredondamento**. "Meio para cima", dois e meio vira três, é o da escola. "Meio para o par", dois e meio vira dois e três e meio vira quatro, é o padrão de várias linguagens. Em Python, arredondar dois e meio dá dois.
Nenhum dos dois é errado. Errado é não escolher, e deixar cada parte do código arredondar de um jeito.

**TELA:** dois comandos em Python. `Decimal(0.1)` → `0.1000000000000000055511151231257827021181583404541015625` ✗. `Decimal("0.1")` → `0.1` ✓.

**NARRAÇÃO:**
Quinta: **o decimal criado de ponto flutuante já nasce errado**. Ponto flutuante é o tipo comum de número quebrado das linguagens. Em Python, se você cria o decimal a partir de zero vírgula um escrito como número, aparece um monte de casas depois. É que o zero vírgula um virou ponto flutuante antes de chegar ao decimal. Criado a partir do texto "zero vírgula um", ele é exato.

**TELA:** uma linha do tempo da Bolsa de Vancouver: "jan/1982: índice começa em 1.000" → milhares de atualizações por dia, cada uma com um corte pequeno para baixo ("truncado na 3ª casa") → "nov/1983: índice ≈ 524 · recalculado direito ≈ 1.098". Nota: "fechamento de sexta, 25/11/1983: 524,811 → corrigido: 1.098,892 (relatos da imprensa da época)".

**NARRAÇÃO:**
E um caso real de arredondamento sem regra. Em janeiro de 1982, a Bolsa de Vancouver lançou um índice que começou em mil. A cada atualização, o valor era **truncado**, ou seja, cortado na terceira casa, em vez de arredondado.
Cortes pequenos, milhares de vezes por dia, sempre para baixo. Em novembro de 1983, o índice marcava cerca de quinhentos e vinte e quatro. O valor recalculado direito era cerca de mil e noventa e oito.
Por quase dois anos, o índice mostrou um número errado. E a causa era só a falta de uma regra de arredondamento.


### 7. Com a IA (≈ 1 min 5 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Transforme este modelo em tabelas, com chaves e restrições: clientes, restaurantes, pedidos e pratos de um app de delivery." O esquema devolvido rola na tela, e três itens de um cartão "confira" se acendem um de cada vez, cada um com a linha do esquema que o dispara: "`total REAL` ✗", "`telefone INTEGER` ✗", "`cliente_id INTEGER`, sem `NOT NULL` nem `REFERENCES` ✗".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. A IA escreve um esquema inteiro em segundos. Peça o modelo com chaves e restrições, e revise três coisas que ela costuma errar.
O tipo do dinheiro: se aparecer ponto flutuante, troque, como no "Da prática".
O tipo dos identificadores: telefone e CPF como número perdem zeros e formatos.
E onde a regra mora: é comum a IA validar só no código e esquecer a restrição no banco. A regra do código protege uma porta; a do banco protege todas.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Crie essas tabelas no SQLite e escreva a função que divide um pedido de R$ 100,00 em 3 parcelas." Dois trechos devolvidos ganham ✗ um de cada vez: o terminal sem `PRAGMA foreign_keys = ON;` e uma inserção com `cliente_id = 999` aceita sem erro; e a função `[round(100/3, 2)] * 3` → "33,33 + 33,33 + 33,33 = 99,99". Depois, a correção pedida: "3.333 + 3.333 + 3.334 = 10.000" ✓, e `Decimal("0.1")`, de texto, ao lado de `Decimal(0.1)` ✗.

**NARRAÇÃO:**
Agora, aprofundando. Peça para rodar as tabelas no SQLite e para dividir cem reais em três parcelas. Duas coisas para conferir.
No SQLite, veja se ela ligou a checagem de chave estrangeira. Se não ligou, um pedido para um cliente que não existe entra sem erro, e o teste passa enganado.
Na divisão, ela arredonda cada parcela e a soma dá noventa e nove e noventa e nove. Peça a conta em centavos, com o resto numa das parcelas, a regra de arredondamento escolhida, e o decimal criado a partir de texto.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tabelas guardam cada coisa num lugar só, chaves ligam as tabelas, e o SQL deixa você perguntar o que quiser. Use tabelas e relações quando os dados se ligam e as regras precisam ser garantidas.
Na próxima aula: o que fazer quando duas operações precisam dar certo juntas, ou nenhuma delas. As transações.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega quer guardar o nome do restaurante dentro de cada pedido "para economizar um JOIN". O restaurante muda de nome. O que acontece na tela "meus pedidos"? Existe algum caso em que guardar a cópia é a escolha certa? *(→ §2; aula 3.1 §3)*
2. A base mostra o mesmo cliente duas vezes: uma com o telefone "11987654321", outra com "+55 (11) 98765-4321" (valores de exemplo). Qual é a causa, e onde se corrige? *(→ §3)*
3. Um relatório soma um milhão de pagamentos de R$ 0,10 guardados em ponto flutuante, e o total não bate com o extrato do banco. Por quê? Qual tipo de coluna você usaria, e que três cuidados vêm junto? *(→ §5)*

<details><summary>Respostas</summary>

1. Os pedidos antigos continuam com o nome velho, e alguém precisa caçar todas as cópias. Com a chave estrangeira, o nome mora num lugar só e muda numa linha. A exceção é quando o pedido precisa registrar o nome **daquele momento**, como o preço na aula 3.1: aí a cópia é um fato do passado, guardada de propósito. (§2; aula 3.1 §3)
2. O telefone entra sem forma canônica: cada tela grava do seu jeito. Corrige-se guardando como texto numa forma só (com o código do país) e convertendo num lugar só, na entrada; uma restrição `UNIQUE` sobre a forma canônica impede o duplicado. (§3)
3. Porque 0,1 não cabe exato em binário e os restos se acumulam nas somas. Saídas: centavos em inteiro (R$ 10,99 → 1099) ou tipo decimal (`numeric` no PostgreSQL). Cuidados: criar o decimal a partir de texto, definir a regra de arredondamento e guardar a moeda junto. (§5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

Modele os pedidos de um app de delivery (ou de outro app que você usa).

1. No papel, liste as **tabelas**, as colunas principais de cada uma, a **chave primária** e as **chaves estrangeiras**.
2. Ao lado de cada ligação, escreva a **cardinalidade**: um para muitos ou muitos para muitos.
3. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para transformar o seu modelo em comandos SQL para **SQLite** e escrever duas consultas: "os pedidos de um cliente, com o nome do restaurante" e "os restaurantes com mais pedidos".
4. Revise o que a IA escreveu: algum nome está repetido em duas tabelas? Toda ligação tem chave estrangeira? Se você tiver como rodar, tente inserir um pedido para um restaurante que não existe e veja o banco recusar. Atenção: no SQLite, a checagem de chave estrangeira vem desligada e precisa do comando `PRAGMA foreign_keys = ON;`. Se a IA não mencionou isso, pergunte por quê. No SQLite, peça também tabelas `STRICT`: sem elas, ele aceita texto numa coluna de número ("Aprofundando", A1).
5. **Dinheiro e identificadores:** confira o tipo que a IA deu à coluna do total. Se for ponto flutuante (`REAL`, `FLOAT`), troque por centavos em inteiro e explique a troca com as suas palavras. Na linguagem que você usa, rode `0.1 + 0.2` e veja o resultado. Confira também o telefone do cliente: é texto, numa forma só? Há uma restrição `UNIQUE` no e-mail?
6. Uma dica de quem trabalha com isso: frameworks geram o SQL por você (o ORM), mas é em SQL que uma consulta lenta é investigada. Escreva as duas consultas do passo 3 à mão antes de comparar com as da IA (o `JOIN` e o `GROUP BY` estão explicados no "Aprofundando", A1). O SQLite, que fica num único arquivo, basta para isso.

## Frase-resumo

> **Tabelas guardam cada coisa num lugar só, chaves ligam as tabelas, SQL pergunta o que você quiser. Use quando os dados se ligam e as regras precisam ser garantidas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Tabela | conjunto de linhas do mesmo tipo de coisa, com colunas de tipo definido |
| Chave primária | identificador único de cada linha |
| Chave estrangeira | coluna que aponta para a chave primária de outra tabela; o banco recusa ligação para o que não existe |
| Cardinalidade | quantos de um lado se ligam a quantos do outro (um para muitos, muitos para muitos) |
| SQL | a linguagem para criar, consultar e alterar dados num banco relacional |
| Declarativo | você diz o que quer; o banco decide como buscar |
| JOIN | juntar linhas de duas tabelas pela chave que as liga |
| Esquema | a estrutura das tabelas e as regras que o banco garante (tipos, chaves, restrições) |
| Migração | mudança controlada no esquema de um banco que já tem dados |
| Restrição (*constraint*) | regra declarada no esquema que o banco recusa violar: `NOT NULL` (nunca vazio), `UNIQUE` (sem repetidos), `CHECK` (condição sobre o valor), chave estrangeira |
| Forma canônica | a única forma em que um identificador é guardado (ex.: telefone com o código do país, só dígitos); convertida na entrada, num lugar só |
| Ponto flutuante (*float*) | tipo para números quebrados, rápido e aproximado; 0,1 não cabe exato |
| Decimal (`numeric`) | número guardado como inteiro mais uma escala em base dez; exato, mais lento |
| Centavos em inteiro | guardar dinheiro como número inteiro de centavos (R$ 10,99 → 1099) |
| ORM | camada do framework que transforma tabelas em objetos do código e gera o SQL por baixo |
| `GROUP BY` | junta as linhas que têm o mesmo valor numa coluna, para contar ou somar por grupo |
| Tabela `STRICT` (SQLite) | tabela do SQLite que recusa valor do tipo errado na coluna; sem ela, o SQLite aceita texto numa coluna de número |
| Arredondamento "meio para o par" | regra que arredonda o 5 para o dígito par mais próximo (2,5 → 2; 3,5 → 4); evita que os arredondamentos puxem sempre para cima |
