# Aula 3.2 — Banco relacional e SQL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~4,7 min de narração (≈ 827 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando tabelas e relações são a escolha certa: dados ligados entre si, regras que o banco precisa garantir e perguntas que ainda não se conhecem; e escolhe o tipo de coluna certo para dinheiro (centavos inteiros ou decimal, nunca ponto flutuante). |
| Pré-requisito | Aula 3.1 |
| Fontes (internas, não narradas) | S3 L03 (bancos relacionais: CRUD, relacionamentos e cardinalidade; insights I1-26, I1-28, I1-46, I1-47) · DDIA cap. 2 (modelo relacional, SQL declarativo, joins, relacional vs documento) · conhecimento de livro-texto: chaves primária e estrangeira, normalização, migrações de esquema · IEEE 754 (0,1 sem representação binária exata) · documentação do PostgreSQL (`numeric`; tipos inteiros de 8 bytes; o tipo `money` depende da configuração de localidade e não guarda a moeda) · Renato Augusto, YouTube `vFBUWtrzz48` [00:01–01:31], [05:01–05:30], [08:31–11:30] (float × dinheiro; centavos inteiros; bibliotecas decimais; precisão × velocidade). Versões precisas ensinadas: decimal é inteiro + escala em base 10, não texto; float64 e int64 têm os mesmos 8 bytes (o ganho do float é velocidade de hardware); construir decimal a partir de texto; arredondamento definido; moeda junto; `numeric` ou centavos `bigint`, nunca `money`; dinheiro em JSON como texto ou centavos |
| Aplicação de referência | pedidos do iFood (cliente, restaurante, itens), real (ver `../../APLICACOES-DE-REFERENCIA.md`). A consulta mostrada é ilustrativa; não afirma nada sobre o banco interno do app. Dinheiro: R$ 10,99 → 1099 centavos, genérico. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo tipo da coluna do dinheiro (ponto flutuante × centavos × decimal, com a versão precisa); o conselho do ORM e do SQLite foi para o exercício. |
| Produção (vídeo) | não produzida |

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

### 3. Exemplo real: os pedidos de um app de delivery (≈ 50 s)

**TELA:** uma consulta SQL aparece linha por linha:

```sql
SELECT pedidos.id, restaurantes.nome, pedidos.total
FROM pedidos
JOIN restaurantes ON restaurantes.id = pedidos.restaurante_id
WHERE pedidos.cliente_id = 42;
```

Ao lado, o resultado: três linhas com número do pedido, nome do restaurante e total (valores de exemplo). Depois, uma tentativa de inserir um pedido com `restaurante_id = 999` desce em direção à tabela e é barrada por um "X", com o rótulo "restaurante 999 não existe". Por fim, uma nova consulta aparece sem esforço ao lado da primeira: "os 10 restaurantes com mais pedidos no bairro".

**NARRAÇÃO:**
Num app de delivery como o iFood, a tela "meus pedidos" precisa de uma pergunta como esta: os pedidos do cliente quarenta e dois, cada um com o nome do restaurante.
E o banco relacional faz mais do que responder. Ele **protege os dados**. Se um defeito no código tentar criar um pedido para um restaurante que não existe, a chave estrangeira recusa. Se a coluna do total exige um número, um texto não entra. Essas regras, guardadas junto com as tabelas, formam o **esquema**.
Por isso, tabelas e relações são a escolha certa quando os dados são **ligados entre si**, quando você precisa de **regras garantidas pelo próprio banco**, e quando ainda não sabe todas as perguntas que vai fazer. Amanhã alguém pede "os dez restaurantes com mais pedidos no bairro". Com tabelas e SQL, é só mais uma consulta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. No prato "o que eu ganho": "cada dado num lugar só", "regras garantidas", "perguntas novas". No prato "o que eu pago": "esquema para manter", "JOIN a cada leitura", "mudança com migração". Ao fundo, apagada, a silhueta de um documento único com todos os dados do pedido dentro, com o rótulo "módulo 8".

**NARRAÇÃO:**
O preço vem junto.
O esquema é rígido de propósito. Para acrescentar um campo, você muda a tabela com uma **migração**, e numa tabela enorme isso exige cuidado.
Juntar muitas tabelas a cada leitura também tem custo. Se a sua tela sempre lê um bloco inteiro de dados que quase não se liga a nada, um modelo de **documento** pode servir melhor. Esse é o assunto do módulo oito.
E quando uma máquina só não aguenta mais, espalhar um banco relacional por várias dá mais trabalho do que em alguns outros tipos de banco. Mas, para a grande maioria dos sistemas, esse dia demora muito a chegar.

### 5. Da prática: o tipo da coluna do dinheiro (≈ 1 min 15 s)

