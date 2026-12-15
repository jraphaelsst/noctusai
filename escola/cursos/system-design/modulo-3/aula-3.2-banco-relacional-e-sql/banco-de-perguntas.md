# Banco de perguntas — Aula 3.2 — Banco relacional e SQL

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- tabela, linha, coluna com tipo → §2
- chave primária, chave estrangeira → §2
- cardinalidade 1:N e N:N; tabela do meio → §2, A1
- SQL declarativo; JOIN → §2, §3
- restrições (`NOT NULL`, `UNIQUE`, `CHECK`, chave estrangeira); esquema → §3
- tipo da coluna como regra; identificador como texto em forma canônica → §3
- migração → §4
- modelo de documento (alternativa) → §4
- ponto flutuante, centavos em inteiro, decimal (`numeric`) → §5
- normalização (nome da ideia "cada dado num lugar só") → A1
- `GROUP BY`, `COUNT`, `ORDER BY`, `LIMIT` → A1

**2. Números e contas**
- 0,1 + 0,2 = 0,30000000000000004 → §5
- R$ 10,99 → 1099 centavos; decimal = 1099 com escala 2 → §5, A2
- float64 e int64: 8 bytes cada → §5
- teto do inteiro de 32 bits em centavos (R$ 21.474.836,47) → A2; aula 1.1 §5
- `numeric(12,2)`: maior valor → A2
- divisão em parcelas sem perder centavo → A2

**3. Como fazer**
- abrir um banco SQLite, `.tables`, `.schema`, `PRAGMA foreign_keys` → A1
- escrever `CREATE TABLE` com chaves e restrições → A1
- ler a mensagem de erro de uma restrição → A1
- consulta com JOIN (1:N e N:N) e com `GROUP BY` → §3, A1
- normalizar telefone/CPF/CEP na entrada, num lugar só → §3
- revisar o esquema da IA (três erros) → §7
- criar decimal a partir de texto → §5, A2

**4. Julgamento**
- quando tabelas e relações são a escolha certa → §3
- o que se paga (esquema rígido, JOIN, migração, espalhar por várias máquinas) → §4
- quando um documento serve melhor → §4
- regra no banco × regra no código → §3, §7
- cópia de propósito (fato do passado) × cópia por preguiça → aula 3.1 §3, A1
- centavos × decimal; definir a regra de arredondamento → §5, A2

**5. Crenças erradas (e o caso que refuta)**
- "CPF é número" → CPF que começa com zero perde o zero (§3)
- "float tem precisão de sobra para dinheiro" → 0,1 + 0,2; um milhão de somas (§5, teste 3)
- "decimal é texto" → é inteiro + escala (§5, A2)
- "float economiza espaço" → os dois ocupam 8 bytes (§5)
- "validar no código basta" → outro código escreve no banco sem passar por ele (§3, §7)
- "copiar o nome economiza JOIN sem custo" → o restaurante muda de nome (§1, §2)
- "o banco sempre recusa o tipo errado" → SQLite sem `STRICT` aceita (A1)
- "arredondar é detalhe" → índice da Bolsa de Vancouver, 1982–83 (A2)

**6. Casos reais**
- tela "meus pedidos" de um app de delivery como o iFood (ilustrativo) → §3
- índice da Bolsa de Vancouver, truncado de 1982 a 1983 → A2
- contador de 32 bits do YouTube, 2014 → aula 1.1 §5 (base do teto em centavos de A2)

**7. Ligações**
- vem de: aula 3.1 (fonte da verdade, preço no pedido), aula 1.1 §5 (todo número tem tamanho)
- vai para: 3.3 (transação), 3.4 (índice; `UNIQUE` cria um), 3.5 (JOIN como correção do N+1), módulo 8 (documento)
- confunde-se com: chave primária × chave estrangeira; 1:N × N:N; decimal × texto; restrição × validação no código

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar tabela, chave primária e chave estrangeira, e por que cada dado mora num lugar só (§2)
- **O2** diferenciar 1:N de N:N e modelar o N:N com a tabela do meio (§2, A1)
- **O3** escrever e ler SQL simples: `CREATE TABLE` com restrições, JOIN e `GROUP BY` (§3, A1)
- **O4** decidir onde uma regra mora e ler a mensagem do banco quando ela é violada (§3, §7, A1)
- **O5** escolher o tipo e a forma canônica de um identificador (§3)
- **O6** calcular com dinheiro sem erro: centavos, limites, divisão e arredondamento (§5, A2)
- **O7** decidir entre relacional, cópia de propósito e documento (§3, §4; aula 3.1 §3)
- **O8** criticar um esquema gerado pela IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Num app de cursos, a tabela `matriculas` guarda `curso_id` e não o título do curso. Explique o que se ganha com isso no dia em que o título do curso for corrigido.
- *Gabarito:* o título mora numa linha só, na tabela de cursos. Corrigido lá, todas as matrículas passam a mostrar o título novo no próximo JOIN. A chave estrangeira ainda impede matrícula num curso que não existe.
- *Erro típico:* "ganha espaço em disco". O ganho principal é ter uma fonte só para o título, não o espaço.

