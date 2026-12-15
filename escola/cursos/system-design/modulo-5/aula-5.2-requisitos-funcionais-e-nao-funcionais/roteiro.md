# Aula 5.2 — Requisitos funcionais e não funcionais

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~10,0 min de narração (≈ 1745 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o que o sistema faz (requisito funcional) de como ele precisa se comportar (requisito não funcional), e escreve cada requisito não funcional com um número que dá para medir (percentil no lugar da média, com a janela de medida). |
| Pré-requisito | Aula 5.1 |
| Fontes (internas, não narradas) | DDIA cap. 1 (vocabulário de requisitos; confiabilidade, escalabilidade, manutenibilidade) · S3 L05 (insight I2-01: funcional guia o desenho de baixo nível, não funcional guia o de alto nível) · E1, vídeo `E1:V31` [06:01–09:01] (exemplos de não funcionais; o caso da venda de ingressos que caiu no pico) e [23:01–24:01] (disponibilidade como cláusula de contrato) · E1, vídeo `E1:V20` [01:31–02:00] (em entrevista, os requisitos vêm dados) · E1, vídeo `E1:V17` [01:00–06:00] (requisitos do caso de ingressos) · caixa de ferramentas do estudo do especialista, item 50 (relatório × modelagem; YouTube `E1:V55` [06:00–07:31]) · conta própria: 0,5% × 86.400 s = 432 s ≈ 7 min 12 s por dia; 0,5% × 730,5 h ≈ 3 h 39 min por mês · **Checagem de fatos 2026-12-15:** Ticketmaster, "Taylor Swift | The Eras Tour Onsale Explained", comunicado de 19/11/2022 (3,5 bilhões de requisições ao sistema, 4× o pico anterior; mais de 3,5 milhões de pré-cadastros; venda ao público geral cancelada): https://business.ticketmaster.com/press-release/taylor-swift-the-eras-tour-onsale-explained/ (lido 2026-12-15). Número da própria empresa, sem auditoria independente |
| Aplicação de referência | Uber (real: o que faz × quão rápido) · venda de ingressos para grandes shows (real, como Ticketmaster e Sympla) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 16 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): percentil (p95) no lugar da média; correção de precisão: "dez minutos estouram o dia" só vale com janela diária (o contrato diz a janela); janela de medida apontando para a 7.3 (SLI · SLO · SLA ficam lá, sem repetir aqui); "se não dá para tirar o relatório, o dado não foi modelado"; bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1 (achar o p95 numa lista e o que ele ainda esconde), A2 (tabela dos noves por dia e por mês), A3 (modelo de requisito não funcional: limite, fração, onde se mede, janela, o que conta como fora do ar), A4 (caso real: abertura de vendas de novembro de 2022); corrigido o exemplo numérico da resposta 2 do teste (90 rápidas + 10 de 5 s não dão média baixa); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um site de ingressos genérico, sem marca. Um contador "visitas por hora: 10.000" e tudo verde. O relógio chega à hora da abertura de vendas de um grande show; o contador salta para "1.000.000 ao mesmo tempo". As peças **Servidor (API)** e **Banco de dados** ganham o halo de alerta; a tela de pagamento trava com um ✗ e o rótulo "fora do ar" (valores de exemplo).

**NARRAÇÃO:**
Um site de venda de ingressos funciona bem o ano inteiro, com cerca de dez mil visitas por hora.
Aí abre a venda de um grande show, e um milhão de pessoas entram ao mesmo tempo. O pagamento trava e o site cai.
O curioso: o sistema fazia tudo o que devia fazer. Listava shows, reservava assentos, cobrava. O que faltou não foi uma função. Foi um comportamento.

### 2. O conceito: o que faz × como se comporta (≈ 1 min 40 s)

