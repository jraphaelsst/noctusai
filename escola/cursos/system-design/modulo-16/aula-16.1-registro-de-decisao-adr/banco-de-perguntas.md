# Banco de perguntas — Aula 16.1 — Registro de decisão (ADR)

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula. Por ser a penúltima aula do curso, o banco pode cobrar qualquer aula anterior; cada ponteiro externo foi aberto e conferido.

## Mapa do assunto

Comparado com a linha 16.1 da `GRADE.md` ("contexto, opções passadas pelas perguntas fixas, o que se abre mão, dívida, premissa, gatilho, resumo de três linhas") e com a ficha do Módulo 16.

**1. Conceitos**
- ADR: um documento curto por decisão, guardado junto do código → §2, A2
- campos: título, status, contexto, opções, decisão, consequências (ganho, o que se abre mão, dívida) → §2, §3
- premissa e gatilho de revisão (os dois campos do curso) → §2, §3, A3
- status e imutabilidade: proposta, aceita, substituída (e obsoleta, no formato de Nygard) → §2, A2
- perguntas fixas do arquiteto → §4, A4
- efeito Lindy como desempate → §4
- triângulo de ferro; dívida registrada × apodrecimento → §5; aula 9.3 §2
- resumo de três linhas para quem decide → §7, A5
- falha de modo comum (a reserva com o mesmo programa) → §1, A1; aula 7.2 §4

**2. Números e contas**
- o gatilho é um número com limite e janela ("p95 > 300 ms por 7 dias seguidos") → §3, A3
- aviso antes do limite (ex.: 80%) para número que só cresce → A3
- custo por mês (fatura; anual ÷ 12) e horas de incidente somadas no trimestre → §7, A5
- Ariane 5: ≈ 37 s o desvio, ≈ 39–40 s a quebra; 7 conversões, 4 protegidas, 3 não; 16 bits com sinal até 32.767; reserva parou 72 ms antes; função de alinhamento ativa ≈ 50 s após o início do modo de voo → §1, A1; aula 1.1 §5
- custo do hábito: meia hora por ADR → §6

**3. Como fazer**
- escrever o ADR campo por campo, a partir de números → §2, §3
- onde guardar, como numerar, como substituir sem editar, como achar a decisão vigente → A2
- transformar premissa em gatilho vigiável (cinco passos) → A3
- passar as opções pelas cinco perguntas (tabela) → §4, A4
- montar o resumo de três linhas com fonte; o que fazer sem medida → §7, A5
- usar a IA: rascunho com os seus números e ataque à premissa; conferir fonte e gatilho → §9

**4. Julgamento**
- quando um ADR vale (decisão difícil de desfazer) e quando é desperdício → §6
- reescrever do zero é a decisão que mais pede ADR → §5
- ceder qualidade pode ser certo, se registrado → §5
- Lindy só desempata; nunca é o primeiro critério → §4, A4
- retórica convence quem concorda; número medido convence quem discorda → §7
- gatilho de revisão ≠ alarme de incidente → A3; aula 7.3 §4

**5. Crenças erradas** (crença — caso que refuta)
- "o Ariane caiu por descuido" — houve análise; faltou a premissa junto do código → §1, A1
- "redundância resolve" — a reserva com o mesmo programa falhou primeiro → §1, A1; aula 7.2 §4
- "decisão mudou, edito o ADR" — escreve-se outro e o antigo vira "substituída" → §2, A2
- "'revisar se crescer muito' é gatilho" — nenhum painel vigia isso → §9, A3
- "o mais antigo é sempre o melhor (Lindy)" — só desempata depois das perguntas → §4
- "ADR é documentação longa de tudo" — uma página, só decisões difíceis de desfazer → §2, §6
- "dívida técnica é sempre erro" — dívida registrada é decisão → §5; aula 9.3 §2
- "número plausível serve no resumo" — sem fonte, sai → §9, A5

**6. Casos reais**
- Ariane 5, voo 501, 4 jun. 1996, relatório público da comissão de investigação → §1, A1
- Michael Nygard, "Documenting Architecture Decisions" (2011) → A2

**7. Ligações**
- vem de: 00.1 §7 ("melhor para quê?"); 0.4 §2 (trade-off); 0.5 §2 (YAGNI, para a peça que não entrou); 1.1 §5 (16 bits); 6.2 §3 (p95); 7.2 §4 (modo comum); 7.3 §4 (alarme); 8.2 §3 (escada da busca); 8.5 §2 (escolher banco, exercício); 9.3 §2–§3 (dívida, as três variáveis); 15.1 §4 (o número que faria mudar de ideia)
- vai para: 16.2 (o projeto final usa os ADRs e o resumo de três linhas)
- confunde-se com: documento de design (16.2, o todo; o ADR é uma decisão) · alarme de incidente (A3) · registro de mudanças (*changelog*: o que mudou, não por quê)

