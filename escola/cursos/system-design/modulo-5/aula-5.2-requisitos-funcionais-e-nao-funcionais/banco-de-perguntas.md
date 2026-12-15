# Banco de perguntas — Aula 5.2 — Requisitos funcionais e não funcionais

> Documentação interna. Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 5.2 da `GRADE.md` ("separar o que o sistema faz de como ele precisa se comportar, e escrever cada requisito não funcional com um número que dá para medir (percentil no lugar da média, com a janela de medida)") e com a ficha do módulo 5. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro.

## Mapa do assunto

### 1. Conceitos
- requisito → §2, glossário
- requisito funcional (verbo; o que faz) → §2
- requisito não funcional = atributo de qualidade (como se comporta: rapidez, capacidade, disponibilidade, garantia do dado, custo) → §2
- funcionais decidem telas, endpoints e tabelas; não funcionais decidem quantas peças, cópias e onde ficam → §2
- percentil, p95; mediana (p50); p99 → §2, A1
- disponibilidade; SLA como contrato → §5, glossário
- o que conta como "fora do ar" (lentidão crítica, tempo esgotado, banco, DNS) → §5, A3
- janela de medida → §5, A2, A3
- onde se mede (servidor × cliente) → A3
- relatório é requisito; dado não modelado → §5

### 2. Números e contas
- p95 como "95 de cada 100 abaixo de X" → §2
- achar p50/p95 numa lista ordenada (posição = 95% de n, arredonda para cima) e comparar com a média → A1
- tempo fora do ar = (100% − alvo) × janela; 99,5% ≈ 7 min 12 s/dia ≈ 3 h 39 min/mês → §5, A2
- fração do orçamento gasta por uma queda (queda ÷ folga) → §5, A2
- cada nove a mais divide a folga por 10 → A2
- proporção 100 leituras por compra → §3

### 3. Como fazer
- escrever requisito não funcional com as 5 partes (o quê · limite · fração · onde se mede · janela) → A3
- calcular o p95 de uma lista de medidas → A1
- calcular a folga de disponibilidade por dia e por mês → §5, A2, exercício
- ler a janela de um contrato e dizer se uma queda o descumpre → §5
- escrever o que conta como fora do ar no contrato → §5, A3
- pedir à IA requisitos com número e conferir a conta → §7

### 4. Julgamento
- não dá para pôr todos os não funcionais no máximo: escolher 2 ou 3 que definem o sistema → §4
- o preço de cada não funcional (cópias, cache, máquinas, velocidade) → §4
- quando o p95 basta e quando usar p99 (os 5% piores importam) → A1
- servidor × cliente: cada medida serve a uma pergunta → A3
- a mesma lista funcional vira arquiteturas diferentes conforme os números → §3

### 5. Crenças erradas (com o caso que refuta)
- "o site caiu porque faltou uma função" → §1, A4 (as funções existiam; faltou o comportamento no pico)
- "a média de tempo de resposta basta" → §2, A1 (média de ~256 ms com 19 de 20 abaixo de 150 ms e uma de 3 s)
- "99,5% são poucos segundos fora do ar por dia" → §5 (432 s)
- "fora do ar é só servidor desligado" → §5
- "p95 mostra os piores casos" → A1 (a busca de 3 s não aparece no p95)
- "o relatório a gente vê depois" → §5 (preço sobrescrito torna o relatório impossível)
- "quanto mais requisitos no máximo, melhor o sistema" → §4

### 6. Casos reais
- venda de ingressos de grande show: requisitos nas duas colunas → §3 (valores de exemplo)
- pré-venda de novembro de 2022 do Ticketmaster: ~3,5 bilhões de pedidos, ~4× o pico anterior (comunicado da empresa, 19/11/2022: "3.5 billion total system requests – 4x our previous peak") → A4
- app de corridas: "achar motorista em poucos segundos" obriga a guardar posição de um jeito especial → §3
- disponibilidade em cláusula de contrato → §5

### 7. Ligações
- vem de: 5.1 (as respostas da prancheta viram requisitos; aula 5.1 §4)
- vai para: 5.3 (o não funcional "aguenta muita gente" vira parâmetro de carga), 6.2 (percentis a fundo, medir no cliente), 7.3 (SLI, SLO, SLA e orçamento de erro), módulo 8 (modelar o dado para o relatório)
- confunde-se com: SLA (o contrato que fixa alguns não funcionais; nem todo não funcional está num SLA) → §5, glossário

### Lacunas que ficaram
- SLI e SLO não são nomeados aqui de propósito (decisão da revisão de 2026-12-05: ficam na 7.3).
- O caso A4 usa números do comunicado da própria empresa, não conferidos de forma independente.

