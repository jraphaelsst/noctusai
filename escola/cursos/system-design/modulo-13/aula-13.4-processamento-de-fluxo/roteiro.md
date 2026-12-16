# Aula 13.4 — Processamento de fluxo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~10,1 min de narração (≈ 1.765 palavras a ~175 palavras/min, das quais 698 na seção "Aprofundando" e 305 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando processar na hora em que acontece: entrada sem fim, cada evento tratado ao chegar, janelas de tempo (fixa, deslizante, de sessão) para contar e somar, a diferença entre a hora do evento e a hora da chegada, a marca d'água com a tolerância escolhida pelo atraso medido (e a regra escrita para o evento atrasado), o custo de operar estado que precisa sobreviver a quedas e o atraso do consumidor como sinal de saúde. |
| Pré-requisito | Aulas 13.2 (log de eventos) e 13.3 (lote) |
| Fontes (internas, não narradas) | **Aula parcial no material do especialista:** ele mostra só o consumo de um log em tempo real, sem janelas nem agregação, em `E1:V12` [37:00–38:00] (um grupo de consumidores filtra gols, cartões e substituições e mantém o estado atual da partida num cache). Núcleo: DDIA cap. 11 (fluxos; hora do evento × hora do processamento; janelas fixas, deslizantes e de sessão; junção de fluxo com tabela; tolerância a falha com checkpoints; idempotência) · Akidau et al., *The Dataflow Model* (VLDB, 2015) (janelas, marcas d'água, eventos atrasados) · documentação do Apache Flink e do Kafka Streams (estado, checkpoints, a semântica "exatamente uma vez" dentro da ferramenta; marcas d'água e *allowed lateness*) · documentação do Apache Kafka (monitorar o atraso do consumidor) |
| Flags de precisão ensinadas | a aprovação de uma compra no cartão é uma chamada síncrona de milissegundos; o fluxo **mantém pronto** o que essa decisão consulta (contagens recentes por cartão), não decide no lugar dela · "exatamente uma vez" de uma ferramenta de fluxo vale para o estado dentro dela e para destinos transacionais (transações do Kafka, *sinks* do Flink com confirmação em duas fases); efeitos externos (e-mail, cobrança) continuam pedindo idempotência |
| Aplicação de referência | antifraude de cartão de crédito · posição do entregador num app de delivery, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (medir o atraso real em percentis e o relógio do aparelho, cálculo da marca d'água, janelas por evento e tamanho do estado, consumidor de janela em pseudocódigo com checkpoint casado ao offset, atraso em segundos); ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um cartão de crédito genérico passa numa maquininha, etiqueta "São Paulo · 14:02". Dois minutos depois, o mesmo cartão aparece num site, etiqueta "outro país · 14:04" (valores de exemplo). Antes de a segunda compra ser aprovada, um alerta acende na peça Cliente: "compra suspeita bloqueada".

**NARRAÇÃO:**
Seu cartão passa numa loja em São Paulo. Dois minutos depois, alguém tenta usar o mesmo cartão num site de outro país. O banco recusa a segunda compra e te manda um alerta.
Se essa conta fosse feita num lote de madrugada, o alerta chegaria amanhã. Tarde demais. Aqui, a resposta perde valor a cada segundo.

### 2. O conceito: uma entrada que não acaba (≈ 1 min)

**TELA:** a variante log da peça Fila como uma fileira de slots numerados que não para de crescer para a direita. Um worker (a peça Servidor (API) com a engrenagem) lê cada slot assim que ele aparece e atualiza um cartão ao lado, "estado: compras recentes por cartão". A palavra "fim?" aparece no fim da fileira e é riscada.

**NARRAÇÃO:**
No **processamento de fluxo**, a entrada não tem fim. Os eventos chegam o tempo todo, e cada um é tratado assim que chega, em milissegundos ou segundos.
Normalmente esses eventos vêm de um log, como o que você viu duas aulas atrás. O processador lê, faz a conta e grava o resultado em algum lugar: um alerta, um contador, um painel.
Repare na diferença em relação ao lote. No lote, você sabia quando a entrada acabava. No fluxo, não existe "acabou". Então, se a pergunta é "quantas compras este cartão fez?", você precisa completar: **em que intervalo de tempo?**

### 3. Janelas e a hora do evento (≈ 1 min 30 s)

**TELA:** a fileira é cortada em janelas. Primeiro, blocos de 5 minutos lado a lado, rótulo "fixa". Depois, uma moldura de 5 minutos que desliza junto com os eventos, rótulo "deslizante". Depois, eventos agrupados por pausas, rótulo "sessão". Por fim, um evento com a etiqueta "aconteceu 14:03 · chegou 14:09" entra atrasado; ele cai na janela errada com halo de alerta e, em seguida, é movido para a janela certa, a das 14:00–14:05. Depois, uma linha vertical tracejada, "marca d'água", anda atrás dos eventos; quando ela passa das 14:05 mais a tolerância de 2 min, a janela 14:00–14:05 fecha com um cadeado. Um evento que chega depois do cadeado se divide em três setas: "descartar e contar", "corrigir o resultado" e "separar para análise". Ao lado, um histograma pequeno, "atraso medido": 99% abaixo de 2 min (valores de exemplo).

**NARRAÇÃO:**
Para isso existem as **janelas**. Uma janela fixa corta o tempo em blocos, por exemplo de cinco em cinco minutos. Uma janela deslizante olha sempre para os últimos cinco minutos. Uma janela de sessão agrupa eventos que vêm juntos e fecha depois de uma pausa.
A regra antifraude vira algo como: "mais de três compras em cinco minutos, em cidades diferentes".
Só que existe uma armadilha. Um celular passa por um túnel, perde o sinal e manda o evento seis minutos depois. Ele **aconteceu** às catorze e três, mas **chegou** às catorze e nove. Se você conta pela hora da chegada, ele cai na janela errada.
Processadores sérios contam pela **hora do evento** e decidem quanto tempo esperar pelos atrasados antes de fechar a janela. Esperar mais deixa a conta mais certa; esperar menos deixa a resposta mais rápida.
Essa espera tem nome: **marca d'água**. É a estimativa do processador de que "eventos mais antigos que tal hora já chegaram". Quando ela passa do fim da janela, a janela fecha.
E o evento que chega depois disso? Você escolhe, e escreve a escolha: descartar e contar quantos foram, corrigir o resultado já enviado, ou separar para análise. Para escolher a tolerância, não chute: meça o atraso real. Se noventa e nove por cento chegam em menos de dois minutos, dois minutos é um bom começo.

### 4. Exemplo real: o entregador no mapa (≈ 40 s)

**TELA:** um mapa simples com um ícone genérico de moto emitindo um ponto de dado a cada poucos segundos. A tela da peça Cliente mostra só o último ponto. Ao lado, um painel "operações" com a lista "entregadores parados há mais de 10 min" (valores de exemplo), e um deles acende.

**NARRAÇÃO:**
No app de entrega, o celular do entregador manda a posição a cada poucos segundos. A tela do cliente só precisa da **última** posição. Já o time de operações quer saber quem está parado há mais de dez minutos.
É a mesma entrada com duas contas diferentes, as duas feitas enquanto os eventos chegam. Uma guarda só o valor mais recente; a outra precisa de uma janela de tempo.
E guardar só o último ponto também é uma escolha de custo: a tela não precisa do caminho inteiro de cada entregador, guardado para sempre.

### 5. O que você abre mão (≈ 1 min)

**TELA:** o worker guarda o cartão "estado". De tempos em tempos, uma cópia do estado é salva com o rótulo "checkpoint". O worker cai (✗); volta, carrega o último checkpoint e relê alguns slots do log. Um mesmo evento passa duas vezes; uma checagem "já contado?" impede a contagem em dobro. Por fim, um mostrador sobre o worker: "atraso do consumidor: 3 s → 4 min" (valores de exemplo), com o halo de alerta.

**NARRAÇÃO:**
Fluxo é mais difícil de operar que lote. O processador guarda estado, como as compras recentes de cada cartão, e precisa salvar esse estado de tempos em tempos para sobreviver a uma queda. Quando volta, ele relê alguns eventos.
Algumas ferramentas prometem processar "exatamente uma vez". Leia a letra miúda: isso vale para o estado dentro delas e para destinos que participam da transação, como outro tópico do log. Um e-mail ou uma cobrança disparados para fora continuam precisando de idempotência.
E corrigir um erro custa mais. No lote, você roda de novo. No fluxo, você só reprocessa se o log ainda guarda os eventos antigos.
O sinal de saúde de um fluxo é o **atraso do consumidor**: quanto tempo ele está atrás do evento mais novo. Vigie em segundos, não em número de mensagens. Um antifraude quatro minutos atrasado está funcionando, mas responde a perguntas que já passaram.

### 6. Da prática (≈ 45 s)

**TELA:** o placar ao vivo da aula 13.2: um grupo de consumidores lê o log de lances, ignora tudo que não é gol, cartão ou substituição, e grava o estado atual da partida na peça Cache. Nenhuma janela aparece. Depois, na cena do cartão de crédito, uma seta síncrona "aprovar?" vai do Servidor (API) até um cartão "contagens recentes deste cartão", que o fluxo mantém atualizado ao fundo.

**NARRAÇÃO:**
No placar ao vivo, o fluxo é simples: um grupo de consumidores lê os lances, filtra o que interessa e grava o estado atual da partida num cache. Não tem janela, não tem ferramenta especial. Muito fluxo na vida real é só isso, e está ótimo.
Uma ferramenta de fluxo dedicada entra quando você precisa de janelas pela hora do evento, de juntar fluxos ou de guardar muito estado.
E um detalhe sobre o antifraude: a aprovação da compra é uma chamada síncrona, de milissegundos. O fluxo não decide no lugar dela. Ele mantém pronto, atualizado, o que essa decisão consulta.

### 7. Aprofundando (≈ 4 min)

**TELA:** o fluxo de eventos da seção 2 volta, correndo da esquerda para a direita sobre janelas de 1 minuto. Cinco etiquetas se acendem: "A1 medir o atraso", "A2 marca d'água", "A3 estado", "A4 consumidor por dentro", "A5 atraso em segundos".

**NARRAÇÃO:**
Até aqui, o básico: janelas, hora do evento, marca d'água e checkpoint. Agora, como escolher os números e como isso funciona por dentro.

#### A1 — Como medir o atraso real, para escolher a tolerância

**TELA:** um evento com duas etiquetas: `hora_evento = 14:03:10` (posta pelo celular) e `hora_chegada = 14:03:55` (anotada por quem recebe); a conta `atraso = 45 s`. Depois, um histograma de atrasos de alguns dias, com duas marcas: "p99 = 2 min" e "p99,9 = 25 min" (valores de exemplo). A tolerância é posta sobre o p99. Por fim, um evento com `hora_evento` "amanhã" chega hoje e é desviado para uma caixa "separados: hora no futuro".

**NARRAÇÃO:**
Como escolher a tolerância da marca d'água? Medindo.
Cada evento carrega a hora em que aconteceu, posta pelo celular ou pelo sistema que o gerou. Quem recebe anota a hora da chegada. Para cada evento, o atraso é a chegada menos a hora do evento.
Junte os atrasos de alguns dias e olhe os percentis, da aula seis ponto dois. "Noventa e nove por cento chegam em menos de dois minutos" é o percentil noventa e nove desse atraso. A tolerância começa por ele.
E se o p noventa e nove vírgula nove for vinte e cinco minutos? Esperar vinte e cinco minutos para acertar zero vírgula nove por cento a mais raramente compensa. A regra do evento atrasado, da seção três, cuida desse resto.
Um cuidado: a hora do evento vem do relógio do aparelho. E ele pode estar errado. Um celular com o relógio adiantado um dia manda eventos "do futuro". Por isso o processador costuma recusar, ou separar, eventos com hora muito à frente da chegada.

#### A2 — Como a marca d'água é calculada

**TELA:** a regra no topo: `marca d'água = maior hora de evento já vista − tolerância (2 min)`. A janela "14:00–14:05" aberta. Chega um evento das 14:06: a marca d'água vai para 14:04; a janela continua aberta. Chega um das 14:07:30: a marca d'água vai para 14:05:30, passa o fim da janela, e a janela fecha e emite o resultado. Um evento das 14:03 chega depois disso e ganha o rótulo "atrasado". No canto, o código do Flink: `WatermarkStrategy.forBoundedOutOfOrderness(Duration.ofMinutes(2))`.

**NARRAÇÃO:**
O jeito mais comum de calcular a marca d'água é: a maior hora de evento já vista, menos a tolerância.
Exemplo, com tolerância de dois minutos. Chegou um evento das catorze e seis. A marca d'água vai para catorze e quatro. A janela das catorze às catorze e cinco ainda está aberta.
Chega um evento das catorze, sete e trinta. A marca d'água vai para catorze, cinco e trinta. Passou do fim da janela: ela fecha e emite o resultado.
Um evento das catorze e três que chegar depois disso é um evento atrasado.
No Flink, essa regra se escreve numa linha, como está na tela.

**TELA:** de madrugada, o fluxo para: nenhum evento novo. A marca d'água congela, e a última janela fica aberta com um relógio girando. Um cartão: "avançar a marca d'água por tempo ocioso: configuração da ferramenta; no código feito à mão, alguém precisa pensar nisso".

**NARRAÇÃO:**
Repare na consequência: a janela só fecha quando **chegam eventos mais novos**.
Se o fluxo para, de madrugada por exemplo, a marca d'água para junto. E a última janela fica aberta, esperando.
As ferramentas têm configuração para avançar a marca d'água quando o fluxo fica ocioso. Em código feito à mão, alguém precisa pensar nisso.

#### A3 — Quantas janelas cada evento toca, e quanto estado isso custa

**TELA:** um evento das 14:03. Na janela fixa, ele cai numa caixa só. Na janela deslizante de 5 min que anda de 1 em 1 min, ele acende cinco caixas sobrepostas. A conta: `estado ≈ chaves ativas × janelas abertas por chave × tamanho da contagem = 2.000.000 × 5 × 16 bytes = 160 MB` (valores de exemplo). Um selo: "cabe em memória · precisa de checkpoint".

**NARRAÇÃO:**
Quanto estado o processador guarda? Depende de quantas janelas cada evento toca.
Numa janela fixa, cada evento cai em uma janela.
Numa janela deslizante de cinco minutos, que anda de um em um minuto, cada evento cai em cinco janelas. E o processador mantém cinco contagens por chave.
O estado cresce com: chaves ativas, vezes janelas abertas por chave, vezes o tamanho de cada contagem. Dois milhões de cartões ativos, cinco janelas, dezesseis bytes por contagem: cento e sessenta megabytes.
Cabe em memória. Mas precisa sobreviver a uma queda. É para isso que serve o checkpoint.

#### A4 — Um consumidor de janela, por dentro

**TELA:** o pseudocódigo, linha a linha, cada linha destacada quando a narração fala dela:
```
para cada evento lido do log:
    janela = inicio_do_minuto(evento.hora_evento)        # hora do EVENTO, não now()
    se janela já foi fechada: aplicar a regra do atrasado (contar/corrigir/separar)
    senão: contagem[janela] += 1
    marca = max(marca, evento.hora_evento) − tolerância
    para cada janela com fim <= marca: emitir(janela, contagem[janela]); fechar(janela)
a cada N segundos (checkpoint):
    numa MESMA transação: gravar contagens abertas + offset do último evento lido
```

**NARRAÇÃO:**
Agora, um consumidor de janela por dentro. É o que o exercício pede à IA, e é com isto que você vai comparar.
Para cada evento lido do log, a janela sai da hora do **evento**, não do relógio de agora.
Se aquela janela já fechou, aplica-se a regra do atrasado: contar à parte, corrigir, ou separar. Se não, soma um na contagem.
Depois, a marca d'água avança, pela regra do A2. E toda janela que terminou antes da marca é emitida e fechada.

**TELA:** o checkpoint em destaque: duas caixas, "contagens abertas" e "offset do último evento lido", entrando juntas numa mesma transação. Depois, dois cenários errados lado a lado: "ponteiro antes, contagens depois → queda no meio → eventos perdidos" e "contagens antes, ponteiro depois → queda no meio → eventos contados duas vezes". Um cartão: "Flink e Kafka Streams fazem esse casamento; no código feito à mão, é com você".

**NARRAÇÃO:**
E repare no checkpoint. As contagens e o ponteiro do log são gravados **juntos**, na mesma transação.
Se o processo cai, ele volta com contagens e ponteiro do mesmo instante. Relê só o que veio depois. Nada é contado em dobro.
Se gravasse o ponteiro antes das contagens, uma queda no meio perderia eventos. Se gravasse as contagens antes do ponteiro, uma queda contaria eventos duas vezes.
Ferramentas como o Flink e o Kafka Streams fazem esse casamento por você. Num consumidor feito à mão, ele é sua responsabilidade.

#### A5 — Atraso do consumidor: de mensagens para segundos

**TELA:** dois mostradores. "LAG: 24.000 eventos" (aula 13.2, A2) e, ao lado, "atraso = agora − hora do evento mais recente processado". Uma conta de aproximação: `24.000 ÷ 400 por s ≈ 60 s` (valores de exemplo). O alarme é posto no mostrador em segundos.

**NARRAÇÃO:**
Na aula treze ponto dois você viu o lag, em número de eventos. Para o fluxo, o número que importa é tempo: agora, menos a hora do evento mais recente já processado.
Se você só tiver o lag, dá para aproximar: o lag dividido pela vazão do consumidor. Vinte e quatro mil eventos atrás, processando quatrocentos por segundo: uns sessenta segundos.
E o alarme é em segundos, porque é em segundos que a resposta perde valor.

### 8. Com a IA (≈ 1 min 45 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Um antifraude precisa saber se um cartão fez mais de três compras em cinco minutos. Isso é lote ou fluxo? O que é hora do evento e hora da chegada, e qual delas a janela usa?" A resposta (exemplo plausível): "Fluxo: a resposta perde valor a cada segundo. Janela deslizante de 5 min. Hora do evento: quando a compra aconteceu; hora da chegada: quando o processador recebeu. Use a hora da chegada, que é mais confiável." Cartão "confira": "fluxo ✓" · "janela de 5 min ✓" · "definições ✓" · "usar a chegada ✗ → a janela conta pela hora do evento (§3)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Descreva o antifraude da abertura e peça: lote ou fluxo, as duas horas, e qual delas a janela usa.
A resposta acerta o principal: é fluxo, porque o alerta perde valor a cada segundo; e propõe uma janela de cinco minutos. As definições das duas horas também estão certas.
Mas veja a recomendação: "use a hora da chegada, que é mais confiável". Aqui ela erra o centro da aula. O celular que saiu do túnel manda às catorze e nove uma compra das catorze e três. Pela chegada, ela cai na janela errada. A janela conta pela hora do evento. O relógio errado do aparelho existe, mas se trata à parte, como você viu no Aprofundando.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Escreva um consumidor que conta pedidos por minuto, pela hora do evento, com checkpoint. Escolha a tolerância a partir destes atrasos medidos: p99 = 1 min 50 s; p99,9 = 25 min." A resposta traz "tolerância: 2 min, pelo p99 ✓ (A1)". No código, três marcas se acendem: `janela = floor(time.time() / 60)`: "hora da máquina = hora da chegada ✗"; `contagens = {}`, nunca gravado: "estado só em memória ✗"; o offset gravado numa transação e as contagens em outra: "ponteiro e contagens separados ✗ → mesma transação (A4)". Embaixo, uma pergunta do aluno: "e se o fluxo parar de madrugada?" → "a marca d'água para junto (A2)".

**NARRAÇÃO:**
Agora, aprofundando. Peça o consumidor com a janela, a hora do evento, a tolerância e o checkpoint escritos no pedido. E dê a ela os atrasos medidos, para escolher a tolerância.
Na tolerância, ela costuma acertar: dois minutos, pelo p noventa e nove, e não vinte e cinco, pelo p noventa e nove vírgula nove. Confira com a A1.
No código, confira três coisas.
Primeiro, de onde vem a hora. É muito comum o código usar a hora do relógio da máquina, que é a hora da chegada, mesmo quando você pediu a do evento.
Segundo, onde fica o estado. Uma contagem guardada só na memória do processo some na primeira reinicialização.
Terceiro, se o checkpoint grava contagens e ponteiro juntos. Separados, uma queda no meio perde eventos ou conta em dobro.
E pergunte o que acontece quando o fluxo para de madrugada. Se a resposta não falar da marca d'água parada, a última janela fica aberta.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a fileira de slots correndo e uma janela deslizante sobre ela.

**NARRAÇÃO:**
Resumindo: fluxo é processar na hora em que acontece. A entrada não acaba, então você conta em janelas, pela hora do evento, e paga o preço de operar estado.
Na próxima aula: usar eventos para desacoplar serviços inteiros.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um painel mostra "pedidos por minuto", e toda noite, quando os celulares sincronizam o que ficou sem sinal, o gráfico das horas anteriores fica errado. O que o processador está fazendo e o que você muda? (→ §3, A1)
2. Um evento aconteceu às 14:03 e chegou às 14:09. Em qual janela de cinco minutos ele deve entrar, e por quê? (→ §3)
3. A ferramenta de fluxo promete "exatamente uma vez". O e-mail de alerta de fraude ainda precisa ser idempotente? Por quê? (→ §5)

<details><summary>Respostas</summary>

1. Está contando pela hora da chegada, ou fechando as janelas cedo demais. Conte pela hora do evento, escolha a tolerância medindo o atraso real (marca d'água) e decida, por escrito, o que fazer com quem chega depois: descartar e contar, corrigir o resultado ou separar (§3; como medir o atraso, A1).
2. Na janela das 14:00 às 14:05, porque a conta é feita pela hora do evento (quando aconteceu), não pela hora da chegada (§3).
3. Sim. A promessa vale para o estado dentro da ferramenta; um efeito externo, como o envio de um e-mail, pode se repetir depois de uma queda e precisa de idempotência (§5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para cada caso, escolha **lote** ou **fluxo** e diga quanto atraso é aceitável:
   a) bloquear uma compra suspeita no cartão;
   b) o relatório de vendas do mês;
   c) mostrar ao cliente onde está o entregador;
   d) recalcular as recomendações de produtos de cada cliente;
   e) avisar o time quando a fila de pedidos passar de 500 (valor de exemplo).