**Lacunas encontradas e o que foi feito:**
- a sequência técnica do voo 501 (exceção, desligamento, padrão de diagnóstico lido como dado) não estava em lugar nenhum → A1; a narração dizia que o voo "terminou cerca de trinta e sete segundos" após a decolagem: 37 s é o desvio, a quebra é ≈ 39 s e o relatório fala em "cerca de 40 s" → narração corrigida;
- onde guardar, numerar e substituir ADRs (o "como fazer") → A2;
- como transformar premissa em gatilho, com janela → A3;
- as perguntas fixas aplicadas a um caso concreto → A4;
- de onde tirar cada número do resumo → A5.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar, com o caso do Ariane 5, por que o ADR registra a premissa e o gatilho, e por que redundância com o mesmo código não protege.
- **O2** · diferenciar os campos do ADR (contexto, decisão, o que se abre mão, dívida, premissa, gatilho) e classificar frases neles.
- **O3** · calcular e interpretar um gatilho: transformar premissa em número com limite e janela e ler um painel contra ele.
- **O4** · decidir entre opções passando-as pelas perguntas fixas, usando o efeito Lindy só como desempate.
- **O5** · diferenciar dívida registrada de apodrecimento e decidir quais decisões merecem ADR.
- **O6** · montar o resumo de três linhas com números de fonte conhecida e criticar um resumo sem fonte.
- **O7** · encontrar a decisão vigente e substituir um ADR sem apagar a história.

## Banco de perguntas

**P1 · O1 · explicar · → §1, A1**
No caso do Ariane 5, as três conversões ficaram sem proteção por descuido? O que faltou, de verdade? E por que a unidade reserva não salvou o voo?
- *Gabarito:* não foi descuido: a análise viu sete conversões arriscadas, protegeu quatro e deixou três de propósito, porque no Ariane 4 aqueles valores tinham limite físico ou margem grande, e havia uma meta de carga do processador. Faltou a justificativa registrada perto do código: quando a trajetória mudou, ninguém sabia que havia uma premissa a conferir. A reserva rodava o mesmo programa com os mesmos números e parou pelo mesmo motivo, 72 ms antes.
- *Erro típico:* "faltou testar mais". Testar ajuda (e o relatório aponta que a trajetória do Ariane 5 não estava na especificação), mas a pergunta é o que faltava no registro da decisão: a premissa.

**P2 · O1 · refutar · → §1, A1; aula 7.2 §4**
Um colega diz: "o problema do Ariane foi ter só uma reserva; com três unidades de navegação, o voo teria sobrevivido". Responda.
- *Gabarito:* três unidades com o mesmo programa e os mesmos números falhariam do mesmo jeito: é falha de modo comum. A regra de desligar a unidade diante de uma exceção foi pensada para falha de peça física, que é aleatória e independente. Redundância só protege contra falhas independentes; contra a mesma premissa errada, protege o registro da premissa e um teste com o contexto novo.
- *Erro típico:* aceitar o argumento porque "mais cópias = mais disponibilidade". Isso vale para falhas independentes (aula 7.2 §2), não para defeito de programa repetido em todas as cópias.

**P3 · O2 · diferenciar · → §2, §3**
Classifique cada frase no campo do ADR em que ela entra (contexto, o que se abre mão, dívida, premissa ou gatilho), para a decisão "lembretes por uma tabela de tarefas no próprio banco, sem broker": (a) "pico de 900 lembretes por minuto às 7h"; (b) "não temos prioridade entre tipos de lembrete"; (c) "um lembrete pode sair até 2 minutos atrasado"; (d) "só este time consome os lembretes"; (e) "tarefas pendentes acima de 20 mil por 3 dias seguidos".
- *Gabarito:* (a) contexto, o número que pesou; (b) dívida, um atalho com custo futuro que deveria ter dono e gatilho de pagamento; (c) o que se abre mão, a troca aceita; (d) premissa, o que precisa continuar verdadeiro; (e) gatilho, o número com janela que manda reabrir.
- *Erro típico:* pôr (d) no contexto. Contexto é o que é verdade hoje e pesou; premissa é o que **precisa continuar** verdadeiro. A diferença é o que permite ver quando a decisão vence.