**TELA:** duas colunas. Coluna "**faz**" (requisito funcional), com verbos: "listar eventos", "buscar evento", "comprar ingresso". Coluna "**como se comporta**" (requisito não funcional), com palavras vagas que, uma por uma, viram números: "rápido" → "95 de cada 100 buscas em menos de 500 ms" (com a etiqueta "p95"); "aguenta muita gente" → "10.000.000 de pessoas ao mesmo tempo no dia do show"; "não falha" → "99,9% do tempo no ar"; "correto" → "nunca vender o mesmo assento duas vezes" (valores de exemplo).

**NARRAÇÃO:**
Requisito é o que o sistema precisa cumprir. E existem dois tipos.
O **requisito funcional** diz o que o sistema faz. Costuma ser um verbo: listar eventos, buscar um evento, comprar um ingresso. Se ele falta, o usuário percebe na hora, porque o botão não existe.
O **requisito não funcional** diz como o sistema precisa se comportar enquanto faz isso: quão rápido, para quantas pessoas, quanto tempo no ar, com que garantia de dado certo, a que custo. Ele também se chama **atributo de qualidade**.
Os dois guiam partes diferentes do desenho. Os funcionais decidem as telas, os endpoints e as tabelas. Os não funcionais decidem quantas peças existem, quantas cópias, onde elas ficam. É por isso que eles definem a arquitetura.
E a regra mais importante desta aula: **requisito não funcional precisa de número**. "Rápido" não se mede. "Noventa e cinco de cada cem buscas em menos de meio segundo" se mede, e dá para saber se o sistema cumpriu.
Esse jeito de escrever tem nome: **percentil**. "Noventa e cinco de cada cem abaixo de meio segundo" é o **p95**. Ele é melhor que a média, porque a média esconde as pessoas que esperaram cinco segundos. A aula seis ponto dois aprofunda os percentis.

### 3. Exemplo real: ingressos e corridas (≈ 1 min)

**TELA:** a lista completa do caso de ingressos, com cada linha caindo na coluna certa. Funcionais: ver eventos, buscar eventos, comprar ingresso. Não funcionais: 10.000.000 de pessoas ao mesmo tempo no dia de grande evento; busca em menos de 500 ms; busca que tolera erro de digitação; nunca o mesmo assento para duas pessoas; 100 leituras para cada escrita; alta disponibilidade (valores de exemplo). Depois, um canto do quadro mostra o app de corridas: "pedir corrida" na coluna "faz", "achar motorista em poucos segundos" na outra.

**NARRAÇÃO:**
Veja o caso dos ingressos montado como requisitos.
Funcionais, são três: ver os eventos, buscar um evento e comprar o ingresso.
Os não funcionais são mais numerosos, e são eles que dão trabalho. Aguentar dez milhões de pessoas ao mesmo tempo no dia de um grande show. Responder a busca em menos de meio segundo. Nunca vender o mesmo assento para duas pessoas. E saber que, para cada compra, acontecem umas cem leituras.
No app de corridas da aula anterior, é igual. "Pedir corrida" é funcional. "Achar um motorista em poucos segundos" é não funcional, e é ele que obriga o sistema a guardar a posição dos carros de um jeito especial.
Repare: uma lista funcional quase idêntica pode virar arquiteturas muito diferentes. Quem decide a diferença são os números da segunda coluna.

### 4. O que você abre mão (≈ 35 s)

**TELA:** os requisitos não funcionais viram controles deslizantes, todos no máximo. Uma etiqueta de preço em cor de alerta cresce. Depois, três controles ficam acesos ("assento único", "pico de abertura", "busca rápida") e os outros descem para um nível razoável.

**NARRAÇÃO:**
Cada requisito não funcional tem preço. Mais disponibilidade pede mais cópias. Mais rapidez pede cache e mais máquinas. Garantia forte de dado certo pode custar velocidade.
Não dá para pedir tudo no máximo. O trabalho é escolher os **dois ou três** que definem o sistema e deixar os outros num nível razoável, por escrito.

### 5. Da prática: disponibilidade é contrato (≈ 1 min 40 s)

