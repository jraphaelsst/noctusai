# Aula 16.1 — Registro de decisão (ADR)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Projeto final |
| Duração-alvo | ~14,1 min de narração (≈ 2471 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno escreve um registro de decisão (ADR) com contexto e números, opções consideradas, a decisão, o que se abre mão, a dívida assumida, a premissa da qual a decisão depende e o gatilho que manda revisá-la; passa as opções pelas perguntas fixas do arquiteto (melhor para quê? medido como? o que acontece quando falha? como desfaço? quanto custa por mês?), usa o efeito Lindy só como desempate e abre o ADR com o resumo de três linhas para quem decide (custo por mês, risco evitado com evidência medida, o que destrava). |
| Pré-requisito | Módulos 0 a 15 (em especial 0.4, 0.5, 9.3 e 15.1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V30` [12:30–15:00] (as variáveis sem proteção e a justificativa que não estava no código) · E1, vídeo `E1:V34` [17:01–19:00] (triângulo de ferro; a qualidade cede quando os três vértices travam) · E1, vídeo `E1:V46` [09:00–10:30] (reescrever sem plano cria um problema novo) · E1, vídeo `E1:V48` [10:31–11:01] (o arquiteto precisa convencer quem decide o investimento) · Michael Nygard, "Documenting Architecture Decisions" (2011) · relatório público da comissão de investigação do voo 501 do Ariane 5 (1996), §2.2 (e §2.1: a função de alinhamento só servia antes da decolagem e continuava por cerca de 50 s, herança do Ariane 4; a unidade reserva, com o mesmo programa, falhou 72 ms antes da principal) · Nassim Taleb, *Antifragile* (2012), efeito Lindy (usado só como desempate, opinião nossa) · aula 00.1 ("melhor para quê?") · S2 · S3 insights I1-72, I2-03 · mapa de necessidades v2, decisão #38 |
| Aplicação de referência | uma decisão do projeto-espinha: a busca de profissionais na agenda de clínicas (simulado) · Ariane 5, voo 501 (real, contado por fontes públicas) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do banco `banco-de-perguntas.md` (P1, P5, P6), que tem 16 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 15 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A5 (o voo 501 pelo relatório, onde o ADR mora e como a história fica inteira, da premissa ao gatilho, as perguntas fixas aplicadas ao ADR-007, o resumo de três linhas com fonte); precisão: o voo terminou cerca de 40 s após a decolagem (o desvio começa ≈ 37 s), narração 987→985 palavras; teste 2 trocado por leitura de painel contra o gatilho; ponteiros no teste; glossário + 3 termos · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 1 min 5 s)

**TELA:** uma linha do tempo curta, desenhada à mão: "4 jun. 1996 · lançamento" → "≈ 37 s · desvio" → "autodestruição". Depois, uma fileira de 7 caixas com o rótulo "conversões que podiam estourar". Quatro ganham um escudo em tinta; três ficam sem escudo. Uma delas, com o rótulo "BH", pisca na cor de alerta. Depois, um cartão vazio com o título "por que só quatro?" e, embaixo, a anotação "a resposta existia, mas não estava aqui". Por fim, duas caixas iguais lado a lado, "unidade principal" e "unidade reserva", com o mesmo rótulo "mesmo programa"; as duas ganham o ✗ quase juntas, com a etiqueta "a reserva falhou primeiro".

**NARRAÇÃO:**
Em mil novecentos e noventa e seis, o primeiro voo do foguete Ariane cinco terminou cerca de quarenta segundos depois da decolagem. Um número grande demais não coube numa variável pequena, o sistema de navegação parou e o foguete se desviou e se destruiu.
A investigação achou algo mais interessante que o erro. Os engenheiros tinham analisado sete conversões arriscadas e protegido quatro. As outras três ficaram sem proteção **de propósito**: no foguete anterior, aqueles valores nunca chegavam perto do limite, e o processador tinha uma meta de carga a respeitar.
A decisão tinha motivo. O problema é que o motivo não estava escrito perto do código. O Ariane cinco era mais rápido, a premissa venceu, e ninguém tinha como saber que ela existia.
E repare em dois detalhes. A função que falhou só tinha utilidade antes da decolagem; continuava rodando depois por herança do foguete anterior. E a unidade reserva rodava o mesmo programa, então falhou do mesmo jeito, uma fração de segundo antes. Redundância com o mesmo código repete a mesma premissa.

### 2. O conceito: um registro por decisão (≈ 1 min)

**TELA:** uma ficha em papel claro, com os campos aparecendo um por vez: "título", "status", "contexto", "opções", "decisão", "o que eu abro mão", "dívida assumida", "premissa", "revisar quando". Os dois últimos campos ganham um contorno na cor de acento.

**NARRAÇÃO:**
Um **registro de decisão de arquitetura**, ou **ADR**, é um documento curto que guarda uma decisão importante e o porquê dela. Um por decisão, de uma página no máximo, guardado junto do código.
O formato mais usado tem poucos campos. Um **título** que diz a decisão. Um **status**: proposta, aceita ou substituída. O **contexto**: o problema, com os números que pesaram. As **opções** que você considerou. A **decisão**. E as **consequências**: o que você ganha, do que abre mão e que dívida assume.
Este curso acrescenta dois campos, por causa do foguete. A **premissa**: o que precisa continuar verdadeiro para a decisão valer. E o **gatilho de revisão**: o número que, se mudar, manda reabrir a decisão.
Um ADR não se edita depois de aceito. Se a decisão muda, você escreve um novo, e o antigo ganha o status "substituída". Assim, a história fica inteira.

### 3. Exemplo real: a busca do projeto-espinha (≈ 1 min)

**TELA:** a ficha preenchida, com o título "ADR-007 · Busca de profissionais com a busca de texto do próprio banco". Contexto: "40 mil profissionais; pico de 50 buscas/s; meta p95 de 300 ms" (valores de exemplo). Opções, como uma escada de três degraus: "1 · LIKE com %" → "2 · busca de texto do banco, com índice" → "3 · motor de busca separado"; o degrau 2 acende. Abro mão: "ranking simples; sem sinônimos". Dívida: "erros de digitação não são tolerados". Premissa: "catálogo abaixo de 1 milhão; uma língua". Revisar quando: "p95 acima de 300 ms por 7 dias, ou catálogo acima de 1 milhão".

**NARRAÇÃO:**
Veja um ADR do projeto-espinha usado como exemplo no curso, a agenda de clínicas.
A decisão: buscar profissionais com a busca de texto do próprio banco de dados.
O contexto traz os números: quarenta mil profissionais cadastrados, cinquenta buscas por segundo no pico, e a meta de responder em até trezentos milissegundos.
As opções são os degraus da escada de busca que você viu no curso: o filtro simples, que varre a tabela inteira; a busca de texto do banco, com índice; e um motor de busca separado.
A escolha é o degrau do meio. Abre mão de um ranking sofisticado. Assume uma dívida: erros de digitação ainda não são tolerados.
A premissa é um catálogo abaixo de um milhão de itens, numa língua só. E o gatilho diz quando reabrir: se a resposta passar de trezentos milissegundos por uma semana, ou se o catálogo passar de um milhão.
Repare que o gatilho é um número. Ninguém precisa lembrar da decisão; o painel avisa.

### 4. Antes de decidir: as perguntas fixas (≈ 50 s)

**TELA:** um cartão em tinta, "perguntas do arquiteto", com cinco linhas que se acendem uma por vez: "melhor para quê?", "medido como?", "o que acontece quando falha?", "como eu desfaço?", "quanto custa por mês?". Depois, duas opções empatadas numa balança equilibrada; uma etiqueta pequena, "desempate: há quanto tempo está em produção no mundo?", inclina a balança para a opção mais antiga. Um selo: "opinião nossa".

**NARRAÇÃO:**
Antes de escrever as opções, passe cada uma pelas mesmas perguntas. Você já viu a primeira no começo do curso: **melhor para quê?** Latência, custo, consistência? Depois: medido como? O que acontece quando falha? Como eu desfaço? Quanto custa por mês?
Perguntas fixas evitam que a opção da moda ganhe por entusiasmo.
E se, depois delas, duas opções empatam? Um desempate, e aqui é opinião nossa: fique com a que está em produção, no mundo, há mais tempo. É o chamado efeito Lindy: o que já durou muito tende a durar mais, com mais gente que conhece e mais falhas já descobertas. É desempate, nunca o primeiro critério.

### 5. Dívida registrada e dívida que apodrece (≈ 45 s)

**TELA:** o triângulo de ferro com os vértices "escopo", "prazo", "custo" e a palavra "qualidade" no centro. Os três vértices travam com um cadeado; a qualidade fica na cor de alerta. Ao lado, duas fichas: uma com o rótulo "dívida registrada: dono, motivo, gatilho" e um ✓; outra, apagada, com o rótulo "dívida esquecida" e manchas que crescem.

**NARRAÇÃO:**
Todo projeto vive preso a três coisas: escopo, prazo e custo. Quando as três ficam travadas ao mesmo tempo, quem cede, em silêncio, é a qualidade.
Às vezes ceder é a decisão certa. Entregar antes, com um atalho, pode valer muito. A diferença está em registrar. Uma **dívida registrada** tem motivo, dono e gatilho de pagamento. Uma dívida que ninguém escreveu vira apodrecimento: o código piora e ninguém sabe mais por quê.
E a decisão mais cara de todas, reescrever um sistema do zero, merece um ADR mais que qualquer outra. Reescrever sem plano só troca um problema por outro.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma balança. No prato "o que eu ganho": "o porquê sobrevive às pessoas". No prato "o que eu pago": "meia hora por decisão", "disciplina de manter".

**NARRAÇÃO:**
O custo: escrever um bom ADR leva meia hora, e o hábito exige disciplina. Registro que ninguém lê também é desperdício.
Por isso, o ADR é curto, fica junto do código e só existe para decisões difíceis de desfazer. Escolher o nome de uma variável não precisa de ADR. Escolher o banco de dados precisa.

### 7. Da prática (≈ 55 s)

**TELA:** uma sala de reunião vista de cima, com um tile "diretoria". Primeiro, um balão com uma longa explicação técnica; a diretoria fica cinza. Depois, um cartão curto com três linhas (valores de exemplo): "custo: R$ 1.800 por mês", "risco evitado: 12 horas de incidente no último trimestre (registro de incidentes)", "destrava: lançar a busca por especialidade". Cada linha ganha uma seta fina para a sua fonte: "fatura", "painel", "registro de incidentes". A diretoria acende.

**NARRAÇÃO:**
Quem forma arquitetos lembra sempre que o arquiteto precisa convencer: a liderança, o produto, quem aprova o orçamento. A recomendação costuma ser investir em comunicação e persuasão.
O conselho é bom. Acrescentamos uma coisa, que é opinião nossa: **o que sobrevive a uma reunião difícil é o número**. Comece o ADR com um resumo de três linhas para quem decide: quanto custa por mês; que risco evita, com a evidência medida, como as horas de incidente do último trimestre; e o que a decisão destrava.
Cada número vem de um dado medido: a fatura, o painel, o registro de incidentes. Se ainda não existe a medida, o resumo diz isso, e o primeiro pedido passa a ser medir.
Retórica convence quem já concorda. Um número bem medido convence quem não concorda.

### 8. Aprofundando (≈ 7 min 40 s)

**TELA:** o ADR-007 do §3 encolhe para o canto. Entra o título "Aprofundando" e cinco rótulos: A1, A2, A3, A4, A5.

**NARRAÇÃO:**
Até aqui, o básico: um registro por decisão, as perguntas fixas, e a dívida que se registra. Agora, cinco partes: o voo 501 contado pelo relatório da investigação, onde o ADR mora, como sair da premissa para o gatilho, as perguntas fixas aplicadas às opções do ADR da busca, e o resumo de três linhas com a fonte de cada número.

#### A1 — O voo 501, pelo relatório da comissão de investigação (1996)

**TELA:** um esquema do foguete com duas caixas lado a lado, "unidade de referência inercial ativa" e "reserva", as duas com a etiqueta "**mesmo programa**". Dentro de uma delas, a conversão: "BH (velocidade horizontal) · ponto flutuante de 64 bits → inteiro de 16 bits com sinal (até 32.767, aula 1.1 §5)". No Ariane 5, o valor passa do limite e a caixa acende "exceção (erro não tratado)". Uma faixa de tempo mostra a função de alinhamento: "útil só antes da decolagem · continuava rodando ~50 s depois do início do modo de voo (herança do Ariane 4)".

**NARRAÇÃO:**
O relatório público da comissão de investigação, de mil novecentos e noventa e seis, conta a sequência passo a passo. E cada passo ensina alguma coisa.
O foguete tinha duas unidades de referência inercial, o sistema de navegação da abertura: uma ativa e uma reserva. As duas com o **mesmo programa**.
Dentro dele, uma função de alinhamento convertia um número de ponto flutuante de sessenta e quatro bits, ligado à velocidade horizontal, para um inteiro de dezesseis bits com sinal, que vai só até trinta e dois mil setecentos e sessenta e sete.
No Ariane 5, a trajetória do começo do voo era diferente da do Ariane 4, e a velocidade horizontal ficava bem maior. O valor não coube. A conversão gerou uma exceção, um erro que o programa não tratou.
E tem um detalhe: essa função só tinha utilidade **antes** da decolagem. Ela continuava rodando por cerca de cinquenta segundos depois do início do voo, uma exigência herdada do Ariane 4, que o Ariane 5 não tinha.

**TELA:** a regra da especificação num cartão: "exceção → registrar a falha e **desligar** o processador da unidade". A reserva aparece já apagada, com a etiqueta "parou pelo mesmo motivo, 72 ms antes (um ciclo de dados)" e a nota "redundância só protege contra falhas independentes (aula 7.2 §4)". Depois, a cadeia final: "padrão de diagnóstico lido como dado de voo → bocais dos motores até o fim do curso → mais de 20 graus de inclinação em relação ao ar → cargas aerodinâmicas quebram o foguete ~39 s após o início do voo → autodestruição".

**NARRAÇÃO:**
A especificação mandava, diante de qualquer exceção, registrar a falha e **desligar** o processador da unidade. Essa regra fazia sentido para falha de peça física, que é aleatória: uma quebra, a reserva assume.
Mas a reserva rodava o mesmo programa, com os mesmos números. E já tinha parado pelo mesmo motivo, setenta e dois milésimos de segundo antes. Redundância só protege contra falhas independentes.
A unidade ativa, ao parar, mandou um padrão de diagnóstico que o computador de bordo leu como se fosse dado de voo. Ele comandou os bocais dos motores até o fim do curso. O foguete passou a voar muito inclinado em relação ao ar, mais de vinte graus. As cargas aerodinâmicas começaram a quebrá-lo uns trinta e nove segundos depois do início do voo, e a autodestruição foi acionada. Por isso a abertura disse "cerca de quarenta segundos".

**TELA:** uma tabela de sete variáveis com risco de estouro: quatro com um escudo "protegida", três sem. Ao lado: "justificativa existia (valores limitados ou com margem + meta de carga do processador) · não estava perto do código · escondida de qualquer revisão externa". Outro cartão: "trajetória do Ariane 5 fora da especificação da unidade → nenhum teste com a trajetória nova". No fim, um ADR com dois campos em branco que se preenchem: **premissa:** "valores do Ariane 4, com margem" · **gatilho:** "revisar se a trajetória mudar".

**NARRAÇÃO:**
Agora, as conversões. A análise encontrou **sete** variáveis com risco de estouro, protegeu **quatro** e deixou **três** sem proteção.
A justificativa existia: valores fisicamente limitados ou com grande margem, mais a meta de carga do processador. Mas não estava registrada perto do código. O relatório diz que a premissa, embora aceita, ficou escondida de qualquer revisão externa.
E os dados de trajetória do Ariane 5 não estavam na especificação da unidade. Então nenhum teste a exercitou com a trajetória nova.
A lição para o ADR: a decisão tinha motivo. Faltava o campo **premissa**, "valores do Ariane 4, com margem", e um **gatilho**, "revisar se a trajetória mudar". E "temos reserva" não é premissa de segurança quando a reserva roda o mesmo código.

#### A2 — Onde o ADR mora e como a história fica inteira

**TELA:** a árvore de um repositório com a pasta `docs/adr/` e arquivos numerados, um aceso: `docs/adr/0007-busca-de-profissionais-com-busca-do-banco.md`. Ao lado, um *pull request* com o código e o ADR na mesma revisão. Depois, quatro regras que entram uma a uma:
- número nunca reaproveitado
- status no topo: "proposta" → revisada → "aceita"
- decisão mudou → ADR novo (0012) "substitui o ADR-007"; o 0007 ganha só uma linha: "substituída pelo ADR-012" (o texto não muda)
- decisão de hoje sobre um tema: siga a corrente "substituída por" até um ADR "aceita"
Por fim, um cartão: "Michael Nygard, 2011 · cinco campos: título, contexto, decisão, status, consequências · quatro status: proposta, aceita, **obsoleta**, substituída · uma ou duas páginas (este curso: uma)".

**NARRAÇÃO:**
Onde o ADR mora? É um arquivo de texto no próprio repositório, numa pasta como `docs/adr`. Um arquivo por decisão, com número sequencial e título curto.
Por que no repositório? Porque ele muda junto com o código, entra na mesma revisão, o *pull request*, e quem lê o código acha o porquê no mesmo lugar.
Quatro regras práticas.
O número nunca é reaproveitado, nem quando o ADR é substituído.
O status vive no topo do arquivo. A proposta é revisada como qualquer mudança de código; quando aprovada, vira "aceita".
Quando a decisão muda, nasce um ADR novo, digamos o doze, que diz "substitui o ADR sete". E o sete ganha só uma linha no status: "substituída pelo ADR doze". O texto do sete não muda. É assim que a história fica inteira.
E para achar a decisão que vale hoje sobre um tema, procure os ADRs do tema e siga a corrente "substituída por" até chegar a um ADR aceito.
O formato original, de Michael Nygard, de dois mil e onze, tem cinco campos: título, contexto, decisão, status e consequências. E quatro status: proposta, aceita, obsoleta, quando deixou de valer sem substituto, e substituída. Nygard fala em uma ou duas páginas; este curso pede uma, para caber na leitura de quem decide.
Existem ferramentas de linha de comando que criam o arquivo numerado e fazem a ligação entre substituto e substituído. Mas uma pasta e um modelo de arquivo bastam.

#### A3 — Da premissa ao gatilho, em cinco passos

**TELA:** cinco degraus:
1. **Premissa**: "o catálogo fica abaixo de 1 milhão de profissionais"
2. **O número que a mede**: contagem de linhas da tabela de profissionais
3. **Onde é medido**: painel ou consulta agendada que alguém já olha (não medido? o ADR pede a medição primeiro)
4. **Limite e janela**: número que oscila → percentil (aula 6.2 §3) + janela: "p95 > 300 ms por 7 dias seguidos" (um dia abaixo zera); número que só cresce → sem janela, com **aviso antes** (ex.: 80% do limite)
5. **Quem recebe**: o dono do ADR, que reabre a decisão
Embaixo, duas colunas: "alarme de incidente: acorda alguém agora (aula 7.3 §4)" × "gatilho de revisão: a premissa venceu, reabrir com calma".

**NARRAÇÃO:**
Um gatilho bom sai da premissa, nunca de um "se crescer muito". São cinco passos.
Um: a premissa, em uma frase. "O catálogo fica abaixo de um milhão de profissionais."
Dois: o número que a mede. Aqui, a contagem de linhas da tabela de profissionais.
Três: onde ele é medido. Um painel, ou uma consulta agendada que alguém já olha. Se o número ainda não é medido, o ADR pede a medição primeiro.
Quatro: o limite e a janela. Para número que oscila, como a latência, use percentil e uma janela. "p95 acima de trezentos milissegundos por sete dias seguidos" quer dizer sete medidas diárias consecutivas acima do limite; um dia abaixo zera a contagem. Para número que só cresce, como o catálogo, a janela não é necessária. Mas vale um **aviso antes**, por exemplo em oitenta por cento do limite, para a revisão começar antes do problema.
Cinco: quem recebe. O dono do ADR, que reabre a decisão.
E um cuidado: gatilho de revisão não é alarme de incidente. O alarme acorda alguém agora, porque o sistema está quebrando. O gatilho diz que a premissa da decisão venceu, e que é hora de reabrir a escolha, com calma.

#### A4 — As perguntas fixas aplicadas às opções do ADR-007

**TELA:** a tabela (valores de exemplo), preenchida coluna a coluna:

| Pergunta | 1 · `LIKE '%…%'` | 2 · busca de texto do banco, com índice | 3 · motor de busca separado |
|---|---|---|---|
| Melhor para quê? | nada além do protótipo | achar por palavra, em português, com acento ou sem | relevância fina, sinônimos, erro de digitação, volume enorme |
| Medido como? | varre a tabela inteira a cada busca; não usa índice comum (aula 8.2 §3) | p95 da busca no painel | p95 da busca e atraso da cópia (idade) |
| O que acontece quando falha? | cai junto com o banco | cai junto com o banco | a busca cai sozinha; o resto segue, se houver plano B |
| Como eu desfaço? | trivial | apagar o índice e a coluna | desligar o motor, desmontar a alimentação por CDC |
| Quanto custa por mês? | zero a mais | o espaço do índice | máquinas do motor + tempo de quem opera (ex.: R$ 1.500/mês) |

Embaixo: "40 mil profissionais · 50 buscas/s → 1 ✗ (lê tudo) · 3 ✗ (paga o que ninguém pediu) · **2 ✓**". Nota: "efeito Lindy só em caso de empate".

**NARRAÇÃO:**
Agora, as perguntas fixas aplicadas às três opções do ADR da busca.
Melhor para quê? O `LIKE`, que procura um pedaço de texto em qualquer posição, não serve para nada além do protótipo. A busca de texto do próprio banco acha por palavra, em português, com acento ou sem. O motor de busca separado dá relevância fina, sinônimos, erro de digitação e volume enorme.
Medido como? O `LIKE` varre a tabela inteira a cada busca, porque não usa um índice comum. Na busca do banco, olha-se o p95 no painel. No motor, o p95 e também o atraso da cópia, porque ele recebe os dados depois do banco.
O que acontece quando falha? As duas primeiras caem junto com o banco. O motor cai sozinho, e o resto do app segue, se houver plano B.
Como eu desfaço? O `LIKE` é trivial. A busca do banco: apagar o índice e a coluna. O motor: desligar e desmontar a alimentação por CDC, a captura das mudanças do banco.
Quanto custa por mês? O `LIKE`, nada a mais. A busca do banco, o espaço do índice. O motor, as máquinas e o tempo de quem opera; no exemplo, uns mil e quinhentos reais por mês.
Com quarenta mil profissionais e cinquenta buscas por segundo, a opção um falha no "medido como", porque cada busca lê tudo. A três paga por capacidades que nenhum requisito pediu. A dois ganha sem precisar de desempate. O efeito Lindy só entraria se duas opções empatassem depois dessas cinco perguntas.

#### A5 — O resumo de três linhas, com a fonte de cada número

**TELA:** um resumo de três linhas, cada uma com um número e uma etiqueta de fonte:
- **Custo por mês** · fonte: as linhas da fatura da nuvem que a decisão cria (máquina, armazenamento, licença); fatura anual ÷ 12
- **Risco evitado** · fonte: registro de incidentes do último trimestre → "2 h + 1 h 30 + 4 h = **7 h 30** no trimestre"
- **O que destrava** · fonte: a meta que depende da decisão → "lançar a busca por especialidade, pedida por 30% das clínicas na pesquisa de outubro"
Embaixo, uma linha "risco: não medido" e o pedido que muda: "primeiro, duas semanas de medição". Por fim, um número sem etiqueta de fonte sendo riscado do resumo.

**NARRAÇÃO:**
Por último, o resumo de três linhas para quem decide. Cada linha leva um número e o lugar de onde ele saiu.
**Custo por mês**: some as linhas da fatura da nuvem que a decisão cria, como máquina, armazenamento e licença. Fatura anual se divide por doze.
**Risco evitado, com evidência**: no registro de incidentes, conte quantos incidentes do último trimestre a decisão teria evitado, e some as horas de cada um. Três incidentes, de duas horas, uma hora e meia e quatro horas, somam sete horas e meia no trimestre.
**O que destrava**: a funcionalidade ou a meta que depende da decisão, com o seu número quando houver. Por exemplo: lançar a busca por especialidade, pedida por trinta por cento das clínicas na pesquisa de outubro.
Quando a medida não existe, o resumo diz isso: "risco: não medido". E o pedido muda: primeiro, duas semanas de medição.
Um número sem fonte, por mais plausível que pareça, sai do resumo.

### 9. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto, dentro do repositório do projeto-espinha (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Escreva o rascunho de um ADR para a busca de profissionais, com estes números: 40 mil profissionais, pico de 50 buscas/s, meta p95 de 300 ms. Campos: título, status, contexto, opções, decisão, o que eu abro mão, dívida, premissa e revisar quando. Não invente número que eu não dei." A resposta entra, curta (exemplo plausível):
- "ADR-007 · Busca de profissionais com a busca de texto do banco · status: proposta"
- "Premissa: catálogo abaixo de 1 milhão; uma língua."
- "Revisar quando: p95 acima de 300 ms por 7 dias, ou catálogo acima de 1 milhão."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "todos os campos, incluindo premissa e gatilho", "status 'proposta', não 'aceita'", "os números são os que você deu".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Entregue os seus números e peça o rascunho do ADR, com todos os campos, e com a ordem de não inventar número.
Confira com a aula. Estão lá os campos, incluindo os dois que este curso acrescenta: a premissa e o gatilho de revisão. O status é "proposta": quem aceita é a revisão, não a IA. E cada número do contexto é um dos que você deu.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Ataque a premissa: qual vence primeiro, e como eu vigio? Escreva o gatilho nos cinco passos, passe as três opções pelas perguntas fixas, e escreva o resumo de três linhas para a diretoria." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "custo: R$ 1.200 por mês · risco evitado: 99,9% de disponibilidade" (sem fonte) ✗ "número sem fonte sai do resumo (A5)"
- "revisar quando o catálogo crescer muito" ✗ "não é gatilho: falta o número, onde se mede e quem recebe (A3)"
- "editei o ADR-007 para trocar a decisão" ✗ "ADR aceito não se edita: escreva o ADR-012, que o substitui (A2)"

**NARRAÇÃO:**
Agora, aprofundando. Peça que ela ataque a premissa, escreva o gatilho nos cinco passos, passe as opções pelas perguntas fixas e monte o resumo de três linhas.
Na revisão, três erros típicos. Primeiro, a origem de cada número. Assistentes completam lacunas com valores que parecem plausíveis e não vieram de lugar nenhum. Cada número precisa da sua fonte: a fatura, o painel, o registro de incidentes. Segundo, o gatilho. "Revisar se crescer muito" não é gatilho; um gatilho é um número que um painel consegue vigiar, com quem recebe o aviso. Terceiro, editar um ADR aceito para mudar a decisão. A história se perde. O certo é um ADR novo, que substitui o antigo.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um ADR guarda a decisão, o porquê, o preço e a premissa. E diz, com um número, quando a decisão precisa ser revista.
Na próxima aula: o projeto final, em que você redesenha o seu projeto-espinha inteiro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No caso do Ariane 5, as três conversões ficaram sem proteção por descuido? O que faltou, de verdade? E por que a unidade reserva não salvou o voo? (→ §1, A1)
2. O ADR-007 tem o gatilho "p95 da busca acima de 300 ms por 7 dias seguidos". O painel mostra o p95 diário dos últimos 10 dias, do mais antigo ao mais recente: 240, 250, 310, 260, 320, 330, 335, 340, 350, 345 ms. Você reabre a decisão hoje? O que faz? (→ §3, A3)
3. O ADR da escolha do banco termina com "revisar se o sistema crescer muito". O que está errado, e como você reescreve? (→ §9, A3)

<details><summary>Respostas</summary>

1. Não foi descuido: houve uma análise, e a justificativa era que, no foguete anterior, aqueles valores ficavam longe do limite (e havia uma meta de carga do processador). Faltou registrar essa premissa junto do código, para que alguém a revisse quando o contexto mudou. A reserva rodava o mesmo programa: a mesma premissa falhou nas duas unidades (ver §1 e A1).
2. Ainda não, pela letra do gatilho: os 7 dias mais recentes são 260, 320, 330, 335, 340, 350 e 345, e o primeiro deles está abaixo de 300; são 6 dias seguidos acima. Mas a tendência é clara: avise o dono do ADR, comece a juntar os números da revisão (catálogo, consultas mais lentas) e, se amanhã o p95 passar de 300 de novo, o gatilho dispara. Um gatilho com janela existe para não reabrir por um dia ruim, e não para ignorar a tendência (ver §3 e A3).
3. O gatilho é vago: ninguém sabe quando ele dispara, e nenhum painel consegue vigiá-lo. Um gatilho é um número ligado à premissa, com janela, por exemplo "p95 da consulta principal acima de 300 ms por 7 dias seguidos, ou mais de 500 escritas por segundo no pico" (valores de exemplo) (ver §9 e A3).
</details>

---

## Exercício (≈ 45 min, fora do vídeo; é o primeiro entregável do projeto final)

Escreva **3 ADRs** do seu projeto-espinha, com os campos da aula, em até uma página cada:

1. **A escolha do banco de dados** (Módulo 8): use o padrão de acesso e a consistência que você precisa, não o nome da tecnologia.
2. **Uma peça que você colocou** porque um número pediu (cache, fila, réplica, busca): escreva o número.
3. **Uma peça que você decidiu NÃO colocar** (sharding, um broker de mensagens, microsserviços): escreva a premissa e o gatilho que fariam você mudar de ideia.

Em cada um, comece com o resumo de três linhas para quem decide: custo por mês, risco evitado com a evidência medida, o que a decisão destrava. Passe as opções pelas perguntas fixas da aula; se duas empatarem, diga qual desempate usou.

Bônus, com a sua IA: dê um dos seus ADRs ao Claude Code, ou à IA que você usa, e peça: "qual premissa deste ADR é mais provável de vencer primeiro, e que número eu deveria vigiar?". Responda você antes de ler a resposta dela.

## Frase-resumo

> **Um ADR guarda a decisão, o porquê, o preço e a premissa, e diz com um número quando a decisão precisa ser revista.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| ADR (registro de decisão de arquitetura) | documento curto, um por decisão, com contexto, opções, decisão e consequências |
| Status do ADR | proposta, aceita ou substituída; um ADR aceito não se edita, é substituído por outro |
| Premissa | o que precisa continuar verdadeiro para a decisão valer |
| Gatilho de revisão | o número que, se mudar, manda reabrir a decisão |
| Dívida técnica registrada | atalho escolhido de propósito, com motivo, dono e gatilho de pagamento |
| Apodrecimento do código | a piora sem registro: o código degrada e ninguém sabe mais por quê |
| Triângulo de ferro | escopo, prazo e custo; quando os três travam, quem cede é a qualidade |
| Perguntas fixas do arquiteto | melhor para quê? medido como? o que acontece quando falha? como desfaço? quanto custa por mês? |
| Efeito Lindy | a ideia de que uma tecnologia que já dura há muito tende a durar mais; aqui, só como desempate |
| Resumo para quem decide | as três linhas do topo do ADR: custo por mês, risco evitado com evidência, o que destrava |
| Obsoleta (status) | no formato original de Nygard, o ADR que deixou de valer sem que outro o substitua (A2) |
| Janela do gatilho | por quanto tempo o número precisa passar do limite para o gatilho disparar, por exemplo "7 dias seguidos"; evita reabrir por um dia ruim (A3) |
| Falha de modo comum (revista) | cópias redundantes que falham juntas porque compartilham a mesma causa, como o mesmo programa (aula 7.2) |
