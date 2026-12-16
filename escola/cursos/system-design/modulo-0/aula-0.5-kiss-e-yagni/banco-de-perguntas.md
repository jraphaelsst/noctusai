# Banco de perguntas — Aula 0.5 — Não construa o que você não precisa (KISS e YAGNI)

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro; `→ aula 0.n §m` é aula anterior.

## Mapa do assunto

Comparado com a linha da 0.5 na `GRADE.md` ("reconhecer over-engineering e projetar para a carga
real, não para uma imaginada"), com o DDIA cap. 1 (pp. 8 e 16) e com o texto "Yagni" de Martin
Fowler (2015).

**1. Conceitos**
- KISS (mantenha simples) e YAGNI (você não vai precisar disso) → §2
- capacidade especulativa; o YAGNI não autoriza deixar o código bagunçado → §2
- a régua: falta de engenharia × excesso de engenharia; o ponto certo é a carga real, medida → §2
- a regra da separação: algo que você não controla **e** duas implementações hoje (a falsa conta) → §3
- medir antes de escolher → §4
- registro de decisão (ADR) → §5, A3
- monólito modular antes de microsserviços → §6
- os quatro custos de construir antes (construir, atraso, carregar, consertar) → A4

**2. Números e contas**
- 3.000.000 por dia ÷ 86.400 ≈ 35 gravações/s; × 10 no pico ≈ 350 → §4
- 3.000.000 × 1 MB ≈ 3 TB por dia ≈ 90 TB por mês → §4
- fator de pico: hora mais cheia ÷ hora média; sem dados, 24 ÷ 8 = 3 → A1
- a conta completa com leituras e unidades (1 TB = 1.000.000 MB) → A2

**3. Como fazer**
- fazer a conta de carga (por dia → por segundo → pico; bytes; leituras) → §4, A2
- estimar o fator de pico com e sem dados → A1
- escrever o registro: o que ficou de fora · por quê · quando rever → §5, A3
- pedir à IA a versão mais simples e o que ficou de fora → §8
- achar uma capacidade especulativa no código → A4

**4. Julgamento**
- quando separar uma peça (IO externo + 2 implementações hoje) e quando é aposta → §3
- o peso pode estar onde você não esperava (bytes, não gravações) → §4
- refazer uma parte um dia é aceitável se a decisão foi consciente → §5
- sistema único bem dividido primeiro; mover fronteira num monólito é mover código, em microsserviços é migrar dados → §6
- mesmo quem adivinha certo paga construir, atraso e carregar → A4

**5. Crenças erradas** (com o caso que a refuta)
- "YAGNI é motivo para não refatorar" → Fowler: vale para capacidade especulativa, não para deixar o código difícil de mudar (§2)
- "deixar tudo pronto para o futuro economiza tempo" → os 8 meios de pagamento, com um só em uso (§3, A4)
- "3 milhões por dia é enorme, precisa de banco distribuído" → ≈ 35 gravações/s (§4)
- "a conta das gravações é a única que importa" → o peso estava nos 3 TB por dia (§4)
- "simples é falta de engenharia" → a régua tem dois erros nas pontas (§2)
- "começar com microsserviços evita refazer depois" → as primeiras fronteiras quase sempre estão erradas (§6)
- "a IA escreve as camadas de graça, então não custa" → custo de carregar (§8, A4)

**6. Casos reais**
- o pagamento só com cartão que nasce com 8 meios (simulado) → §3
- o serviço de arquivos com 3 milhões de envios por dia (caso de entrevista) → §4
- o texto "Yagni" de Martin Fowler (2015) e o formato ADR de Michael Nygard (2011) → §2, A3, A4

**7. Ligações**
- vem de: 0.4 (todo ganho tem um custo), 0.3 (medir antes do próximo passo), 0.2 (o banco guarda os dados; o arquivo vai para o armazenamento), 00.1 (a peça só entra com o problema)
- vai para: Módulo 1 (a base: computador e rede), 5.5 (estimativas de guardanapo, fator de pico), 9 (registro de decisões, evolução), 10.5 (portas, Fake e real)
- confunde-se com: YAGNI × não refatorar; simples × fácil; under-engineering × KISS

## Objetivos

Ao final, o aluno consegue…

- **O1** explicar KISS e YAGNI e onde o YAGNI para de valer (refatoração). *(mapa 1, 5)*
- **O2** diferenciar excesso de engenharia, falta de engenharia e capacidade especulativa. *(mapa 1)*
- **O3** calcular gravações por segundo, bytes e fator de pico a partir de dados. *(mapa 2, 3)*
- **O4** decidir quando uma separação em volta de uma peça se justifica hoje. *(mapa 1, 4)*
- **O5** escrever um registro de decisão com um sinal de revisão. *(mapa 3)*
- **O6** decidir entre monólito modular e microsserviços no começo de um produto. *(mapa 4)*
- **O7** criticar uma proposta inflada, da IA ou de um colega. *(mapa 4, 5)*
- **O8** explicar os quatro custos de construir antes e achar uma capacidade especulativa no código. *(mapa 1, 3)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · refutar · → §2** *(teste da aula, pergunta 1)*
Um colega se recusa a quebrar uma função de 300 linhas que todo mundo tem medo de mexer, e justifica: "YAGNI". Ele está usando o princípio certo? Por quê?
- *Gabarito:* não. O YAGNI vale para capacidade especulativa (funcionalidades e estruturas para um futuro imaginado). Refatorar um código confuso que já é usado hoje não é especulação: é manter o código fácil de mudar, e é isso que permite adiar o resto com segurança.
- *Erro típico:* "ele está certo, refatorar é construir algo que não foi pedido". Refatorar não acrescenta capacidade; deixa a que existe fácil de mudar.

**P2 · O3 · calcular · → §4; A2** *(teste da aula, pergunta 2)*
Um sistema vai receber 2 milhões de pedidos por dia. Quantas gravações por segundo isso dá, em média, e o que essa conta diz sobre a escolha do banco?
- *Gabarito:* 2.000.000 ÷ 86.400 ≈ 23 por segundo; com pico de 10×, uns 230. Um banco comum, bem configurado, dá conta: não há motivo, por essa carga, para um banco distribuído.
- *Erro típico:* dividir por 3.600 (horas, não segundos do dia) e achar 555 por segundo, ou esquecer o pico.

**P3 · O4, O5 · decidir · → §3; §5** *(teste da aula, pergunta 3)*
Para a agenda de uma clínica com 3 profissionais, a IA propôs uma interface de "provedor de calendário" com quatro implementações e um barramento de eventos. Pela regra da aula, o que fica, o que sai e o que você escreve sobre o que saiu?
- *Gabarito:* a interface só fica se embrulha algo que você não controla (o calendário externo) **e** já tem duas implementações hoje: a real e uma falsa para os testes. As outras implementações e o barramento saem. Sobre o que saiu, escreva o registro: o que ficou de fora, por quê, e qual sinal faz rever (por exemplo, "uma segunda clínica pedindo outro calendário").
- *Erro típico:* tirar a interface inteira, inclusive a falsa dos testes. A falsa é uma implementação em uso hoje.

**P4 · O1 · explicar · → §2**
Explique por que a aula diz que YAGNI "não é preguiça, é custo".
- *Gabarito:* toda peça a mais é mais uma coisa para entender, testar, operar e consertar, mesmo sem ser usada. Não construir agora não é fugir do trabalho: é não pagar hoje por um futuro que talvez não chegue.
- *Erro típico:* "é para entregar mais rápido". Entregar rápido é um efeito; o motivo é o custo que a peça carrega enquanto existe.

**P5 · O2 · diferenciar · → §2**
Classifique cada caso: (a) um cadastro de clientes com quinze camadas e três padrões de projeto; (b) um sistema inteiro num único arquivo de 4.000 linhas, com consultas ao banco no meio do HTML; (c) uma tabela "moedas" com 30 moedas, numa loja que só vende em real.
- *Gabarito:* (a) excesso de engenharia; (b) falta de engenharia; (c) capacidade especulativa (um tipo de excesso: estrutura para um cenário imaginado).
- *Erro típico:* chamar (b) de "KISS". Simples não é jogar tudo num lugar só; é a solução mais simples que resolve e continua fácil de mudar.

**P6 · O3 · calcular · → A1**
Uma lanchonete recebeu 14.400 pedidos pelo app num dia. Na hora mais cheia foram 1.800. Qual é o fator de pico? Quantos pedidos por segundo chegam nessa hora?
- *Gabarito:* média por hora = 14.400 ÷ 24 = 600; fator = 1.800 ÷ 600 = **3**. Na hora de pico: 1.800 ÷ 3.600 = **0,5 pedido por segundo**.
- *Erro típico:* dividir pelas horas de funcionamento sem dizer; ou comparar o pico com o total do dia (1.800 ÷ 14.400) em vez da média por hora.

**P7 · O3 · calcular · → A2; §4**
Um app recebe 200 mil vídeos curtos por dia, de 25 MB cada. Calcule as gravações por segundo (média e com pico de 10×) e os bytes por dia e por mês. Onde está o peso desse sistema?
- *Gabarito:* gravações: 200.000 ÷ 86.400 ≈ **2,3 por segundo**; pico ≈ **23**. Bytes: 200.000 × 25 MB = 5.000.000 MB = **5 TB por dia**, ≈ **150 TB por mês**. O peso está em guardar e servir os bytes, não no banco.
- *Erro típico:* parar na conta das gravações e concluir que "o sistema é pequeno". As duas contas dizem coisas diferentes.

**P8 · O3 · interpretar · → A1; §4**
Esta é a média de pedidos por hora de um app num dia comum. Qual a média por hora do dia, o fator de pico e o que isso diz sobre o banco?

| Faixa do dia | Pedidos por hora |
|---|---|
| 0h–7h (7 horas) | 50 |
| 7h–11h (4 horas) | 300 |
| 11h–14h (3 horas) | 900 |
| 14h–19h (5 horas) | 300 |
| 19h–24h (5 horas) | 330 |

- *Gabarito:* total = 350 + 1.200 + 2.700 + 1.500 + 1.650 = 7.400 pedidos; média = 7.400 ÷ 24 ≈ **308 por hora**; fator de pico = 900 ÷ 308 ≈ **2,9**. No pico, 900 ÷ 3.600 = 0,25 pedido por segundo: um banco comum sobra.
- *Erro típico:* tirar a média das cinco linhas da tabela sem pesar as horas ((50+300+900+300+330) ÷ 5 = 376). Cada faixa tem uma duração diferente.

**P9 · O5 · decidir · → §5; A3**
Você decidiu não pôr cache no catálogo da loja por enquanto: o catálogo abre em 180 ms com 120 acessos por minuto no pico. Escreva o registro dessa decisão.
- *Gabarito:* "Sem cache no catálogo. Por quê: abre em 180 ms no pico de 120 acessos por minuto; o banco aguenta com folga. Rever quando: o catálogo passar de 500 ms no pico, ou os acessos passarem de 1.000 por minuto." (Os números do sinal são escolha do aluno; o que se cobra é ter o que, o porquê com número e um sinal concreto.)
- *Erro típico:* "rever quando crescer". Sem um sinal medível, ninguém sabe quando a hora chegou.

**P10 · O6 · decidir · → §6**
Três pessoas vão começar um produto novo e ainda não sabem se alguém vai usá-lo. Uma propõe começar com cinco microsserviços "para não ter de separar depois". O que você propõe, e por quê?
- *Gabarito:* um sistema único, bem dividido em módulos (monólito modular). No começo, a prioridade é descobrir se o produto serve; cada hora em infraestrutura distribuída sai do produto. E as primeiras fronteiras quase sempre estão erradas: num sistema único, corrigir é mover código; em microsserviços, é migrar dados entre sistemas.
- *Erro típico:* "microsserviços agora, porque depois é mais caro separar". O mais caro é separar errado cedo.

**P11 · O7 · refutar · → §8; §3; A4**
A IA entregou o cadastro de clientes com interface, fábrica, serviço e repositório, e explicou: "deixei pronto para escalar no futuro; não custa nada, eu já escrevi". Responda.
- *Gabarito:* escrever é só o primeiro custo; as camadas cobram o custo de carregar em toda mudança, e o de consertar se o futuro vier diferente. Para cada camada: ela embrulha algo que você não controla e tem duas implementações hoje? Se não, é aposta: peça a versão mais simples e a lista do que ficou de fora, com o número que faria entrar.
- *Erro típico:* aceitar porque "já está pronto". O código pronto continua custando enquanto existe.

**P12 · O8 · explicar · → A4**
Explique os quatro custos de construir uma capacidade antes da hora, com o exemplo de deixar pronta a exportação de relatórios para cinco formatos quando os clientes só pedem PDF.
- *Gabarito:* construir: o tempo gasto nos quatro formatos que ninguém usa. Atraso: o que deixou de ser entregue nesse tempo. Carregar: toda mudança no relatório precisa passar pelos cinco formatos. Consertar: se um cliente pedir um formato de verdade, as exigências dele podem ser outras, e o que foi feito precisa ser refeito.
- *Erro típico:* citar só o custo de construir. Mesmo que algum formato seja usado um dia, o atraso e o carregar já foram pagos.

**P13 · O4 · diferenciar · → §3**
Compare duas separações: (a) uma interface em volta do envio de SMS, com a implementação real (que chama o fornecedor) e uma falsa usada nos testes; (b) uma interface em volta da função que calcula o desconto, escrita por vocês, com uma única implementação. Qual se justifica hoje, e por quê?
- *Gabarito:* (a) se justifica: o SMS é algo que vocês não controlam e já há duas implementações em uso. (b) não: o desconto é código de vocês, com uma implementação só; a interface é aposta.
- *Erro típico:* justificar (b) "porque um dia o desconto pode mudar". Mudar o código de vocês não precisa de interface; precisa de código fácil de mudar.

**P14 · O8 · achar · → A4**
Você vai fazer o exercício 1 da aula num projeto da empresa. Que sinais procura no código para achar uma capacidade especulativa? Cite três.
- *Gabarito:* código que nenhum caminho chama, ou opção de configuração que ninguém liga; interface com uma única implementação e nenhuma falsa para testes; tabela ou coluna sempre vazia; comentários como "para quando precisarmos" ou "para escalar no futuro".
- *Erro típico:* procurar "código feio" ou "arquivos grandes". Isso é sinal de falta de engenharia, não de capacidade especulativa.

**P15 · O3, O5, O7 · interpretar · → §8; A2; A3**
A IA estimou para o seu app de recibos: "1,2 milhão de recibos por dia ÷ 3.600 ≈ 333 por segundo; com pico de 3 vezes, 1.000 por segundo; recomendo fila e 4 servidores". E escreveu o registro: "Decisão: usar fila. Por quê: escalabilidade." O que está errado?
- *Gabarito:* ela dividiu pelos segundos de uma hora. O dia tem 86.400 s: 1.200.000 ÷ 86.400 ≈ 14 por segundo; com pico de 3 vezes, ≈ 42 por segundo (A2). A recomendação foi feita sobre um número 24 vezes maior. E o registro não traz o número que sustenta a decisão ("escalabilidade" não é número) nem a terceira parte, quando rever (A3).
- *Erro típico:* corrigir só a conta e manter a fila "por garantia". Com o número certo, a fila precisa de um problema medido para entrar.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P1, P4 · O2: P5 · O3: P2, P6, P7, P8, P15 · O4: P3, P13 · O5: P3, P9, P15 · O6: P10 · O7: P11, P15 · O8: P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P6 e P8 usam o fator de pico com dados do A1; P7 a conta de bytes do §4 e do A2; P9 o formato do A3; P12 e P14 os quatro custos e os sinais do A4. O exercício 1 ("ache uma peça construída para o futuro") agora tem o como fazer no A4.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P8 exige pesar as horas de cada faixa; a conta "média por hora = total do dia ÷ 24" está no A1. P9 aceita números de sinal diferentes do gabarito; a forma é o que se cobra.
- **Contagem por tipo:** refutar 2 (P1, P11) · calcular 3 (P2, P6, P7) · decidir 3 (P3, P9, P10) · explicar 2 (P4, P12) · diferenciar 2 (P5, P13) · interpretar 2 (P8, P15) · achar 1 (P14). **Total: 15.**
- **Teste da aula:** P1, P2 e P3.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O8;
  banco com 14 perguntas. Narração sem mudança (776 palavras). Viraram leitura: de onde vem o
  fator de pico (A1; a aula usava "10×" sem dizer como achar o seu), a conta completa com
  leituras e unidades (A2), o registro de decisão com nome e exemplo (A3) e os quatro custos de
  Fowler com os sinais de capacidade especulativa (A4), que o exercício 1 pedia sem a aula
  ensinar. Teste mantido, com ponteiros. Nenhum erro de precisão no conteúdo existente.
- Lacunas que ficaram: tráfego de fundo e a confiança de uma estimativa (aula 5.5); a porta com
  suíte única no Fake e no real (aula 10.5).
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 776 → 1.499 palavras (~4,4 → ~8,6 min).
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P15 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.499 → 1.668 palavras.