**TELA:** um contrato genérico com uma cláusula destacada: "disponibilidade mínima: 99,5%". Embaixo, a conta escrita à mão:
- "1 dia = 86.400 s"
- "0,5% de 86.400 s = 432 s ≈ 7 min 12 s por dia"
- "≈ 3 h 39 min por mês"
Ao lado, uma lista do que conta como "fora do ar": servidor caído, lentidão crítica, tempo esgotado, banco falhando, erro de DNS. Por fim, um cartão "relatório: desconto dado por mês?" ligado a uma tabela com linhas datadas, uma por desconto; uma segunda versão, com o preço apenas sobrescrito, recebe ✗.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: muitas vezes, o requisito não funcional mora num **contrato**. A empresa fecha com um cliente grande, e lá está a cláusula: disponibilidade mínima de noventa e nove vírgula cinco por cento. Ficar abaixo vira multa e prejuízo.
E fora do ar não é só o servidor desligado. Lentidão crítica, tempo esgotado, banco falhando, erro de DNS: para quem usa, tudo isso é "não funciona". Vale combinar, no próprio contrato, o que conta como fora do ar.
Agora, faça a conta, porque ela costuma circular errada. Um dia tem oitenta e seis mil e quatrocentos segundos. Meio por cento disso são quatrocentos e trinta e dois segundos: **cerca de sete minutos e doze segundos por dia**, ou umas três horas e trinta e nove minutos por mês. Não são poucos segundos por dia, como às vezes se diz; a conta diária e a mensal precisam bater uma com a outra.
Esse número guia o desenho. E leia a janela do contrato: se a medida é por dia, uma queda de dez minutos já estoura; se é por mês, a mesma queda gasta uns cinco por cento do orçamento.
A aula sete ponto três volta a esse contrato e separa o que se mede, a meta interna do time e o que se promete ao cliente.
Um segundo conselho, sobre os funcionais: relatório também é requisito. Se o negócio vai perguntar quanto desconto deu por mês, cada desconto precisa ficar guardado como um registro com data. Se o sistema só sobrescreve o preço, o relatório é impossível. Se não dá para tirar o relatório, o dado não foi modelado.

### 6. Aprofundando (≈ 4 min 20 s)

**TELA:** entra o título "Aprofundando" e quatro rótulos: A1, A2, A3, A4.

**NARRAÇÃO:**
Até aqui, o básico: o que o sistema faz, e como ele precisa se comportar. Agora, as contas e o modelo por trás dos números: como achar o p95, quanto tempo fora do ar cada alvo permite, como escrever um requisito não funcional e um caso real em que ele faltou.

#### A1 — Como achar o p95 numa lista de medidas, e o que ele ainda esconde

**TELA:** uma fileira de 20 medidas de tempo de busca, em milissegundos (ms), já em ordem crescente:
`90 · 95 · 97 · 98 · 99 · 100 · 101 · 102 · 105 · 108 · 110 · 112 · 115 · 118 · 120 · 125 · 130 · 140 · 150 · 3000`
Rótulo: "valores de exemplo". Os passos entram um por um:
1. ordene, da menor para a maior;
2. posição do p95: 95% de 20 = 19 → **150 ms** (conta quebrada: arredonde para cima);
3. p50 (a mediana): posição 10 → **108 ms**;
4. média: soma ÷ 20 ≈ **256 ms**.
A medida de 3000 ms pisca, fora da faixa do p95. Embaixo: "p99 = 99 de cada 100: só faz sentido com centenas ou milhares de medidas".

