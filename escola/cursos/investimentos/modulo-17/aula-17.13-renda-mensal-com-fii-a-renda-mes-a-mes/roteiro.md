# Aula 17.13 — Renda mensal com FII: a renda mês a mês

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras (bloco C · composições por finalidade) |
| Duração-alvo | ~9,9 min de narração (≈ 1.729 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta o **calendário de pagamentos** de uma carteira (data-com e data de pagamento de cada fundo, quanto cai em cada semana do mês) e sabe que escalonar datas espalha a renda sem aumentá-la; explica a **suavização** que cada fundo faz com a própria reserva (regra semestral dos 95%) e quando ela é legítima ou avisa corte; dimensiona uma **reserva de renda** própria (um colchão de meses de renda, separado da reserva de emergência) com uma regra de gasto fixo; e **mistura fontes** de renda com calendários diferentes (FII mensal, cupom semestral do Tesouro, dividendos de ações) sabendo o que cada uma muda no mês. |
| Pré-requisito | Aula 17.12 (renda-alvo; corte na carteira → aula 17.12 A3), aula 6.6 (data-com, ex-data, aviso, regra dos 95% e o semestre → aula 6.6 A1, A2, A4), aula 7.4 (resultado × distribuição: o mês e o semestre → aula 7.4 §3, A2), aula 7.5 (fôlego e payout → aula 7.5 A1, A2), aula 0.4 (reserva de emergência e onde guardar → aula 0.4 A2), aula 3.4 (cupom semestral, datas e IR → aula 3.4 A1, A3), aula 11.3 (calendário de um provento de ação → aula 11.3 A4), aula 3.2 (IR regressivo) |
| Fontes (internas, não narradas) | GRADE, linha 17.13 ("montar o calendário de pagamentos da carteira e explicar a suavização pela reserva dos fundos"; C-Pro I 2.6; vem de `02` §8, v0 9.2) · `02-metodo-de-analise-fii.md` §8 (T2v/T2): data-com e data de pagamento, "precisa ter a cota no fechamento da data-com; depois ela negocia 'ex'"; pagamento "dias a ~2 semanas depois"; MXRF11 "data-com 30/10 → pago 16/11"; B3 Bora Investir, https://borainvestir.b3.com.br/colunistas/professor-mira/como-receber-renda-passiva-com-fundos-imobiliarios/ e agenda semanal B3, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/dividendos-dos-fiis-confira-a-agenda-dos-fundos-que-pagam-na-semana-de-16-marco/ (via `02`, lidas 2026-12-15); "escalonar: combinar fundos com pagamento em semanas diferentes espalha o dinheiro no mês [análise]"; "suavização: como a regra é semestral, o gestor suaviza com reserva — legítimo, mas distribuição acima do resultado de forma persistente avisa corte" · aviso de rendimento do MXRF11 de out/2026 (data-base 30/10/2026, pagamento 16/11/2026, R$ 0,095, isento) via aula 6.6 A4 · relatório gerencial MXRF11 out/2026 (mês no azul, semestre no vermelho, reserva R$ 0,0183/cota) via aula 7.4 §3 · Lei 8.668/1993, art. 10, parágrafo único (95%, semestral, caixa) via aula 6.6 A1 · cupom da NTN-B com vencimento em maio: cupons em maio e novembro; 6% ao ano → 2,9563% ao semestre via aula 3.4 A1 · Itaú: data-com no último dia útil de cada mês; WEG: pagamentos anuais em agosto, via aula 11.3 A4 · calendário da Bia, carteira de suavização e colchão: **[exemplo]** (fundos A–E inventados) com contas **[análise]** · Da prática: **[análise]** |
| Caso real | O fundo do curso em outubro de 2026 (caso de estudo, não recomendação): o aviso com data-base em 30/10 e pagamento em 16/11, R$ 0,095 por cota; e o relatório do mesmo mês, com o mês no azul (ganhou R$ 0,098, pagou R$ 0,095) e o semestre no vermelho (pagou R$ 6,5 milhões a mais do que ganhou, usando a reserva). É a suavização vista por dentro, e o porquê de o provento ter caído de R$ 0,10 para R$ 0,095. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 9.2; GRADE: `02` §8). Promessas cumpridas: aula 6.6 ("escalonar datas de pagamento entre fundos = assunto de carteira, módulo 17") → §2, A1; aula 3.4 ("montar renda com vários ativos numa carteira: módulo 17"; cupom semestral) → A4. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (o tamanho do colchão de renda é do aluno: a aula mostra a conta e não escolhe), D11. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um calendário de um mês. Moedas caem em dias diferentes: algumas no dia 7, várias no dia 14, uma no 25. Embaixo, as contas da casa: "aluguel dia 5 · cartão dia 10 · escola dia 15". Uma pergunta: "a renda chega quando eu preciso?".