**P4 · O3 · calcular · → §3, A3**
Uma premissa diz "o catálogo fica abaixo de 1 milhão de itens". Hoje há 300 mil, e o catálogo cresce 6% ao mês. Em quantos meses o limite é atingido? Onde você põe o aviso antecipado de 80%, e quando ele dispara?
- *Gabarito:* 300 mil × 1,06ⁿ = 1 milhão → n = ln(3,33) ÷ ln(1,06) ≈ 1,204 ÷ 0,0583 ≈ **21 meses**. O aviso em 800 mil: n = ln(2,67) ÷ 0,0583 ≈ **17 meses**, o que dá uns quatro meses para revisar a decisão com calma antes de a premissa vencer.
- *Erro típico:* crescimento linear: 700 mil ÷ (6% de 300 mil = 18 mil por mês) ≈ 39 meses. Juros compostos encurtam o prazo quase pela metade; planejar pelo linear faz a revisão chegar tarde.

**P5 · O3 · interpretar · → §3, A3**
O ADR-007 tem o gatilho "p95 da busca acima de 300 ms por 7 dias seguidos". O painel mostra o p95 diário dos últimos 10 dias, do mais antigo ao mais recente: 240, 250, 310, 260, 320, 330, 335, 340, 350, 345 ms. Você reabre a decisão hoje? O que faz?
- *Gabarito:* pela letra, ainda não: os 7 dias mais recentes incluem o 260, então há 6 dias seguidos acima de 300. Mas a série sobe e está estável acima do limite: avise o dono, junte os números da revisão (tamanho do catálogo, consultas mais lentas) e, se amanhã ficar acima de 300, o gatilho dispara. A janela existe para não reabrir por um dia ruim (como o 310 isolado do dia 3), não para ignorar tendência.
- *Erro típico:* "reabre, porque há 7 dias acima de 300 no total". A janela pede dias **seguidos**; contar dias soltos faria qualquer oscilação disparar a revisão.

**P6 · O3 · decidir · → §9, A3**
O ADR da escolha do banco termina com "revisar se o sistema crescer muito". O que está errado, e como você reescreve?
- *Gabarito:* é vago: ninguém sabe quando dispara e nenhum painel vigia. Reescreva a partir da premissa, com número, janela e dono: "revisar se o p95 da consulta principal passar de 300 ms por 7 dias seguidos, ou se as escritas passarem de 500 por segundo no pico; dono: time da agenda" (valores de exemplo).
- *Erro típico:* trocar por outro adjetivo ("crescer significativamente"). Continua sem número; o gatilho precisa ser algo que um painel consiga medir.

**P7 · O4 · decidir · → §4, A4**
Para enviar lembretes, duas bibliotecas de fila passaram igual pelas cinco perguntas fixas: as duas resolvem o requisito, medem a profundidade da fila, reentregam em caso de falha, são fáceis de trocar e custam o mesmo por mês. Uma está em produção, no mundo, há 12 anos; a outra foi lançada há 1 ano e é 15% mais rápida num teste de desempenho, numa carga que você nunca vai ter. Qual escolhe, e como registra no ADR?
- *Gabarito:* a de 12 anos, pelo desempate do efeito Lindy (opinião do curso): mais gente que conhece, mais falhas já descobertas. O ganho de 15% não pesa porque não muda nenhum requisito. No ADR, a opção nova aparece nas opções, com "empate nas perguntas fixas; desempate: tempo em produção" e um gatilho para olhar de novo (ex.: se a carga chegar a um nível em que os 15% importem).
- *Erro típico:* escolher a mais rápida "porque é melhor". Melhor para quê? (aula 00.1 §7). Um número de desempenho que não toca nenhum requisito não decide.

**P8 · O4 · refutar · → §4**
Um colega diz: "pelo efeito Lindy, devemos sempre escolher a tecnologia mais antiga". Responda com um exemplo.
- *Gabarito:* Lindy é desempate, nunca o primeiro critério. A opção passa antes pelas cinco perguntas, e a mais antiga pode perder numa delas. Exemplo da aula: o `LIKE '%…%'` é a opção mais antiga e mais simples da escada de busca, mas falha em "medido como?", porque varre a tabela inteira a cada busca (A4; aula 8.2 §3).
- *Erro típico:* concordar porque "o que dura, dura". O efeito diz algo sobre a sobrevivência da tecnologia, não sobre ela servir ao seu problema.

