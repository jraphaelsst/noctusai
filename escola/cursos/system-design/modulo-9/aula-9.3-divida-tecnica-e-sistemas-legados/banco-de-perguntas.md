# Banco de perguntas — Aula 9.3 — Dívida técnica e sistemas legados

> Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 9.3 da `GRADE.md` ("tratar dívida como decisão registrada, não como acidente") e com a ficha do módulo (decisão #38: dívida intencional registrada × apodrecimento; técnicas com nome; biblioteca antes de serviço). Documento interno. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `aula X.Y` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- sistema legado = o que já tem cliente e fatura → §1
- dívida técnica, a metáfora (empréstimo e juros) e a versão original de Cunningham → §2
- dívida intencional registrada × apodrecimento → §2
- os quatro tipos de dívida (deliberada/sem perceber × prudente/imprudente) → A3
- teste de caracterização, costura, estrangulamento → §4, A2, A4
- módulo ou biblioteca antes de serviço → §4
- ponto quente e juros → §6, A1
- execução em paralelo → A4

### 2. Números e contas
- Ariane 5: sete conversões em risco, quatro protegidas, três sem justificativa registrada → §3
- meta de 80% de carga do processador como motivo citado no relatório → A3
- juros por ano ≈ mudanças por ano × horas extras por mudança → A1
- ponto quente = frequência de mudança cruzada com tamanho/complexidade → §6, A1

### 3. Como fazer
- escrever o registro de dívida: atalho, por quê, quando pagar, gatilho → §2
- listar os arquivos que mais mudaram com `git log` e medir o tamanho com `wc -l` → A1
- criar uma costura por parâmetro → A2
- escrever testes de caracterização e conferir que passam contra o código atual → §4, §8, exercício
- estrangular em sete passos, com execução em paralelo e desvio gradual → A4

### 4. Julgamento
- pague a dívida que cobra juros; "feio, mas parado" espera → §6, A1
- escada: testes nas áreas sensíveis → estrangulamento → reescrita só com plano → §6
- estrangular é lento (dois sistemas por um tempo) × reescrever perde regras não documentadas → §5, A4
- serviço só se precisar rodar separado (escala, time, isolamento) → §4

### 5. Crenças erradas (com o que as refuta)
- "dívida técnica é licença para código mal feito" → a metáfora original de Cunningham (§2)
- "legado é lixo a jogar fora" → é o que fatura (§1)
- "o teste deve dizer o comportamento certo" → caracterização fotografa o atual (§4, §8)
- "reescrever do zero é mais rápido" → regras não documentadas; caso Netscape (§5, A4)
- "comece pelo código mais feio" → juros só existem onde o código muda (§6, A1)
- "para reaproveitar, crie um serviço" → módulo ou biblioteca primeiro (§4)
- "uma decisão boa não precisa de registro" → Ariane 5: as três conversões sem justificativa (§3, A3)

### 6. Casos reais
- Ariane 5 (relatório Lions, 1996, seção 2.2) → §3, A3
- sistema central de um banco × app novo (estrangulamento por API) → §1, §4
- Netscape, de 4.0 a 6.0 (Spolsky, 2000) → A4
- biblioteca Scientist, do GitHub (2016), para execução em paralelo → A4

### 7. Ligações
- vem de: registrar atalhos, KISS e YAGNI → aula 0.5 · os quatro sintomas → aula 9.1 §3 · interface com duas implementações → aula 9.1 §5 · premissa de faixa e Ariane → aula 9.2 §4 · feature flag e desvio gradual → aula 7.7 §5
- vai para: extrair um serviço com estrangulamento (9.4)
- confunde-se com: dívida × defeito (a dívida funciona e custa caro para mudar; o defeito não funciona) → §2; caracterização × teste de especificação → §4

### Lacunas que ficaram
- Medidas finas de complexidade (complexidade ciclomática etc.) não são ensinadas; A1 usa número de linhas como aproximação.
- Como convencer a empresa a financiar o pagamento da dívida (o "se a empresa topar" da §6) não é ensinado nesta aula.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a metáfora da dívida técnica na versão precisa e por que o legado vale tanto;
- **O2** diferenciar dívida intencional registrada de apodrecimento, e classificar uma dívida nos quatro tipos;
- **O3** escrever um registro de dívida com gatilho;
- **O4** decidir qual técnica usar (caracterização, costura, estrangulamento, biblioteca antes de serviço);
- **O5** encontrar os pontos quentes no histórico de versões e calcular os juros para priorizar;
- **O6** criticar a reescrita do zero e o teste que "opina".

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique a metáfora da dívida técnica: o que é o empréstimo, o que são os juros, e o que acontece quando não se paga.
- *Gabarito:* o empréstimo é o tempo ganho agora com um atalho; os juros são o custo extra de cada mudança futura naquele código; sem pagar, os juros se acumulam e cada mudança fica mais cara.
- *Erro típico:* "dívida é o tempo que vou gastar para consertar depois". Isso é o principal; os juros são o custo recorrente enquanto não se paga.

**P2 · O1 · refutar · → §2**
Um colega diz: "dívida técnica é normal, até o criador da expressão disse que dá para escrever rápido e mal e arrumar depois". Responda.
- *Gabarito:* na ideia original de Cunningham, a dívida era lançar com o entendimento que se tinha naquele momento e reorganizar o código conforme se aprende. Não era licença para código mal feito.
- *Erro típico:* aceitar a metáfora como permissão para pular qualidade.

**P3 · O2 · diferenciar · → §2, A3**
Classifique nos quatro tipos de dívida: (a) "lançamos só com Pix e pomos cartão quando passarmos de 500 pedidos por dia" (registrado); (b) "não tem teste porque não deu tempo" (ninguém escreveu nada); (c) "depois de um ano em produção, entendemos que pedidos e entregas deviam ser módulos separados". Qual delas é dívida intencional, no sentido da aula?
- *Gabarito:* (a) deliberada e prudente: é a dívida intencional (registrada, com gatilho). (b) deliberada e imprudente, sem registro: vira apodrecimento. (c) sem perceber e prudente: a metáfora original, aprender e reorganizar.
- *Erro típico:* chamar (b) de intencional "porque foi escolhida". Sem registro e sem gatilho, ninguém sabe quando pagar.

**P4 · O3 · decidir · → §2**
O time vai lançar a loja com o frete calculado por uma tabela fixa por estado, sabendo que o certo é cotar com a transportadora. Escreva o registro de dívida.
- *Gabarito:* atalho: frete por tabela fixa por estado. Por quê: lançar em X semanas sem integrar a transportadora. Quando pagar / gatilho: um número ou evento (ex.: quando a diferença entre o frete cobrado e o pago passar de 5% no mês, ou ao chegar a 1.000 pedidos/mês). Onde: arquivo de decisões, marcador no código ou cartão no quadro.
- *Erro típico:* gatilho vago ("quando der tempo"). Sem número ou evento, o registro não manda pagar nunca.

**P5 · O3 · interpretar · → §3, A3**
O relatório do Ariane 5 diz que, de sete conversões em risco, quatro foram protegidas, e que o motivo citado para não proteger todas foi uma meta de 80% de carga do processador. Escreva o registro que faltou e diga o que ele teria mudado.
- *Gabarito:* atalho: três conversões sem proteção; por quê: meta de 80% de carga; premissa: no Ariane 4 os valores ficam bem abaixo de 32.767; gatilho: reconferir ao reusar o software numa trajetória nova. Teria dado a quem reaproveitou o software uma premissa para conferir.
- *Erro típico:* "o erro foi não proteger". Havia um motivo; o erro foi a decisão não estar registrada no código.

**P6 · O4 · diferenciar · → §4**
Qual a diferença entre um teste de caracterização e um teste comum que descreve o comportamento correto? Quando usar cada um?
- *Gabarito:* o de caracterização fotografa o que o sistema faz hoje, mesmo que pareça errado; serve para perceber mudança sem querer antes de mexer num legado. O comum afirma o comportamento certo; serve para código novo ou para fixar uma regra decidida.
- *Erro típico:* "o de caracterização prova que o sistema está certo". Não prova; só avisa quando o comportamento mudou.

**P7 · O4 · decidir · → §4, A2**
A função `calcula_comissao(venda)` busca a meta do vendedor direto no banco lá dentro, e você precisa de testes antes de mexer. Onde você cria a costura, e como fica a função?
- *Gabarito:* passar quem busca a meta como parâmetro, com o padrão de produção: `calcula_comissao(venda, buscador_de_meta=banco_metas)`. O código de produção continua igual; o teste passa um buscador falso com meta fixa. Depois disso, escrevem-se os testes de caracterização.
- *Erro típico:* reescrever a função para "ficar testável" antes de ter testes. Mudança grande sem rede de proteção; a costura por parâmetro é pequena e mecânica.

**P8 · O4 · decidir · → §4, A4**
O banco quer tirar o extrato do sistema central antigo e passar para um serviço novo, sem parar. Descreva os passos.
- *Gabarito:* camada na frente do legado que só repassa; caracterizar o extrato atual; escrever o novo; rodar os dois com a mesma entrada e comparar as respostas (execução em paralelo); desviar uma parte dos pedidos com um interruptor que volta atrás; ir a 100%; repetir com outras funções; desligar o legado quando não receber mais nada.
- *Erro típico:* trocar tudo num dia ("virada"). Sem comparação, as regras não documentadas aparecem como reclamação de cliente.

**P9 · O4 · decidir · → §4**
O cálculo de impostos está preso no legado e o app novo precisa dele. O time quer criar um "serviço de impostos". O que você propõe primeiro, e o que justificaria o serviço?
- *Gabarito:* extrair como módulo ou biblioteca, com testes de caracterização antes. Serviço só se ele precisar rodar separado: escala diferente, time próprio ou isolamento.
- *Erro típico:* serviço como primeiro passo para reaproveitar. Reuso de código não exige rede.

**P10 · O5 · achar · → A1**
Como você descobre, com o histórico de versões, quais arquivos do seu projeto mais mudaram no último ano?
- *Gabarito:* `git log --since="1 year ago" --format=format: --name-only`, contando quantas vezes cada arquivo aparece (`sort | uniq -c | sort -rn`). Depois cruzar com o tamanho (`wc -l`).
- *Erro típico:* olhar só o tamanho dos arquivos. O tamanho sozinho não diz onde a dívida cobra juros.

**P11 · O5 · interpretar · → §6, A1**
Levantamento do último ano: `comissao.py` (48 mudanças, 2.100 linhas), `relatorio_legado.py` (2 mudanças, 4.800 linhas), `checkout.py` (35 mudanças, 300 linhas), `config.py` (60 mudanças, 80 linhas). Por onde começar?
- *Gabarito:* `comissao.py`: muda muito e é grande, então cobra juros quase toda entrega. `relatorio_legado.py` é o maior, mas parado. `config.py` muda muito mas é pequeno e simples.
- *Erro típico:* começar pelo maior arquivo, ou pelo que mais muda sem olhar o tamanho.

**P12 · O5 · calcular · → A1**
O módulo A muda 25 vezes por ano, e cada mudança custa 3 horas a mais por causa da bagunça. O módulo B muda 4 vezes por ano, com 8 horas extras cada. Arrumar cada um custa 40 horas. Calcule os juros anuais e diga qual arrumar primeiro e em quanto tempo ele se paga.
- *Gabarito:* A: 25 × 3 = **75 h/ano**; B: 4 × 8 = **32 h/ano**. Arrumar A primeiro: as 40 h se pagam em pouco mais de meio ano (40 ÷ 75 ≈ 0,53 ano). B levaria mais de um ano (40 ÷ 32 = 1,25).
- *Erro típico:* escolher B "porque cada mudança nele dói mais" (8 h). Os juros dependem também de quantas vezes se muda.

**P13 · O6 · refutar · → §5, A4**
"Esse sistema é tão ruim que é mais rápido reescrever do zero." Responda com um caso.
- *Gabarito:* o legado guarda regras que ninguém documentou, e a reescrita fica meses sem entregar nada novo. A Netscape reescreveu o navegador do zero e passou cerca de três anos entre as versões 4.0 e 6.0. Reescrever só como último degrau e com plano; antes, estrangular aos poucos.
- *Erro típico:* estimar a reescrita pelo que se vê do sistema, sem as regras escondidas.

**P14 · O6 · interpretar · → §4, §8**
A IA gerou o teste de caracterização `assert calcula_frete(peso=0) == 10.0  # frete mínimo`. Rodando contra o código atual, ele falha: a função devolve 0. O que isso diz sobre o teste, e o que você faz?
- *Gabarito:* o teste opinou: afirmou o comportamento que a IA acha certo, não o atual. Para caracterizar, o teste afirma `== 0` (o que o sistema faz hoje). Se frete zero é um defeito, isso vira uma decisão separada, registrada, depois que os testes protegem o resto.
- *Erro típico:* corrigir o código para o teste passar. Aí você mudou o comportamento sem querer, exatamente o que a caracterização devia impedir.

**P15 · O6 · interpretar · → §8**
Você pediu testes de caracterização para `calcula_desconto`. Hoje, para um cliente novo, a função devolve 0. A IA entregou `assert calcula_desconto(cliente_novo, 100) == 10  # pela regra, o certo é 10%`, avisou que o teste falha e sugeriu "reescrever o módulo de descontos do zero, numa arquitetura nova". O que você faz?
- *Gabarito:* o teste opina em vez de fotografar: o esperado é o que a função devolve hoje, 0. Um teste de caracterização que falha no código atual é o sinal do erro (§4). Se o 0 for mesmo um defeito, isso vira uma decisão separada, registrada. E reescrever do zero sem conhecer as regras do legado é o risco da aula: peça costura, caracterização e estrangulamento (A4).
- *Erro típico:* mudar a função para o teste passar. Aí você mudou o comportamento sem querer, que é justamente o que o teste devia impedir.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3 · O3: P4, P5 · O4: P6, P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15.
- **Contagem por tipo:** explicar 1 (P1) · diferenciar 2 (P3, P6) · calcular 1 (P12) · achar 1 (P10) · decidir 4 (P4, P7, P8, P9) · refutar 2 (P2, P13) · interpretar 4 (P5, P11, P14, P15). **Total: 15.**
- **Ponteiros:** §1–§8 e A1–A4 desta aula. Nenhum aponta aula posterior (o mapa cita 9.4 só como ligação, nunca em pergunta).
- **Como fazer ensinado:** achar pontos quentes → A1 (antes só "o histórico de versões mostra"); costura → A2 (antes só a definição); estrangulamento → A4. O exercício (registro de dívida, testes de caracterização que passam sem mudar o código) usa §2, §4 e §7.
- **Todo item do mapa tem seção:** sim, exceto as "Lacunas que ficaram".

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; "Para aprofundar" A1–A4 criado (pontos quentes com `git log` e a conta dos juros; costura por parâmetro com código; quatro tipos de dívida de Fowler, 2009, e o registro que faltou no Ariane com a meta de 80% de carga citada no relatório Lions; estrangulamento em sete passos com execução em paralelo e o caso Netscape). Teste da aula: ponteiros e pergunta 2 (memória) trocada por uma de interpretar (tabela de pontos quentes). Glossário: juros, execução em paralelo. Narração sem mudança (799 palavras). Conteúdo existente conferido: sem erro de precisão; a §3 diz "o processador era apertado", que a A3 agora detalha com o número do relatório.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 3 confirmados (meta de 80% de carga; 7 conversões/4 protegidas; Netscape 4.0 → 6.0, ~3 anos), 0 corrigidos, 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