**NARRAÇÃO:**
Você calculou a renda-alvo: tanto por mês. Mas "por mês" é uma média. Na vida real, cada fundo paga num dia, e as suas contas também têm dia. E alguns meses vêm menores.
Nesta aula, a renda mês a mês: o calendário da carteira, o que cada fundo faz para pagar parecido todo mês, e o que você pode fazer do seu lado.

### 2. O conceito: três camadas de estabilidade (≈ 1 min 50 s)

**TELA:** três camadas empilhadas, de baixo para cima. "1 · **o calendário**: cada fundo tem data-com e data de pagamento (aula 6.6); a renda da carteira é a soma, espalhada pelo mês". "2 · **a suavização do fundo**: a lei olha o semestre; o fundo guarda reserva para pagar parecido todo mês". "3 · **a sua reserva de renda**: um colchão de alguns meses de renda, para você gastar um valor fixo". Uma etiqueta ao lado da camada 1: "escalonar datas espalha a renda; não aumenta".

**NARRAÇÃO:**
A renda de uma carteira de fundos imobiliários fica estável por três camadas.
A primeira é o **calendário**. Cada fundo anuncia uma data-com, a data em que você precisa ter a cota no fechamento, e uma data de pagamento, que cai de alguns dias a umas duas semanas depois, como na aula seis seis. Somando os fundos, você vê quanto entra em cada semana. Combinar fundos que pagam em semanas diferentes espalha o dinheiro no mês. Repare: espalha. Não aumenta nada.
A segunda é a **suavização** que cada fundo faz. A lei manda distribuir pelo menos noventa e cinco por cento do lucro do semestre, não de cada mês. Então o fundo guarda uma reserva nos meses bons e a usa nos fracos, para pagar parecido todo mês.
A terceira camada é **sua**: uma pequena reserva de renda, alguns meses de renda guardados, para você gastar um valor fixo mesmo quando um mês vem menor.

### 3. Exemplo real: o fundo do curso em outubro de 2026 (≈ 1 min 40 s)

**TELA:** à esquerda, o aviso do MXRF11: "data-base (data-com): 30/10/2026 · pagamento: 16/11/2026 · R$ 0,095 por cota · isento: sim". Uma seta: "17 dias entre a data-com e o dinheiro". À direita, o relatório do mesmo mês (aula 7.4): "outubro: ganhou R$ 0,098 por cota · pagou R$ 0,095 ✓" e "julho a outubro: pagou R$ 6,5 milhões a mais do que ganhou ✗ · reserva: R$ 0,0183 por cota". Uma seta final: "provento: R$ 0,10 → R$ 0,095". Rodapé: "Fundos.NET, aviso e relatório gerencial de out/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo do curso, em outubro de 2026, mostra as duas primeiras camadas num só mês.
O calendário: a data-com foi trinta de outubro. O dinheiro caiu dezesseis de novembro, dezessete dias depois. Quem conta com esse provento para uma conta do dia cinco vai esperar até o mês seguinte.
A suavização: no relatório do mesmo mês, que você leu na aula sete quatro, outubro estava no azul. O fundo ganhou nove centavos e oito décimos por cota e pagou nove e meio. Mas no semestre, de julho a outubro, ele pagou seis milhões e meio a mais do que ganhou. A diferença saiu da reserva.
É a suavização funcionando: o cotista recebeu parecido todo mês, mesmo com meses fracos. E é também o seu limite: quando a reserva não basta, o provento é ajustado. Foi o que aconteceu, de dez para nove centavos e meio.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Renda suavizada: previsível mês a mês" × "o que a suavização pode esconder: meses pagando acima do que o fundo ganha".

