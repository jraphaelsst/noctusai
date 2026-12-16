# Banco de perguntas — Aula 00.3 — Os papéis: dev, arquiteto de software, arquiteto de soluções

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro. Aula de carreira: banco de 6 a 10
> perguntas.

## Mapa do assunto

Comparado com a linha da 00.3 na `GRADE.md` ("saber o que cada papel decide: design de baixo
nível vs alto nível, requisitos funcionais vs não funcionais") e com o README do Módulo 00.
A aula 5.2 aprofunda requisitos; aqui fica a primeira versão, com número.

**1. Conceitos**
- requisito funcional (o que faz) × não funcional / atributo de qualidade (como se comporta) → §2
- requisito × solução ("usar Redis" não é requisito) → §9
- fila de espera virtual → §2, A3
- dev, arquiteto de software, arquiteto de soluções; as fronteiras se misturam; arquitetura é habilidade, não cargo → §3
- comprar × construir → §3, A5
- design de baixo nível × alto nível; o sentido em entrevista → §4
- percentil (p95) → A1
- disponibilidade → §2, A2
- certificação de nuvem como nota lateral → §8

**2. Números e contas**
- requisito com número: "95% dos pagamentos em até 2 s" → §2, A1
- a conta do percentil (ordenar, posição = quantidade × %, arredondar para cima) → A1
- 99,9% = ≈ 43 min fora por mês; 99% ≈ 7 h; 99,99% ≈ 4 min → A2
- tempo da fila virtual = pessoas ÷ entradas por minuto → A3

**3. Como fazer**
- transformar "rápido" em requisito com número → §2, §9, Exercício
- calcular o p95 de uma lista de tempos → A1
- converter disponibilidade em minutos → A2
- conferir a lista de atributos de qualidade para achar o que faltou → A4
- questionar um conselho: contexto, carga medida, custo → §6

**4. Julgamento**
- quando a resposta ao pico é mais servidor e quando é controlar a entrada (fila virtual) → §2, A3
- o que a fila virtual não resolve (demanda maior que a oferta; robôs) → A3
- comprar o que não diferencia; construir o coração do negócio → A5
- especializar cedo × estudar os dois lados → §5
- certificação: sinal barato, não substitui fundamentos → §8

**5. Crenças erradas** (com o caso que a refuta)
- "o sistema caiu porque alguma regra estava errada" → no site de ingressos, os funcionais estavam certos; falhou o não funcional (§1, §2)
- "o sistema deve ser rápido é um requisito" → sem número não dá para testar (§2)
- "usar Kafka/uma fila é um requisito" → é solução; o requisito é o comportamento (§9)
- "pico se resolve com mais servidor" → a fila virtual controla a entrada (§2, A3); e nem ela basta quando a demanda passa da oferta (caso de 2022, A3)
- "85% do sucesso vem das habilidades com pessoas" → número de um levantamento de opiniões de 1918, sem medição (§6)
- "baixo nível = arquiteto de software, sempre" → é convenção; em entrevista, baixo nível costuma ser modelar classes (§4)
- "a média do tempo de resposta basta" → a média esconde quem esperou muito (A1)

**6. Casos reais**
- a venda de ingressos de um show grande (desenhada com peças genéricas) → §1, §2
- a pré-venda da turnê Eras na Ticketmaster, novembro de 2022 → A3
- o checkout de um e-commerce de perto e de longe → §4
- a origem do "85%" (levantamento de 1918) → §6

**7. Ligações**
- vem de: 00.1 (a regra da peça com número), 00.2 (questionar a fonte; conferir a IA)
- vai para: 0.3 (crescer, falhar, pressão: os não funcionais em ação), 5.2 (requisitos com percentil e janela), 6.2 (percentis), 7.3 (noves e SLO), 10.1 (coração do negócio), 14 (nuvem e custo)
- confunde-se com: requisito × solução; baixo nível de arquitetura × baixo nível de entrevista

## Objetivos

Ao final, o aluno consegue…

- **O1** diferenciar requisito funcional, requisito não funcional e solução. *(mapa 1, 5)*
- **O2** escrever um requisito não funcional com número que dá para testar e achar os atributos de qualidade que faltam. *(mapa 2, 3)*
- **O3** calcular o p95 de uma lista de tempos, a disponibilidade em minutos e o tempo de uma fila virtual. *(mapa 2, 3)*
- **O4** diferenciar o que decide o dev, o arquiteto de software e o arquiteto de soluções. *(mapa 1, 4)*
- **O5** explicar design de baixo nível × alto nível e o sentido do termo em entrevista. *(mapa 1, 5)*
- **O6** criticar um conselho ou um número de especialista com as três perguntas da aula. *(mapa 3, 5)*
- **O7** decidir uma resposta de arquitetura para um pico além de "mais servidor". *(mapa 4)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · diferenciar · → §2; §9** *(teste da aula, pergunta 1)*
A ficha da loja tem três linhas: "login com Google", "usar Redis" e "a vitrine abre em até 1 s no celular". Classifique cada uma.
- *Gabarito:* "login com Google" é funcional. "A vitrine abre em até 1 s no celular" é não funcional, e já tem número. "Usar Redis" não é requisito: é uma solução, e precisa dizer qual comportamento garante.
- *Erro típico:* chamar "usar Redis" de requisito não funcional "porque é técnico". Técnico não é o mesmo que comportamento.

**P2 · O3, O2 · calcular · → A1**
Estes são os tempos de 20 pagamentos, em segundos, já em ordem: 0,3 · 0,3 · 0,4 · 0,4 · 0,4 · 0,5 · 0,5 · 0,5 · 0,6 · 0,6 · 0,7 · 0,7 · 0,8 · 0,8 · 0,9 · 1,0 · 1,1 · 1,4 · 1,9 · 7,5. O requisito é "95% dos pagamentos em até 2 s". Ele foi atendido? Qual a média, e o que ela esconde?
- *Gabarito:* posição = 20 × 95% = 19; o 19º tempo é **1,9 s**: atendido. A média é 21,3 ÷ 20 ≈ **1,07 s**: parece ótima e esconde que um pagamento levou 7,5 s.
- *Erro típico:* usar a média para julgar o requisito, ou pegar o último valor (7,5 s) como o p95. O p95 é o tempo na posição 19 de 20.

**P3 · O3, O7 · calcular · → A3**
Na abertura de uma venda, 480 mil pessoas entram na fila virtual. O pagamento aguenta, medido, 4.000 compras por minuto. Quanto tempo espera o último da fila? E se a equipe deixar entrar 8.000 por minuto "para andar mais rápido"?
- *Gabarito:* 480.000 ÷ 4.000 = **120 minutos** (2 horas). Com 8.000 por minuto, o último entraria em 60 minutos, mas o pagamento recebe o dobro do que aguenta e volta a travar: o número de entrada vem do que o pagamento aguenta, não da pressa.
- *Erro típico:* "dobrar a entrada resolve". A fila protege o pagamento justamente por limitar a entrada.

**P4 · O4 · diferenciar · → §3; A5**
Para cada decisão, diga que papel costuma tomá-la: (a) corrigir o cálculo do frete grátis; (b) dividir o sistema em módulos de catálogo, pedido e pagamento; (c) usar um gateway de pagamento pronto em vez de construir um; (d) manter dois servidores para o site não cair se um parar.
- *Gabarito:* (a) dev; (b) arquiteto de software (organização interna); (c) arquiteto de soluções (comprar × construir); (d) arquiteto de soluções (como o todo aguenta e falha). Na prática, a mesma pessoa pode ter os dois chapéus de arquiteto.
- *Erro típico:* pôr (c) com o dev "porque é integração de código". A decisão de comprar ou construir é sobre custo, dependência e o coração do negócio.

**P5 · O5 · explicar · → §4**
Explique, com o exemplo de um sistema de reservas de hotel, a diferença entre olhar o sistema de perto e de longe. E o que provavelmente esperam de você numa entrevista que pede "o design de baixo nível de um estacionamento"?
- *Gabarito:* de perto (baixo nível): módulos e classes, como Reserva, Quarto e Pagamento, e como um chama o outro. De longe (alto nível): as peças do sistema, como cliente, servidor, banco, cache e fila, e como se ligam. Na entrevista, "baixo nível" costuma ser modelar classes e objetos do estacionamento; vale perguntar o que querem dizer.
- *Erro típico:* desenhar servidores e balanceadores na entrevista de baixo nível. O nome muda de sentido conforme quem pergunta.

**P6 · O7, O4 · decidir · → §2; §3; A3** *(teste da aula, pergunta 2)*
Abriu a venda de um show e um milhão de pessoas chegaram ao mesmo tempo. Cite uma resposta de arquitetura que não seja "pôr mais servidores", e diga que papel costuma decidi-la.
- *Gabarito:* uma fila de espera virtual, que deixa entrar poucas pessoas por vez e protege o pagamento. Costuma ser decisão do arquiteto de soluções; na prática, a mesma pessoa pode ter os dois papéis.
- *Erro típico:* "mais servidores, automaticamente". Às vezes ajuda, mas não muda o fato de que o pagamento tem um limite.

**P7 · O6 · decidir · → §6** *(teste da aula, pergunta 3)*
Alguém recomenda uma arquitetura dizendo que "é o que as grandes empresas usam". Qual pergunta da aula você faria primeiro?
- *Gabarito:* em que contexto isso vale, e a que carga, medida, isso responde (ou qual é o custo). Uma empresa grande resolve problemas de uma carga que talvez você não tenha.
- *Erro típico:* "se funciona para eles, funciona para mim". A carga e o custo deles não são os seus.

**P8 · O6 · refutar · → §6**
Um colega diz: "não preciso estudar arquitetura a fundo; está provado que 85% do sucesso vem das habilidades com pessoas". Responda.
- *Gabarito:* o conselho "comunicação importa" é bom: o arquiteto precisa explicar escolhas difíceis de um jeito simples. Mas o número não se sustenta: vem de um levantamento de opiniões de 1918, sem medição. Um conselho pode estar certo e o número, não; e comunicar bem uma escolha errada continua sendo uma escolha errada.
- *Erro típico:* jogar fora o conselho junto com o número ("então comunicação não importa").

**P9 · O1, O2, O3 · interpretar · → §2; §9; A2**
A IA devolveu esta lista de "requisitos" para a sua loja, sem perguntar nada. O que está bom, o que está errado e o que você pergunta?

| # | Requisito proposto |
|---|---|
| 1 | O sistema deve ser rápido |
| 2 | Usar Kafka para os pedidos |
| 3 | 99,9% de disponibilidade no mês |
| 4 | Aguentar 1 milhão de usuários ao mesmo tempo |
| 5 | O cliente consegue cancelar o pedido em até 2 horas |

- *Gabarito:* 5 é funcional e está bom. 3 é não funcional com número (cerca de 43 minutos fora do ar por mês: decida se é aceitável). 1 não tem número: vire "95% das páginas em até ___ s". 2 é solução, não requisito: qual comportamento ela deveria garantir? 4 tem número, mas foi inventado: pergunte de onde veio; um número inventado parece decisão.
- *Erro típico:* aceitar o 4 porque "tem número". Ter número não basta: o número precisa vir do problema.

**P10 · O2 · achar · → A4**
Você escreveu três requisitos não funcionais para a loja: um de tempo de resposta, um de disponibilidade e um de custo. Onde você confere quais atributos de qualidade ficaram de fora? Cite dois que faltam, com um requisito com número para cada.
- *Gabarito:* na lista de atributos do A4 (ou no catálogo da norma ISO/IEC 25010). Faltam, por exemplo, segurança ("nenhum cliente abre o pedido de outro") e escalabilidade ("2.000 pedidos por minuto no pico sem passar do tempo combinado"); também manutenibilidade ("um meio de pagamento novo vai ao ar em até uma semana").
- *Erro típico:* listar mais requisitos funcionais ("ter carrinho", "ter cupom"). Atributo de qualidade é como o sistema se comporta, não o que ele faz.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P1, P9 · O2: P2, P9, P10 · O3: P2, P3, P9 · O4: P4, P6 · O5: P5 · O6: P7, P8 · O7: P3, P6.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P2 usa o método de três passos do A1; P3 a conta e o critério do A3 ("o que o pagamento aguenta, medido"); P4 o comprar × construir do §3 e do A5; P9 a conta de minutos do A2; P10 a tabela do A4.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P5 usa um exemplo novo (hotel) com a mesma lente do checkout do §4. P9 exige converter 99,9% em minutos, que está no A2.
- **Contagem por tipo:** diferenciar 2 (P1, P4) · calcular 2 (P2, P3) · explicar 1 (P5) · decidir 2 (P6, P7) · refutar 1 (P8) · interpretar 1 (P9) · achar 1 (P10). **Total: 10.**
- **Teste da aula:** P1, P6 e P7.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O7;
  banco com 10 perguntas. Narração sem mudança (905 palavras). A aula pedia "requisito com
  número", mas não ensinava a ler o número: viraram leitura o percentil (A1), a disponibilidade
  em minutos (A2), a conta e os limites da fila virtual com o caso de 2022 (A3), a lista de
  atributos de qualidade (A4) e o comprar × construir, citado na narração sem explicação (A5).
  Teste mantido, com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- ~~Pendente: os números do comunicado da Ticketmaster (A3) estão marcados [não verificado].~~ Conferido em 2026-12-15 (3,5 bilhões de requisições, 4× o pico anterior; venda geral de 18/11/2022 cancelada); fonte na ficha.
  Percentil, noves e SLO são aprofundados nas aulas 5.2, 6.2 e 7.3; o A1 e o A2 são a primeira
  versão, curta.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 905 → 1.840 palavras (~5,2 → ~10,5 min).
- 2026-12-15 — checagem de fatos: 2 confirmados, 2 corrigidos, 0 sem fonte (mantidos marcados). Corrigidos: a venda cancelada era a do dia seguinte (não "dos dias seguintes"); a ISO/IEC 25010:2023 também acrescentou uma 9ª característica (*safety*), não só mudou nomes. Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §9 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §9 continuam valendo. Sem pergunta nova: o banco já tem uma pergunta de interpretar a saída da IA. Narração 1.863 → 2.038 palavras.