**NARRAÇÃO:**
Você mediu o tempo de vinte buscas, em milissegundos, e pôs em ordem, da menor para a maior.
Para achar o p95, ache a posição: noventa e cinco por cento de vinte é dezenove. O p95 é a medida na posição dezenove: cento e cinquenta milissegundos. Se a conta der um número quebrado, arredonde para cima.
Do mesmo jeito, o p50, a mediana, a busca do meio, está na posição dez: cento e oito.
Agora a média: some tudo e divida por vinte. Dá uns duzentos e cinquenta e seis.
O que esses números dizem? A média sugere que todo mundo espera um quarto de segundo. Mas dezenove das vinte buscas levaram cento e cinquenta ou menos, e **uma** levou três segundos. A média mistura as duas coisas e não descreve nenhuma pessoa real.
E repare: o p95 também **não mostra** a busca de três segundos. Ele diz até onde chegam noventa e cinco de cada cem. Os cinco piores ficam de fora.
Quando esses cinco importam, como no pagamento, use o **p99**, noventa e nove de cada cem. Com só vinte medidas, o p99 é a última. Por isso ele só faz sentido com centenas ou milhares de medidas.
As ferramentas de monitoramento usam variações dessa regra de posição. Com muitas medidas, a diferença some. A aula 6.2 aprofunda.

#### A2 — Tabela dos noves: quanto tempo fora do ar cada alvo permite

**TELA:** a conta no topo: "tempo fora do ar = (100% − alvo) × tamanho da janela". Ao lado: "1 dia = 86.400 s · 1 mês médio ≈ 730,5 h (365,25 dias ÷ 12)". A tabela entra linha a linha:

| Alvo | Por dia | Por mês (~730,5 h) |
|---|---|---|
| 99% | 864 s ≈ 14 min 24 s | ≈ 7 h 18 min |
| 99,5% | 432 s ≈ 7 min 12 s | ≈ 3 h 39 min |
| 99,9% | 86,4 s ≈ 1 min 26 s | ≈ 43 min 50 s |
| 99,99% | 8,64 s | ≈ 4 min 23 s |

Depois, uma barra de "folga do mês a 99,9%" (43,8 min) e um bloco de 30 min de queda que come ≈ 68% dela: "30 ÷ 43,8 ≈ 68%".

**NARRAÇÃO:**
Quanto tempo fora do ar cada alvo permite? A conta é: cem por cento menos o alvo, vezes o tamanho da janela. Um dia tem oitenta e seis mil e quatrocentos segundos. Um mês médio tem umas setecentas e trinta horas.
Noventa e nove por cento deixa uns catorze minutos por dia, umas sete horas por mês. Noventa e nove vírgula nove deixa um minuto e meio por dia, uns quarenta e quatro minutos por mês. Noventa e nove vírgula noventa e nove deixa menos de nove segundos por dia, uns quatro minutos e meio por mês.
Duas leituras práticas.
Primeira: **cada nove a mais divide a folga por dez**. Ir de noventa e nove vírgula nove para noventa e nove vírgula noventa e nove tira uns trinta e nove minutos de folga por mês. E isso custa máquinas reserva, troca automática e gente de plantão.
Segunda: quanto do orçamento uma queda gasta. É a queda dividida pela folga da janela. Trinta minutos de queda, num mês a noventa e nove vírgula nove, gastam uns sessenta e oito por cento do mês, de uma vez.

#### A3 — Modelo para escrever um requisito não funcional

**TELA:** uma tabela de cinco linhas que se preenche:

| Parte | Pergunta | Exemplo |
|---|---|---|
| o quê | qual comportamento? | tempo de resposta da busca |
| limite | qual número? | menos de 500 ms |
| fração | para quantos? | 95 de cada 100 buscas (p95) |
| onde se mede | no servidor ou no cliente? | no servidor |
| janela | em que período? | por dia |

As células se juntam numa frase: "**p95 do tempo de resposta da busca abaixo de 500 ms, medido no servidor, por dia.**" Depois, dois relógios: um dentro da caixa "servidor", outro no celular, com a rede no meio; o do celular marca mais. Por fim, um cartão de disponibilidade: "pedido que falha ou demora mais de 5 s conta como fora do ar".