**NARRAÇÃO:**
O que você abre mão. A suavização dá previsibilidade, e é por isso que a renda mensal de fundos imobiliários é tão procurada. O preço é que ela pode esconder um fundo pagando mais do que ganha. Provento estável não é prova de saúde: é a reserva trabalhando, e você precisa olhar se ela está enchendo ou esvaziando.
Do seu lado, o colchão também tem preço: o dinheiro parado nele rende menos do que a carteira. É o custo de não depender do dia exato de cada pagamento.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "gaste um valor fixo por mês, um pouco abaixo da renda média; o que sobrar vai para o colchão; quando o colchão estiver cheio, o excesso volta para a carteira".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: decida um valor fixo para gastar por mês, um pouco abaixo da renda média. O que sobrar enche o seu colchão de renda. Quando ele estiver cheio, o excesso volta para a carteira. Assim, um corte não muda a sua vida no mês seguinte.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · montar o calendário da carteira", "A2 · a suavização pela reserva do fundo", "A3 · a sua reserva de renda", "A4 · misturar fontes: FII, cupom semestral e dividendos", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: calendário, suavização do fundo e a sua reserva. Agora, cinco partes: montar o calendário com contas, ler a suavização, dimensionar o colchão, misturar fontes com ritmos diferentes, e as crenças erradas.

#### A1 — Montar o calendário da carteira

**TELA:** a carteira da Bia, "[exemplo], fundos inventados", R$ 150.000 em cinco fundos de R$ 30.000. Tabela: "fundo · tipo · yield · provento do mês · data-com · pagamento". "A · papel CDI+ · 13,5% · R$ 337,50 · último dia útil · dia 7". "B · papel IPCA+ · 12,5% · R$ 312,50 · último dia útil · dia 10". "C · logística · 11,5% · R$ 287,50 · último dia útil · dia 14". "D · shopping · 11% · R$ 275,00 · dia 8 · dia 14". "E · renda urbana · 11,5% · R$ 287,50 · dia 15 · dia 25". Total: "R$ 1.500". Embaixo, por semana: "dias 1–7: R$ 337,50 · 8–14: R$ 875,00 · 15–21: R$ 0 · 22–31: R$ 287,50". Onde achar: "no aviso de cada fundo, campos 'data-base' e 'data de pagamento' (aula 6.6 A4); a B3 publica uma agenda semanal dos fundos que pagam". Um aviso: "comprou depois da data-com? o primeiro provento vem só no mês seguinte".

**NARRAÇÃO:**
Monte o calendário com a carteira da Bia, de exemplo: cento e cinquenta mil em cinco fundos inventados, trinta mil em cada.
Para cada fundo, três números: o provento do mês, a data-com e a data de pagamento. Você acha os três no aviso de rendimento, campo por campo, como na aula seis seis. A bolsa também publica, no portal de educação, uma agenda semanal dos fundos que pagam.
Somando: o fundo A paga trezentos e trinta e sete e cinquenta no dia sete. O B, no dia dez. O C e o D, no dia catorze. O E, no dia vinte e cinco. Total: mil e quinhentos.
Agora olhe por semana. Na primeira, trezentos e trinta e sete. Na segunda, oitocentos e setenta e cinco. Na terceira, nada. Na última, duzentos e oitenta e sete.
Se a Bia quisesse renda toda semana, poderia trocar um fundo do dia catorze por um equivalente que pague no dia vinte. A renda do mês seria a mesma; só mudaria o dia.
E um detalhe que confunde quem está começando: quem compra depois da data-com só recebe o provento seguinte. O primeiro mês de uma carteira nova costuma vir incompleto.

#### A2 — A suavização pela reserva do fundo

