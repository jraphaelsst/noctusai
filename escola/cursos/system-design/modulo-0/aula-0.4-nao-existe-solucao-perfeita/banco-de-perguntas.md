# Banco de perguntas — Aula 0.4 — Não existe solução perfeita, existe trade-off

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro; `→ aula 0.n §m` é aula anterior.

## Mapa do assunto

Comparado com a linha da 0.4 na `GRADE.md` ("explicar uma escolha técnica dizendo o que se
ganha e o que se perde"), com o DDIA cap. 1 (o caso Twitter), o IEEE 754 e a carta da Amazon
de 2015.

**1. Conceitos**
- trade-off: ganhar uma coisa pagando com outra; a solução perfeita não existe → §2
- a pergunta certa: que problema resolvo e do que abro mão → §2
- trabalhar na leitura × na escrita; fan-out → §3, A1
- a solução híbrida (escrita para quase todos, leitura para as celebridades) → §3
- decisão reversível (mão dupla) × difícil de desfazer (mão única) → §4, A4
- ponto flutuante; decimal exato; centavos inteiros → §5, A2
- hash de senha lento de propósito → §5
- todo padrão de projeto tem desvantagens → §5
- triângulo de ferro; a qualidade no centro → §6
- "melhores para quê?" → §6

**2. Números e contas**
- Twitter 2012: 4.600 tweets/s em média, picos acima de 12.000; 300.000 leituras de feed/s → §3
- proporção ≈ 65 leituras por tweet; fan-out 4.600 × 75 ≈ 345.000 gravações/s; 30 milhões numa conta → A1
- 0,1 + 0,2 = 0,30000000000000004 → §5, A2
- parcelas em centavos com sobra (10.000 ÷ 3 = 3.333 + 3.333 + 3.334) → A2

**3. Como fazer**
- calcular a proporção leitura/escrita e o fan-out → A1
- ver o erro do ponto flutuante no console; criar o decimal a partir de texto → A2
- conferir o tipo de uma coluna (`\d` no `psql`, ou a migração) → A2
- dividir valores em centavos sem perder a sobra → A2
- escrever o cartão de uma escolha → A3
- perguntar "é fácil desfazer?" antes de gastar tempo → §4, A4

**4. Julgamento**
- os números do problema decidem leitura × escrita → §3, A1
- quanto tempo gastar numa decisão (mão dupla × mão única) → §4, A4
- decimal exato (mais lento) × centavos inteiros (cuidado com arredondamento); ponto flutuante serve para animação → §5
- escolher o que cede, em voz alta, em vez de deixar ceder sozinho → §6

**5. Crenças erradas** (com o caso que a refuta)
- "existe o melhor banco / a melhor arquitetura" → as respostas se contradizem porque a pergunta está errada (§1, §2)
- "o jeito 2 do Twitter é o certo para feed" → o Twitter misturou os dois; o mural interno pede o jeito 1 (§3, teste)
- "float serve para dinheiro se arredondar no fim" → 0,1 + 0,2 ≠ 0,3; o erro acumula (§5, A2)
- "usar Decimal resolve" → `Decimal(0.1)` copia o erro do float (A2)
- "dá para travar escopo, prazo e custo" → cede a qualidade (§6)
- "melhores práticas" sem dizer para quê (§6)
- "toda decisão merece a mesma análise" → mão dupla × mão única (§4, A4)

**6. Casos reais**
- o feed do Twitter, números de 2012 (DDIA cap. 1) → §3, A1
- a carta da Amazon aos acionistas de 2015 (decisões de tipo 1 e 2) → A4
- 0,1 + 0,2 no console (IEEE 754) → A2

**7. Ligações**
- vem de: 0.1 (toda peça tem um preço), 0.2 (contador como cópia), 0.3 (cada passo tem custo)
- vai para: 0.5 (o erro oposto: construir sem precisar), 3.2 (tipos e restrições no banco), 4.3 (hash de senha), 5.6 (leitura × escrita), 9 (registro de decisão)
- confunde-se com: "depende" sem dizer do quê; reversível × sem importância

## Objetivos

Ao final, o aluno consegue…

- **O1** explicar o que é um trade-off e trocar "qual é o melhor X?" pela pergunta certa. *(mapa 1, 5)*
- **O2** calcular a proporção leitura/escrita e o fan-out, e decidir entre trabalhar na leitura ou na escrita. *(mapa 2, 3, 4)*
- **O3** decidir quanto tempo gastar numa escolha pela facilidade de desfazê-la. *(mapa 1, 4)*
- **O4** diferenciar os dois caminhos para dinheiro, mostrar o erro do ponto flutuante e encontrar o tipo de uma coluna. *(mapa 2, 3, 5)*
- **O5** explicar o triângulo de ferro e o que cede quando os três vértices travam. *(mapa 1)*
- **O6** escrever e conferir o cartão de uma escolha (ganho, custo, número que a mudaria). *(mapa 3)*
- **O7** criticar uma análise que só traz vantagens, um "depende" sem do quê ou "as melhores práticas". *(mapa 5)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §1; §2**
Explique por que, ao pesquisar "qual o melhor banco de dados?", você encontra respostas que se contradizem, e reescreva a pergunta do jeito que a aula ensina.
- *Gabarito:* cada resposta escolheu um ganho e aceitou um custo diferente, para um problema diferente; nenhuma é "a melhor" em geral. A pergunta certa: qual problema eu estou resolvendo, e do que aceito abrir mão para resolver? Ex.: "preciso de consistência no saldo e aceito pagar com mais latência".
- *Erro típico:* concluir que metade das respostas está errada. A pergunta é que está errada.

**P2 · O2 · calcular · → A1**
O app de notícias de um clube tem 2 publicações por segundo e 20.000 aberturas do feed por segundo. Cada publicação tem, em média, 300 seguidores. Calcule a proporção leitura/escrita e o custo de trabalhar na escrita (gravações por segundo). Que jeito você escolhe?
- *Gabarito:* proporção: 20.000 ÷ 2 = **10.000 leituras por publicação**. Na escrita: 2 × 300 = **600 gravações por segundo**, barato. Trabalhar na escrita: a leitura fica baratíssima e quase todo o tráfego é leitura.
- *Erro típico:* dividir ao contrário (2 ÷ 20.000) e concluir que a escrita domina; ou esquecer de multiplicar pelos seguidores.

**P3 · O2 · decidir · → §3; A1** *(teste da aula, pergunta 1)*
Um mural interno de uma empresa de 200 pessoas: todo mundo posta muito, e quase ninguém abre o mural. Você monta o mural na leitura ou na escrita? Por quê?
- *Gabarito:* na leitura. Aqui a operação mais frequente é postar, e montar na escrita copiaria cada post para todos sem que quase ninguém leia. É o caso contrário ao do Twitter, e os números do problema decidem.
- *Erro típico:* "na escrita, como o Twitter". A escolha do Twitter veio dos números dele.

**P4 · O2 · decidir · → §3; A1**
Num app, quase todos os usuários têm uns 150 seguidores, mas 12 contas têm mais de 8 milhões cada. O app monta o feed na escrita. O que acontece quando uma dessas 12 contas posta, e o que você muda?
- *Gabarito:* um post dela vira mais de 8 milhões de gravações de uma vez. A saída é a do Twitter: na escrita para quase todos, na leitura para essas contas (os posts delas entram no feed na hora em que o seguidor abre).
- *Erro típico:* mudar tudo para a leitura por causa de 12 contas. A mistura resolve a exceção sem encarecer a leitura de todo mundo.

**P5 · O4 · decidir · → §5; §8; A2** *(teste da aula, pergunta 2)*
A IA gerou, no modelo do produto da loja, o campo `preco: float`. O que está errado, e quais são as duas correções possíveis?
- *Gabarito:* ponto flutuante não guarda centavos exatamente, e a soma de preços erra. Correções: um tipo decimal exato, ou guardar o valor em centavos como número inteiro.
- *Erro típico:* "basta arredondar na hora de mostrar". O erro aparece nas somas e comparações antes de mostrar.

**P6 · O4 · interpretar · → A2**
Você rodou isto no console do Python. Explique cada saída e diga qual linha usar com dinheiro.

```
>>> 0.7 + 0.1
0.7999999999999999
>>> Decimal(0.7)
Decimal('0.6999999999999999555910790149937383830547332763671875')
>>> Decimal("0.70") + Decimal("0.10")
Decimal('0.80')
```

- *Gabarito:* a 1ª mostra o ponto flutuante errando: 0,7 e 0,1 não têm representação exata em base 2. A 2ª mostra a armadilha: o decimal criado a partir de um float copia a aproximação. A 3ª é o jeito certo: decimal criado a partir de texto, resultado exato. Com dinheiro, a 3ª (ou centavos inteiros).
- *Erro típico:* achar que a 2ª é a certa "porque usa Decimal". O que importa é de onde o valor veio.

**P7 · O4 · calcular · → A2**
Um cliente vai pagar R$ 250,00 em 3 parcelas, e o sistema guarda centavos inteiros. Quais são as parcelas, em centavos e em reais?
- *Gabarito:* 25.000 ÷ 3 = 8.333, com sobra de 1 centavo. Parcelas: **8.333, 8.333 e 8.334** centavos, ou R$ 83,33 + R$ 83,33 + R$ 83,34 = R$ 250,00.
- *Erro típico:* três parcelas de R$ 83,33 (somam R$ 249,99: some um centavo) ou de R$ 83,34 (cobra um centavo a mais).

**P8 · O4 · diferenciar · → §5**
Qual a diferença entre guardar dinheiro num tipo decimal exato e em centavos inteiros? Diga o que cada um ganha e o que cada um paga.
- *Gabarito:* decimal exato: acerta a conta com casas decimais, mas calcula mais devagar. Centavos inteiros: exato e rápido, mas pede cuidado com arredondamento em divisões e com a conversão na hora de mostrar.
- *Erro típico:* dizer que um deles "não tem custo". Os dois são exatos; o preço de cada um é diferente.

**P9 · O3 · decidir · → §4; A4**
Classifique cada escolha como mão dupla ou mão única e diga quanto tempo ela merece: (a) a biblioteca que desenha os gráficos do painel interno; (b) o banco onde vão morar os pedidos; (c) o formato do número do pedido que vai impresso nas notas e nas mensagens aos clientes; (d) o texto do botão "comprar".
- *Gabarito:* (a) e (d): mão dupla, decida rápido. (b): mão única, faça a conta com calma (trocar exige migrar todos os pedidos). (c): mão única: depois de impresso e enviado, o formato não volta.
- *Erro típico:* tratar (c) como detalhe. Parece pequeno, mas o que sai para fora do sistema não se desfaz.

**P10 · O5 · decidir · → §6** *(teste da aula, pergunta 3)*
Num projeto, alguém fixou escopo, prazo e custo ao mesmo tempo. O que acaba cedendo, e como isso aparece depois?
- *Gabarito:* a qualidade, que fica no centro do triângulo de ferro: testes não escritos, refatoração adiada, código sem revisão. Aparece depois como defeito e retrabalho.
- *Erro típico:* "o time trabalha mais e entrega tudo". Hora extra é custo: se o custo estava travado, o que cede é o que ninguém está olhando.

**P11 · O4 · achar · → A2**
Você quer saber se a coluna `preco` da tabela `produtos`, num PostgreSQL, guarda o valor de forma exata. Onde você olha, e que tipo espera ver?
- *Gabarito:* no arquivo de migração que cria a tabela, ou no `psql` com `\d produtos`, que lista o tipo de cada coluna. Espera ver `numeric` (por exemplo, `numeric(12,2)`), ou um inteiro se o valor está em centavos. `real` ou `double precision` é ponto flutuante: errado para dinheiro.
- *Erro típico:* confiar no nome da coluna ou no valor que aparece na tela ("mostra 19,90, então está certo"). O tipo é que diz se a conta é exata.

**P12 · O6 · interpretar · → A3; §2**
Um colega entregou este cartão. O que falta, e como você completaria?

| Linha | Conteúdo |
|---|---|
| Decisão | servir o feed da loja a partir de um cache |
| O que ganho | o feed abre em 40 ms em vez de 600 ms |
| O que pago | — |
| Por que vale aqui | o feed é aberto muitas vezes por minuto |
| Que número mudaria a escolha | — |
| Fácil de desfazer? | sim |

- *Gabarito:* faltam o custo e o número. Custo: o feed pode mostrar um produto alguns segundos desatualizado, e há o trabalho de manter o cache certo (aula 0.1 §6). Número: por exemplo, "se o feed fosse aberto poucas vezes por hora, ou se o banco respondesse em menos de 50 ms, o cache não pagaria o custo".
- *Erro típico:* aprovar porque "o ganho é enorme". Com o prato do custo vazio, a análise não acabou.

**P13 · O7 · refutar · → §6; §8**
A IA respondeu: "use microsserviços, é a melhor prática de mercado; as vantagens são escalabilidade, independência dos times, tecnologia livre e resiliência". Responda com o que a aula ensinou.
- *Gabarito:* "melhor prática" para quê? Velocidade, consistência, disponibilidade, custo, facilidade de mudar: melhorar uma quase sempre piora outra. A resposta só trouxe vantagens; faltam os custos (mais coisas para operar, chamadas pela rede, dados espalhados) e o número que justificaria a escolha.
- *Erro típico:* contestar uma vantagem da lista e aceitar o resto. O problema é a balança sem o prato do custo.

**P14 · O1 · refutar · → §3**
Um colega diz: "o Twitter montava o feed na escrita, então essa é a arquitetura certa para qualquer feed". Responda com o próprio caso do Twitter.
- *Gabarito:* o Twitter começou na leitura, mudou para a escrita porque lia muito mais do que escrevia, e no fim **misturou** os dois, por causa das contas com milhões de seguidores. A escolha veio dos números dele; com outros números, como os do mural interno, a resposta é outra.
- *Erro típico:* "então o certo é sempre o híbrido". Também é uma resposta de números, não uma regra.

**P15 · O3, O4, O7 · interpretar · → §8; A2; A4**
A IA escreveu, para o seu sistema de passagens de ônibus, `total = 0.0` e `total += poltrona.preco` para cada poltrona. No cartão da escolha "código da reserva com 6 letras", escreveu: "Fácil de desfazer? sim". O código vai impresso no bilhete e no e-mail do passageiro. O que você corrige?
- *Gabarito:* o total é dinheiro somado em ponto flutuante: trocar por decimal criado a partir de texto ou por centavos inteiros (A2). E o código da reserva, impresso em bilhetes e e-mails, não muda depois de emitido: é porta de mão única, merece calma e conta (A4). A linha "fácil de desfazer" está errada.
- *Erro típico:* "nos testes o total deu certo". O erro do ponto flutuante aparece em somas e comparações com centavos; e "é só um campo" ignora onde o código já foi impresso.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P1, P14 · O2: P2, P3, P4 · O3: P9, P15 · O4: P5, P6, P7, P8, P11, P15 · O5: P10 · O6: P12 · O7: P13, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P2 e P4 usam as duas contas e a regra do A1; P6, P7 e P11 o console, as parcelas e o `\d` do A2; P9 as portas do A4; P12 o cartão do A3 e o custo do cache da aula 0.1 §6 (anterior).
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P13 pede custos de microsserviços que a aula não lista; o gabarito aceita qualquer custo plausível, e a parte cobrada é a balança sem custo e o "melhores para quê?" (§6, §8). Os custos de microsserviços em si não são cobrados aqui.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P2, P7) · decidir 5 (P3, P4, P5, P9, P10) · interpretar 3 (P6, P12, P15) · diferenciar 1 (P8) · achar 1 (P11) · refutar 2 (P13, P14). **Total: 15.**
- **Teste da aula:** P3, P5 e P10.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O7;
  banco com 14 perguntas. Narração sem mudança (876 palavras). Viraram leitura: as contas que
  decidem o caso Twitter (A1: proporção ≈ 65 e fan-out ≈ 345 mil gravações/s, do DDIA), o como
  fazer do dinheiro (A2: ver o float errar, criar o decimal a partir de texto, parcelas em
  centavos, conferir o tipo da coluna), o cartão de uma escolha (A3, que dá forma ao "Com a IA")
  e a origem e os dois erros das portas de mão dupla e única (A4). Teste mantido, com ponteiros.
  Saídas do console conferidas rodando no Python 3. Nenhum erro de precisão no conteúdo
  existente.
- Lacunas que ficaram: o hash de senha lento só é citado (aula 4.3); o registro de decisões com
  nome (ADR) fica para a 0.5 (A3) e o Módulo 9.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 876 → 1.684 palavras (~5,0 → ~9,6 min).
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 1 sem fonte (mantidos marcados). Sem fonte (mantido marcado): 4.600 tweets/s de média e ~75 seguidores por tweet (DDIA cap. 1, não aberto). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P15 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.684 → 1.815 palavras.
