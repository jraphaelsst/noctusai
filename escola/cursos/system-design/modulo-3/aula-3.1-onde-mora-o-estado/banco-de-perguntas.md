# Banco de perguntas — Aula 3.1 — Onde mora o estado

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- estado: o que o sistema lembra entre uma ação e outra → §2
- guardado, calculado, temporário → §2
- fonte da verdade → §2, glossário
- cache como cópia temporária → §2, §3
- sessão; sessão na memória × compartilhada × token → §3
- fato do passado se guarda (preço no pedido) → §3
- dado derivado guardado (saldo) → §4, A1, A2
- "a tela lê cópia, a decisão lê a fonte" → §4
- servidor sem estado → §5
- proliferação de cópias derivadas; minimização (LGPD art. 6º, III) → §5
- estado na memória do processo → §7, A3
- validade do cache (TTL) → A2
- conferência (reconciliação) → A1
- estado no aparelho do cliente → A4

**2. Números e contas**
- custo de recalcular × ler o derivado (linhas por dia) → A1
- atraso máximo de um cache = validade, contada a partir da cópia → A2
- ordem de grandeza memória × cache pela rede × banco → aula 1.1 §3 e §7 (revisão; a aula não cobra de novo)

**3. Como fazer**
- classificar um dado com "se sumir agora, o que se perde?" → §2
- descobrir onde mora um dado sem ver o código (outro aparelho, sair e entrar, modo avião, o tempo) → A3
- achar estado na memória do processo no código e provar com um reinício → A3, §7
- conferir saldo guardado contra a fonte → A1
- pedir a classificação à IA e conferir os dois erros típicos → §7

**4. Julgamento**
- quando guardar o derivado e quando calcular → §4, A1
- o que cada lugar cobra (guardar, calcular, temporário) → §4
- o cache só mostra; decidir lê a fonte → §4, A2
- antes de criar uma cópia, quem vai apagá-la → §5

**5. Crenças erradas (e o caso que refuta)**
- "cache é um banco mais rápido" → cache expira e some no reinício (§2, §3)
- "tudo o que dá para calcular deve ser calculado" → a conta de 24 bilhões de linhas por dia (A1)
- "o total do pedido pode ser recalculado" → Ana, R$ 50 × R$ 60 (§3, teste 2)
- "sessão na memória funciona" → o segundo servidor não a conhece (§3)
- "apagar do banco apaga o dado" → a mensagem de chat que sobrevive na notificação, no índice e no backup (§5)
- "variável no código é guardada" → reinicie e ela some (A3, §7)
- "o que o aparelho mandou é confiável" → o usuário pode alterar o que mora no aparelho (A4)

**6. Casos reais**
- carrinho do Mercado Livre que aparece em outro aparelho (comportamento observável) → §3
- cache compartilhado da Steam, 2015, servindo páginas de conta de outros → aula 1.6 §6, retomado em A2
- mensagem de chat apagada que deixa rastro (exemplo genérico) → §5
- *lacuna que fica:* não há, nesta aula, caso real datado de sessão perdida por estado na memória; os exemplos são genéricos

**7. Ligações**
- vem de: aula 0.2, aula 1.4 (cliente e servidor), aula 1.1 (memória × disco), aula 1.5 (validade do DNS), aula 1.6 (cache do HTTP)
- vai para: 3.2 (o banco relacional), 3.3 (mudar fonte e derivado juntos), 4.3 (sessão e token), 6.5 (servidor sem estado), módulo de cache
- confunde-se com: cache × dado derivado guardado (A2); sessão × token (§3); "guardado" × "aparece na tela"

## Objetivos