**TELA:** um fundo "[exemplo]", seis meses. Duas linhas por mês: "ganhou por cota: 0,92 · 1,08 · 0,88 · 1,05 · 0,97 · 1,10 = **6,00** no semestre" e "pagou: 0,96 todo mês = **5,76**". A conta: "5,76 ÷ 6,00 = 96% ≥ 95% ✓ (Lei 8.668, art. 10; aula 6.6 A1) · reserva cresceu 0,24 por cota". Ao lado, um segundo fundo "[exemplo]": "ganha 0,90 por mês · paga 1,00 · buraco 0,10 por mês · reserva 0,30 → ~3 meses de fôlego (aula 7.5 A1)". Dois carimbos: "suaviza ✓" e "pede corte ✗". Uma regra: "a reserva enche e esvazia? (legítimo) · ou só esvazia, mês após mês? (aviso de corte)".

**NARRAÇÃO:**
Como um fundo suaviza? Veja um de exemplo, por seis meses. O que ele ganhou por cota variou: noventa e dois centavos, um e oito, oitenta e oito, um e cinco, noventa e sete, um e dez. Seis reais no semestre.
Ele pagou noventa e seis centavos todo mês: cinco e setenta e seis no semestre. Noventa e seis por cento do que ganhou, acima do mínimo de noventa e cinco da lei, que você viu na aula seis seis. E guardou vinte e quatro centavos por cota de reserva. O cotista recebeu o mesmo valor nos seis meses, embora o fundo tenha ganhado diferente em cada um. Isso é suavização legítima.
Agora outro fundo. Ele ganha noventa centavos por mês e paga um real. Falta dez centavos todo mês, e a reserva é de trinta centavos. São uns três meses de fôlego, a conta da aula sete cinco. Esse fundo não está suavizando; está adiando um corte.
A pergunta que separa os dois: a reserva enche e esvazia, ou só esvazia, mês após mês?

#### A3 — A sua reserva de renda

**TELA:** dois potes separados. "Reserva de emergência (aula 0.4): para o imprevisto da vida · 3 a 12 meses de **gastos** · liquidez diária". "Reserva de renda: para os meses fracos da carteira · alguns meses de **renda** · liquidez diária (aula 0.4 A2)". A regra da Bia, "[exemplo]": "renda média R$ 1.500 · gasta fixo R$ 1.400 · sobra R$ 100 por mês → colchão · alvo do colchão: 3 meses de renda = R$ 4.500 · cheio → o excesso volta para a carteira". Um teste: "corte de 13% num fundo de 20% (aula 17.12 A3): renda cai para ~R$ 1.461 → a Bia continua gastando R$ 1.400 sem tocar no colchão". Outro: "se a renda cair para R$ 1.300 por 6 meses: o colchão cobre R$ 100 por mês, e a regra se revê". Rodapé: "tamanho do colchão: escolha sua [análise]".

**NARRAÇÃO:**
Do seu lado, a ferramenta é uma reserva de renda. Não confunda com a reserva de emergência da aula zero quatro. A de emergência é para o imprevisto da vida, e se mede em meses de gastos. A de renda é para os meses fracos da carteira, e se mede em meses de renda. As duas ficam em algo de liquidez diária, mas em potes separados.
A regra da Bia, de exemplo: a renda média é mil e quinhentos; ela decide gastar um valor fixo de mil e quatrocentos. Os cem que sobram vão para o colchão, até ele ter três meses de renda, quatro mil e quinhentos. Cheio o colchão, o excesso volta para a carteira.
Teste a regra. Um fundo de vinte por cento corta treze por cento: a renda cai para perto de mil quatrocentos e sessenta. A Bia continua gastando mil e quatrocentos e nem toca no colchão. Agora um cenário pior: a renda cai para mil e trezentos por seis meses. O colchão cobre os cem que faltam por mês, e dá tempo de rever a regra com calma, sem vender nada no susto.
Quantos meses de colchão? Isso é escolha sua. A conta é sempre a mesma: o tamanho do buraco que você quer aguentar, vezes os meses.
E uma regra para quando o colchão começar a esvaziar de verdade: se ele cair abaixo da metade, reveja o valor fixo de gasto ou a composição da carteira. Esvaziar um pouco é o colchão funcionando; esvaziar sempre é a renda real menor do que a regra supõe.

#### A4 — Misturar fontes: FII, cupom semestral e dividendos