**P2 · O2 · diferenciar · → §2, A1**
No mesmo app: cada curso tem **um** professor responsável, e um professor é responsável por vários cursos; um aluno faz vários cursos, e cada curso tem vários alunos, com data de matrícula e nota. Diga a cardinalidade de cada ligação e onde ficam a data e a nota.
- *Gabarito:* professor → cursos é 1:N: `cursos.professor_id` aponta para `professores.id`. Aluno ↔ curso é N:N: pede a tabela do meio `matriculas (aluno_id, curso_id, data, nota)`. Data e nota são da matrícula, não do aluno nem do curso.
- *Erro típico:* pôr `curso_id` dentro da tabela de alunos. Isso só permite um curso por aluno.

**P3 · O3 · achar · → A1**
A IA criou o banco SQLite do seu exercício. Como você vê a definição real da tabela `pedidos`, e como confirma que a checagem de chave estrangeira está ligada?
- *Gabarito:* `sqlite3 arquivo.db`, depois `.schema pedidos` mostra o `CREATE TABLE` com as regras. `PRAGMA foreign_keys;` responde `1` (ligada) ou `0` (desligada); se der 0, rode `PRAGMA foreign_keys = ON;`, que vale para aquela conexão.
- *Erro típico:* confiar no código que a IA mostrou na conversa. O que vale é o que está no arquivo do banco; e a checagem vem desligada por padrão.

**P4 · O3 · interpretar · → A1**
A tabela `pedidos` tem 6 linhas com `restaurante_id` = 1, 2, 1, 3, 1, 2 (restaurantes 1 = Cantina, 2 = Sushi, 3 = Grill). Qual é o resultado da consulta com `JOIN restaurantes`, `GROUP BY restaurantes.id`, `COUNT(*) AS qtd_pedidos`, `ORDER BY qtd_pedidos DESC`, `LIMIT 2`?
- *Gabarito:* Cantina 3, Sushi 2. O Grill (1 pedido) fica de fora pelo `LIMIT 2`.
- *Erro típico:* devolver 6 linhas, uma por pedido. O `GROUP BY` junta as linhas do mesmo restaurante numa só.

**P5 · O4 · interpretar · → A1, §3**
No cadastro, o servidor recebe do banco `UNIQUE constraint failed: clientes.email`. O que aconteceu, quem barrou, e o que a tela deve dizer ao usuário?
- *Gabarito:* tentou-se gravar um e-mail que já existe; quem barrou foi a restrição `UNIQUE` do esquema. A tela deve dizer algo como "este e-mail já tem cadastro; quer entrar ou recuperar a senha?", nunca a mensagem crua do banco.
- *Erro típico:* "o banco deu erro, tente de novo". Repetir não muda nada: a regra vai recusar de novo.

**P6 · O4 · decidir · → §3, §7**
A API valida que a quantidade de um item é maior que zero. Outro time escreve uma importação noturna que grava direto no banco, sem passar pela API, e entra uma linha com quantidade 0. Onde a regra deveria morar, e por quê?
- *Gabarito:* no esquema, com `CHECK (quantidade > 0)`. A regra do código protege uma porta (a API); a do banco protege todas, inclusive a importação e o código que ainda não existe. A validação na API continua útil para dar uma mensagem boa ao usuário.
- *Erro típico:* "pedir ao outro time para copiar a validação". Cada código novo teria de lembrar; o banco não esquece.

**P7 · O5 · decidir · → §3**
Você vai guardar o CEP do endereço. Os usuários digitam "01310-100", "01310100" e "1310100" (valores de exemplo). Que tipo e que forma você escolhe, e onde faz a conversão?
- *Gabarito:* texto, sempre na mesma forma, por exemplo os 8 dígitos sem traço: "01310100". A conversão fica num lugar só, na entrada. O terceiro caso mostra o zero perdido de quem tratou o CEP como número.
- *Erro típico:* coluna numérica "porque o CEP só tem dígitos". O zero do começo some, e ninguém faz conta com CEP.

