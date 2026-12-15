# Aula 00.3 — Os papéis: dev, arquiteto de software, arquiteto de soluções

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 00 · Antes de começar: como estudar este curso |
| Duração-alvo | ~11,6 min de narração (≈ 2.038 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que cada papel decide (dev, arquiteto de software, arquiteto de soluções), separa design de baixo nível de design de alto nível e requisitos funcionais de não funcionais, e sabe questionar um conselho de especialista perguntando em que contexto ele vale. |
| Pré-requisito | Aulas 00.1 e 00.2 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V31` [01:30–09:30] (software × soluções; requisitos funcionais × não funcionais; o caso da venda de ingressos; o arquiteto híbrido) · E1, vídeo `E1:V48` [00:30–02:31] (o que o arquiteto faz), [07:31–08:30] (diagramas de alto e baixo nível), [09:00–11:01] (comunicação; a porcentagem citada ali é tratada como mito) · E1, vídeo `E1:V23` [13:31–14:30] (exposição prolongada a problema), [22:00–23:00] (mesma matéria em profundidades diferentes) · E1, vídeo `E1:V10` [10:31–11:32] (vagas sênior por indicação) · S3 L05 (G23) · S3 insights I2-01 a I2-07, I1-92 · mapa de necessidades v2 (⚠ da 00.3; decisão #41) · checagem de fatos 2026-12-15: Ticketmaster, 19/11/2022: "3.5 billion total system requests – 4x our previous peak", ataques de robôs, https://business.ticketmaster.com/press-release/taylor-swift-the-eras-tour-onsale-explained/ (lido 2026-12-15) · cancelamento da venda geral de 18/11/2022, anunciado em 17/11 ("extraordinarily high demands on ticketing systems and insufficient remaining ticket inventory"), https://www.cbsnews.com/news/ticketmaster-cancels-taylor-swift-eras-tour-ticket-sales (lido 2026-12-15) · ISO/IEC 25010:2023: entra *safety* (9 características), usabilidade → capacidade de interação, portabilidade → flexibilidade, https://quality.arc42.org/articles/iso-25010-update-2023 (lido 2026-12-15; iso.org bloqueou a leitura) · 85/15 "extrapolado" de Mann (1918), *A Study of Engineering Education*, segundo a própria Carnegie Foundation, https://carnegiefoundation.org/faqs/recently-read-somewhere-carnegie-foundation-report-said-85-persons-job-success-product-interpersonal-skills-15-success-result-technical-knowle (lido 2026-12-15) |
| Aplicação de referência | o checkout de um e-commerce e a venda de ingressos de um show grande (real, desenhados com peças genéricas) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P1, P6 e P7 do banco (`banco-de-perguntas.md`, 10 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "atributos de qualidade" como nome do não funcional; requisito não funcional só vale com número; a fila de espera virtual como resposta de arquitetura ao pico (não é só mais servidor); arquiteto de soluções também decide comprar × construir; nova seção 8 "Com a IA" (inventa números; confunde requisito com solução); teste reescrito em cenários; glossário ganha "fila de espera virtual"; marcadores de tempo recontados · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 10 perguntas em `banco-de-perguntas.md`; narração sem mudança (905 palavras); nova seção "Para aprofundar" (A1 percentil; A2 disponibilidade em minutos; A3 a fila de espera virtual, a conta e o caso de 2022; A4 os atributos de qualidade; A5 comprar ou construir); teste com ponteiros; glossário ganha "percentil" e "disponibilidade" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um site de ingressos genérico. Num dia comum, um contador "10 mil visitas por hora" e um ✓. Corte para o dia em que abre a venda de um show grande: o contador salta para "1 milhão de pessoas ao mesmo tempo" (valores de exemplo). O botão "pagar" gira e vira um ✗ na cor de alerta. Por cima, a pergunta: "quem errou?".

**NARRAÇÃO:**
Um site de venda de ingressos funciona perfeitamente num dia comum. Escolher o setor, reservar o assento, pagar: tudo certo.
Aí abre a venda de um show enorme. Um milhão de pessoas entram ao mesmo tempo, e o pagamento trava.
Nenhuma regra de negócio estava errada. O sistema fazia tudo o que precisava fazer. Então, quem errou, e onde?

### 2. O que o sistema faz e como ele se comporta (≈ 1 min 5 s)

**TELA:** duas colunas. À esquerda, "requisitos funcionais: o que faz", com cartões "reservar assento", "pagar", "emitir ingresso". À direita, "requisitos não funcionais: como se comporta", com cartões "responder em até 200 ms", "aguentar o pico da abertura", "99,9% de disponibilidade", "não estourar o orçamento" (valores de exemplo). O ✗ da abertura pula para a coluna da direita. Depois, um cartão riscado, "o sistema deve ser rápido", ao lado de um cartão aceso, "95% dos pagamentos em até 2 s, com 1 milhão de pessoas na abertura" (valores de exemplo). Por fim, na frente do Servidor (API), surge uma fila de tiles genéricos de pessoas com o rótulo "fila de espera virtual": ela deixa passar poucos por vez, e o ✗ vira ✓.

**NARRAÇÃO:**
Todo sistema tem dois tipos de requisito.
Os **requisitos funcionais** dizem o que ele faz: reservar um assento, cobrar, emitir o ingresso.
Os **requisitos não funcionais**, também chamados de **atributos de qualidade**, dizem como ele precisa se comportar fazendo isso: responder em até duzentos milissegundos, aguentar o pico da abertura, ficar no ar noventa e nove vírgula nove por cento do tempo, sem estourar o orçamento.
No site de ingressos, os funcionais estavam todos certos. O que falhou foi um não funcional: ninguém projetou o sistema para aquele pico.
Repare também que um requisito não funcional só serve se tiver número. "O sistema deve ser rápido" não diz nada. "Noventa e cinco por cento dos pagamentos respondem em até dois segundos, com um milhão de pessoas na abertura" dá para testar.
E a resposta nem sempre é mais servidor. Muitos sites de ingresso põem as pessoas numa **fila de espera virtual** e deixam entrar poucas por vez. O pico continua lá fora, mas o pagamento só recebe o que aguenta. É uma decisão de arquitetura, e ela muda o que o usuário vive.
Essa separação é o primeiro passo para entender quem decide o quê.

### 3. Três papéis, três perguntas (≈ 55 s)

**TELA:** três tiles em fila, cada um com a sua pergunta embaixo. "Dev: como eu construo esta funcionalidade?" · "Arquiteto de software: como o sistema se organiza por dentro?" · "Arquiteto de soluções: como o sistema inteiro aguenta, falha e custa?". Uma chave em tinta une os dois arquitetos, com o rótulo "muitas vezes, a mesma pessoa".

**NARRAÇÃO:**
Com isso, dá para separar três papéis.
O **dev** constrói as funcionalidades: escreve o código, testa, corrige. A pergunta dele é: como eu faço isto funcionar bem?
O **arquiteto de software** decide como o sistema se organiza por dentro: em que módulos ele se divide, como esses módulos conversam, que padrões o time segue. Para isso, ele precisa entender o negócio antes de qualquer tecnologia.
O **arquiteto de soluções** decide como o sistema inteiro roda: quanto ele aguenta, o que acontece quando uma máquina cai, quanto custa no mês, o que comprar pronto e o que construir. É ele que olha primeiro para os requisitos não funcionais.
Na prática, as fronteiras se misturam. Muitas empresas nem têm o cargo: um grupo de pessoas sêniores faz esse trabalho. E muita gente acumula os dois chapéus e é chamada só de arquiteto de software.
Por isso, pense em arquitetura como **um conjunto de habilidades**, não como um cargo. Você pratica antes de ganhar o título.

### 4. O mesmo checkout, de perto e de longe (≈ 45 s)

**TELA:** o mesmo checkout desenhado duas vezes, lado a lado. À esquerda, "de perto": caixas em tinta com os nomes "Carrinho", "Pedido", "Pagamento" e setas de chamada entre elas. À direita, "de longe": as peças **Cliente**, **Balanceador**, **Servidor (API)**, **Banco de dados**, **Cache** e **Fila**, com o ponto de dado passando. Um rótulo embaixo da esquerda, "baixo nível", e outro embaixo da direita, "alto nível". Depois, um pequeno asterisco ao lado de "baixo nível" com a nota "em entrevista: design de classes".

**NARRAÇÃO:**
Olhe o mesmo checkout de dois jeitos.
De perto, você vê módulos e classes: carrinho, pedido, pagamento, e como um chama o outro. Isso costuma se chamar **design de baixo nível**.
De longe, você vê as peças do sistema: o cliente, o servidor, o banco, um cache, uma fila. Isso é o **design de alto nível**, e é o foco principal deste curso.
Um cuidado com os nomes. Há quem diga que o arquiteto de software faz o baixo nível e o de soluções faz o alto. É uma convenção útil, não uma regra. Em entrevistas de emprego, "design de baixo nível" costuma significar outra coisa: modelar classes e objetos de um problema pequeno. Pergunte sempre o que a pessoa quer dizer com o termo.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. No prato "o que eu ganho": "decisões que não se contradizem". No prato "o que eu pago": "estudar os dois lados". O tile do projeto-espinha, na cor de acento, aparece no centro da balança.

**NARRAÇÃO:**
O custo: se especializar cedo num só lado é mais rápido, mas tem um preço. Onde cortar o sistema e como fazê-lo aguentar o pico dependem um do outro. Quem só sabe um lado desenha coisas que o outro lado não consegue rodar.
Por isso o curso ensina os dois, nessa ordem: primeiro o alto nível, depois as fronteiras do domínio, no Nível três.

### 6. Da prática (≈ 45 s)

**TELA:** um cartão com uma frase de efeito em tinta: "85% do sucesso vem das habilidades com pessoas". Uma lupa passa por cima e revela a etiqueta "origem: levantamento de opiniões, 1918; nada foi medido". O número se apaga; a frase "comunicação importa" continua. Depois, três perguntas aparecem embaixo do cartão: "em que contexto?", "a que carga, medida?", "qual o custo?".

**NARRAÇÃO:**
Um conselho que quem forma arquitetos repete muito, e com razão: **comunicação importa**. O arquiteto precisa explicar escolhas difíceis de um jeito simples, para o time e para quem decide o orçamento.
Às vezes, esse conselho vem junto com um número: oitenta e cinco por cento do sucesso viria das habilidades com pessoas. Esse número não se sustenta. Ele vem de um relatório antigo que reunia opiniões, sem medição.
E isso é uma lição sobre como estudar com qualquer especialista, inclusive os deste curso: a experiência dele é a primeira fonte, mas não é inquestionável. O conselho pode estar certo e o número, não.
Diante de qualquer recomendação, pergunte: em que contexto isso vale? A que carga, medida, isso responde? Qual é o custo? Quando o curso discordar do especialista, ele vai dizer onde e por quê.

### 7. Aprofundando (≈ 5 min 21 s)

**TELA:** as duas colunas da seção 2 voltam pequenas; a coluna "requisitos não funcionais: como se comporta" se destaca. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e os casos por trás dele: o que quer dizer "noventa e cinco por cento em até dois segundos", quanto tempo fora do ar cabe em noventa e nove vírgula nove, como funciona a fila de espera virtual, a lista dos atributos de qualidade, e o primeiro olhar sobre comprar ou construir.

#### A1 — "95% em até 2 segundos": o percentil

**TELA:** a frase da seção 2: "95% dos pagamentos respondem em até 2 s". Por baixo, ela se reescreve: "percentil 95 (p95) do tempo de resposta ≤ 2 s".

**NARRAÇÃO:**
No site de ingressos, um requisito bom tinha número: "noventa e cinco por cento dos pagamentos respondem em até dois segundos". Esse jeito de escrever tem nome: **percentil**. Dizer "noventa e cinco por cento em até dois segundos" é dizer que o **percentil noventa e cinco**, que se escreve pê noventa e cinco, do tempo de resposta é de no máximo dois segundos.

**TELA:** três passos: "1 · ordene os tempos do menor para o maior" · "2 · quantidade × porcentagem, arredonde para cima = posição" · "3 · o tempo nessa posição é o percentil". Depois, dez tempos em ordem, em segundos: 0,4 · 0,5 · 0,5 · 0,6 · 0,7 · 0,7 · 0,8 · 0,9 · 1,2 · 6,0. A conta "10 × 90% = 9" aponta para a 9ª posição: "p90 = 1,2 s". Ao lado, "média = 1,23 s", e o 6,0 ganha o halo de alerta.

**NARRAÇÃO:**
Como achar o percentil de uma lista de tempos? Três passos.
Ordene os tempos do menor para o maior. Multiplique a quantidade de tempos pela porcentagem e arredonde para cima: essa é a posição. O tempo nessa posição é o percentil.
Um exemplo com dez pedidos, já em ordem. O pê noventa está na posição dez vezes noventa por cento, que dá nove. Na nona posição está um vírgula dois segundo. Então "noventa por cento dos pedidos em até um vírgula dois segundo" é algo que dá para testar.
E a média? Dá um vírgula vinte e três segundo. Ela mistura todo mundo e esconde que alguém esperou seis segundos.
Por isso não se usa a média: ela não diz quantas pessoas esperaram muito. O percentil diz: tantos por cento esperaram até tanto. O Módulo seis aprofunda, com pê cinquenta, pê noventa e cinco, pê noventa e nove e o porquê de a média mentir.

#### A2 — Disponibilidade em minutos

**TELA:** um mês de 30 dias vira uma barra de minutos: "30 × 24 × 60 = 43.200 min". Três fatias vermelhas, uma por vez: "99% → 432 min (mais de 7 h)" · "99,9% → 43.200 × 0,001 ≈ 43 min" · "99,99% → ≈ 4 min". Uma etiqueta: "cada nove a mais: ÷ 10 no tempo fora, e bem mais caro".

**NARRAÇÃO:**
"Noventa e nove vírgula nove por cento de disponibilidade" parece quase cem. Faça a conta do que sobra.
Um mês de trinta dias tem trinta vezes vinte e quatro vezes sessenta: quarenta e três mil e duzentos minutos.
Noventa e nove vírgula nove por cento no ar é zero vírgula um por cento fora. Quarenta e três mil e duzentos vezes zero vírgula zero zero um dá uns quarenta e três minutos fora do ar por mês.
Com noventa e nove por cento, são quatrocentos e trinta e dois minutos: mais de sete horas por mês. Com noventa e nove vírgula nove nove, cerca de quatro minutos.
Cada nove a mais divide o tempo fora do ar por dez, e custa bem mais caro de garantir. Por isso o número é uma decisão, não um enfeite. O Módulo sete aprofunda.

#### A3 — A fila de espera virtual: como funciona e a conta do tempo

**TELA:** uma sala de espera desenhada antes do site de compra. Cada pessoa que chega recebe um número. Uma porta deixa passar "N pessoas por minuto (o que o pagamento aguenta, medido)". Na tela de quem espera: "sua posição: 48.211 · tempo estimado: 24 min".

**NARRAÇÃO:**
A fila de espera virtual funciona assim. Na abertura da venda, quem chega entra numa sala de espera e recebe um lugar na fila. O sistema deixa entrar no site de compra um número fixo de pessoas por minuto: o que o pagamento aguenta, medido. Quem está na fila vê a posição e o tempo estimado.

**TELA:** valores de exemplo: "300.000 na fila · entrada de 2.000/min". A conta: "300.000 ÷ 2.000 = 150 min = 2 h 30". Embaixo, em tinta: "a fila não some com o pico: transforma o pico em espera organizada".

**NARRAÇÃO:**
A conta do tempo, com valores de exemplo: trezentas mil pessoas na fila, com entrada de duas mil por minuto. O último entra depois de trezentos mil dividido por dois mil: cento e cinquenta minutos, duas horas e meia.
A fila não faz o pico sumir. Ela transforma o pico em espera organizada.

**TELA:** dois limites, cada um com um ✗ pequeno: "mais gente do que ingressos → a maioria espera e não compra" · "robôs também entram na fila". Depois, uma linha do tempo: "nov. 2022 · pré-venda da turnê Eras (Taylor Swift), EUA · Ticketmaster com fila virtual · falhas · 3,5 bilhões de requisições, 4× o maior pico anterior, parte de robôs · venda geral do dia seguinte cancelada". Uma etiqueta pequena no canto: "produtos prontos de sala de espera existem".

**NARRAÇÃO:**
O que ela não resolve? Duas coisas. Se há muito mais gente do que ingressos, a maioria vai esperar e não comprar. E robôs também entram na fila.
Um caso real: em novembro de dois mil e vinte e dois, na pré-venda da turnê Eras, de Taylor Swift, nos Estados Unidos, a Ticketmaster usava fila virtual, e mesmo assim o site teve falhas. A empresa disse publicamente que recebeu três vírgula cinco bilhões de requisições, quatro vezes o seu maior pico anterior, muitas delas de robôs. E cancelou a venda geral marcada para o dia seguinte, por falta de ingressos para tanta procura.
E uma boa notícia: existem produtos prontos de sala de espera. Você não precisa construir uma do zero.

#### A4 — Os atributos de qualidade mais comuns

**TELA:** uma tabela de conferência, linha por linha: "Atributo · Pergunta · Requisito com número (valores de exemplo)".
- Desempenho · quanto demora? · 95% das buscas em até 300 ms
- Disponibilidade · quanto tempo fica no ar? · 99,9% no mês
- Escalabilidade (capacidade) · quanto aguenta? · 5.000 pedidos por minuto no pico, sem passar do tempo acima
- Segurança · quem pode ver e fazer o quê? · nenhum cliente consegue abrir o pedido de outro
- Manutenibilidade · quanto custa mudar? · uma regra de frete nova vai ao ar em até 1 dia
- Custo · quanto custa por mês? · infraestrutura até R$ 2.000 por mês

**NARRAÇÃO:**
Agora, uma lista para conferir se você esqueceu algum atributo de qualidade. Cada um tem uma pergunta e um exemplo de requisito com número.
**Desempenho**: quanto demora? Por exemplo, noventa e cinco por cento das buscas em até trezentos milissegundos.
**Disponibilidade**: quanto tempo fica no ar? Noventa e nove vírgula nove por cento no mês.
**Escalabilidade**, ou capacidade: quanto aguenta? Cinco mil pedidos por minuto no pico, sem passar do tempo de resposta combinado.
**Segurança**: quem pode ver e fazer o quê? Nenhum cliente consegue abrir o pedido de outro.
**Manutenibilidade**: quanto custa mudar? Uma regra de frete nova vai ao ar em até um dia.
E **custo**: quanto custa por mês? Infraestrutura até dois mil reais por mês.

**TELA:** um selo: "ISO/IEC 25010". Duas etiquetas: "2011 · 8 características (ex.: eficiência de desempenho, confiabilidade, segurança, manutenibilidade)" · "2023 · 9 características: entra *safety* (proteção contra danos); usabilidade vira capacidade de interação; portabilidade vira flexibilidade". Por cima, em tinta: "não precisa decorar".

**NARRAÇÃO:**
Existe uma norma internacional que cataloga esses atributos, a ISO IEC vinte e cinco mil e dez. A versão de dois mil e onze lista oito características de qualidade, entre elas eficiência de desempenho, confiabilidade, segurança e manutenibilidade. A revisão de dois mil e vinte e três acrescentou uma nona, a proteção contra danos a pessoas e ao ambiente, e mudou alguns nomes.
Você não precisa decorar a norma. Use a tabela como lista de conferência.

#### A5 — Comprar ou construir: o primeiro olhar

**TELA:** duas colunas. "Compre: o que não diferencia e alguém já faz bem" com tiles genéricos "pagamento (gateway)", "e-mail", "login com Google", "mapas". "Construa: o coração do negócio" com o tile do projeto. Embaixo de cada coluna, o preço: "comprar: paga por uso · depende do fornecedor (aula 0.3) · aceita os limites dele" · "construir: tempo agora · manutenção para sempre".

**NARRAÇÃO:**
Por último, o arquiteto de soluções também decide o que comprar pronto e o que construir.
Compre o que não diferencia o seu negócio e que alguém já faz bem: processar o pagamento, com um gateway, enviar e-mail, login com Google, mapas.
Construa o que é o coração do negócio: o que faz o cliente escolher você.
Os dois têm preço. Comprar é pagar por uso, depender do fornecedor, porque se ele cai ou fica lento você sente, e aceitar os limites dele. A aula zero ponto três volta nisso. Construir custa tempo agora e manutenção para sempre.
O Módulo dez aprofunda como achar o coração do negócio, e o Módulo catorze, os custos de nuvem.

### 8. Nota lateral: certificação (≈ 15 s)

**TELA:** um cartão menor, à margem, com o rótulo "nota lateral". Dentro: "certificação de entrada em nuvem: sinal barato no currículo · não substitui os fundamentos · nuvem no Módulo 14".

**NARRAÇÃO:**
Uma nota lateral, porque essa pergunta aparece sempre: vale tirar uma certificação de nuvem? A de entrada é um sinal barato no currículo e pode valer a pena. Ela não substitui os fundamentos. A nuvem aparece no Módulo catorze, depois que as peças já fazem sentido.

### 9. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Para o checkout da minha loja, separe os requisitos funcionais dos não funcionais. Se faltar algum número, me pergunte em vez de inventar." A resposta (exemplo), em duas colunas: "o que o sistema faz: ver o carrinho · pagar com cartão ou Pix · receber a confirmação" e "como se comporta: rápido · escalável · seguro". Um cartão "confira": "coluna 1 ✓" · "coluna 2 ? sem número, ainda não é requisito" · "não perguntou nada".

**NARRAÇÃO:**
Agora, a aula feita com a IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça que ela separe o que o checkout faz de como ele se comporta, e que pergunte quando faltar número.
Os funcionais vieram certos: ver o carrinho, pagar, receber a confirmação. Os não funcionais vieram como palavras soltas: rápido, escalável, seguro. Você já sabe que isso ainda não é requisito: falta o número. E ela não perguntou nada. Responda você: quantas pessoas no pico, e em quanto tempo o pagamento precisa responder.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Com estes dados (pico de 2.000 compras por minuto; o pagamento hoje responde em 1,5 s), escreva os requisitos não funcionais pela lista de atributos de qualidade. Para a disponibilidade, diga quantos minutos fora do ar por mês." A resposta (exemplo): "Desempenho: tempo médio de pagamento de 2 s · Disponibilidade: 99,9% (≈ 8,7 h fora por mês) · Escalabilidade: 10.000 usuários simultâneos · Arquitetura: usar Kafka e microsserviços". Cada linha ganha uma marca em tinta: "média → p95 (A1)" · "8,7 h é por ano; no mês, ≈ 43 min (A2)" · "10.000: de onde veio? inventado" · "Kafka: solução, não requisito".

**NARRAÇÃO:**
Agora, aprofundando. Dê à IA os números que você tem, o pico e o tempo de hoje, e peça os requisitos pela lista de atributos, com a disponibilidade em minutos.
Leia linha por linha. O desempenho veio como tempo médio: o A um mostrou que a média esconde quem esperou muito; o requisito é um percentil, noventa e cinco por cento em até tanto. A disponibilidade de noventa e nove vírgula nove veio com "oito vírgula sete horas fora por mês". Pela conta do A dois, são uns quarenta e três minutos no mês; as oito vírgula sete horas são do ano.
E os dois erros típicos. Dez mil usuários simultâneos: você não deu esse número. Ela inventou, e um número inventado parece decisão. E "usar Kafka e microsserviços" não é requisito, é uma solução. O requisito é o comportamento que essa solução deveria garantir.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: requisitos funcionais dizem o que o sistema faz; os não funcionais, como ele se comporta. O dev constrói, o arquiteto de software organiza por dentro, o de soluções faz o todo aguentar. E todo conselho vem com um contexto.
No próximo módulo, começa o Nível um: como pensar em sistemas.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A ficha da loja tem três linhas: "login com Google", "usar Redis" e "a vitrine abre em até 1 s no celular". Classifique cada uma. *(→ §2; §9)*
2. Abriu a venda de um show e um milhão de pessoas chegaram ao mesmo tempo. Cite uma resposta de arquitetura que não seja "pôr mais servidores", e diga que papel costuma decidi-la. *(→ §2; §3; A3)*
3. Alguém recomenda uma arquitetura dizendo que "é o que as grandes empresas usam". Qual pergunta da aula você faria primeiro? *(→ §6)*

<details><summary>Respostas</summary>

1. "Login com Google" é funcional (o que o sistema faz). "A vitrine abre em até 1 s no celular" é não funcional, e já tem número. "Usar Redis" não é requisito: é uma solução, e precisa dizer qual comportamento ela garante. (§2; §9)
2. Uma fila de espera virtual, que deixa entrar poucas pessoas por vez e protege o pagamento. Costuma ser decisão do arquiteto de soluções (como o sistema inteiro aguenta o pico); na prática, a mesma pessoa pode ter os dois papéis. (§2; §3; A3)
3. Em que contexto isso vale, a que carga, medida, isso responde (ou qual é o custo). Uma empresa grande resolve problemas de uma carga que talvez você não tenha. (§6)
</details>

---

## Exercício: fechamento do módulo no projeto-espinha (≈ 30 min, fora do vídeo)

Use o seu projeto-espinha (aula 00.1). Se não tem um, use o padrão, a loja do aluno.

1. Escreva **3 requisitos funcionais** dele (o que ele faz). São as 3 funções principais do projeto.
2. Escreva **3 requisitos não funcionais** (como ele precisa se comportar). Use um número em cada um, mesmo que seja um chute por enquanto (ex.: "a vitrine abre em até 1 segundo no celular"). Sem número, ainda não é requisito: "rápido" vira "em até ___ segundos"; "aguenta muita gente" vira "___ pessoas ao mesmo tempo".
3. Para cada requisito não funcional, escreva qual papel cuidaria dele e por quê.
4. **A decisão com número.** Junte à ficha da 00.1 (nome, uma frase, quem usa) um chute do número de usuários no primeiro mês e feche com uma frase: "o meu projeto é ___, para ___, e eu espero ___ usuários no primeiro mês". O chute será refeito com conta no Módulo 5.

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, uma "arquitetura recomendada" para o seu projeto. Para cada peça que ela sugerir, faça as três perguntas da aula: em que contexto, a que carga, qual o custo. Marque as peças que você ainda não tem número para justificar. Se ela colocar um número nos seus requisitos sem perguntar, pergunte de onde ele veio.

## Frase-resumo

> **Funcionais: o que o sistema faz. Não funcionais: como ele se comporta. Arquitetura é um conjunto de habilidades, e todo conselho vem com um contexto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Requisito funcional | o que o sistema faz (reservar, cobrar, emitir) |
| Requisito não funcional | como o sistema se comporta fazendo isso (tempo de resposta, pico, disponibilidade, custo); também chamado de atributo de qualidade; só vale com número |
| Fila de espera virtual | sala de espera na frente do sistema que deixa entrar poucas pessoas por vez durante um pico |
| Dev | quem constrói e mantém as funcionalidades no código |
| Arquiteto de software | quem decide a organização interna: módulos, como conversam, padrões do time |
| Arquiteto de soluções | quem decide como o sistema inteiro roda: capacidade, falhas, custo |
| Design de baixo nível | o sistema visto de perto: módulos e classes; em entrevistas, costuma ser modelar classes |
| Design de alto nível | o sistema visto de longe: cliente, servidor, banco, cache, fila e como se ligam |
| Certificação de nuvem | prova de um fornecedor de nuvem; a de entrada é sinal de currículo, não substitui fundamentos |
| Percentil | "95% dos pedidos em até 2 s" é o percentil 95 (p95): o tempo abaixo do qual ficam 95% dos pedidos |
| Disponibilidade | a fração do tempo em que o sistema atende; 99,9% num mês de 30 dias deixa ≈ 43 minutos fora do ar |