**TELA:** um calendário de doze meses com três cores. "FII: todo mês". "Tesouro IPCA+ com juros semestrais, vencimento em maio: cupons em **maio e novembro** · 6% ao ano → 2,9563% por semestre sobre o valor corrigido (aula 3.4 A1) · IR regressivo a cada cupom (aula 3.4 A3)". "Ações: calendário de cada empresa · ex.: Itaú, data-com no último dia útil de cada mês · WEG, pagamentos anuais em agosto (aula 11.3 A4)". A conta, "[exemplo]": "R$ 20.000 corrigidos numa NTN-B → cupom ≈ R$ 591 bruto em maio e em novembro · com IR de 15% → ≈ R$ 503". Uma legenda: "o cupom chega em dois meses 'gordos'; a ação pode chegar uma vez por ano: o colchão (A3) transforma os dois em renda de todo mês".

**NARRAÇÃO:**
E se a carteira tiver outras fontes de renda? Cada uma tem o seu ritmo.
O fundo imobiliário paga todo mês. O Tesouro IPCA mais com juros semestrais paga duas vezes por ano: o título com vencimento em maio paga em maio e em novembro, como na aula três quatro. Com cupom de seis por cento ao ano, são perto de dois vírgula noventa e seis por cento do valor corrigido por semestre, com imposto de renda descontado a cada cupom. Vinte mil reais corrigidos rendem perto de quinhentos e noventa brutos por semestre; com quinze por cento de imposto, uns quinhentos.
Ações seguem o calendário de cada empresa. Você viu dois extremos na aula onze três: um banco com data-com todo fim de mês, e uma indústria com pagamentos uma vez por ano, em agosto.
Misturar fontes não muda a renda do ano; muda o desenho do mês. O cupom chega em dois meses gordos; o dividendo anual, num só. É aí que a sua reserva de renda trabalha: ela recebe os meses gordos e solta um valor fixo nos outros.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'Escalonar as datas aumenta a minha renda' ✗ → espalha; o total é o mesmo (A1)". "'Provento igual todo mês = fundo saudável' ✗ → pode ser reserva esvaziando (A2; o fundo do curso pagou R$ 6,5 mi a mais no semestre)". "'Comprei hoje, recebo este mês' ✗ → só se comprou até a data-com". "'Gasto o provento no dia em que ele cai' ✗ → sem colchão, um corte vira corte no seu mês".

**NARRAÇÃO:**
Quatro crenças erradas.
"Escalonar as datas aumenta a minha renda." Só espalha; o total é o mesmo.
"Provento igual todo mês quer dizer fundo saudável." Pode ser a reserva esvaziando; o fundo do curso pagou seis milhões e meio a mais do que ganhou no semestre.
"Comprei hoje, recebo este mês." Só se você comprou até a data-com.
"Gasto o provento no dia em que ele cai." Sem colchão, o corte do fundo vira corte no seu mês.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o calendário. Depois, a suavização e o colchão.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: os avisos de rendimento do último mês dos meus fundos de exemplo] Monte uma tabela: fundo, provento por cota, cotas, valor, data-com, data de pagamento; e a soma por semana". Confira: "datas copiadas dos avisos ✓"; "confundiu data-com com data de pagamento ✗"; "inventou a data de um fundo que não estava no anexo ✗"; "somou amortização como renda ✗ (aula 6.7)".

**NARRAÇÃO:**
Dê à IA os avisos e peça a tabela com as duas datas e a soma por semana. Confira três erros: trocar data-com por data de pagamento; inventar a data de um fundo que você não anexou; e somar amortização como se fosse renda. Cada data na tabela tem de bater com um aviso.
E confira a soma por semana você mesmo: some os valores da tabela e compare com o total do mês. Se a IA espalhou os pagamentos em semanas diferentes das que estão nos avisos, o desenho do mês que você vai usar para pagar as contas está errado, mesmo que o total esteja certo.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexo: 6 meses de resultado e distribuição por cota de um fundo] A reserva está enchendo ou esvaziando? Quantos meses de fôlego? Depois: minha renda média é R$ 2.100 e quero gastar um valor fixo; proponha a conta de um colchão de 3 meses e diga o que acontece se a renda cair 10% por 4 meses". Confira: "olhou o semestre, não só o último mês ✓"; "chamou de 'sustentável' só porque o provento é constante ✗"; "misturou colchão de renda com reserva de emergência ✗"; "recomendou trocar de fundo ✗ (a decisão é sua)".