Ao final, o aluno consegue…
- **O1** classificar um dado como guardado, calculado ou temporário com a pergunta "se sumir agora, o que se perde?" (§2, §3)
- **O2** diferenciar fonte, cache e dado derivado guardado pelo que cada um promete (§4, A2)
- **O3** calcular o custo de recalcular um derivado e o atraso máximo de um cache, e decidir por eles (A1, A2)
- **O4** decidir onde mora a sessão quando há mais de um servidor, e explicar o servidor sem estado (§3, §5)
- **O5** decidir de onde uma decisão lê: da fonte, nunca de uma cópia (§4)
- **O6** explicar por que um fato do passado é guardado, e não recalculado (§3)
- **O7** encontrar onde mora um dado num app real e no código (A3, §7)
- **O8** criticar a criação de cópias e aplicar a minimização (§5)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Num app de academia, classifique e justifique com a pergunta da aula: (a) os treinos que o aluno fez no mês; (b) a frase "você treinou 12 vezes este mês"; (c) a lista "aparelhos mais procurados" da tela inicial, copiada do banco a cada 5 minutos.
- *Gabarito:* (a) guardado: se sumir, a informação se perde para sempre. (b) calculado: é a contagem de (a), refaz-se a qualquer momento. (c) temporário (cache): se sumir, perde-se só o tempo de buscar de novo no banco.
- *Erro típico:* "(b) é guardado porque aparece na tela". Aparecer na tela não classifica nada; o que classifica é o que se perde se sumir.

**P2 · O6 · explicar · → §3**
A tabela de produtos já tem o preço de cada item. Explique por que, mesmo assim, o pedido copia o preço de cada item para dentro dele.
- *Gabarito:* o preço do momento da compra é um fato do passado. O produto muda de preço; se o pedido só apontasse para o produto, o valor da compra antiga mudaria junto, e relatório, nota e reembolso ficariam errados.
- *Erro típico:* "é duplicação; basta apontar para o produto". Apontar faz o passado mudar quando o presente muda.

**P3 · O3 · calcular · → A1**
Um programa de pontos tem 500 mil clientes, cada um com, em média, 1.200 movimentos de pontos, e cada cliente abre o app 2 vezes por dia. Quantas linhas são somadas por dia se o saldo de pontos for recalculado a cada abertura? E se ele for guardado? O que o saldo guardado passa a custar?
- *Gabarito:* 500.000 × 2 × 1.200 = **1,2 bilhão de linhas por dia**. Guardado: 500.000 × 2 = **1 milhão de leituras de uma linha**. O custo vai para a escrita: cada movimento grava a linha e o saldo novo, juntos, na mesma transação.
- *Erro típico:* esquecer de multiplicar pelas aberturas, ou dizer que guardar "não custa nada". Custa uma escrita a mais e a obrigação de manter as duas versões iguais.

**P4 · O3 · calcular · → A2**
O cache da página de produto tem validade de 120 s. A cópia foi feita às 13:59:50 e o preço mudou às 14:00:30. Até que horas a página pode mostrar o preço velho, e por quantos segundos depois da mudança? Qual é o pior caso com essa validade?
- *Gabarito:* a cópia vale até 13:59:50 + 120 s = **14:01:50**, ou seja, **80 s** de preço velho depois da mudança. No pior caso (a fonte muda logo depois da cópia), o atraso chega aos **120 s** inteiros.
- *Erro típico:* somar a validade à hora da mudança (14:02:30). A validade conta a partir de quando a cópia foi feita.

**P5 · O7 · achar · → A3**
Sem ver o código, você quer saber se a lista "assistir depois" de um app de vídeo mora no servidor ou só no aparelho. Que teste você faz e o que cada resultado significa?
- *Gabarito:* entrar na mesma conta em outro aparelho ou navegador. Se a lista aparece, ela é guardada do lado do servidor. Se não aparece, mora só no aparelho e se perde na troca de aparelho. (O modo avião mostra o que o aparelho tem copiado.)
- *Erro típico:* "fechar e abrir o app no mesmo celular". Isso só prova que o aparelho guardou alguma coisa, não que o servidor guardou.

**P6 · O7 · achar · → A3, §7**
Revisando código que a IA escreveu, você vê no topo de `servidor.py` a linha `sessoes = {}`, e a rota de login faz `sessoes[token] = usuario`. Onde mora a sessão, como você prova o problema com um teste simples, e o que acontece com dois servidores?
- *Gabarito:* na memória do processo. Prova: faça login, **reinicie o servidor** e repita uma requisição: você está deslogado. Com dois servidores, cada um tem o seu dicionário, e a requisição que cai no outro não encontra a sessão.
- *Erro típico:* "está no código, então está guardado". Uma variável mora na memória, não em disco, e não é compartilhada entre servidores.