## Objetivos

Ao final, o aluno consegue:
- **O1** diferenciar requisito funcional de não funcional e dizer que parte do desenho cada um decide;
- **O2** reescrever um requisito vago como requisito não funcional medível (limite, fração/percentil, onde se mede, janela);
- **O3** calcular quanto tempo fora do ar um alvo permite, por dia e por mês, e quanto do orçamento uma queda gasta;
- **O4** encontrar o p50 e o p95 numa lista de medidas e explicar o que a média e o p95 escondem;
- **O5** decidir quais 2 ou 3 requisitos não funcionais definem um sistema, sabendo o preço de cada um;
- **O6** explicar por que relatório também é requisito e o que o dado precisa guardar para ele existir;
- **O7** criticar requisitos e respostas de IA com adjetivo, média ou conta de noves errada.

## Banco de perguntas

**P1 · O1 · diferenciar · → §2**
Classifique: (a) "o aluno envia a lição de casa em PDF"; (b) "o envio aceita arquivos de até 20 MB"; (c) "o professor vê a nota média da turma"; (d) "a página de notas abre em menos de 1 s para 95 de cada 100 aberturas".
- *Gabarito:* (a) funcional; (c) funcional (verbo: ver a média é uma função). (b) e (d) não funcionais: dizem como o sistema se comporta (limite de tamanho, rapidez).
- *Erro típico:* marcar (c) como não funcional porque tem "média". O número ali é o conteúdo da função, não um comportamento do sistema.

**P2 · O1 · explicar · → §2, §3**
Duas empresas têm a mesma lista funcional para uma loja online. Explique como elas podem acabar com arquiteturas muito diferentes.
- *Gabarito:* os não funcionais decidem quantas peças, cópias e onde ficam. Uma loja com 50 pedidos por dia e outra com picos de milhões de visitas têm as mesmas funções, mas números diferentes na segunda coluna, e por isso desenhos diferentes.
- *Erro típico:* "a arquitetura depende das funções". As funções decidem telas, endpoints e tabelas, não a quantidade de peças.

**P3 · O2 · decidir · → §2, A3**
O cliente escreveu: "o app tem que ser rápido e aguentar muita gente". Reescreva como dois requisitos não funcionais medíveis (invente números plausíveis e diga que são suposições).
- *Gabarito (exemplo):* "p95 do tempo de abertura do cardápio abaixo de 800 ms, medido no celular, por dia (suposição)"; "aguentar 2.000 pessoas ao mesmo tempo no horário de pico, com p95 dentro da meta (suposição)". Cada um tem limite, fração, onde se mede e janela.
- *Erro típico:* "o app responde em 800 ms em média". Média e sem janela: esconde quem espera muito e não dá para saber em que período foi cumprido.

**P4 · O3 · calcular · → §5, A2**
Um contrato pede 99,9% de disponibilidade. Quanto tempo fora do ar ele permite por dia e por mês (mês de ~730,5 h)?
- *Gabarito:* dia: 0,1% × 86.400 s = **86,4 s ≈ 1 min 26 s**. Mês: 0,1% × 730,5 h ≈ 0,73 h ≈ **43 min 50 s**.
- *Erro típico:* calcular 0,1% de 24 h e escrever "0,024 h = 2,4 min" (erro de vírgula: 0,1% de 24 h = 0,024 h ≈ 1,44 min). Refazer em segundos evita o erro.

**P5 · O3 · calcular · → §5, A2**
Contrato de 99% medido por mês. Neste mês, o sistema ficou 2 h fora do ar. Quanto do orçamento foi gasto? E se a janela fosse diária e as 2 h caíssem num dia só?
- *Gabarito:* folga mensal: 1% × 730,5 h ≈ 7,3 h → 2 ÷ 7,3 ≈ **27%** do mês. Janela diária: folga de 14 min 24 s; 2 h num dia **descumpre** o contrato naquele dia.
- *Erro típico:* "99% é muito, 2 h não importa" sem fazer a conta da janela. O mesmo evento cumpre ou descumpre conforme a janela.

**P6 · O4 · achar · → A1**
Tempos de 20 cargas de página, já em ordem (ms): 60, 62, 65, 66, 70, 71, 73, 75, 78, 80, 82, 85, 88, 90, 95, 100, 110, 120, 900, 1.500. Ache o p50 e o p95.
- *Gabarito:* p50 = posição 10 = **80 ms**. p95 = posição 19 (95% de 20) = **900 ms**. Aqui o p95 pega a carga de 900 ms; só a de 1.500 fica de fora.
- *Erro típico:* pegar a posição 20 para o p95 (1.500 ms, que é o máximo) ou tirar 95% do maior valor (1.425 ms). O percentil é uma **posição** na lista ordenada.