**NARRAÇÃO:**
No aprofundamento, peça a leitura da reserva do fundo e a conta do seu colchão. Pegue três erros: chamar o fundo de sustentável só porque o provento é constante; misturar o colchão de renda com a reserva de emergência; e sair recomendando trocar de fundo. A leitura é da IA; a decisão é sua.
Para conferir a leitura do fundo, faça você a conta do semestre: some o que ele ganhou, some o que pagou, e veja se a diferença saiu da reserva. Para conferir o colchão, multiplique o buraco do mês pelos meses do cenário e compare com o tamanho do colchão. Se a IA chegou a outro número, peça a conta linha por linha.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: papel e tijolo na mesma carteira".

**NARRAÇÃO:**
Resumindo: a renda mês a mês tem três camadas, o calendário dos fundos, a suavização que cada fundo faz com a reserva, e o seu colchão de renda; escalonar espalha, não aumenta, e provento estável pode ser reserva esvaziando.
Na próxima aula, a primeira escolha de composição dentro da renda com fundos: quanto de papel e quanto de tijolo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Três fundos pagam R$ 400 no dia 5, R$ 350 no dia 12 e R$ 450 no dia 12. Você troca o de R$ 450 por um equivalente que paga no dia 22. O que muda na renda do mês? *(→ §2, A1)*
2. Um fundo ganhou, no semestre, R$ 0,95 · 0,80 · 0,90 · 0,85 · 0,80 · 0,90 por cota e pagou R$ 0,95 todo mês. Cumpriu os 95%? A reserva encheu ou esvaziou? *(→ A2; aula 6.6 A1)*
3. Sua renda média é R$ 2.400 e você gasta fixo R$ 2.200. Quanto tempo leva para encher um colchão de 2 meses de renda, e o que acontece depois? *(→ A3)*

<details><summary>Respostas</summary>

1. Nada no total (R$ 1.200); só o desenho: antes R$ 400 na 1ª semana e R$ 800 na 2ª; depois R$ 400 · R$ 350 · R$ 450 em três semanas. Escalonar espalha, não aumenta. (§2, A1)
2. Ganhou 5,20; pagou 5,70 = 110% do que ganhou: cumpre o mínimo (≥ 95%, a lei não proíbe pagar mais se houver reserva), mas a reserva **esvaziou** R$ 0,50 por cota no semestre: é aviso de corte, não suavização. (A2; aula 6.6 A1)
3. Colchão = 2 × 2.400 = R$ 4.800; sobra R$ 200 por mês → **24 meses**. Depois de cheio, o excesso volta para a carteira (reinvestido). (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Monte uma carteira de exemplo com 4 a 6 fundos reais, como caso de estudo (não é recomendação). Para cada um, abra o último aviso de rendimento no Fundos.NET e anote provento, data-com e data de pagamento (aula 6.6 A4).
2. Faça o calendário de A1 com um valor de exemplo por fundo e some por semana.
3. Para o fundo de maior peso, abra o relatório gerencial e responda: a reserva está enchendo ou esvaziando no semestre? (A2; aula 7.4 A2)
4. Escreva a sua regra de reserva de renda (A3): valor fixo de gasto, tamanho do colchão em meses e o que fazer quando ele encher.

## Frase-resumo

> **A renda mês a mês tem três camadas: o calendário dos fundos, a suavização que cada fundo faz com a reserva e o seu colchão de renda. Escalonar datas espalha a renda, não aumenta; e provento estável pode ser reserva esvaziando.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Calendário de pagamentos | a tabela de quanto cada fundo paga, com data-com e data de pagamento, somada por semana |
| Escalonar | combinar fundos que pagam em semanas diferentes; espalha a renda, não a aumenta |
| Suavização | o fundo guarda reserva nos meses bons para pagar parecido nos fracos; a lei olha o semestre |
| Reserva de renda (colchão) | alguns meses de renda guardados por você, separados da reserva de emergência, para gastar um valor fixo |
| Valor fixo de gasto | o quanto você decide gastar por mês, abaixo da renda média; a sobra enche o colchão |
| Cupom semestral | juros que um título do Tesouro paga a cada seis meses |
