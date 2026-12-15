# Aula 15.5 — Projeto: checkout de e-commerce na Black Friday

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~11,2 min de narração (≈ 1.954 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 933 palavras) e a seção "Com a IA" (≈ 254 palavras) |
| Objetivo | Ao final, o aluno combina capacity planning, fila e idempotência num checkout de pico: calcula as instâncias do pico e pré-escala, reserva o estoque com uma escrita condicional dentro da requisição, aceita o pedido e processa o pagamento por fila com consumidor idempotente, trata o estoque do produto da vitrine (linha quente) e organiza os passos como saga com um pivô. |
| Pré-requisito | Aula 15.1 · 5.4 (capacity planning) · 6.8 (trabalho assíncrono) · 7.4 e 7.5 (retry e idempotência) · 12.8 (saga) · 14.2 (auto-scaling) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [11:31–15:30] (o pico multiplicado pelas chamadas síncronas; o atraso do auto-scaling) · `E1:V32` [33:30–35:31] (aceitar o pedido e confirmar o pagamento depois) · `E1:V01` [12:30–15:30] (compensável, pivô e reexecutável no checkout) · S3 insights I1-81 (pagamento confirmado de forma assíncrona), I2-42 ("dez instâncias e um balanceador" sem conta é chute), I2-59 (o botão "pagar" apertado várias vezes) · docs públicos do Stripe (requisições idempotentes) · mapa v2, decisão #11, regras §6.3 e §6.4, e flag da 13.5 (estoque consumido depois do pedido vende a mais) · revisão 2026-12-05: docs do Postgres (bloqueio de linha em `UPDATE` concorrente); caixa de ferramentas #26 (dinheiro nunca é float) |
| Aplicação de referência | Mercado Livre e Amazon na Black Friday (reais); na tela, loja genérica (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: correção da amplificação (4 chamadas por pedido × 2.000 = ~8 mil chamadas internas/s, não 10 mil); partes A1–A5 (a escrita condicional em SQL e o que a API responde com 0 linhas; a conta de instâncias com teto e folga; a caixa d'água em números; o estoque dividido da linha quente; o prazo da reserva e a devolução condicional, mais dinheiro em centavos); glossário +3; teste com ponteiros · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um relógio vira para "00:00 · Black Friday". Um gráfico de pedidos por segundo sai de uma linha baixa e sobe quase na vertical. Num canto, um bilhete: "ano passado: 10 instâncias + balanceador. Deu certo?".

**NARRAÇÃO:**
Meia-noite de Black Friday. Os pedidos saem de um ritmo normal e sobem quase na vertical em poucos minutos.
Alguém sugere: dez servidores e um balanceador, como no ano passado. Isso não é desenho. **É um chute.** Esta aula troca o chute por quatro decisões.

### 2. Decisão um: capacidade, com conta (≈ 1 min 10 s)

**TELA:** guardanapo (valores de exemplo): "pico: 2.000 pedidos/s" · "cada pedido chama estoque, pagamento, nota fiscal, aviso → ~8 mil chamadas internas/s se tudo for síncrono" · "1 instância: 250 pedidos/s a 70% de uso → 8 instâncias; com margem, 10". Depois, uma linha do tempo do auto-scaling: o pico chega às 00:00, as instâncias novas ficam prontas às 00:04 (faixa vermelha "4 min de erro"). Por fim, a mesma linha com "pré-escalar às 23:30" e a faixa vermelha some. Acima da linha de capacidade, as requisições que sobram recebem "503 + Retry-After" em vez de esperar.

**NARRAÇÃO:**
Primeiro, a conta. Digamos que o pico seja de dois mil pedidos por segundo. Se cada pedido chama, na hora, estoque, pagamento, nota fiscal e aviso, esses dois mil viram umas **oito mil chamadas internas por segundo** espalhadas pelo sistema. O pico se multiplica.
Se uma instância aguenta duzentos e cinquenta pedidos por segundo com folga, o pico pede oito. Com margem, dez. Agora o número tem justificativa.
E o auto-scaling? Ele ajuda, mas **tem atraso**. Até perceber a carga e subir máquinas novas, passam minutos, e são justamente os minutos mais valiosos do ano.
Para um pico com hora marcada, a regra é **pré-escalar**: subir a capacidade antes da meia-noite. O auto-scaling fica para o imprevisto.
E se, mesmo assim, chegar mais do que a conta? Recuse cedo o excedente, com uma resposta de "tente daqui a pouco", em vez de deixar todo mundo lento. Esse é o assunto da aula 15.8.

### 3. Decisão dois: aceitar agora, processar depois (≈ 1 min 30 s)

**TELA:** quadro "arquitetura atual" (P1). **Cliente** → **Balanceador** → **Servidor (API)**. Dentro da requisição, só duas coisas: uma escrita no **Banco de dados** "estoque = estoque − 1 SE estoque ≥ 1" (aceso em tinta) e o pedido gravado como "pendente". A resposta volta logo: "recebemos seu pedido". O pedido entra numa **Fila**; **workers** retiram no ritmo que o provedor de pagamento aceita (etiqueta "300/s"). A fila cresce no pico e esvazia depois, como uma caixa d'água. Depois, um zoom no produto da vitrine: mil setas por segundo chegam à mesma linha "estoque do item 7", e elas formam uma fila na porta da linha (halo de gargalo, P2; etiqueta "uma linha: ~mil alterações/s, valores típicos"). A linha se divide em dez linhas de 100 unidades, e as setas se espalham entre elas.

**NARRAÇÃO:**
Segunda decisão: tirar o trabalho lento da requisição.
Dentro da requisição ficam só duas coisas. Reservar o estoque e gravar o pedido como pendente. Daí, a resposta volta na hora: recebemos seu pedido.
O pagamento, a nota e os avisos vão para uma **fila**, e workers processam no ritmo que o provedor de pagamento aguenta. A fila funciona como uma caixa d'água: enche no pico e esvazia depois, sem derrubar ninguém.
Mas repare em **onde** o estoque é reservado: dentro da requisição, com uma escrita condicional. Diminua um, só se ainda houver pelo menos um. Se o estoque ficasse para o worker, a loja aceitaria mil pedidos de um produto que só tem cem.
**A correção mora no banco. A fila só alivia a carga.**
E o cenário que um sênior levanta: o produto da vitrine. Se metade dos pedidos é do mesmo item em promoção, mil escritas por segundo disputam **a mesma linha**, e cada uma espera a anterior soltar a trava. Se cada transação segura a linha por um milésimo de segundo, o teto fica perto de mil por segundo, e o resto espera. A saída é dividir o estoque desse item em, digamos, dez linhas de cem unidades; cada pedido tenta uma delas.

### 4. Decisão três: idempotência em todo o caminho (≈ 45 s)

**TELA:** um dedo aperta "Pagar" três vezes. Três requisições saem, todas com a mesma etiqueta "chave: tentativa-81". No **Banco de dados**, a primeira grava; as outras duas encontram a chave e voltam com a mesma resposta. Depois, a **Fila** entrega a mesma mensagem duas vezes ao worker; o worker confere "pedido 81 já pago?" e ignora a segunda. A chave segue até o provedor de pagamento.

**NARRAÇÃO:**
Terceira decisão. No pico, tudo fica lento, e as pessoas apertam "pagar" de novo. E de novo.
O app manda uma **chave de idempotência**, a mesma em todas as tentativas daquela compra. O servidor grava a chave com uma regra de unicidade: a primeira tentativa vale, as outras recebem a mesma resposta.
E a fila também repete: ela entrega pelo menos uma vez, às vezes duas. Então **o worker é idempotente**: antes de cobrar, confere se aquele pedido já foi pago. E manda a mesma chave ao provedor de pagamento, que também deduplica.

### 5. Decisão quatro: a saga e o ponto de não retorno (≈ 50 s)

**TELA:** linha com o ponto de não retorno (P11): "criar pedido" → "reservar estoque" → **"pagamento" (pivô, aceso)** → "nota fiscal" → "aviso" → "expedição". À esquerda do pivô, setas tracejadas de desfazer ("cancelar pedido", "devolver estoque"). À direita, laços de retry e uma caixinha "fila manual".

**NARRAÇÃO:**
Por fim, os passos depois da fila formam uma **saga**, e ela tem um ponto de não retorno.
Antes do pagamento, tudo se desfaz: se o pagamento for recusado, o pedido é cancelado e o estoque volta.
O **pagamento aprovado é o pivô**. Depois dele, ninguém cancela a venda porque a nota fiscal falhou ou porque o aviso não saiu. Esses passos são reexecutáveis: tenta de novo, com espera crescente, e, se insistir em falhar, vai para uma fila de tratamento manual.

### 6. O que você abre mão (≈ 30 s)

**TELA:** a tela do cliente dizendo "pedido recebido, confirmando pagamento…", com um relógio. Ao lado, um estoque reservado com um anel de contagem regressiva (P21) "devolve se o pagamento falhar".

**NARRAÇÃO:**
O cliente não vê "compra aprovada" na hora: vê "recebemos, estamos confirmando". É consistência eventual, e a tela precisa dizer isso com clareza.
E estoque reservado para pagamento que falhou precisa voltar à prateleira. A reserva tem prazo: se o pagamento não confirmar em, digamos, quinze minutos, um job devolve a unidade. A compensação é código que você escreve, testa e monitora.

### 7. Da prática (≈ 40 s)

**TELA:** a cadeia síncrona do começo: um pedido acendendo quatro serviços em sequência, cada um somando tempo. Depois, a mesma cadeia cortada pela fila, com a resposta voltando ao cliente depois do primeiro passo.

**NARRAÇÃO:**
Quem viveu e-commerce grande conta duas coisas.
A primeira: grandes marketplaces não seguram você na tela enquanto cobram o cartão. Eles aceitam o pedido e confirmam depois. Você já viu isso como cliente.
A segunda: o pivô. Depois do pagamento aprovado, não se desfaz a venda; se insiste.
Onde a gente é mais preciso: escalar na horizontal não "só adia o problema". O problema é o atraso do auto-scaling e a multiplicação das chamadas síncronas. Pré-escalar resolve o primeiro; a fila resolve o segundo.

### 8. Aprofundando (≈ 5 min 20 s)

**TELA:** o quadro "arquitetura atual" da §3, menor, com cinco lupas: sobre a escrita condicional no **Banco de dados** (A1), sobre as instâncias atrás do **Balanceador** (A2), sobre a **Fila** (A3), sobre a linha "estoque do item 7" (A4) e sobre o anel de contagem regressiva da reserva (A5).

**NARRAÇÃO:**
Até aqui, o básico: as quatro decisões do checkout. Agora, vamos escrever a escrita condicional de verdade e fazer as contas das instâncias, da fila, da linha disputada e do prazo da reserva.

#### A1 — A escrita condicional, escrita de verdade

**TELA:** o comando, no Postgres:

```sql
UPDATE estoque
   SET quantidade = quantidade - 1
 WHERE produto_id = 7
   AND quantidade >= 1;
```

Embaixo, a resposta do `psql` em duas variantes: "`UPDATE 1` → a reserva valeu → grava o pedido pendente, na mesma transação ✓" e "`UPDATE 0` → não havia estoque → nada gravado → a API responde `409 Conflict`: 'esgotou enquanto você comprava'". Uma etiqueta: "no código: o 'número de linhas afetadas' do driver". Depois, a tabela ganha um cadeado: "`CHECK (quantidade >= 0)` → segunda barreira (aula 12.1 §4)". Por fim, o jeito errado, em dois comandos, com ✗ (P14): "`SELECT quantidade …` → se > 0 → `UPDATE … SET quantidade = quantidade - 1`", e entre os dois um segundo pedido passando, com a etiqueta "isolamento padrão do Postgres não impede".

**NARRAÇÃO:**
Na aula, eu disse: diminua um, só se ainda houver pelo menos um. No Postgres, e com a mesma ideia em qualquer banco relacional, isso é o comando da tela: uma atualização com a condição "quantidade maior ou igual a um" dentro do próprio comando.
O banco responde quantas linhas mudou. No terminal do Postgres, aparece "UPDATE um" ou "UPDATE zero". No seu código, é o número de linhas afetadas que o driver devolve.
**Um** quer dizer que a reserva valeu. Grave o pedido como pendente, na mesma transação.
**Zero** quer dizer que não havia estoque. Nada foi gravado. E a API responde que o produto esgotou, por exemplo com quatrocentos e nove, conflito, e a mensagem "esgotou enquanto você comprava", em vez de aceitar o pedido.
E vale uma segunda barreira: uma restrição na tabela que recusa quantidade negativa. Ela segura o erro no dia em que algum código esquecer a condição.
O jeito errado, que a IA costuma escrever, são dois comandos: primeiro lê a quantidade, e, se for maior que zero, atualiza. Entre os dois, outro pedido passa. E, no nível de isolamento padrão do Postgres, a transação em volta não impede isso.

#### A2 — A conta de instâncias, com teto e folga

**TELA:** quatro passos numa escada, um por vez: "1. capacidade de uma instância = teste de carga, no teto de 60 a 70% (nunca 100%)" · "2. instâncias = pico ÷ capacidade de uma, arredondado para cima" · "3. **+1** (ou mais), para sobreviver à queda de uma" · "4. a conta de trás: pico × chamadas internas por pedido = carga de cada serviço de trás e do banco (aula 5.4 §3 e §4)". O guardanapo (valores de exemplo): "2.000 pedidos/s ÷ 250 por instância a 70% = 8 · +1 = 9 · margem → 10". Depois, a linha do tempo do auto-scaling da §2: "~4 min para aprontar uma máquina (valor de exemplo) → degrau à meia-noite = 4 min de erro", e um calendário com "mínimo do dia sobe antes, por agendamento (aula 14.2 §3)".

**NARRAÇÃO:**
Na aula, a conta das instâncias usou números redondos. A conta completa tem quatro passos.
Um: a capacidade de uma instância, medida por teste de carga, já no teto de utilização. Algo entre sessenta e setenta por cento, nunca cem.
Dois: instâncias são o pico dividido pela capacidade de uma, arredondado para cima.
Três: mais uma, ou mais, para continuar de pé quando uma cair.
Quatro, a conta de trás: o pico vezes as chamadas internas por pedido. Isso é a **amplificação**, e ela dá a carga de cada serviço de trás e do banco, que precisam da própria conta.
No exemplo: pico de dois mil pedidos por segundo, duzentos e cinquenta por instância a setenta por cento. Dá oito. Mais uma, nove. Arredondando a margem, dez.
E a pré-escala: se o auto-scaling leva uns quatro minutos para aprontar uma máquina, valor de exemplo, um degrau de carga à meia-noite dá quatro minutos de erro. Por isso, o mínimo do dia sobe **antes**, por agendamento.

#### A3 — A caixa d'água em números

**TELA:** a caixa d'água da §3, com uma torneira de entrada e uma de saída. Duas fórmulas: "**acúmulo** = (entrada − saída) × duração do pico" · "**tempo para esvaziar** = acúmulo ÷ (saída − entrada depois do pico)". O guardanapo (valores de exemplo): "entram 600/s por 10 min · provedor aceita 300/s → acúmulo = 300/s × 600 s = **180.000** mensagens" · "depois do pico entram 100/s → esvazia a 200/s → 180.000 ÷ 200 = 900 s = **15 min**". Esse número se liga a duas coisas: a tela do cliente ("confirmando, pode levar alguns minutos") e o anel da reserva ("prazo > espera na fila?"). Se não for, a unidade volta para a prateleira antes de o pagamento ser processado (halo de alerta). Por fim, um painel de autoescala dos workers: "sinal = tamanho da fila ou idade da mensagem mais velha, não CPU (aula 6.8 §3) · teto = o que o provedor aceita".

**NARRAÇÃO:**
A fila do pagamento é uma caixa d'água. Ela enche quando entra mais do que sai, e esvazia quando sai mais do que entra. Dá para fazer a conta.
O **acúmulo** é a entrada menos a saída, vezes a duração do pico.
O **tempo para esvaziar** é esse acúmulo, dividido pela saída menos a entrada depois do pico.
Um exemplo, com valores inventados. Entram seiscentos pagamentos por segundo durante dez minutos, e o provedor aceita trezentos. O acúmulo é trezentos por segundo, vezes seiscentos segundos: cento e oitenta mil mensagens.
Depois do pico, entram cem por segundo. A fila esvazia a duzentos por segundo. Cento e oitenta mil divididos por duzentos dá novecentos segundos: quinze minutos.
Esse número decide duas coisas. O que a tela diz ao cliente: "confirmando, pode levar alguns minutos". E se o prazo da reserva é maior que a espera na fila. Se a fila demora mais que o prazo, o estoque volta para a prateleira antes de o pagamento ser processado.
E quando escalar os workers? O sinal é o **tamanho da fila**, ou a idade da mensagem mais velha, não a CPU. E o teto é o que o provedor aceita. Mais workers do que isso só geram recusas.

#### A4 — A linha quente, por dentro

**TELA:** a linha "estoque do item 7" com um cadeado. Um `UPDATE` entra, fecha o cadeado e segura a linha por **t**; o próximo espera na porta. A fórmula: "teto da linha ≈ **1 ÷ t** alterações/s" e dois exemplos: "t = 1 ms → ~1.000/s" · "t = 4 ms → ~250/s". Uma transação curta ("escrita condicional + pedido pendente") ao lado de uma longa com ✗ (P14): "chamada externa no meio". Depois, o estoque dividido (sufixo da aula 11.6 §3): "item 7, 1.000 unidades → 10 linhas de 100 (`parte 0` … `parte 9`)". Um pedido sorteia a parte 3, tenta a escrita condicional, recebe "0 linhas", e tenta a parte 8. Etiqueta: "'esgotado' = **todas** as partes deram 0". Por fim, dois custos: "total exibido = soma das partes" · "fim do estoque mais caro: várias tentativas quando sobram poucas unidades espalhadas".

**NARRAÇÃO:**
Agora, a linha disputada por dentro. No Postgres, uma atualização trava a linha até a transação terminar. A próxima atualização da mesma linha espera.
Se cada transação segura a linha por um tempo t, o teto daquela linha fica perto de **um dividido por t** alterações por segundo. Com um milésimo de segundo, umas mil por segundo. Com quatro milésimos, umas duzentas e cinquenta.
Por isso a transação da reserva tem de ser curta: só a escrita condicional e o pedido pendente. Nada de chamada externa no meio.
E o estoque dividido funciona assim. O item sete, com mil unidades, vira dez linhas de cem. Cada pedido sorteia uma parte e tenta a escrita condicional nela. Se der zero linhas, tenta outra parte.
"Esgotado" só é verdade quando **todas** as partes derem zero.
O preço: o total exibido passa a ser a soma das partes. E o fim do estoque fica mais caro: quando sobram poucas unidades espalhadas, cada pedido faz várias tentativas.

#### A5 — O prazo da reserva, e o dinheiro

**TELA:** o anel de contagem regressiva (P21) da reserva, "15 min". O job de devolução aparece com o seu comando, em tinta: "devolva **só se** a reserva deste pedido ainda estiver pendente". Uma variante sem a condição, com ✗ (P14): o job devolve o estoque de um pedido que acabou de ser pago. Depois, a corrida do outro lado (aula 12.8 §3): o pagamento confirma depois de o prazo vencer; a confirmação é "vendido, **se** a reserva ainda for deste pedido"; com "0 linhas" → "tenta outra unidade ou estorna automaticamente". Por fim, um cartão de dinheiro: "`0.1 + 0.2` → `0.30000000000000004`" (JavaScript, Python) com ✗, e as correções: "`numeric` no Postgres" · "inteiro em centavos: R$ 19,90 → `1990`".

**NARRAÇÃO:**
Por último, o prazo da reserva, e o dinheiro.
A reserva que espera o pagamento tem prazo, quinze minutos no exemplo da aula. E o job que devolve a unidade **também é uma escrita condicional**: devolva só se a reserva deste pedido ainda estiver pendente.
Sem essa condição, o job pode devolver o estoque de um pedido que acabou de ser pago.
E o caso contrário: o pagamento confirma depois de o prazo vencer. É uma corrida. A confirmação da venda é "vendido, **se** a reserva ainda for deste pedido". Se der zero linhas, o sistema tenta outra unidade, ou estorna automaticamente.
E o dinheiro: nunca em ponto flutuante. Em binário, zero vírgula um não tem representação exata. Numa linguagem como JavaScript ou Python, zero vírgula um mais zero vírgula dois dá zero vírgula três, seguido de um monte de zeros e um quatro no final.
Guarde valores como decimal, que no Postgres é o tipo numeric, ou como inteiro em centavos: dezenove reais e noventa vira mil novecentos e noventa.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Checkout de e-commerce na Black Friday: pico de 2.000 pedidos/s, e cada pedido chama 4 serviços. Quais decisões de desenho você toma, e por quê?" A resposta da IA, curta: "pré-escalar antes da meia-noite · reservar o estoque no banco com escrita condicional · aceitar o pedido e cobrar por fila · chave de idempotência · saga com compensação". Ao lado, o cartão "confira": "as quatro decisões da aula estão lá? ✓" · "a amplificação? ✗ faltou: 2.000 × 4 ≈ 8 mil chamadas internas/s" · "o pivô: depois do pagamento aprovado, não se desfaz? peça".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Passe o pico e as chamadas por pedido, e peça as decisões de desenho, com o porquê.
Ela devolve uma lista boa: pré-escalar, reservar no banco, aceitar agora e cobrar pela fila, idempotência e saga.
Confira com a aula. As quatro decisões estão lá. Mas falta a conta que explica por que a fila importa: a **amplificação**. Dois mil pedidos vezes quatro chamadas dão umas oito mil chamadas internas por segundo. E pergunte pelo pivô: depois do pagamento aprovado, a venda não se desfaz; se insiste.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora escreva, em Python com Postgres, a reserva do estoque e a chamada ao provedor de pagamento, e calcule quantas instâncias para 2.000 pedidos/s, com 250 por instância a 70%." A resposta da IA aparece, e quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "`SELECT estoque`; se > 0, `UPDATE`" → "`UPDATE … WHERE quantidade >= 1`, e conferir as linhas alteradas (A1)" · "chave de idempotência nova a cada tentativa" → "uma chave por compra, reusada nas tentativas" · "`preco: float`" → "decimal (`numeric`) ou inteiro em centavos (A5)" · "2.000 ÷ 250 = 8 instâncias" → "+1 para a queda de uma: 9; com margem, 10 (A2)".

**NARRAÇÃO:**
Agora, o aprofundado. Peça o código da reserva e do pagamento, e a conta das instâncias. Revise com as partes do Aprofundando. Quatro erros típicos aparecem nesse nível.
Ela costuma ler o estoque e só depois diminuir. Entre as duas operações, outro pedido passa: é a venda a mais. A escrita condicional da parte A1 faz as duas numa só, e o número de linhas alteradas diz se valeu.
Ela costuma gerar uma chave de idempotência **nova a cada tentativa**, o que anula a proteção. A chave nasce uma vez por compra e se repete nas tentativas.
Às vezes ela guarda preço em ponto flutuante. Pela parte A5, dinheiro é decimal, ou inteiro em centavos.
E, na conta, ela para em oito instâncias. Falta a folga da parte A2: mais uma, para continuar de pé quando uma cair.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: conte e pré-escale; reserve o estoque com escrita condicional; aceite agora e processe por fila; idempotência do botão ao provedor; e nada se desfaz depois do pivô.
Na próxima aula: a venda de ingressos, onde todos querem o mesmo assento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O time propõe, para a Black Friday, só ligar o auto-scaling: "sobe máquina quando a CPU passar de 70%". O que você responde? (→ §2, A2)
2. Por que a reserva do estoque fica dentro da requisição, e não no worker da fila? (→ §3, A1)
3. A nota fiscal falhou depois do pagamento aprovado. O pedido deve ser cancelado? Por quê? (→ §5)

<details><summary>Respostas</summary>

1. (§2, A2) Que ele tem atraso: até perceber a carga e subir máquinas, passam minutos, e o pico tem hora marcada. Faça a conta das instâncias do pico, pré-escale antes da meia-noite e deixe o auto-scaling para o imprevisto; o excedente recebe "tente daqui a pouco".
2. (§3, A1) Porque a correção mora no banco: uma escrita condicional ("diminua um se houver pelo menos um") impede vender mais do que existe. No worker, a loja aceitaria pedidos sem estoque.
3. (§5) Não. O pagamento é o pivô: depois dele, os passos são reexecutáveis. Tenta de novo e, se insistir, vai para tratamento manual.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Para a loja do seu projeto-espinha (ou uma loja que você conhece), estime o pico da Black Friday a partir de um dia normal, com fator de pico. Quantas instâncias? Quando pré-escalar?
2. Escreva a escrita condicional que reserva o estoque no banco que você conhece, e o que a API responde quando ela não altera nenhuma linha.
3. Desenhe a saga do seu checkout e marque o pivô. Para cada passo, escreva: compensável, pivô ou reexecutável.
4. Peça à IA que você usa para revisar o seu desenho procurando onde um pedido pode ser cobrado duas vezes. Explique cada achado com as suas palavras antes de corrigir.

## Frase-resumo

> **No pico: conte e pré-escale, reserve no banco, aceite agora e processe por fila, idempotência de ponta a ponta, e nada se desfaz depois do pivô.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Pré-escalar | subir a capacidade antes de um pico com hora marcada |
| Atraso do auto-scaling | o tempo entre a carga subir e as máquinas novas ficarem prontas |
| Escrita condicional | alterar só se a condição ainda valer ("diminua se houver estoque"), numa operação atômica |
| Aceitar agora, processar depois | responder logo e deixar o trabalho lento para workers via fila |
| Chave de idempotência | identificador da tentativa; repetir com a mesma chave não repete o efeito |
| Saga | sequência de passos em serviços diferentes, sem uma transação única |
| Pivô | o passo depois do qual não se desfaz mais; só se reexecuta |
| Consistência eventual | o estado fica certo depois de um tempo, não no mesmo instante |
| Linha quente | uma linha do banco que muitas requisições querem alterar ao mesmo tempo; cada uma espera a anterior |
| Amplificação | um pedido que vira várias chamadas internas; o pico de dentro é o pico de fora vezes o número de chamadas |
| Linhas alteradas | o número que o banco devolve depois de um `UPDATE`; 0 numa escrita condicional quer dizer "a condição não valia mais" |
| Estoque dividido | o estoque de um item quente repartido em várias linhas, para as escritas não esperarem umas pelas outras |