**P9 · O4 · explicar · → §4; aula 00.1 §7**
Por que o curso pede que **toda** opção passe pelas mesmas cinco perguntas, e não só a que você já prefere?
- *Gabarito:* perguntas fixas evitam que a opção da moda ganhe por entusiasmo: todas são comparadas nos mesmos eixos (o que melhora, como medir, como falha, como desfazer, quanto custa). A primeira, "melhor para quê?", obriga a dizer qual qualidade você está comprando, porque cada escolha melhora uma coisa e piora outra (aula 0.4 §2).
- *Erro típico:* "para documentar a escolha". O ADR documenta, mas as perguntas servem antes, para **decidir**; respondidas só para a opção preferida, viram justificativa.

**P10 · O5 · diferenciar · → §5; aula 9.3 §2**
Diferencie dívida registrada de apodrecimento e dê um exemplo de cada no mesmo sistema.
- *Gabarito:* dívida registrada é um atalho escolhido de propósito, com motivo, dono e gatilho de pagamento: "frete calculado por tabela fixa até chegarmos a 15 lojas; dono: Ana; pagar quando passar de 15". Apodrecimento é a piora que ninguém decidiu: o mesmo cálculo de frete copiado em quatro lugares, cada um com uma regra diferente, sem ninguém saber qual é a certa. A diferença é o registro.
- *Erro típico:* "dívida boa é a pequena, ruim é a grande". O tamanho não define; o que define é se ela foi escolhida e escrita, com gatilho.

**P11 · O5 · decidir · → §5, §6**
Quais destas decisões merecem um ADR? (a) o nome de uma função; (b) trocar o banco relacional por um banco de documentos; (c) colocar uma fila para os lembretes; (d) o formato de indentação do código; (e) reescrever do zero o módulo de cobrança. Justifique.
- *Gabarito:* (b), (c) e (e): são difíceis de desfazer e mexem em custo, falha e operação. A (e) é a que mais pede ADR: reescrever sem plano troca um problema por outro. (a) e (d) se desfazem em minutos; ADR para elas é registro que ninguém lê, o que também é desperdício.
- *Erro típico:* "tudo merece ADR, para ficar documentado". O hábito custa meia hora por decisão; registro demais vira ruído e as decisões importantes se perdem no meio.

**P12 · O6 · calcular · → §7, A5**
Você vai propor uma réplica de leitura. A fatura mostra que ela custaria R$ 6.600 por ano de máquina e R$ 1.200 por ano de armazenamento. O registro de incidentes do último trimestre tem três casos de "painel do dono derrubou o banco": 1 h 20, 2 h 10 e 3 h 30. Escreva as duas primeiras linhas do resumo para quem decide.
- *Gabarito:* custo: (6.600 + 1.200) ÷ 12 = **R$ 650 por mês** (fonte: fatura). Risco evitado: 1 h 20 + 2 h 10 + 3 h 30 = **7 horas** de banco fora no último trimestre, em três incidentes (fonte: registro de incidentes). Cada número leva a sua fonte.
- *Erro típico:* escrever o custo anual (R$ 7.800) como se fosse mensal, ou somar as horas errado tratando minutos como fração decimal (1,20 + 2,10 + 3,30 = 6,6 h). Horas e minutos somam em base 60.

**P13 · O6 · interpretar · → §7, §9, A5**
A IA rascunhou este resumo: "Custo: baixo. Risco evitado: reduz incidentes em cerca de 40%. Destrava: escalabilidade futura." O que está errado em cada linha, e como você corrige?
- *Gabarito:* "baixo" não é número: custo é R$ por mês, tirado da fatura. "Cerca de 40%" não tem fonte; parece plausível, mas veio de lugar nenhum: troque pelas horas de incidente medidas no registro, ou escreva "não medido" e peça medição. "Escalabilidade futura" não diz o que destrava: nomeie a funcionalidade ou a meta. Sem medida, o primeiro pedido é medir.
- *Erro típico:* corrigir só o estilo e manter o 40%. O erro mais grave é justamente o número sem fonte, porque é ele que convence quem decide.

**P14 · O7 · decidir · → §2, A2**
Oito meses depois, o catálogo do ADR-007 passou de 1 milhão e o time decide adotar um motor de busca separado. O que acontece com o arquivo do ADR-007, e o que você cria?
- *Gabarito:* cria um ADR novo, com o próximo número (ex.: ADR-019), contexto com os números de hoje, as opções e a linha "substitui o ADR-007". No ADR-007 muda só o status: "substituída pelo ADR-019". O texto antigo fica como estava, para que alguém entenda por que a busca do banco foi a escolha certa naquela época.
- *Erro típico:* editar o ADR-007 para dizer "motor de busca". Apaga o porquê da decisão anterior e a premissa que venceu, exatamente o que o ADR existe para guardar.