**P7 · O4 · interpretar · → A1, §2**
Um painel mostra, para o pagamento: média 210 ms, p95 180 ms, p99 4.200 ms. O que esses três números dizem juntos? Qual deles a meta do pagamento deveria acompanhar?
- *Gabarito:* 95 de cada 100 pagamentos levam até 180 ms, mas 1 de cada 100 leva mais de 4 s; a média (210) fica acima do p95 porque é puxada por esses poucos lentos. Num fluxo em que os piores casos importam (dinheiro), a meta deve acompanhar o **p99**.
- *Erro típico:* "está ótimo, o p95 é 180 ms". O p95 não mostra o 1% que espera 4 s.

**P8 · O4 · refutar · → A1**
Um colega diz: "se a média é 250 ms, quase todo mundo espera uns 250 ms". Responda com o exemplo da A1.
- *Gabarito:* na A1 a média é ~256 ms, mas 19 de 20 buscas levaram 150 ms ou menos e uma levou 3 s. A média não descreve ninguém: mistura os rápidos com um muito lento.
- *Erro típico:* aceitar porque "média é o valor típico". Com poucos valores muito altos, a média se afasta de quase todo mundo.

**P9 · O2 · diferenciar · → A3**
Qual a diferença entre medir o tempo de resposta no servidor e no cliente? Dê um exemplo em que os dois números ficam bem diferentes.
- *Gabarito:* no servidor conta só o tempo dentro do sistema; no cliente conta também a rede e o aparelho, é o que a pessoa sente. Exemplo: servidor responde em 100 ms, mas o celular numa rede 3G fraca leva 2 s para mostrar a página.
- *Erro típico:* "é o mesmo número, só muda quem anota". A rede e o aparelho entram em um e não no outro.

**P10 · O5 · decidir · → §4**
Você projeta o sistema de notas de uma escola com 800 alunos. A lista de não funcionais do rascunho pede: 99,99% de disponibilidade, p99 de 50 ms, aguentar 1 milhão de pessoas ao mesmo tempo, nota nunca perdida, custo baixo. Quais 2 ou 3 você mantém fortes, e o que faz com os outros?
- *Gabarito:* fortes: **nota nunca perdida** (garantia do dado) e **custo baixo**; talvez disponibilidade razoável no período de fechamento de notas. Os outros descem para um nível razoável, por escrito (ex.: 99,5%, p95 de 1 s, algumas centenas ao mesmo tempo). 1 milhão de pessoas para 800 alunos e 99,99% pagariam máquinas e plantão que o problema não pede.
- *Erro típico:* manter tudo no máximo "por segurança". Cada não funcional tem preço (mais cópias, mais máquinas).

**P11 · O5 · explicar · → §4**
Por que "mais disponibilidade" custa mais? E por que "garantia forte de dado certo" pode custar velocidade?
- *Gabarito:* disponibilidade maior pede mais cópias prontas para assumir. Garantia forte de dado certo exige conferir e combinar antes de responder (por exemplo, não vender o assento duas vezes), e isso leva tempo.
- *Erro típico:* "custa mais porque o servidor é mais caro". O custo vem da quantidade de peças e do trabalho extra, não do preço de uma peça.

**P12 · O6 · decidir · → §5**
Uma academia quer, no fim do ano, saber "quantos alunos cancelaram por mês e por quê". Hoje o sistema só tem o campo `ativo = sim/não` no cadastro do aluno. O que precisa mudar, e por quê é requisito agora?
- *Gabarito:* cada cancelamento precisa virar um registro com data e motivo (uma linha por cancelamento). Com só `ativo`, o sistema sobrescreve o estado e perde quando e por quê; o relatório fica impossível. Se não dá para tirar o relatório, o dado não foi modelado.
- *Erro típico:* "no fim do ano a gente conta quantos estão com ativo = não". Isso dá o total de hoje, não o mês nem o motivo.

**P13 · O3 · refutar · → §5**
Um colega diz: "99,5% de disponibilidade dá uns poucos segundos fora do ar por dia". Refute com a conta.
- *Gabarito:* 0,5% de 86.400 s = **432 s ≈ 7 min 12 s por dia**, e ≈ 3 h 39 min por mês. A conta diária e a mensal precisam bater.
- *Erro típico:* confundir 99,5% com 99,99% (8,6 s por dia). Cada nove muda a folga em 10 vezes.