**TELA:** uma conta aparece: "0,1 + 0,2 = 0,30000000000000004", com o último 4 em amarelo. Ao lado, a fração 1/3 virando "0,3333…" sem fim, com o rótulo "assim como 1/3 não cabe em decimal, 0,1 não cabe em binário". Depois, duas saídas lado a lado: "centavos inteiros: R$ 10,99 → 1099"; e "decimal: 1099 com escala 2", com as partes anotadas em cores ("número inteiro" · "casas depois da vírgula"). Embaixo, dois cartões do mesmo tamanho: "ponto flutuante: 8 bytes, rápido" e "inteiro: 8 bytes". Por fim, uma lista de três itens que se marcam um a um: "criar a partir de texto", "regra de arredondamento", "moeda junto do valor"; e um ✗ sobre a etiqueta "tipo money".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o tipo da coluna também protege o dado. E o caso clássico é dinheiro.
Some zero vírgula um com zero vírgula dois num número de **ponto flutuante**, o tipo que as linguagens usam para números quebrados. Não dá zero vírgula três exato: lá na décima sétima casa aparece um quatro. Não é defeito da linguagem. Zero vírgula um não cabe exato em binário, assim como um terço não cabe exato em decimal. Num sistema que soma milhões de pagamentos, esses restos viram diferença no caixa.
Tem duas saídas. A primeira: guardar **centavos em inteiro**. Dez reais e noventa e nove viram mil e noventa e nove. A segunda: o tipo **decimal**, que no PostgreSQL se chama numeric. Ele guarda um número inteiro e quantas casas ficam depois da vírgula, em base dez. Por isso é exato.
E o preço? Não é espaço: um inteiro e um ponto flutuante comuns ocupam os mesmos oito bytes. O ponto flutuante ganha em velocidade, porque o processador faz a conta direto. O decimal é mais lento. Para dinheiro, exatidão vence.
Três cuidados que costumam faltar. Crie o decimal a partir de texto, nunca de um ponto flutuante, que já chega errado. Defina a regra de arredondamento, porque cem reais divididos por três não fecham. E guarde a moeda junto do valor. Evite o tipo money do PostgreSQL, que depende da configuração do servidor; e, na API, mande o valor como texto ou em centavos.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tabelas guardam cada coisa num lugar só, chaves ligam as tabelas, e o SQL deixa você perguntar o que quiser. Use tabelas e relações quando os dados se ligam e as regras precisam ser garantidas.
Na próxima aula: o que fazer quando duas operações precisam dar certo juntas, ou nenhuma delas. As transações.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que a tabela de pedidos guarda o identificador do restaurante, e não o nome dele?
2. Um pedido tem vários pratos e um prato aparece em vários pedidos. Como isso fica em tabelas?
3. Por que uma coluna de preço não deve ser de ponto flutuante, e quais são as duas saídas?

<details><summary>Respostas</summary>

1. Para o nome morar num lugar só: se ele mudar, muda numa linha. E a chave estrangeira impede um pedido de apontar para um restaurante que não existe.
2. Com uma tabela no meio (itens do pedido), que liga pedido e prato e guarda a quantidade: uma relação de muitos para muitos.
3. Porque 0,1 não cabe exato em binário e os restos se acumulam nas somas. Saídas: centavos em inteiro (R$ 10,99 → 1099) ou tipo decimal (`numeric` no PostgreSQL), criado a partir de texto, com regra de arredondamento e a moeda guardada junto.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Modele os pedidos de um app de delivery (ou de outro app que você usa).

1. No papel, liste as **tabelas**, as colunas principais de cada uma, a **chave primária** e as **chaves estrangeiras**.
2. Ao lado de cada ligação, escreva a **cardinalidade**: um para muitos ou muitos para muitos.
3. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para transformar o seu modelo em comandos SQL para **SQLite** e escrever duas consultas: "os pedidos de um cliente, com o nome do restaurante" e "os restaurantes com mais pedidos".
4. Revise o que a IA escreveu: algum nome está repetido em duas tabelas? Toda ligação tem chave estrangeira? Se você tiver como rodar, tente inserir um pedido para um restaurante que não existe e veja o banco recusar. Atenção: no SQLite, a checagem de chave estrangeira vem desligada e precisa do comando `PRAGMA foreign_keys = ON;`. Se a IA não mencionou isso, pergunte por quê.
5. **Dinheiro:** confira o tipo que a IA deu à coluna do total. Se for ponto flutuante (`REAL`, `FLOAT`), troque por centavos em inteiro e explique a troca com as suas palavras. Na linguagem que você usa, rode `0.1 + 0.2` e veja o resultado.
6. Uma dica de quem trabalha com isso: frameworks geram o SQL por você (o ORM), mas é em SQL que uma consulta lenta é investigada. Escreva as duas consultas do passo 3 à mão antes de comparar com as da IA. O SQLite, que fica num único arquivo, basta para isso.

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
| Ponto flutuante (*float*) | tipo para números quebrados, rápido e aproximado; 0,1 não cabe exato |
| Decimal (`numeric`) | número guardado como inteiro mais uma escala em base dez; exato, mais lento |
| Centavos em inteiro | guardar dinheiro como número inteiro de centavos (R$ 10,99 → 1099) |
| ORM | camada do framework que transforma tabelas em objetos do código e gera o SQL por baixo |