**P15 · O7 · achar · → A2**
Você entrou num time e quer saber qual é a decisão que vale hoje sobre autenticação. Na pasta `docs/adr/` há três arquivos sobre o tema: o 0004 ("substituída pelo ADR-011"), o 0011 ("substituída pelo ADR-016") e o 0016 ("aceita"). Onde está a decisão vigente, e por que vale ler os outros dois?
- *Gabarito:* no ADR-016, o último da corrente "substituída por" com status "aceita". Os outros dois contam por que as decisões anteriores fizeram sentido e qual premissa venceu em cada troca: é a história que evita repetir uma escolha que já falhou.
- *Erro típico:* ler o 0004 porque é o primeiro ou o de número menor. O número diz a ordem em que foi escrito, não se ainda vale; quem diz é o status.

**P16 · O6 · interpretar · → §9**
Você deu à IA dois números, 40 mil profissionais e pico de 50 buscas/s, e pediu o rascunho do ADR da busca. No resumo veio: "cerca de 2 milhões de buscas por mês; 35% das clínicas pediram a busca por especialidade. Revisar quando: o sistema crescer muito." O que você corrige?
- *Gabarito:* (1) "2 milhões de buscas por mês" e "35% das clínicas" não vieram de você: sem fonte, saem do resumo ou viram "não medido", e o pedido passa a ser medir (A5); (2) "crescer muito" não é gatilho: falta o número, onde se mede, a janela e quem recebe, por exemplo "p95 acima de 300 ms por 7 dias seguidos, ou catálogo acima de 1 milhão, com aviso em 80%" (A3).
- *Erro típico:* manter os 35% porque "parecem plausíveis". Plausível não é fonte; é exatamente o que a IA produz quando completa uma lacuna.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2 · O2: P3 · O3: P4, P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12, P13, P16 · O7: P14, P15.
- Tipo → perguntas: explicar P1, P9 · calcular P4, P12 · achar P15 · diferenciar P3, P10 · decidir P6, P7, P11, P14 · refutar P2, P8 · interpretar P5, P13, P16 · **Total: 16**.
- Ponteiros externos (todos para aulas anteriores, seções abertas e conferidas): 00.1 §7 ("melhor para quê?"), 0.4 §2 (toda escolha é troca), 7.2 §2 e §4 (redundância; modo comum com o Ariane), 8.2 §3 (o `LIKE` varre a tabela), 9.3 §2 (dívida intencional × apodrecimento). Nos A-itens: 1.1 §5, 6.2 §3, 7.2 §4, 7.3 §4, 8.2 §3.
- Releitura como aluno: P4 usa logaritmo, que a aula não ensina; o aluno pode resolver por tentativa (1,06 elevado a 20 e a 21) com a calculadora ou a IA, e o gabarito aceita "entre 20 e 21 meses". P12 exige somar horas e minutos, conta de escola.
- Teste da aula = P1, P5, P6.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa do assunto em 7 camadas; objetivos O1–O7; banco de 15 perguntas; "Para aprofundar" A1 (o voo 501 pelo relatório: exceção, desligamento por regra pensada para falha física, padrão de diagnóstico lido como dado, 7/4/3 conversões, trajetória fora da especificação), A2 (onde o ADR mora, numeração, substituir sem editar, status "obsoleta" de Nygard), A3 (da premissa ao gatilho: número, onde medir, limite, janela, dono; gatilho ≠ alarme), A4 (as perguntas fixas aplicadas às três opções do ADR-007), A5 (as três linhas com fonte). Precisão corrigida na narração: o voo terminou "cerca de quarenta segundos" depois da decolagem (antes: trinta e sete, que é o início do desvio); 987 → 985 palavras. Teste: pergunta 2 (memória sobre editar ADR) trocada por P5 (painel contra o gatilho); ponteiros nas três. Glossário + 3 termos (obsoleta, janela do gatilho, falha de modo comum revista).
- Lacunas que ficaram: o "Da prática" credita a comunicação e persuasão ao especialista sem exemplo de reunião real; não há caso real datado de ADR em empresa conhecida (destino: decidir na revisão do dono do Módulo 16 se vale um caso público; nenhum foi verificado nesta revisão).
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- **2026-12-15 (ordem nova da aula):** o Com a IA (§9) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §9 continuam válidos. Pergunta nova P16 (interpretar a saída da IA no IA2, → §9). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