**P14 · O7 · interpretar · → §7, §5**
A IA devolveu estes requisitos para o seu app: "alta disponibilidade (99,9%, ou seja, cerca de 9 horas fora do ar por ano); tempo médio de resposta de 200 ms; sistema escalável". Aponte os erros.
- *Gabarito:* (1) a conta de 99,9% por ano é ~8,8 h (0,1% × 8.766 h): "cerca de 9 horas" está aproximadamente certo, mas falta a janela do contrato (por mês, a folga é ~44 min, e uma queda de 2 h já estoura); (2) "tempo médio" no lugar de percentil, sem onde se mede; (3) "escalável" é adjetivo, sem número.
- *Erro típico:* aceitar porque "tem números". Ter número não basta: falta percentil, janela e o número de "escalável".

**P15 · O1 · refutar · → §1, A4**
Um gerente diz: "nosso site de ingressos caiu na abertura porque faltou alguma funcionalidade; vamos listar o que faltou". Responda com o caso da aula.
- *Gabarito:* o sistema fazia tudo o que devia (listar, reservar, cobrar); o que faltou foi um comportamento, o requisito não funcional de aguentar o pico de abertura, com número. A A4 mostra o mesmo enredo na pré-venda de novembro de 2022.
- *Erro típico:* procurar uma função a mais. Mais funções não fazem o sistema aguentar mais gente.

**P16 · O7 · interpretar · → §7**
A IA devolveu: "Requisito: tempo médio de resposta do pagamento abaixo de 800 ms. Disponibilidade de 99,99%, o que permite cerca de 4 min 23 s fora do ar por dia." Aponte os erros.
- *Gabarito:* (1) média no lugar de percentil: no pagamento, os piores importam, então p95 ou p99; (2) faltam onde se mede (servidor ou cliente) e a janela, duas das cinco partes do modelo (A3); (3) a conta dos noves está na coluna errada: 99,99% permite 8,64 s por dia; uns 4 min 23 s é por mês (A2).
- *Erro típico:* aceitar o "4 min 23 s" porque o número aparece na tabela dos noves. Ele aparece, mas na coluna do mês.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2, P15 · O2: P3, P9 · O3: P4, P5, P13 · O4: P6, P7, P8 · O5: P10, P11 · O6: P12 · O7: P14, P16.
- **Contagem por tipo:** explicar 2 (P2, P11) · calcular 2 (P4, P5) · achar 1 (P6) · diferenciar 2 (P1, P9) · decidir 3 (P3, P10, P12) · refutar 3 (P8, P13, P15) · interpretar 3 (P7, P14, P16). **Total: 16.**
- **Ponteiros:** só §1–§7 e A1–A4 desta aula; nenhum para aula posterior (6.2 e 7.3 aparecem só como "aprofunda" no conteúdo).
- **Números das perguntas ≠ exemplos:** 99,9% e 99% (o exemplo da narração é 99,5%; P13 repete 99,5% de propósito, para refutar a crença), lista de 20 cargas diferente da lista da A1.
- **Releitura como aluno:** P14 usa ano (8.766 h = 365,25 × 24); a conta é a mesma da A2 com outra janela, e o ponto cobrado (falta de janela, média, adjetivo) não depende dela.
- **Teste da aula (roteiro):** mantidas as 3 perguntas (diferenciar · decidir · decidir), com ponteiros §2, §2/A3 e §5/A2; corrigido o exemplo numérico da resposta 2.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto em 7 camadas; objetivos O1–O7; banco de 15 perguntas com os 7 tipos. "Para aprofundar": A1 (achar p50/p95 numa lista; o que média e p95 escondem; quando usar p99), A2 (tabela dos noves por dia e mês; fração do orçamento), A3 (modelo de 5 partes; servidor × cliente; o que conta como fora do ar), A4 (caso real de novembro de 2022). Glossário: p99, janela de medida. **Erro de precisão corrigido:** a resposta 2 do teste dizia que "90 respostas rápidas e 10 de cinco segundos ainda podem dar uma média aceitável"; isso dá média de ~590 ms, acima da meta de 300 ms. Trocado por 97 de 100 ms + 3 de 5 s (média ~250 ms). Narração sem mudança (847 palavras). Pendente: conferir os números do comunicado da A4 na fonte original.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 1 confirmado (Ticketmaster: 3,5 bilhões de requisições, 4× o pico, comunicado de 19/11/2022; "pedidos" virou "requisições ao sistema", como no comunicado), 0 corrigidos, 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§7) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §7 continuam válidos. Pergunta nova P16 (interpretar a saída da IA no IA2, → §7). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
