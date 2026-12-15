# Aula 0.5 — Não construa o que você não precisa (KISS e YAGNI)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~9,5 min de narração (≈ 1.668 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece over-engineering (e o erro oposto, a falta de engenharia), projeta para a carga real medida e registra conscientemente os atalhos que toma. |
| Pré-requisito | Aulas 0.1 a 0.4 |
| Fontes (internas, não narradas) | DDIA cap. 1 (p. 8, cortar caminho com consciência; p. 16, produto inicial e carga hipotética) · S3 insights I1-56, I1-62, I1-63, I2-10, I2-31 · Martin Fowler, "Yagni" (2015): vale para capacidade especulativa, não para deixar o código difícil de mudar · E1, vídeo `E1:V47` [00:01–05:00] (todos os meios de pagamento no dia 1; origem do YAGNI no XP) · `E1:V58` [05:30–06:30] (portão antes do muro) · `E1:V36` [13:54–19:00] (excesso × falta de engenharia) · `E1:V15` [06:01–06:32] (3 milhões de envios/dia ≈ 35 gravações/s; fator de pico nosso) · `E1:V44` [06:31–07:31] (MVP primeiro, microsserviços custam infraestrutura) · regra "IO que não controlamos + 2 implementações hoje (o Fake conta)": decisão #37 do mapa de necessidades. Não usados, por precisão: a técnica "refatore só quando necessário" (contraria Fowler), a sigla "SINE" (não existe; "simples ≠ fácil" é de Rich Hickey) e a frase atribuída a Da Vinci (atribuição falsa) · checagem de fatos 2026-12-15: M. Nygard, "Documenting Architecture Decisions", 15/11/2011, https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions (lido 2026-12-15) · M. Fowler, "Yagni", 26/05/2015 (quatro custos; não vale para refatorar), https://martinfowler.com/bliki/Yagni.html (lido 2026-12-15) |
| Aplicação de referência | pagamento só com cartão que nasce com 8 meios de pagamento (simulado) · serviço de arquivos com 3 milhões de envios/dia (caso de entrevista) · agenda de uma clínica pequena, simulada, no exercício (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P1, P2 e P3 do banco (`banco-de-perguntas.md`, 14 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): YAGNI na versão do Fowler, régua excesso × falta, 8 meios de pagamento com a regra das 2 implementações, conta de carga com pico; sai o exemplo dos dois times · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a conta de carga ganha a dimensão que importa nesse caso (bytes: ≈ 3 TB/dia no armazenamento de arquivos, não gravações no banco); nova seção 7 "Com a IA" (a IA escreve camadas de graça e exagera; pedir a versão mais simples e o que ficou de fora); teste reescrito em cenários (função de 300 linhas; a proposta da IA para a clínica); glossário: KISS com a sigla completa; marcadores de tempo recontados · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O8 e banco de 14 perguntas em `banco-de-perguntas.md`; narração sem mudança (776 palavras); nova seção "Para aprofundar" (A1 de onde vem o fator de pico; A2 a conta completa com unidades; A3 o registro de decisão; A4 os quatro custos de construir antes e como achar uma capacidade especulativa no código, que o exercício pedia); teste com ponteiros; glossário ganha "ADR" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um terreno vazio com um portão enorme e trancado no meio, sem nenhum muro em volta.

**NARRAÇÃO:**
Imagine alguém que compra um terreno e, antes de levantar qualquer muro, instala um portão de segurança caríssimo.
Parece ridículo. Mas em software isso acontece o tempo todo: começar pela melhoria, e não pelo problema.
Na aula passada, você aprendeu a pensar em trade-offs. Agora vem o erro mais comum de quem acabou de aprender: construir defesas para problemas que ainda não existem.

### 2. O conceito: KISS e YAGNI (≈ 1 min)

**TELA:** duas placas aparecem: "KISS: mantenha simples" e "YAGNI: você não vai precisar disso". Depois, uma régua horizontal. Na ponta esquerda, "falta de engenharia": uma única caixa com tudo dentro (tela, regra, banco, e-mail). Na ponta direita, "excesso de engenharia": dezenas de caixinhas e setas para um cadastro simples. Um ponto de dado desliza pela régua e para perto do meio, sob o rótulo "carga real, medida".

**NARRAÇÃO:**
Dois princípios protegem você disso.
O primeiro é o **KISS**, do inglês *Keep It Simple*: mantenha simples. Entre duas soluções que resolvem o problema, escolha a mais simples.
O segundo é o **YAGNI**, do inglês *You Aren't Gonna Need It*: você não vai precisar disso. Não construa hoje uma capacidade que só seria útil num futuro que talvez nunca chegue.
Não é preguiça. É custo. Toda peça a mais é mais uma coisa para entender, testar, operar e consertar.
Agora, um cuidado importante. O YAGNI fala de **capacidade especulativa**: uma funcionalidade ou uma estrutura para um cenário imaginado. Ele **não** autoriza deixar o código bagunçado. Manter o código fácil de mudar, refatorando aos poucos, é justamente o que deixa você adiar o resto com tranquilidade.
Pense numa régua. Numa ponta, o excesso de engenharia: uma tela de cadastro com vinte camadas. Na outra, a falta: tudo jogado num lugar só, sem estrutura nenhuma. Os dois são erros. O ponto certo da régua quem marca é a carga real, medida.

### 3. Exemplo: todos os meios de pagamento no dia um (≈ 50 s)

**TELA:** o app do aluno com um Servidor (API) no centro e oito conectores em volta: cartão, Pix, boleto, carteira digital, criptomoeda, dois gateways alternativos e "outro". Só o conector "cartão" acende; os outros sete ficam apagados e cinzentos. Depois, ao lado do conector aceso, aparecem duas etiquetas: "real" e "falso (para testes)".

**NARRAÇÃO:**
Um caso que todo programador já viveu. A tarefa é simples: aceitar pagamento com cartão.
Mas a cabeça começa a viajar. E se amanhã quiserem Pix, boleto, criptomoeda? E se o fornecedor ficar caro? Melhor deixar tudo pronto. Dias depois, existe um sistema cheio de camadas para oito meios de pagamento.
E na produção o cliente usa um só: o cartão. Os outros sete ficaram apagados, mas cada mudança agora atravessa todas aquelas camadas.
Então nunca se cria uma separação em volta do pagamento? Cria, quando ela já tem uso hoje. Uma regra simples: vale separar quando a peça conversa com algo que você não controla, como um serviço externo, **e** já existem duas implementações hoje. A real e uma falsa, que você usa nos testes, já são duas. Aí a separação não é aposta: está sendo usada agora.

### 4. Medir antes de escolher (≈ 55 s)

**TELA:** a conta aparece passo a passo: "3.000.000 de arquivos enviados por dia" → "÷ 86.400 s" → "≈ 35 gravações/s" → "× 10 no pico ≈ 350 gravações/s". Ao lado, a peça Banco de dados, com uma etiqueta "um banco comum dá conta". Depois, uma segunda conta, embaixo da primeira, chegando à peça Armazenamento de arquivos: "3.000.000 × 1 MB ≈ 3 TB por dia" → "≈ 90 TB por mês"; o halo de alerta passa do banco para o armazenamento. Nota: "valores de exemplo".

**NARRAÇÃO:**
O antídoto contra o portão sem muro é fazer a conta.
Um caso comum de entrevista é um serviço de arquivos com três milhões de envios por dia. Parece enorme. Divida pelos segundos do dia: dá umas trinta e cinco gravações por segundo. Mesmo com um pico de dez vezes isso, são umas trezentas e cinquenta. Um banco de dados comum, bem configurado, dá conta.
Quem pula essa conta costuma escolher logo um banco altamente distribuído, feito para outra escala, e paga o custo dele sem precisar.
E faça a conta de tudo, não só da que você esperava. O banco guarda só os dados de cada envio; o arquivo vai para um armazenamento de arquivos. Com um megabyte por arquivo, são uns três terabytes novos por dia, perto de noventa por mês. O peso desse sistema não está no banco: está em guardar e servir esses bytes. Medir mostra onde está o problema de verdade.

### 5. O que você abre mão (≈ 15 s)

**TELA:** um caderno de decisões se abre. Uma linha é escrita: "Sem réplica do banco por enquanto. Rever quando passar de 10 mil usuários."

**NARRAÇÃO:**
Simplicidade também tem preço: um dia, talvez você precise refazer uma parte.
Isso é aceitável, desde que seja uma decisão consciente, não um esquecimento. Por isso, todo atalho vira um registro: o que ficou de fora, por quê, e qual sinal faz a gente rever.

### 6. Da prática (≈ 25 s)

**TELA:** uma setinha percorre a ordem "sistema único bem organizado → monólito modular → serviço separado, quando houver motivo medido".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não comece um sistema novo com microsserviços. No começo, a prioridade é descobrir se o produto serve para alguém, e cada hora gasta com infraestrutura distribuída sai do produto.
Comece com um sistema único, bem dividido em módulos. As primeiras fronteiras quase sempre estão erradas, e num sistema único corrigir uma fronteira é mover código. Em microsserviços, é migrar dados entre sistemas.

### 7. Aprofundando (≈ 4 min 08 s)

**TELA:** a régua da seção 2 volta, de "falta de engenharia" a "excesso de engenharia", com o marcador "carga real, medida". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico: simples primeiro, e a carga medida decide. Agora, quatro partes para fazer isso de verdade: de onde vem o fator de pico, a conta completa com unidades, o registro de decisão e os quatro custos de construir antes da hora.

#### A1 — De onde vem o fator de pico

**TELA:** a conta da seção 4 com "× 10 no pico" circulado e uma interrogação: "de onde vem o 10?". Dois caminhos: "com dados" e "sem dados".

**NARRAÇÃO:**
Na conta dos arquivos, a gente usou um pico de dez vezes como exemplo. O seu número sai de um de dois caminhos.

**TELA:** caminho "com dados", valores de exemplo. Um gráfico de barras com 24 horas: "12.000 pedidos no dia ÷ 24 = 500 por hora (média)"; a barra mais alta: "2.000". A conta: "2.000 ÷ 500 = fator de pico 4". Depois, caminho "sem dados": um dia com só 8 horas acesas: "24 ÷ 8 = 3× a média do dia" + "margem para o minuto mais cheio" + carimbo "estimativa".

**NARRAÇÃO:**
Com dados: pegue a hora mais cheia e compare com a hora média. Um exemplo, com valores de exemplo: doze mil pedidos num dia dão doze mil dividido por vinte e quatro, quinhentos por hora, em média. Na hora mais cheia, foram dois mil. O fator de pico é dois mil dividido por quinhentos: quatro.
Sem dados: pense em quando as pessoas usam. Se quase todo o uso cabe em oito horas do dia, a média dentro dessas horas já é vinte e quatro dividido por oito: três vezes a média do dia inteiro. Some uma margem para o minuto mais cheio dentro da hora mais cheia, e anote que é uma estimativa.
O Módulo cinco aprofunda, com o fator de pico, o tráfego de fundo e a confiança de uma estimativa.

#### A2 — A conta completa, passo a passo, com unidades

**TELA:** quatro passos: "1 · por dia → por segundo: ÷ 86.400 (24 × 60 × 60)" · "2 · média → pico: × fator de pico" · "3 · bytes: quantidade × tamanho; por mês: × 30" · "4 · leituras também".

**NARRAÇÃO:**
Agora, a conta completa, em quatro passos.
Um: de por dia para por segundo, divida por oitenta e seis mil e quatrocentos, que são os segundos de um dia: vinte e quatro vezes sessenta vezes sessenta.
Dois: da média para o pico, multiplique pelo fator de pico.
Três: os bytes. Quantidade vezes o tamanho de cada item; e, para o mês, vezes trinta.
Quatro: as leituras também. Se cada item é visto muitas vezes, a leitura pode pesar mais que a gravação.

**TELA:** valores de exemplo: "500.000 fotos/dia · 2 MB cada · cada foto vista 50 vezes". Três contas acendem: "gravações: 500.000 ÷ 86.400 ≈ 6/s · pico 10× ≈ 60/s" · "bytes: 500.000 × 2 MB = 1.000.000 MB = 1 TB/dia ≈ 30 TB/mês" · "leituras: 500.000 × 50 = 25 milhões/dia ≈ 290/s em média". Embaixo, pequeno: "1 TB = 1.000 GB = 1.000.000 MB · TiB (base 2) ≈ 10% maior · para estimar, tanto faz".

**NARRAÇÃO:**
Um exemplo, com valores de exemplo. Um app recebe quinhentas mil fotos por dia, de dois megabytes cada, e cada foto é vista cinquenta vezes.
Gravações: quinhentas mil dividido por oitenta e seis mil e quatrocentos dá umas seis por segundo. Com pico de dez vezes, umas sessenta.
Bytes: quinhentas mil vezes dois megabytes dá um milhão de megabytes. Isso é um terabyte por dia, uns trinta terabytes por mês.
Leituras: quinhentas mil vezes cinquenta dá vinte e cinco milhões por dia, umas duzentas e noventa por segundo, em média. Bem mais que as seis gravações.
Sobre as unidades: aqui, um terabyte é mil gigabytes, ou um milhão de megabytes. Existem também as unidades de base dois, como o tebibyte, cerca de dez por cento maiores. Para estimar, tanto faz.

#### A3 — O registro de decisão

**TELA:** o caderno de decisões da seção 5 vira uma pasta de arquivos numerados: `docs/decisoes/0003-sem-replica-do-banco.md`. Selo: "ADR · *Architecture Decision Record* · Michael Nygard, 2011". O arquivo se abre com três campos: "o que foi decidido (e o que ficou de fora)" · "por quê (com o número)" · "quando rever (o sinal concreto)".

**NARRAÇÃO:**
Aquele registro de atalho tem nome: em inglês, **ADR**, de *Architecture Decision Record*, registro de decisão de arquitetura. É um formato proposto por Michael Nygard em dois mil e onze.
Cada decisão vira um arquivo curto, numerado, guardado junto do código. Ele tem três partes: o que foi decidido, e o que ficou de fora; por quê, com o número que sustentou a decisão; e quando rever, com o sinal concreto que reabre a decisão.

**TELA:** o exemplo preenchido: "Sem réplica de leitura do banco. · Por quê: pico medido de 40 consultas/s; banco abaixo de 30% de processador. · Rever quando: processador do banco > 70% no pico, ou > 10 mil usuários." Depois, um arquivo novo "0007" aparece ao lado com a linha "substitui a 0003"; o 0003 continua na pasta.

**NARRAÇÃO:**
Um exemplo. "Sem réplica de leitura do banco. Por quê: pico medido de quarenta consultas por segundo, e o banco fica abaixo de trinta por cento de processador. Rever quando: o processador do banco passar de setenta por cento no pico, ou o produto passar de dez mil usuários."
E uma decisão revista não apaga o registro antigo. Escreve-se um novo, que diz qual ele substitui.

#### A4 — Os quatro custos de construir antes, e como achar o que sobrou

**TELA:** os oito conectores de pagamento da seção 3, com sete apagados. Quatro etiquetas aparecem uma por vez: "1 · construir: os dias gastos" · "2 · atraso: o que deixou de ser entregue" · "3 · carregar: toda mudança atravessa as camadas, para sempre" · "4 · consertar: o Pix real é diferente do adivinhado". No canto: "Martin Fowler, 'Yagni', 2015". Os três primeiros ganham a etiqueta "paga mesmo acertando".

**NARRAÇÃO:**
No texto "Yagni", de dois mil e quinze, Martin Fowler separa o que custa construir uma capacidade antes da hora. Volte aos oito meios de pagamento.
O **custo de construir**: os dias gastos com as camadas e com os sete meios que ninguém usa.
O **custo do atraso**: o que deixou de ser entregue nesses dias.
O **custo de carregar**: toda mudança no pagamento atravessa as camadas extras, para sempre.
E o **custo de consertar**: quando o Pix chegar de verdade, as regras dele podem ser diferentes do que foi adivinhado, e a camada pronta precisa ser refeita.
Mesmo quem adivinha certo paga os três primeiros. Por isso a aposta quase nunca compensa.

**TELA:** uma lupa sobre um código genérico. Quatro achados se marcam: "código que nenhum caminho chama · opção de configuração que ninguém liga" · "interface com uma única implementação, e nenhuma falsa para testes" · "tabela ou coluna sempre vazia" · "comentário: 'para quando precisarmos' / 'para escalar no futuro'".

**NARRAÇÃO:**
E como achar uma capacidade especulativa num código? O exercício pede uma. Procure quatro sinais.
Código que nenhum caminho chama, ou uma opção de configuração que ninguém liga.
Uma interface com uma única implementação, e nenhuma versão falsa para os testes.
Uma tabela ou coluna sempre vazia.
E comentários como "para quando precisarmos" ou "para escalar no futuro".

### 8. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Faça a versão mais simples do cadastro de clientes que resolve hoje. Liste o que você deixou de fora e o número que faria cada coisa entrar." A resposta (exemplo): "um formulário e uma tabela 'clientes'. Deixei de fora: cache (entra quando houver muitos acessos) · fila de e-mails (entra quando o sistema crescer)". As palavras "muitos" e "crescer" ganham o halo de alerta e a etiqueta "qual número?".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça a versão mais simples que resolve, com a lista do que ficou de fora e o número que faria cada coisa entrar.
A versão veio simples, e isso é bom. Mas olhe a lista: o cache entra "quando houver muitos acessos", a fila "quando o sistema crescer". Muitos quantos? Crescer quanto? Sem número, ninguém sabe quando reabrir a decisão. Peça o número, medido: por exemplo, quantas consultas por segundo no pico.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "São 200 mil cadastros por dia, com pico de 4 vezes. Quantos por segundo no pico? Escreva o registro de decisão de não usar fila." A resposta (exemplo): "200.000 ÷ 3.600 ≈ 56 por segundo; no pico, ≈ 222" e um registro com só duas partes, "decisão" e "por quê". Depois, o código do cadastro sai do tile neutro "IA" como uma torre de camadas: "interface", "fábrica", "serviço", "repositório", com o comentário "para escalar no futuro". Marcas em tinta: "um dia = 86.400 s → ≈ 2,3 por segundo; pico ≈ 9 (A2)" · "falta 'quando rever' (A3)" · "interface com uma implementação só + 'para escalar no futuro' (A4)". Uma tesoura corta as camadas sem uso.

**NARRAÇÃO:**
Agora, aprofundando. Dê à IA um volume e o fator de pico, e peça a conta por segundo e o registro de decisão.
A conta veio errada na unidade: ela dividiu por três mil e seiscentos, os segundos de uma hora. Pelo A dois, um dia tem oitenta e seis mil e quatrocentos segundos: duzentos mil por dia dão uns dois vírgula três por segundo, e uns nove no pico. Não duzentos e vinte e dois.
O registro veio com duas partes. Falta a terceira do A três: quando rever, com o sinal concreto que reabre a decisão.
E o erro típico deste assunto: a IA escreve camadas de graça, e é justamente por isso que exagera. Interface, fábrica, serviço e repositório, tudo "para escalar no futuro". São dois sinais do A quatro. Para cada camada que ela insistir em manter, pergunte: isso tem duas implementações hoje? Se não tem, é aposta.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: projete para o problema que você tem, não para o que você imagina. Mantenha simples, meça antes de escolher e registre cada atalho com o motivo e a hora de rever.
Com isso, você fecha o Módulo 0. No próximo módulo, a gente desce para a base: como o computador e a rede funcionam de verdade.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega se recusa a quebrar uma função de 300 linhas que todo mundo tem medo de mexer, e justifica: "YAGNI". Ele está usando o princípio certo? Por quê? *(→ §2)*
2. Um sistema vai receber 2 milhões de pedidos por dia. Quantas gravações por segundo isso dá, em média, e o que essa conta diz sobre a escolha do banco? *(→ §4; A2)*
3. Para a agenda de uma clínica com 3 profissionais, a IA propôs uma interface de "provedor de calendário" com quatro implementações e um barramento de eventos. Pela regra da aula, o que fica, o que sai e o que você escreve sobre o que saiu? *(→ §3; §5)*

<details><summary>Respostas</summary>

1. Não. O YAGNI vale para capacidade especulativa (funcionalidades e estruturas para um futuro imaginado). Refatorar um código confuso que já é usado hoje não é especulação: é manter o código fácil de mudar, e é isso que permite adiar o resto com segurança. (§2)
2. 2.000.000 ÷ 86.400 ≈ 23 por segundo; com pico de 10×, uns 230. Um banco comum, bem configurado, dá conta: não há motivo, por essa carga, para um banco distribuído. (§4; A2)
3. A interface só fica se embrulha algo que você não controla (o calendário externo) **e** já tem duas implementações hoje: a real e uma falsa para os testes. As outras implementações e o barramento saem. Sobre o que saiu, escreva o registro: o que ficou de fora, por quê, e qual sinal faz rever (por exemplo, "uma segunda clínica pedindo outro calendário"). (§3; §5)
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Pense num projeto (seu, de um colega ou da empresa onde trabalha). Ache **uma peça** que foi construída "para o futuro" e ainda não é usada. Quanto ela custa para manter?
2. Agora o contrário: ache **um atalho** que foi tomado. Ele foi registrado? Escreva o registro que deveria existir, no formato: *o que foi pulado · por quê · quando rever*.
3. **Na ponta do lápis:** estime as gravações por segundo do seu projeto (por dia ÷ 86.400, vezes um fator de pico). Se não tiver um projeto, use a agenda de uma clínica pequena: 3 profissionais, 30 consultas por dia cada. O que essa conta diz sobre microsserviços para a clínica? Peça à IA que você usa (no piloto, o Claude Code) para refazer a conta e explicar cada passo, e confira se o resultado bate com o seu.
4. Uma frase: qual sinal concreto (número de usuários, de pedidos, de dados) faria você mudar a arquitetura desse projeto?

## Exercício: fechamento do módulo no projeto-espinha (≈ 40 min, fora do vídeo)

**Capacidade nova do módulo 0: a primeira "arquitetura atual".** Use o seu projeto do curso (a ficha da 00.1 e da 00.3). Se não tem um, use o padrão, a loja do aluno.

1. **O quadro "arquitetura atual"** (o mesmo desenho que as aulas usam): desenhe as cinco peças da aula 0.1 (banco, cache, busca, fila, lote). Acenda só as que o projeto precisa hoje; deixe as outras apagadas, em cinza.
2. **O ciclo do dado** (aula 0.2): siga a função principal do projeto do clique até o banco e de volta. Marque o que é dado original e o que seria cópia.
3. **As quatro situações** (aula 0.3): para cada peça acesa, diga o que acontece quando o projeto cresce, quando ela falha, quando há pico e quando o projeto muda.
4. **Um corte de YAGNI:** escolha uma peça apagada e escreva o registro "não entrou, e por quê", no formato *o que ficou de fora · por quê · que número faria ela entrar*.
5. **A decisão com número.** Feche com uma frase: "hoje o projeto mantém ___ peças acesas, porque ___". O número é o de peças mantidas.

Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para criticar o seu desenho. Antes de aceitar uma peça a mais, pergunte a carga que a justifica.

## Frase-resumo

> **Projete para o problema que você tem, não para o que você imagina. Meça antes de escolher e registre cada atalho com o motivo e a hora de rever.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| KISS | *Keep It Simple, Stupid* (o último S é uma provocação; a ideia é "mantenha simples"): entre duas soluções que funcionam, escolha a mais simples |
| YAGNI | *You Aren't Gonna Need It*: não construa hoje uma capacidade que só seria útil num futuro incerto; não vale como desculpa para não refatorar |
| Capacidade especulativa | funcionalidade ou estrutura feita para um cenário imaginado, sem uso hoje |
| Over-engineering | excesso de engenharia: complexidade acima do que o problema pede |
| Under-engineering | falta de engenharia: tudo num lugar só, sem estrutura, difícil de mudar |
| Fator de pico | quantas vezes a carga do momento mais cheio supera a média |
| Monólito modular | um sistema único, organizado por dentro em módulos separados por assunto |
| Microsserviços | o sistema dividido em vários serviços independentes, cada um com seu deploy |
| Registro de decisão | anotação do que foi decidido, por quê e quando rever |
| ADR | sigla em inglês para registro de decisão de arquitetura (*Architecture Decision Record*) |
