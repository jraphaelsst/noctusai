# Banco de perguntas — Aula 10.1 — Domínio e subdomínios (core, suporte, genérico)

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("achar o que é o coração do negócio") e com a ficha do módulo 10.

**1. Conceitos**
- domínio, subdomínio → §2
- core, suporte, genérico (o que cada um é) → §2, A1
- DDD; a versão de Khononov → §2
- construir / comprar ou integrar / fazer simples → §3
- conciliação (comprar ≠ esquecer) → §3, A3
- churn → §7

**2. Números e contas**
- custo de construir × comprar em pessoa-mês e reais, em N anos → A2
- custo de oportunidade (pessoa-mês tirado do core) → A2, §6
- contagem de divergências da conciliação → A3

**3. Como fazer**
- achar o core: as duas perguntas → §4
- classificar todas as partes: a tabela das quatro perguntas; "três fornecedores vendem = genérico" → A1
- conciliar: mandar o id do pedido (`metadata`, `external_reference`), baixar a lista, juntar, três divergências → A3
- pedir a classificação à IA e pedir que discorde → §9

**4. Julgamento**
- a classificação decide o estilo do código (modelo rico × cadastro direto × tradutor) → §5
- classificação é hipótese e muda com a estratégia → §4, §6
- errar nos dois sentidos (genérico à mão; core comprado) → §6
- recorte começa como módulo e endurece quando o domínio fica claro → §7, A4

**5. Crenças erradas (e o que as refuta)**
- "crítico é core" → refuta: pagamento num app de delivery é crítico e genérico (§3)
- "comprou, esqueceu" → refuta: a borda pede tradução e conciliação diária (§3, A3)
- "um microsserviço por subdomínio" → refuta: o e-commerce que precisou recortar tudo de novo (§7); subdomínio é problema, serviço é publicação (A4)
- "a classificação é definitiva" → refuta: pagamento é genérico para a loja e core para quem vende pagamento (§4)
- "core é onde tem mais código" → refuta: biblioteca de login tem milhares de linhas e é genérica (A1)
- "suporte e genérico são a mesma coisa" → refuta: o genérico existe pronto; o suporte é específico e simples (A1)

**6. Casos reais**
- iFood: pedido e entrega (core), pagamento/login/nota (genérico), cadastro de restaurante (suporte) — ilustração do comportamento público, não do desenho interno → §3
- e-commerce recortado cedo demais (produtos/pedidos/clientes; estoque e promoções) — conselho de E1 → §7

**7. Ligações**
- vem de: 0.3 (gastar esforço onde o erro custa caro), 0.5 (YAGNI), 9.4 (monólito modular, extrair quando um número ou time pede)
- vai para: 10.2 (contextos), 10.4 (tradutor na porta do genérico), 10.5 (modelo rico no core), 13.7 (histórico de eventos)
- confunde-se com: contexto delimitado e serviço (A4); "crítico" (§3)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que são domínio e subdomínio e o que caracteriza core, suporte e genérico.
- **O2** diferenciar crítico de core, e suporte de genérico.
- **O3** decidir, para cada parte, construir com cuidado, comprar/integrar ou fazer simples, e que estilo de código cada uma pede.
- **O4** calcular o custo de construir × comprar um genérico, incluindo o custo de oportunidade.
- **O5** encontrar o core e classificar um sistema com a tabela das quatro perguntas, e conciliar um genérico comprado.
- **O6** criticar classificações (de colegas ou da IA) que confundem crítico com core ou subdomínio com serviço.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2, A1**
A emissão de nota fiscal tem regras complexas e muda quando a lei muda. Explique por que, para uma loja virtual, ela é um subdomínio genérico e não core.
- *Gabarito:* genérico é o problema que todo mundo tem e que já foi resolvido; complexidade não decide. Vários fornecedores vendem emissão de nota pronta, e nenhum cliente escolhe a loja porque a nota é original. Quem acompanha a lei é o fornecedor.
- *Erro típico:* "é core porque é complexo". Complexidade é uma das quatro perguntas; a que separa o core é a vantagem sobre o concorrente.

**P2 · O2 · diferenciar · → §2, A1**
Numa academia com app próprio, dê um exemplo de subdomínio de suporte e um de genérico, e diga o que separa os dois.
- *Gabarito:* suporte: cadastro dos planos e horários das aulas (específico da academia, simples, sem vantagem). Genérico: cobrança recorrente no cartão, login (existe pronto). O que separa: o genérico existe pronto igual para todos; o suporte é do seu negócio, mas simples o bastante para fazer você mesmo.
- *Erro típico:* "os dois são a mesma coisa porque não dão vantagem". Erram na pergunta 2 da tabela (existe pronto?).