2. Para um caso de fluxo, escreva a regra com a janela: tipo de janela, tamanho e o que é contado.
3. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para escrever um consumidor que conta pedidos por minuto lendo um log, pela hora do evento. Antes de aceitar, responda: o que ele faz com um evento que chega atrasado? E se ele cair e reler eventos? Compare com o pseudocódigo de A4 da seção "Aprofundando".

## Frase-resumo

> **Fluxo é processar na hora em que acontece: a entrada não acaba, então você conta em janelas, pela hora do evento, e paga o preço de operar estado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Processamento de fluxo | tratar cada evento assim que ele chega, numa entrada que não tem fim |
| Janela | intervalo de tempo dentro do qual o fluxo conta ou soma eventos |
| Janela fixa | blocos de tempo do mesmo tamanho, lado a lado, sem sobreposição |
| Janela deslizante | intervalo que anda junto com o tempo ("os últimos cinco minutos") |
| Janela de sessão | agrupa eventos próximos e fecha depois de uma pausa |
| Hora do evento × hora da chegada | quando o fato aconteceu × quando o sistema recebeu a notícia dele |
| Estado (no fluxo) | o que o processador guarda entre um evento e outro, como contagens recentes |
| Checkpoint | cópia salva do estado, para o processador retomar depois de uma queda |
| Marca d'água | a estimativa de que eventos mais antigos que certa hora já chegaram; quando passa do fim da janela, ela fecha |
| Evento atrasado | evento que chega depois de a janela dele fechar; a regra diz se é descartado, corrige o resultado ou é separado |
| Atraso do consumidor | quanto tempo o processador está atrás do evento mais novo; o principal sinal de saúde do fluxo |
| Tolerância (da marca d'água) | quanto o processador espera pelos atrasados: marca d'água = maior hora de evento vista − tolerância (A2) |