**P8 · O5 · refutar · → §3**
Um colega diz: "CPF é número, então coluna `BIGINT`, que ainda ocupa menos espaço que texto". Responda.
- *Gabarito:* CPF é identificador, não quantidade: ninguém soma CPFs. Como número, o CPF que começa com zero perde o zero, e a forma escrita se perde. Espaço não é o critério; o critério é preservar o identificador numa forma canônica, como texto.
- *Erro típico:* aceitar o argumento do espaço. Economizar bytes não compensa um dado errado.

**P9 · O6 · calcular · → §5**
Um produto custa R$ 1.234,56. Como ele fica guardado em centavos em inteiro? E num decimal de escala 2, quais são as duas partes?
- *Gabarito:* 123456 centavos. No decimal: o inteiro 123456 e a escala 2 (duas casas depois da vírgula).
- *Erro típico:* "o decimal guarda o texto '1234,56'". Ele guarda um inteiro e uma escala, em base dez.

**P10 · O6 · calcular · → A2; aula 1.1 §5**
Um marketplace guarda o total vendido do mês, em centavos, numa coluna de inteiro de 32 bits com sinal. A partir de qual valor em reais a coluna não aguenta mais? O que você muda?
- *Gabarito:* 2.147.483.647 centavos = **R$ 21.474.836,47**. Acima disso, transborda. Muda-se a coluna para 64 bits (`BIGINT` no PostgreSQL) antes de chegar perto, com uma migração.
- *Erro típico:* fazer a conta em reais (R$ 2,1 bilhões), esquecendo que a unidade guardada é o centavo, 100 vezes menor.

**P11 · O6 · calcular · → A2**
Um pedido de R$ 250,00 vai ser pago em 3 parcelas. Calcule as parcelas em centavos de modo que a soma bata.
- *Gabarito:* 25.000 ÷ 3 = 8.333, resto 1. Parcelas: 8.333 + 8.333 + 8.334 = 25.000 (o centavo do resto vai para uma delas, por uma regra escrita, por exemplo a última).
- *Erro típico:* três parcelas de R$ 83,33 = R$ 249,99. Some um centavo, e o caixa não fecha.

**P12 · O6 · refutar · → §5, A2**
Dois colegas defendem o ponto flutuante para dinheiro. Um diz: "o decimal é exato porque guarda o número como texto". O outro: "o float ocupa menos espaço". Responda aos dois.
- *Gabarito:* o decimal guarda um inteiro e uma escala em base dez; por isso é exato, não por ser texto. E o float de 64 bits ocupa os mesmos 8 bytes de um inteiro de 64 bits; o ganho do float é velocidade, e para dinheiro a exatidão vence.
- *Erro típico:* concordar com um dos dois. As duas premissas são falsas.

**P13 · O6 · interpretar · → A2, §5**
No terminal do Python:
```
>>> Decimal(0.1)
Decimal('0.1000000000000000055511151231257827021181583404541015625')
>>> Decimal("0.1")
Decimal('0.1')
```
O que estas duas linhas mostram, e qual forma você usa num sistema de pagamentos?
- *Gabarito:* na primeira, o `0.1` virou ponto flutuante antes de chegar ao decimal, e o decimal guardou o erro do float com todas as casas. Na segunda, o decimal nasce do texto e é exatamente 0,1. Use sempre a forma a partir de texto (ou centavos em inteiro).
- *Erro típico:* "o decimal do Python é impreciso". O decimal é exato; quem errou foi o float usado para criá-lo.

**P14 · O7 · decidir · → aula 3.1 §3; §2**
O cliente muda de endereço. Na tela "meus pedidos", os pedidos antigos devem mostrar o endereço novo ou o endereço para onde cada um foi entregue? Como você modela isso?
- *Gabarito:* o endereço da entrega é um fato do passado: cada pedido guarda uma cópia do endereço daquele momento. O cadastro do cliente continua com o endereço atual, num lugar só. É a cópia de propósito, não por preguiça.
- *Erro típico:* "o pedido aponta para o endereço do cliente, para não duplicar". Aí o pedido de ontem passa a dizer que foi entregue no endereço de hoje.