**P3 · O2 · refutar · → §3**
Um colega diz: "o login não pode cair nunca, então é core e precisa do nosso melhor time". Responda.
- *Gabarito:* crítico quer dizer que, se falhar, o negócio para; core quer dizer que é ali que a empresa ganha a disputa. Login é crítico e genérico: compre um serviço confiável e ponha o melhor time no core. Ninguém escolhe o produto pelo login.
- *Erro típico:* concordar e sugerir "então compre o melhor login e trate como core". A classificação continua genérica; o cuidado com a disponibilidade vem do fornecedor e do contrato.

**P4 · O3 · decidir · → §3, §6**
Uma plataforma de cursos online tem: player de vídeo, motor que monta a trilha de estudo de cada aluno pelo desempenho (o que os clientes elogiam), emissão de certificado em PDF e cobrança da assinatura. O time tem cinco pessoas. Onde vai cada uma, e o que você compra?
- *Gabarito:* core: o motor de trilha (constrói, com as melhores pessoas e testes de cada regra). Genérico: player de vídeo e cobrança (compra ou integra). Suporte: certificado em PDF (faz simples). A maior parte do time vai para o motor de trilha.
- *Erro típico:* construir o player "porque vídeo é o produto". O vídeo é entregue por soluções prontas; a vantagem está em como a trilha se adapta.

**P5 · O3 · decidir · → §5**
O time quer usar, no cadastro de convênios de uma clínica (suporte), o mesmo rigor do core: modelo rico, histórico de eventos e uma camada de testes de regra. Você aprova? O que propõe?
- *Gabarito:* não. A classificação decide o estilo do código: no suporte, um cadastro direto no banco, uma transação por ação, já resolve. O rigor vai para o core, onde as regras são muitas e mudam toda semana.
- *Erro típico:* "mais rigor nunca faz mal". Faz: gasta o tempo que o core precisa.

**P6 · O4 · calcular · → A2**
Construir um envio de e-mails transacionais próprio leva 3 pessoas por 2 meses, a R$ 18 mil por pessoa-mês, com manutenção de 25% do custo inicial por ano. Um serviço pronto custa R$ 2.000 por mês, com integração de 1 pessoa-mês. Compare o custo em 3 anos. O que a conta não mostra?
- *Gabarito:* construir = 6 × 18 = R$ 108 mil + 3 × 27 = R$ 81 mil → **R$ 189 mil**. Comprar = 18 + 3 × 24 = **R$ 90 mil**. A conta não mostra o custo de oportunidade: 6 pessoa-mês que deixaram de ir para o core.
- *Erro típico:* comparar só o primeiro mês (R$ 108 mil × R$ 2 mil) ou esquecer a manutenção. A conta é em anos, com os dois lados completos.

**P7 · O5 · achar · → A1**
Aplique a tabela das quatro perguntas ao motor de preço dinâmico de um app de transporte (o preço sobe com a demanda) e classifique.
- *Gabarito:* vantagem? sim (preço e tempo de espera decidem a escolha do passageiro). Existe pronto para o caso? não. Regras complexas? sim. Mudam com frequência? sim. → **core**.
- *Erro típico:* "genérico, porque todo app de transporte tem preço dinâmico". Todos têm, mas cada um disputa justamente por fazê-lo melhor; não se compra pronto.

**P8 · O5 · interpretar · → A3**
A conciliação de ontem devolveu esta tabela. O que cada linha significa e o que você faz?

| Pedido | Seu sistema | Gateway |
|---|---|---|
| 501 | pago, R$ 80,00 | cobrado, R$ 80,00 |
| 502 | pago, R$ 45,00 | — |
| 503 | aguardando pagamento | cobrado, R$ 60,00 |
| 504 | pago, R$ 99,90 | cobrado, R$ 89,90 |

- *Gabarito:* 501 confere. 502: pedido pago sem cobrança — não entregar antes de entender (o sistema acha que recebeu e não recebeu). 503: cobrado sem pedido pago — provavelmente o aviso do gateway se perdeu; corrigir o pedido (o cliente pagou). 504: valor diferente — conferir desconto ou cupom aplicado de um lado só.
- *Erro típico:* tratar 503 como "tudo bem, o cliente pagou". O cliente pagou e o seu sistema não sabe: ele não vai receber o produto.

**P9 · O5 · achar · → A3**
Você vai integrar um gateway novo. Que campo você procura na documentação dele no primeiro dia, pensando na conciliação, e por quê?
- *Gabarito:* o campo que guarda uma referência sua na cobrança (no Stripe, `metadata`; no Mercado Pago, `external_reference`). Sem mandar o id do seu pedido junto, não dá para juntar as duas listas depois.
- *Erro típico:* "o id da cobrança do gateway basta". Ele só existe do lado de lá; você precisa da ponte para o seu pedido.

**P10 · O1 · explicar · → §4**
Um marketplace começa a oferecer crédito aos lojistas, e a análise de risco passa a ser o que diferencia a oferta. Explique o que acontece com a classificação da análise de risco.
- *Gabarito:* ela muda de ilha: o que era genérico (comprar um score pronto) vira core, porque a empresa agora ganha ou perde a disputa ali. A classificação acompanha a estratégia.
- *Erro típico:* "a classificação foi feita no início, não muda". É uma hipótese que se revisa.

