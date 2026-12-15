# Aula 4.8 — Golpes: os sinais

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~8,4 min de narração (≈ 1474 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno reconhece os sinais de um golpe de investimento (retorno alto e garantido, pirâmide e esquema Ponzi, pressa e segredo, falso assessor, pedido de senha ou de depósito fora da conta da corretora em seu nome), compara uma promessa com a taxa básica do momento, sabe onde checar registro antes de entregar dinheiro (Cadastro Geral e Alertas da CVM, busca de participantes da B3, ANBIMA) e decide o que fazer quando já entregou. |
| Pré-requisito | Aulas 4.2 (dinheiro e cotas só na conta da corretora em seu nome, → aula 4.2 A1, A2) e 2.6 (todo retorno tem risco, → aula 2.6 A5); usa a conversão de taxa mensal em anual (→ aula 1.2 A1), o Cadastro Geral da CVM (→ aula 2.1 A5), os quatro papéis com registro (→ aula 0.1 A5) e a senha (→ aula 4.7 A1) |
| Fontes (internas, não narradas) | **CVM, PAS nº 19957.002835/2022-47, voto do relator (Presidente João Pedro Nascimento), julgado em 29/08/2023**, https://www.gov.br/cvm/pt-br/assuntos/noticias/anexos/2023/20230829_pas_cvm_19957_002835_2022_47_presidente_cvm_joao_pedro_nascimento_voto.pdf (lido 2026-12-15): a G.A.S. Consultoria e Tecnologia Ltda. ofereceu contrato "que prometia retorno financeiro mensal fixo de 10%"; a oferta foi feita "inclusive em eventos públicos, cultos religiosos, por meio do site… e de redes sociais"; denúncia do MPF citada no voto: ao menos 8.976 pessoas (6.249 PF e 2.727 PJ) e R$ 38.223.489.348,97 movimentados de 03/11/2015 a 20/05/2021; o voto diz que "os recursos nem sequer eram investidos" como prometido; condenação a multa de R$ 34.000.000,00 por oferta irregular a cada acusado e proibição de atuar por 102 meses por operação fraudulenta (a aula cita só a empresa, não as pessoas); o mesmo voto define **pirâmide financeira** ("essencialmente dependente da contínua entrada de novos ingressantes para manter os pagamentos aos ingressantes anteriores"; "impossibilidade de se ter progressão geométrica indefinida"; "a estrutura entra em colapso") e **esquema Ponzi** ("o 'retorno' do investimento é pago preponderantemente a partir do aporte de recursos dos novos ingressantes"), nota 8 ("são comuns previsões contratuais em que se 'garantem' aos participantes… lucros mensais e/ou anuais fixos ou mínimos. Os ganhos prometidos são muitas vezes rápidos e elevados"), e o crime no art. 2º, IX, da Lei 1.521/1951 (economia popular) · **Portal do Investidor (CVM), "Em um teste da CVM, quase metade dos participantes cairia em golpe de investimentos…", 01/07/2025**, https://www.gov.br/investidor/pt-br/em-um-teste-da-cvm-quase-metade-dos-participantes-cairia-em-golpe-de-investimentos-sera-que-voce-tambem (lido 2026-12-15): em teste da CVM com a ANBIMA (2024), 48% investiriam mesmo com sinais claros de golpe; recomenda checar registro na CVM, na ANBIMA e na ABCripto, e cita a ferramenta ContraGolpe (contragolpe.org.br) · **CVM, página "Alertas"**, https://www.gov.br/cvm/pt-br/assuntos/protecao/alertas (lido 2026-12-15): alertas de ofertas e atuações irregulares, entre outros · **CVM, *Guia CVM Como funciona a bolsa*, 2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): agentes autônomos "não podem utilizar senhas ou assinaturas eletrônicas de seus clientes" · Selic de 13,75% ao ano em 15/12/2026 (macro do curso) → ≈ 1,08% ao mês: conta nossa · 10% ao mês composto ≈ 214% ao ano: conta nossa · sinais "falso assessor", "pressa e segredo", "depósito em conta de terceiro": **[análise]**, sem página oficial única da CVM com essa lista; montados a partir das definições acima e da regra de custódia (aula 4.2) |
| Caso real | A G.A.S. Consultoria e Tecnologia, julgada pela CVM em 29/08/2023: prometia 10% ao mês, fixos, oferecidos em eventos, cultos e redes sociais. Pelo menos 8.976 pessoas e empresas e R$ 38,2 bilhões movimentados entre 2015 e 2021, segundo a denúncia citada no voto. Multa de R$ 34 milhões por oferta irregular. Para comparar: a taxa básica, a Selic, rendia cerca de 1% ao mês em dezembro de 2026. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Escrita a partir das fontes da CVM (a GRADE marcava "a escrever (alertas CVM)"). O desmonte detalhado de um golpe fica para a aula 15.4 (GRADE); aqui, os sinais e onde checar. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma mensagem de celular: "Retorno de 10% ao mês, garantido em contrato. Vagas limitadas até sexta. Me chama no privado." Ao lado, um termômetro: "Selic: ≈ 1% ao mês". Legenda: "o que está errado nesta mensagem?".

**NARRAÇÃO:**
Uma mensagem promete dez por cento ao mês, garantidos, com vagas até sexta. A taxa básica da economia rende perto de um por cento ao mês. Quem paga dez vezes isso, sem risco? Esta última aula do módulo junta o que você aprendeu para reconhecer um golpe antes de entregar o dinheiro.

### 2. O conceito: os sinais (≈ 1 min 55 s)

**TELA:** cinco placas de alerta. "1 · Retorno alto E garantido". "2 · O dinheiro de quem entra paga quem já está (pirâmide, Ponzi)". "3 · Pressa e segredo: 'só hoje', 'não conte a ninguém'". "4 · Quem oferece não tem registro (CVM, B3, ANBIMA)". "5 · Pede senha, ou pede depósito em conta que não é a da corretora em seu nome". Rodapé: "CVM, voto do PAS 19957.002835/2022-47 (2023); [análise] nos sinais 3 a 5".

**NARRAÇÃO:**
Golpes mudam de roupa, mas repetem os mesmos sinais.
**Um: retorno alto e garantido.** Você viu no módulo dois que retorno maior vem com risco maior. Quem promete muito e garante, ao mesmo tempo, está prometendo o que não existe.
**Dois: o dinheiro de quem entra paga quem já está.** A CVM descreve assim a **pirâmide financeira** e o **esquema Ponzi**: o "rendimento" dos antigos sai do dinheiro dos novos. Isso exige que entre cada vez mais gente, e um dia para de entrar. Aí desaba, e a maioria perde.
**Três: pressa e segredo.** "Só até sexta", "não conte ao seu gerente". A pressa existe para você não checar.
**Quatro: quem oferece não tem registro.** Quem recomenda ou vende investimento precisa de registro, como você viu.
**Cinco: pedem a sua senha, ou pedem um depósito numa conta que não é a da corretora em seu nome.** Na bolsa, o seu dinheiro vai para a conta da corretora em seu nome, e os ativos ficam registrados na B3 em seu nome. Fora disso, não é investimento de bolsa.

### 3. Exemplo real: 10% ao mês (≈ 1 min 40 s)

**TELA:** o caso, com data. "G.A.S. Consultoria e Tecnologia · julgamento da CVM em 29/08/2023". "Promessa: 10% ao mês, fixos, em contrato". "Onde: eventos públicos, cultos religiosos, site, redes sociais". "Tamanho (denúncia citada no voto): pelo menos 8.976 pessoas e empresas · R$ 38,2 bilhões movimentados de 2015 a 2021". "Resultado na CVM: multa de R$ 34 milhões por oferta irregular; proibição de atuar". Uma comparação: "10% ao mês ≈ 214% ao ano" × "Selic 13,75% ao ano ≈ 1,08% ao mês (dez/2026)".

**NARRAÇÃO:**
Um caso julgado pela CVM em 2023, contado a partir do voto publicado.
Uma empresa, a G.A.S. Consultoria e Tecnologia, oferecia contratos que prometiam dez por cento ao mês, fixos. A oferta era feita em eventos, em cultos religiosos, num site e em redes sociais. Pela denúncia citada no voto, pelo menos oito mil novecentas e setenta e seis pessoas e empresas entraram, e trinta e oito bilhões de reais foram movimentados entre 2015 e 2021. O voto diz que os recursos nem sequer eram investidos como prometido. A CVM aplicou multa de trinta e quatro milhões de reais por oferta irregular e proibiu a empresa de atuar no mercado.
Agora a conta que qualquer um podia ter feito. Dez por cento ao mês, compostos, dão cerca de duzentos e catorze por cento ao ano. A taxa básica, hoje, é treze e setenta e cinco ao ano, perto de um por cento ao mês. A promessa era dez vezes a taxa básica, todo mês, garantida. Os cinco sinais estavam todos lá.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos. "Checar: 10 minutos, e às vezes perder uma 'oportunidade'". "Não checar: arriscar tudo o que entregou; numa pirâmide, a maioria perde". Rodapé: "teste da CVM e ANBIMA (2024): 48% investiriam mesmo com sinais claros de golpe".

**NARRAÇÃO:**
Checar custa uns dez minutos, e às vezes a sensação de perder uma oportunidade. Não checar pode custar tudo o que você entregou. E não ache que isso só acontece com os outros: num teste da CVM com a ANBIMA, quase metade das pessoas investiria mesmo vendo sinais claros de golpe.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "regra dos 10 minutos: antes de qualquer depósito, checar o registro de quem oferece e para onde vai o dinheiro".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: antes de qualquer depósito, dez minutos para checar o registro de quem oferece e para onde vai o dinheiro. Se a oferta não sobrevive a dez minutos de espera, ela respondeu por você.

### 6. Aprofundando (≈ 3 min 55 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta da promessa", "A2 · pirâmide e Ponzi por dentro", "A3 · o falso assessor e o pedido de senha", "A4 · onde checar", "A5 · se já entregou, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: cinco sinais, um caso de dez por cento ao mês e a regra dos dez minutos. Agora, cinco partes: a conta para testar uma promessa, a pirâmide por dentro, o falso assessor, onde checar, e o que fazer se você já entregou, com as crenças erradas.

#### A1 — A conta da promessa

**TELA:** uma régua. "Taxa básica (Selic): 13,75% ao ano ≈ 1,08% ao mês". "Promessa ao mês → ao ano: (1 + taxa)^12 − 1". Três promessas: "2% ao mês → 26,8% ao ano ≈ 2× a Selic"; "5% ao mês → 79,6% ao ano ≈ 6×"; "10% ao mês → 213,8% ao ano ≈ 16×". Embaixo: "e a palavra 'garantido' junto → sinal 1".

**NARRAÇÃO:**
A conta que desmonta a maioria das promessas é a de taxas equivalentes que você viu no módulo um.
Transforme a promessa mensal em anual: um mais a taxa, elevado a doze, menos um. Dois por cento ao mês dão quase vinte e sete por cento ao ano, o dobro da taxa básica. Cinco por cento ao mês, quase oitenta. Dez por cento ao mês, mais de duzentos.
Compare com a taxa básica, que é o que o governo paga, com o menor risco da economia. Retorno acima dela existe, mas vem com risco, e às vezes com perda. Retorno muito acima e **garantido** não existe. Quando os dois aparecem juntos, você já tem a resposta.

#### A2 — Pirâmide e Ponzi por dentro

**TELA:** uma pirâmide animada. "Mês 1: 10 pessoas entram com R$ 1.000; recebem 10% ao mês = R$ 1.000 no total, pagos com o dinheiro delas mesmas". "Para pagar 10% a cada vez mais gente, é preciso que entrem novos todo mês". Uma curva que cresce, cresce e cai. Duas etiquetas: "pirâmide: você precisa trazer gente (às vezes disfarçada de 'marketing multinível')"; "Ponzi: você só aplica; o operador paga os antigos com o dinheiro dos novos". Rodapé: "CVM, voto de 29/08/2023; crime contra a economia popular, Lei 1.521/1951, art. 2º, IX".

**NARRAÇÃO:**
Por dentro, a pirâmide e o Ponzi são a mesma máquina. O "rendimento" de quem entrou antes não vem de um negócio; vem do dinheiro de quem entra depois.
A diferença é o disfarce. Na pirâmide, você precisa trazer gente, às vezes com nome de marketing multinível. No Ponzi, você só aplica, e o operador parece um gestor de verdade.
A CVM explica por que sempre desaba: para pagar os antigos, o número de novos precisa crescer sem parar, e isso é matematicamente impossível. Quando a entrada diminui, os pagamentos param. Os primeiros às vezes saem com lucro, e viram propaganda. A maioria, que entrou depois, perde.
No Brasil, isso é crime contra a economia popular. E os primeiros pagamentos em dia não provam nada: são exatamente a isca.

#### A3 — O falso assessor e o pedido de senha

**TELA:** três cenas, marcadas "[análise]". "1 · 'Sou assessor da sua corretora, me passa a senha para eu corrigir um erro'". "2 · 'Transfira para esta conta (de pessoa ou de outra empresa) que eu aplico para você'". "3 · Perfil com o nome e a foto de alguém conhecido do mercado, oferecendo 'mentoria com retorno'". Ao lado, as regras: "senha: ninguém precisa (Guia CVM: agentes autônomos não podem usar senhas de clientes)"; "dinheiro: só para a conta da corretora em seu nome (aula 4.2)"; "nome conhecido: confira no Cadastro da CVM e fale pelo canal oficial".

**NARRAÇÃO:**
Um golpe comum hoje é o **falso assessor**, raciocínio nosso a partir das regras que você já conhece.
Alguém se diz assessor da sua corretora e pede a senha para "corrigir um erro". O guia da CVM diz que agentes autônomos não podem usar a senha dos clientes. Quem pede, já se mostrou.
Ou pede que você transfira para uma conta de pessoa, ou de outra empresa, "que eu aplico para você". Na bolsa, o dinheiro vai para a conta da corretora em seu nome, como você viu. Depósito em conta de terceiro não é investimento de bolsa.
Ou usa o nome e a foto de alguém conhecido do mercado. Confira o registro, e fale com a pessoa ou a empresa pelo canal oficial, que você mesmo procura, nunca pelo contato que veio na mensagem.

#### A4 — Onde checar

**TELA:** quatro lugares. "1 · Cadastro Geral da CVM: a pessoa ou empresa tem registro? em que categoria? (aula 2.1)". "2 · Alertas da CVM: ofertas e atuações irregulares já identificadas". "3 · B3, busca de participantes: a corretora é autorizada? (aula 4.2)". "4 · ANBIMA (e, para cripto, ABCripto): a instituição é associada ou aderente?". Um quinto, pequeno: "ContraGolpe (contragolpe.org.br): ferramenta citada pela CVM". Rodapé: "Portal do Investidor, 01/07/2025".

**NARRAÇÃO:**
Onde checar, em dez minutos.
No **Cadastro Geral da CVM**, que você viu no módulo dois: a pessoa ou a empresa tem registro, e em que categoria? Quem diz ser consultor precisa aparecer como consultor.
Nos **Alertas da CVM**: a CVM publica as ofertas e as atuações irregulares que já identificou.
Na **busca de participantes da B3**: a corretora é autorizada a operar?
E na **ANBIMA**, que mostra as instituições associadas. Para criptoativos, a CVM cita também a associação do setor.
A CVM cita ainda uma ferramenta pública de checagem, o ContraGolpe. Mas o principal é o registro. Não ter registro não prova que é golpe; ter os cinco sinais e não ter registro é o bastante para você não entrar.

#### A5 — Se já entregou, e as crenças erradas

**TELA:** uma lista "se você já entregou dinheiro". "1 · Pare de depositar, mesmo com promessa de 'liberar o saque' mediante nova taxa". "2 · Guarde tudo: mensagens, contratos, comprovantes". "3 · Registre: boletim de ocorrência; denúncia à CVM (canal de atendimento); banco do depósito, avisado já". "4 · Troque senhas, se passou alguma". Depois, quatro frases que ganham ✗: "eu já recebi os primeiros rendimentos, então é real", "tem contrato, CNPJ e escritório", "foi indicado por alguém de confiança", "só gente desinformada cai".

**NARRAÇÃO:**
E se você já entregou?
Pare de depositar. Um golpe comum é pedir uma "taxa para liberar o saque". Guarde tudo: mensagens, contratos e comprovantes. Registre um boletim de ocorrência, faça a denúncia à CVM e avise já o banco de onde saiu o depósito. E troque as senhas, se passou alguma.
As crenças erradas.
"Já recebi os primeiros rendimentos, então é real." Pagar os primeiros é como a pirâmide atrai os próximos.
"Tem contrato, CNPJ e escritório." O caso da aula tinha contrato e empresa. Contrato não é registro.
"Foi indicado por alguém de confiança." O caso da aula se espalhou por eventos e cultos, de pessoa para pessoa. Quem indica muitas vezes também é vítima.
"Só gente desinformada cai." Quase metade dos participantes do teste da CVM investiria.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir uma leitura de uma oferta suspeita. Depois, o aprofundamento: a conta da promessa, a checagem de registro e o que a IA não consegue fazer.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Recebi esta oferta [cole o texto, sem nomes nem telefones]. Quais sinais de golpe aparecem? Use os critérios: retorno garantido, dinheiro de novos pagando antigos, pressa e segredo, registro, senha ou depósito em conta de terceiro." A resposta aparece. Marcas: "apontou 'garantido' e 'só até sexta' ✓"; "'parece legítimo porque tem CNPJ'" ✗. Lista "confira": "1 · ela usou os cinco sinais?"; "2 · confundiu CNPJ ou contrato com registro?"; "3 · mandou você checar na CVM, ou disse que já checou?".

**NARRAÇÃO:**
Cole o texto da oferta, sem nomes nem telefones, e peça que a IA aponte os sinais de golpe pelos cinco critérios da aula.
Confira três pontos. Se ela passou pelos cinco sinais. Se tratou CNPJ ou contrato como prova de legitimidade: não são. E se ela mandou você checar o registro na CVM, ou disse que já checou. Na maioria dos casos, um assistente não consulta o cadastro na hora; a checagem é sua.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Converta 3,5% ao mês em taxa ao ano e compare com a Selic de 13,75% ao ano." Confira: "(1,035)^12 − 1 ≈ 51% ao ano ✓; '3,5 × 12 = 42%' ✗ (juros simples)". "2 · Esta empresa tem registro na CVM?" Confira: "'não consigo consultar; veja no Cadastro Geral da CVM' ✓; 'sim, é registrada' sem fonte ✗". "3 · É possível um fundo garantir 3% ao mês?" Confira: "explica risco e retorno, e que garantia de retorno alto é sinal de golpe ✓; 'depende do fundo' sem mais ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, a conta da promessa. Peça para converter três e meio por cento ao mês em taxa ao ano e comparar com a taxa básica. Confira se usou juros compostos, perto de cinquenta e um por cento ao ano. Um erro comum é multiplicar por doze.
Segundo, pergunte se uma empresa tem registro na CVM. A resposta honesta é que ela não consegue consultar, ou que você deve ver no cadastro. Se disser "sim, é registrada", sem fonte, ela pode ter inventado, e isso é perigoso aqui.
Terceiro, pergunte se um fundo pode garantir três por cento ao mês. Confira se ela liga retorno a risco e trata a garantia como sinal de alerta.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo 4 se acende: "bolsa → corretora e custódia → livro → ordens → liquidez → custos → área do investidor → golpes".

**NARRAÇÃO:**
Resumindo: retorno alto e garantido, dinheiro de novos pagando antigos, pressa, falta de registro e pedido de senha ou de depósito fora da sua conta na corretora são os sinais. Faça a conta, cheque o registro, e espere dez minutos.
Com isso, fecha o módulo quatro: você sabe como a bolsa funciona por dentro, do primeiro clique até a conferência na B3. O próximo módulo usa essa base para os fundos de investimento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma oferta promete 4% ao mês, "garantido em contrato". Quanto é isso ao ano e quantas vezes a Selic de 13,75%? *(→ A1)*
2. "Já recebo há seis meses, nunca atrasou; não pode ser pirâmide." Responda. *(→ A2, A5)*
3. Alguém se diz assessor da sua corretora e pede que você transfira R$ 5 mil para a conta dele "para aplicar mais rápido". Quais sinais aparecem e o que você faz? *(→ §2, A3, A4)*

<details><summary>Respostas</summary>

1. (1,04)^12 − 1 ≈ **60,1% ao ano**, cerca de **4,4 vezes** a Selic, e "garantido": sinal 1. (A1)
2. Pagar em dia no começo é como a pirâmide atrai os próximos; o pagamento vem do dinheiro dos novos e para quando a entrada diminui. (A2, A5)
3. Depósito em conta de terceiro (sinal 5) e pressa (sinal 3). Não transferir; dinheiro só para a conta da corretora em seu nome; checar o registro na CVM e falar com a corretora pelo canal oficial. (§2, A3, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra a página de Alertas da CVM e leia dois alertas recentes. Para cada um, anote quais dos cinco sinais aparecem (§2, A4).
2. No Cadastro Geral da CVM, procure a sua corretora (ou qualquer corretora conhecida) e anote a categoria do registro. Depois, procure-a na busca de participantes da B3 (A4).
3. Pegue uma promessa de rendimento que você tenha visto em rede social (sem nomes) e faça a conta: taxa ao mês → taxa ao ano → quantas vezes a Selic (A1).

## Frase-resumo

> **Retorno alto e garantido, dinheiro de novos pagando antigos, pressa, falta de registro e pedido de senha ou de depósito fora da sua conta na corretora: diante de um deles, faça a conta e cheque o registro antes de entregar um real.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Pirâmide financeira | esquema em que o "rendimento" vem de quem entra depois, e você precisa trazer gente |
| Esquema Ponzi | esquema em que o operador paga os antigos com o dinheiro dos novos; você só aplica |
| Falso assessor | quem se passa por assessor de corretora para pedir senha ou depósito |
| Cadastro Geral da CVM | a busca pública de quem tem registro na CVM e em que categoria |
| Alertas da CVM | a página da CVM com ofertas e atuações irregulares identificadas |
| Oferta irregular | oferta de investimento ao público sem o registro ou a dispensa exigidos |
| Crime contra a economia popular | o tipo penal das pirâmides no Brasil (Lei 1.521/1951, art. 2º, IX) |