**NARRAÇÃO:**
Um requisito não funcional bem escrito responde a cinco perguntas.
O quê: qual comportamento? Por exemplo, o tempo de resposta da busca. Limite: qual número? Menos de quinhentos milissegundos. Fração: para quantos? Noventa e cinco de cada cem buscas, o p95. Onde se mede: no servidor ou no cliente? E a janela: em que período? Por dia.
Junte tudo e a frase fica: p95 do tempo de resposta da busca abaixo de quinhentos milissegundos, medido no servidor, por dia.
Sobre onde se mede. Medido **no servidor**, o número conta só o tempo dentro do sistema. Medido **no cliente**, no celular ou no navegador, ele inclui a rede e o aparelho da pessoa. Por isso costuma ser maior, e é o que a pessoa sente. Os dois são úteis, mas o requisito precisa dizer qual. A aula 6.2 volta a isso.
E para disponibilidade, o "o quê" inclui **o que conta como fora do ar**. Por exemplo: pedido que falha, ou que demora mais de cinco segundos, conta como fora do ar. Sem isso, um sistema lento demais para usar pode ser contado como "no ar".

#### A4 — Caso real: quando o pico vira o requisito que faltava

**TELA:** uma linha do tempo: "novembro de 2022 · pré-venda de uma grande turnê nos EUA · Ticketmaster". Ícones de fila de horas, erro e "venda ao público geral cancelada". Um cartão com os números: "≈ 3,5 bilhões de requisições ao sistema · 4× o maior pico anterior", com a etiqueta "números do comunicado da empresa, 19/11/2022". Embaixo, duas colunas: "funções: existiam ✓ (listar, entrar na fila, comprar)" e "comportamento no pico: faltou ✗ (aguentar N pessoas na abertura)".

**NARRAÇÃO:**
Para fechar, um caso real. Em novembro de dois mil e vinte e dois, a pré-venda de ingressos de uma grande turnê nos Estados Unidos sobrecarregou o sistema do Ticketmaster. Filas de horas, erros, e a venda ao público geral foi cancelada.
Em comunicado público, a empresa disse que recebeu cerca de três bilhões e meio de requisições ao sistema, quatro vezes o maior pico anterior. Esses números são da própria empresa.
O que o caso ensina, no vocabulário desta aula? As funções existiam: listar, entrar na fila, comprar. O que faltou foi o comportamento no pico: o requisito não funcional "aguentar tantas pessoas ao mesmo tempo na abertura", com o número certo. É o mesmo enredo da abertura desta aula.

### 7. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Estes são os requisitos do meu app de ingressos: 'o usuário compra o ingresso; o sistema tem que ser rápido e estar sempre no ar'. Separe o que o sistema faz do que ele precisa cumprir, e troque cada adjetivo por um número com o jeito de medir." A resposta entra, curta (exemplo plausível):
- "Funcionais: listar shows, escolher assento, pagar."
- "Não funcionais: p95 da compra abaixo de 2 s; disponibilidade de 99,9% por mês."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "funções separadas do comportamento", "número no lugar de 'rápido'", "percentil, não média".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Cole a sua lista vaga e peça que ela separe o que o sistema faz de como ele precisa se comportar, trocando cada adjetivo por um número com o jeito de medir. Ela é rápida nisso.
Confira com a aula. As funções ficaram de um lado, o comportamento do outro. "Rápido" virou um número. E o número é um percentil, o p95, não uma média.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Escreva cada requisito não funcional nas cinco partes: o quê, limite, fração, onde se mede e janela. E calcule quanto tempo fora do ar 99,9% permite por dia e por mês." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "O sistema deve ter alta disponibilidade e ser escalável" ✗ "adjetivo sem limite nem janela (A3)"
- "Tempo médio de resposta abaixo de 1 s, medido…" (sem dizer onde) ✗ "média no lugar de percentil; falta onde se mede (A1, A3)"
- "99,9% = 8,6 s fora do ar por dia" ✗ "conta dos noves errada: 0,1% de 86.400 s = 86,4 s (A2)"