**P11 · O6 · refutar · → §7, A4**
Num projeto novo, um colega propõe: "já que classificamos seis subdomínios, criamos seis microsserviços, cada um com o seu banco". Responda com o caso da aula.
- *Gabarito:* subdomínio é uma classificação do problema; serviço é uma unidade de publicação. No começo o domínio ainda está sendo descoberto: no caso do e-commerce, o estoque se mostrou colado ao produto e as promoções cruzavam produto e pedido; com serviços e bancos separados, foi recortar tudo de novo. Comece com módulos e endureça quando o domínio ficar claro.
- *Erro típico:* "microsserviço é mais moderno". Moda não é critério; o custo de mover uma fronteira entre serviços é um projeto inteiro.

**P12 · O6 · interpretar · → §3, §9, A4**
A IA devolveu: "Core: pagamento (não pode falhar), entrega. Genérico: login. Suporte: cardápio. Arquitetura: um microsserviço por subdomínio." Aponte os dois erros e corrija.
- *Gabarito:* (1) pagamento marcado como core por ser crítico: ele é genérico (crítico ≠ core). (2) um microsserviço por subdomínio: subdomínio é classificação de negócio; o recorte começa como módulo.
- *Erro típico:* só ver um dos erros, ou aceitar "pagamento core" porque a justificativa soa responsável.

**P13 · O2 · diferenciar · → A4**
Qual a diferença entre subdomínio, contexto delimitado e serviço? Dê um exemplo de cada no app de delivery.
- *Gabarito:* subdomínio é parte do problema, descoberta no negócio (entrega). Contexto delimitado é uma fronteira desenhada no software, onde cada palavra tem um sentido só (o módulo Entrega, onde "pedido" é uma corrida). Serviço é um programa publicado separado (um dia, o serviço de entrega, se um time ou um número pedir).
- *Erro típico:* usar as três palavras como sinônimos e concluir que cada subdomínio já nasce como serviço.

**P14 · O3 · refutar · → §6**
Para "ganhar tempo", a diretoria quer comprar de um fornecedor o motor de recomendação, que é o core da sua loja de nicho. O fornecedor vende o mesmo motor a três concorrentes. O que você argumenta?
- *Gabarito:* comprar o core entrega a vantagem ao fornecedor: os concorrentes recebem a mesma coisa, e a sua diferença some. Além disso, você fica preso ao ritmo dele para mudar a regra que mais muda. O tempo deve vir de comprar os genéricos e simplificar o suporte.
- *Erro típico:* "comprar é sempre mais barato". É mais barato no genérico; no core, o preço é a vantagem.

**P15 · O6 · interpretar · → §9, A1, A2**
A IA devolveu esta resposta para "construir × comprar a emissão de nota fiscal da loja, em 3 anos" (construir: 4 pessoa-mês a R$ 15 mil, manutenção de 20% ao ano; comprar: R$ 800 por mês, integração de meio pessoa-mês):

```
construir: 4 × 15 mil = R$ 60 mil
comprar:   800 × 36 = R$ 28,8 mil
conclusão: construir custa só o dobro; e a nota é core, porque as regras são complexas e mudam com a lei
```

Aponte o que falta nas contas e o erro de classificação.
- *Gabarito:* construir = 60 + 3 × 12 = **R$ 96 mil** (faltou a manutenção); comprar = 7,5 + 28,8 = **R$ 36,3 mil** (faltou a integração): perto de 2,6 vezes, fora o custo de oportunidade de 4 pessoa-mês tirados do core (A2). A classificação está errada: complexidade não faz core; vários fornecedores vendem emissão de nota, ninguém escolhe a loja por ela e quem acompanha a lei é o fornecedor. É genérico (A1).
- *Erro típico:* corrigir só as contas e aceitar "core porque é complexo". A pergunta que separa o core é a vantagem sobre o concorrente.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§9, A1–A4); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P10), O2 (P2, P3, P13), O3 (P4, P5, P14), O4 (P6), O5 (P7, P8, P9), O6 (P11, P12, P15).
- Tipos: explicar (P1, P10), calcular (P6), achar (P7, P9), diferenciar (P2, P13), decidir (P4, P5), refutar (P3, P11, P14), interpretar (P8, P12, P15).
- Exercício: o passo 3 ("o que você usaria pronto") agora tem o "como" em A1 (procurar fornecedores); o passo 4 usa §9 (Com a IA).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (tabela das quatro perguntas; "core não é onde tem mais código"), A2 (conta de construir × comprar, com custo de oportunidade), A3 (conciliação na prática: `metadata` do Stripe, `external_reference` do Mercado Pago, três divergências) e A4 (subdomínio × contexto × serviço). Teste da aula com ponteiros. Narração sem mudança (875 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhum caso real datado e com fonte pública de "core comprado" ou "genérico construído à mão"; os exemplos seguem ilustrativos (iFood só pelo comportamento público). Os valores de A2 são de exemplo.
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