**P7 · O2 · diferenciar · → A2, §4**
Qual a diferença entre o saldo guardado numa coluna da tabela de contas e o mesmo saldo guardado num cache? Diga um uso certo para cada um.
- *Gabarito:* a coluna é um dado derivado guardado: mora no banco, não some, e muda na mesma transação que a linha do extrato, então não fica velha. O cache pode sumir e pode estar velho até a validade acabar. Uso: a coluna pode servir à decisão de débito; o cache só serve para mostrar o saldo numa tela de resumo.
- *Erro típico:* "são iguais, os dois são cópias". São cópias com contratos diferentes: durabilidade e forma de ficar em dia.

**P8 · O4 · decidir · → §3, §5**
Sua loja vai passar de 1 para 3 servidores na Black Friday. Hoje, o carrinho de quem não entrou na conta fica num dicionário na memória do servidor. O que vai acontecer e o que você faz antes?
- *Gabarito:* as requisições do mesmo cliente vão cair em servidores diferentes, e o carrinho vai "sumir" e "voltar" conforme o servidor. Antes da data, tire o carrinho do servidor: banco ou cache compartilhado (ou um identificador que viaja com o cliente e aponta para o carrinho guardado). Com o servidor sem estado, dá para ligar e desligar servidores sem ninguém perceber.
- *Erro típico:* "dar mais memória a cada servidor". O problema não é tamanho; é que cada servidor tem a sua memória.

**P9 · O5 · decidir · → §4**
Um app de ingressos mostra "últimos 4 lugares", lido de um cache atualizado a cada 30 s. Um cliente clica em "comprar" no que parece ser o último lugar. De onde o servidor lê para decidir a venda, e qual é o papel do cache nessa hora?
- *Gabarito:* do banco, a fonte da verdade. O cache só serviu para mostrar o número na tela; se o banco disser que o lugar já foi vendido, a compra é recusada com uma mensagem honesta. (Como garantir que só um entre dois compradores simultâneos leva o lugar é assunto da aula 3.3.)
- *Erro típico:* "do cache, porque é mais rápido e foi atualizado há pouco". Em 30 s o lugar pode ter sido vendido; decidir por uma cópia vende o que não existe.

**P10 · O8 · refutar · → §5**
Um colega diz: "o usuário pediu para apagar a conta; rodei o DELETE no banco e pronto, os dados sumiram". Responda.
- *Gabarito:* apagar a fonte não apaga as cópias. O dado pode continuar no cache, em logs, no índice de busca, em backups e em notificações já entregues. Cada cópia precisa de alguém que a apague; e a melhor defesa vem antes, coletando só o necessário (minimização).
- *Erro típico:* tratar o banco como o único lugar onde o dado mora.

**P11 · O1, O5 · refutar · → §2, §3**
"Cache é só um banco mais rápido. Vamos gravar os pedidos lá e ganhar velocidade." Refute.
- *Gabarito:* o cache é temporário: expira, é esvaziado quando a memória enche e some num reinício. Um pedido que se perde é informação perdida para sempre, então mora no banco. Cache só guarda o que dá para refazer.
- *Erro típico:* "dá para configurar o cache para nunca expirar". Ele ainda some no reinício ou com memória cheia, e deixa de ser cópia para virar fonte sem as garantias de uma.

**P12 · O3 · refutar · → A1, §4**
"Guardar o saldo é erro de modelagem: tudo o que dá para calcular deve ser calculado." Responda com uma conta e com a condição que torna o saldo guardado seguro.
- *Gabarito:* com muitas leituras e muitas linhas, recalcular custa bilhões de linhas somadas por dia (a conta de A1); ler o saldo guardado custa uma linha. É seguro quando a fonte está declarada (o extrato) e os dois mudam juntos, na mesma transação; a conferência pega qualquer divergência.
- *Erro típico:* responder com o extremo oposto, "então guarde tudo o que é calculado". Cada cópia guardada é uma versão a mais para manter igual.

**P13 · O2 · interpretar · → A1, A2**
A conferência noturna produziu esta tabela. O que ela diz, qual valor vale na conta 102, e o que você investiga?

| Conta | Soma do extrato | Saldo guardado |
|---|---|---|
| 101 | 1.250,00 | 1.250,00 |
| 102 | 830,00 | 880,00 |
| 103 | 0,00 | 0,00 |