**NARRAÇÃO:**
Agora, aprofundando. Peça cada requisito não funcional escrito nas cinco partes do modelo, e a conta dos noves para o alvo que ela mesma propôs.
Na revisão, três erros típicos. Primeiro, adjetivo no lugar de número: alta disponibilidade, escalável, performático, sem limite nem janela. Segundo, média no lugar de percentil. "Tempo médio abaixo de um segundo" esconde as buscas lentas; e um requisito sem dizer onde se mede, no servidor ou no cliente, ainda está incompleto. Terceiro, a conta dos noves errada. Refaça de cabeça: um dia tem oitenta e seis mil e quatrocentos segundos. Um décimo de por cento disso são oitenta e seis segundos, não oito.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o requisito funcional diz o que o sistema faz; o não funcional diz como ele se comporta, e precisa de número. São os não funcionais que desenham a arquitetura.
Na próxima aula: quando alguém diz "precisa escalar", a pergunta que vem antes. Escalar o quê?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "O usuário pode cancelar um pedido" e "o cancelamento responde em menos de um segundo". Qual é funcional e qual é não funcional? *(→ §2)*
2. Alguém propõe o requisito "tempo médio de resposta abaixo de 300 ms". O que falta nele, e como você o reescreveria? *(→ §2, A3)*
3. Um contrato pede 99,5% de disponibilidade, medida por mês. Ontem o sistema ficou 20 minutos fora do ar. O contrato foi descumprido? *(→ §5, A2)*

<details><summary>Respostas</summary>

1. Cancelar é funcional (o que o sistema faz). Responder em menos de um segundo é não funcional (como ele se comporta) (§2).
2. A média esconde quem esperou muito: 97 respostas de 100 ms e 3 de 5 segundos dão média de cerca de 250 ms, dentro da meta, com 3 de cada 100 pessoas esperando 5 s. Melhor um percentil com o lugar e a janela de medida: "p95 abaixo de 300 ms, medido no servidor, por dia". Um bom requisito diz quanto, para quantos e com que medida (§2; modelo em A3; o que o p95 ainda esconde, em A1).
3. Ainda não. Medida por mês, a folga é de umas 3 horas e 39 minutos (0,5% de ~730 horas); os 20 minutos gastam cerca de 9% dela. Se o contrato medisse por dia (≈ 7 min 12 s), teria sido descumprido. Por isso a janela de medida faz parte do requisito (§5; tabela em A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o app que você escolheu na aula 5.1.

1. Escreva de **3 a 5 requisitos funcionais** (verbos).
2. Escreva de **3 a 5 requisitos não funcionais**, cada um com número e com o jeito de medir. Exemplo: "a lista de pedidos abre em menos de 1 s para 95 de cada 100 aberturas, medido no celular".
3. Marque os **dois ou três** não funcionais que mais definem esse sistema. Justifique em uma linha cada.
4. Escolha um alvo de disponibilidade (99%, 99,5% ou 99,9%) e calcule quanto tempo fora do ar ele permite por dia e por mês. Peça à IA que você usa para conferir a conta, e confira a dela.

## Frase-resumo

> **O funcional diz o que o sistema faz; o não funcional diz como ele se comporta, com número. São os não funcionais que desenham a arquitetura.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Requisito funcional | o que o sistema faz (listar, buscar, comprar) |
| Requisito não funcional | como o sistema se comporta: rapidez, capacidade, disponibilidade, garantia do dado, custo |
| Atributo de qualidade | outro nome para requisito não funcional |
| Disponibilidade | a fração do tempo em que o sistema funciona para quem usa (99,5% ≈ 7 min 12 s fora do ar por dia) |
| SLA | acordo de nível de serviço: o contrato que fixa números como a disponibilidade, e a multa se não forem cumpridos |
| Percentil (p95) | o valor abaixo do qual ficam 95 de cada 100 medidas; mostra o que a média esconde |
| p99 | o valor abaixo do qual ficam 99 de cada 100 medidas; mostra o que o p95 ainda esconde (A1) |
| Janela de medida | o período sobre o qual o número é calculado: por dia, por mês (A2, A3) |