**P15 · O7 · diferenciar · → §3, §4**
Diferencie quando tabelas e relações são a escolha certa e quando um modelo de documento pode servir melhor. Dê um exemplo de cada.
- *Gabarito:* tabelas: dados ligados entre si, regras garantidas pelo banco e perguntas ainda desconhecidas (pedidos, clientes e restaurantes; "os 10 restaurantes do bairro" amanhã). Documento: a tela lê sempre um bloco inteiro que quase não se liga a nada (por exemplo, as configurações de aparência de um usuário, lidas e gravadas sempre juntas). O módulo 8 aprofunda.
- *Erro típico:* "documento é mais moderno, então é melhor". A escolha segue o formato dos dados e das perguntas.

**P16 · O8 · interpretar · → §7, §3, §5**
A IA entregou:
```sql
CREATE TABLE pedidos (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER,
  telefone_cliente INTEGER,
  total REAL
);
```
Aponte os problemas e a correção de cada um.
- *Gabarito:* (1) `total REAL` é ponto flutuante: trocar por centavos em inteiro (ou decimal). (2) `telefone_cliente INTEGER`: telefone é texto numa forma canônica; e mora na tabela de clientes, não copiado no pedido. (3) `cliente_id` sem `NOT NULL` e sem `REFERENCES clientes(id)`: falta a chave estrangeira e a regra de não ficar vazio.
- *Erro típico:* corrigir só o dinheiro. A IA costuma errar os três: dinheiro, identificador e regra só no código.

**P17 · O6 · interpretar · → §7, A1, A2**
A IA rodou o teste do esquema no SQLite e relatou: "inseri um pedido com `cliente_id = 999`, que não existe, e ele foi aceito; o banco está correto". Na mesma resposta, a função de parcelas devolve `[33.33, 33.33, 33.33]` para R$ 100,00. O que cada resultado diz?
- *Gabarito:* o pedido aceito com um cliente que não existe mostra que a chave estrangeira não foi conferida: no SQLite ela vem desligada, e falta `PRAGMA foreign_keys = ON;` na conexão (o resultado certo era `FOREIGN KEY constraint failed`). As parcelas somam 99,99: um centavo sumiu. A conta deve ser em centavos (10.000 ÷ 3 = 3.333, resto 1), com o resto numa das parcelas: 3.333 + 3.333 + 3.334.
- *Erro típico:* aceitar o "o banco está correto" da IA. Um pedido aceito apontando para o que não existe é a prova de que a regra não está valendo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2 · O3: P3, P4 · O4: P5, P6 · O5: P7, P8 · O6: P9, P10, P11, P12, P13, P17 · O7: P14, P15 · O8: P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** `.schema`, `PRAGMA`, `GROUP BY` e as mensagens de erro estão em A1; teto em centavos, parcelas e `Decimal` de float, em A2; o teto de 32 bits vem da aula 1.1 §5, anterior.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 · calcular 3 · achar 1 · diferenciar 2 · decidir 3 · refutar 2 · interpretar 5. **Total: 17.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 16 perguntas. O roteiro ganhou "Para aprofundar" A1 (SQL por partes, como rodar no SQLite, mensagens de erro das restrições, JOIN de N:N, `GROUP BY`, normalização) e A2 (dinheiro: teto de 32 bits em centavos, `numeric(12,2)`, dividir sem perder centavo, regra de arredondamento, `Decimal` de float, índice de Vancouver). Exercício: o passo 6 pedia uma consulta com contagem por restaurante que nenhuma aula tinha ensinado; agora aponta para A1. Teste da aula mantido, com ponteiros. Narração sem mudança (1.023 palavras).
- **Erro de precisão corrigido (fora da narração):** a narração diz que "um texto não entra" numa coluna de número. Vale para o PostgreSQL, mas não para o SQLite sem `STRICT`, que o exercício usa. A1 e o exercício, passo 4, agora avisam. A frase da narração ficou como está, porque o vídeo fala do PostgreSQL. Se o dono quiser, ela pode virar "no PostgreSQL, um texto não entra" (+3 palavras).
- **Lacunas que ficaram:** os números do índice de Vancouver (início 1.000, cerca de 524 em nov/1983, cerca de 1.098 recalculado) vêm de memória de relatos da imprensa da época. São muito citados; conferidos em 2026-12-15 em duas fontes secundárias que citam a imprensa de 1983 (o *Wall Street Journal* de 8/11/1983 e o *Toronto Star* de 29/11/1983, ambos sem acesso aberto); fontes na ficha.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Nota interna e marca da TELA retiradas. Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§7) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1 e A2); a ponte de A2 que dizia que o "Da prática" vinha "logo a seguir" agora diz que ele já foi visto (§5 vem antes); os ponteiros §7 continuam valendo; nova P17 (interpretar a saída da IA, → §7, A1, A2).