- *Gabarito:* a conta 102 diverge em 50,00. Vale o extrato, que é a fonte: o saldo é refeito para 830,00. A investigação procura o caminho do código que mudou o saldo sem gravar a linha (ou gravou a linha sem mudar o saldo), ou seja, que não fez as duas coisas na mesma transação.
- *Erro típico:* "vale o saldo, porque é o que o cliente vê". O que o cliente vê é a cópia; a fonte é o extrato.

**P14 · O4 · interpretar · → §3, A3**
Log de requisições de um mesmo cliente:
```
10:02  GET /carrinho  → servidor A  → 3 itens
10:03  GET /carrinho  → servidor B  → 0 itens
10:04  GET /carrinho  → servidor A  → 3 itens
```
O que está acontecendo e onde o carrinho deveria morar?
- *Gabarito:* o carrinho mora na memória do servidor A; o B não sabe dele. O carrinho precisa sair dos servidores e ir para um lugar compartilhado (banco ou cache compartilhado), e o servidor fica sem estado.
- *Erro típico:* "o banco perdeu os itens e depois recuperou". O que alterna no log é o servidor, não o banco.

**P15 · O8 · decidir · → §5**
Para depurar um erro, alguém propõe gravar no log o corpo inteiro de cada requisição de checkout, que inclui CPF e endereço. O que você pergunta antes de aceitar, e o que propõe no lugar?
- *Gabarito:* o log é uma cópia derivada: quem vai apagá-lo, e quando? Precisa mesmo do CPF e do endereço para depurar? Pela minimização, grave só o necessário (o id do pedido e o tipo de erro); o dado completo continua na fonte.
- *Erro típico:* "log é interno, então não conta". Log é cópia, sobrevive à fonte e se espalha.

**P16 · O7 · interpretar · → §7, A2, A3**
A IA escreveu o serviço do carrinho e explicou: "o carrinho fica em `carrinhos = {}` para ser rápido; o estoque é conferido no cache antes de fechar a compra, com validade de 60 segundos". Leia a explicação: o que vai falhar, quando, e o que você pede no lugar?
- *Gabarito:* dois problemas. O carrinho na memória do processo some no próximo reinício e não aparece para um segundo servidor (a prova é reiniciar e repetir). O estoque conferido no cache pode estar até 60 segundos velho, contados da cópia: dá para vender o que acabou. Peça o carrinho num lugar compartilhado (banco ou cache compartilhado) e a conferência do estoque no banco, que é a fonte, na hora de decidir.
- *Erro típico:* aceitar o cache porque "60 segundos é pouco". Para mostrar, tudo bem; para decidir uma venda, qualquer atraso vende o que não existe.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P11 · O2: P7, P13 · O3: P3, P4, P12 · O4: P8, P14 · O5: P9, P11 · O6: P2 · O7: P5, P6, P16 · O8: P10, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** a conta de linhas por dia e a conferência estão em A1; a validade contada a partir da cópia, em A2; os testes de outro aparelho e de reinício, em A3; o restante, em §2–§5.
- **Todo item do mapa tem seção:** sim; a única lacuna é de caso real datado (ver Revisão).
- **Contagem por tipo:** explicar 2 · calcular 2 · achar 2 · diferenciar 1 · decidir 3 · refutar 3 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. O roteiro ganhou "Para aprofundar" A1 (conta de guardar × recalcular; conferência), A2 (cache × derivado guardado; validade contada a partir da cópia; Steam 2015 retomado da aula 1.6), A3 (como descobrir onde mora um dado, no app e no código) e A4 (estado no aparelho, que nunca é fonte). Teste da aula mantido (já eram cenários de decisão), agora com ponteiros. Exercício, passo 2, aponta para A3. Glossário ganhou "validade do cache (TTL)" e "conferência". Narração sem mudança (1.015 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** nenhum caso real datado de sessão perdida por estado na memória (os exemplos seguem genéricos); a ordem de grandeza das latências fica na aula 1.1 e não é cobrada aqui.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§7) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1 e A3); os ponteiros §7 continuam valendo; nova P16 (interpretar a saída da IA, → §7, A2, A3).
