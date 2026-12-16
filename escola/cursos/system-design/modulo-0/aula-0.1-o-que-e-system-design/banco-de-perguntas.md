# Banco de perguntas — Aula 0.1 — O que é system design (e o que não é)

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro; `→ aula 00.n §m` é aula anterior.

## Mapa do assunto

Comparado com a linha da 0.1 na `GRADE.md` ("diferenciar arquitetura de sistemas de design de
interface e de escolher framework") e com o DDIA cap. 1 (as peças de um sistema de dados e as
três preocupações: confiabilidade, escalabilidade, manutenibilidade).

**1. Conceitos**
- o que system design não é: interface, framework, desenhar caixinhas antes das perguntas → §2
- a crise do software (1968) e por que a disciplina existe → §3
- as cinco peças: banco de dados, cache, índice de busca, fila, processamento em lote → §4
- juntar peças atrás de uma API cria um sistema novo; quem cola é o seu código → §4
- definição: decidir peças, ligações e o que o sistema garante → §4
- fonte da verdade (o banco) → §5
- toda peça resolve um problema e cria uma responsabilidade → §6
- validade (TTL) e invalidar → §6, A2
- mostrar pode atrasar, cobrar não → §6
- as três perguntas: falha (confiabilidade), cresce (escalabilidade), muda (manutenibilidade) → §7

**2. Números e contas**
- "um segundo" entre o toque e o "pedido confirmado" → §1, §5
- o preço de R$ 50 para R$ 55 (a cópia diverge) → §6
- atraso máximo do cache = a validade; a conta com horários → A2
- "dez vezes mais usuários, dez vezes mais dados" → §7

**3. Como fazer**
- reconhecer as cinco peças pelos sinais de fora do app → A1, Exercício
- manter o cache certo: validade, apagar na mudança, ou os dois → §6, A2
- separar mostrar (cache) de cobrar (banco) → §6
- aplicar as três perguntas a um app → §7, Exercício
- pedir à IA o mapa e perguntar, por peça, "resolve o quê, cria que responsabilidade?" → §10

**4. Julgamento**
- quando o cache vale (mostrar, com atraso aceitável) e quando não (cobrar) → §6
- validade × apagar na mudança: atraso contra o risco de esquecer um lugar → A2
- copiar a arquitetura de empresa grande: paga o preço sem o benefício → §8
- de fora, identificar a peça é hipótese, não certeza → A1

**5. Crenças erradas** (com o caso que a refuta)
- "system design é deixar as telas bonitas / escolher o framework" → §2
- "começa desenhando servidor, banco e balanceador" → as perguntas vêm antes (§2, §7)
- "o cache se atualiza sozinho" → o preço de R$ 50 no cache com R$ 55 no banco (§6)
- "com cache, posso cobrar o que aparece na tela" → cobrar lê o banco (§6)
- "se as grandes usam, eu também devo" → o problema delas não é o seu (§8)
- "o que aparece na hora vem de um cache no servidor" → pode ser cópia no próprio celular (A1)

**6. Casos reais**
- o app de delivery (pedido de pizza) com as cinco peças → §1, §5
- a conferência de 1968 e a crise do software → §3
- os mapas de apps que o aluno usa → A1, Exercício

**7. Ligações**
- vem de: 00.1 (a regra da peça com problema), 00.3 (requisito × solução; não funcionais)
- vai para: 0.2 (fonte da verdade × derivado), 0.3 (as três perguntas viram quatro situações), 0.4 (o custo de cada peça é um trade-off), Módulo 6 (cache: validade e invalidação), Módulo 7 (confiabilidade)
- confunde-se com: design de interface; arquitetura de software "de perto" (00.3 §4)

## Objetivos

Ao final, o aluno consegue…

- **O1** diferenciar system design de design de interface, de escolher framework e de desenhar caixinhas. *(mapa 1, 5)*
- **O2** explicar o papel de cada uma das cinco peças e por que juntá-las cria um sistema novo. *(mapa 1)*
- **O3** encontrar as peças num app real pelos sinais de fora. *(mapa 3, 4)*
- **O4** explicar por que cada peça cria uma responsabilidade e decidir de onde cada leitura vem (mostrar × cobrar). *(mapa 1, 4)*
- **O5** calcular quanto tempo um cache com validade pode mostrar um dado velho, e diferenciar validade de apagar na mudança. *(mapa 2, 3)*
- **O6** aplicar as três perguntas (falha, cresce, muda) e nomear cada uma. *(mapa 1, 3)*
- **O7** explicar de onde vem a disciplina (a crise do software). *(mapa 1)*
- **O8** criticar uma arquitetura copiada de empresa grande ou um mapa da IA sem o problema de cada peça. *(mapa 4, 5)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · refutar · → §2; §4** *(teste da aula, pergunta 1)*
Um colega diz: "o system design do nosso app é ótimo, a gente usa o framework mais moderno e as telas ficaram lindas". O que ele está confundindo?
- *Gabarito:* telas são design de interface, e framework é ferramenta. System design é escolher as peças por trás das telas, ligá-las e saber o que acontece quando o sistema falha, cresce e muda.
- *Erro típico:* "ele está certo, framework moderno escala melhor". Trocar a ferramenta quase nunca resolve um problema de arquitetura.

**P2 · O2 · diferenciar · → §4**
Num app de música, qual peça atende cada necessidade? (a) achar "bossa nova" quando a pessoa digita "bosa nova"; (b) gerar a retrospectiva do ano com as músicas mais ouvidas; (c) guardar as playlists do usuário; (d) mostrar a tela inicial na hora; (e) avisar os seguidores de um artista sobre o lançamento sem fazer o artista esperar.
- *Gabarito:* (a) índice de busca; (b) processamento em lote; (c) banco de dados; (d) cache; (e) fila.
- *Erro típico:* pôr (b) na fila. A fila faz uma tarefa depois, para não prender quem pediu; o lote calcula de tempos em tempos sobre um volume grande acumulado.

**P3 · O2 · explicar · → §4**
Explique por que, ao juntar banco, cache e fila atrás de uma mesma API, você criou um sistema novo, e o que isso passa a exigir de você.
- *Gabarito:* nenhuma peça resolve tudo sozinha; quem cola uma na outra é o seu código. A combinação não existia antes, e as garantias dela (o que o sistema promete a quem usa) agora são suas: nenhuma das ferramentas garante que as três concordam.
- *Erro típico:* "é só integração; cada ferramenta cuida de si". Cada uma cuida de si; ninguém cuida do conjunto, a não ser você.

**P4 · O3 · achar · → A1**
No app do seu banco: (1) o saldo aparece na hora ao abrir; (2) o comprovante de um pagamento chega por e-mail um minuto depois; (3) o "resumo do mês" aparece todo dia 1º. Que peça cada sinal sugere, e por que é só hipótese?
- *Gabarito:* (1) cache (ou uma cópia no celular); (2) fila: a ação não esperou o e-mail; (3) processamento em lote. É hipótese porque de fora você vê o comportamento, não o código: o que aparece na hora pode vir de uma cópia no próprio aparelho.
- *Erro típico:* afirmar com certeza que (1) é um cache no servidor. O sinal é compatível com mais de uma explicação.

**P5 · O5 · calcular · → A2**
O cardápio fica num cache com validade de 2 minutos. A cópia foi feita às 19:58:00. O preço mudou no banco às 19:59:00. Até que horas o cardápio pode mostrar o preço velho, e por quanto tempo? Com essa validade, qual o pior caso possível?
- *Gabarito:* a cópia vale até 20:00:00, então o preço velho aparece das 19:59:00 às 20:00:00: **1 minuto**. O pior caso é a mudança logo depois da cópia: quase **2 minutos**.
- *Erro típico:* responder "2 minutos" direto, sem olhar quando a cópia foi feita; ou achar que o cache percebe a mudança do banco. Com só a validade, ele não percebe.

**P6 · O4 · decidir · → §6** *(teste da aula, pergunta 3)*
O cardápio mostra a pizza a R$ 50 (vindo do cache), mas o banco já tem R$ 55. O cliente toca em "fazer pedido". De onde o preço cobrado deve ser lido, e o que o cliente vê?
- *Gabarito:* do banco de dados, a fonte da verdade. Como o preço mudou, o cliente vê R$ 55 antes de confirmar. Mostrar pode atrasar; cobrar, não.
- *Erro típico:* cobrar R$ 50 "porque foi o que o cliente viu". O que se cobra vem da fonte da verdade; o cliente é avisado da mudança antes de confirmar.

**P7 · O5 · diferenciar · → A2; §6**
Qual a diferença entre manter o cache certo por validade e por apagar na mudança? Diga o atraso e o risco de cada um, e por que muitos sistemas usam os dois.
- *Gabarito:* validade: simples, atraso de até o tempo da validade. Apagar na mudança: atraso perto de zero, mas todo lugar que grava precisa lembrar de apagar; se um esquecer, a cópia velha fica. Os dois juntos: apagar dá rapidez, e a validade é a rede de segurança para o lugar que esqueceu.
- *Erro típico:* "apagar na mudança é sempre melhor". O risco dele é justamente o esquecimento, que a validade cobre.

**P8 · O6 · decidir · → §7; §5** *(teste da aula, pergunta 2)*
No app de delivery, o serviço que manda as notificações cai por dez minutos. Qual das três perguntas isso testa, e o que um bom desenho garante ao cliente nesse tempo?
- *Gabarito:* "o que acontece quando ele falha?" (confiabilidade). O pedido continua sendo aceito e gravado no banco; a notificação espera na fila e chega quando o serviço voltar.
- *Erro típico:* "o app para até o serviço voltar". A notificação não precisa acontecer antes do "pedido confirmado": é por isso que ela vai para a fila.

**P9 · O4, O5 · interpretar · → §6; A2**
Leia o registro e diga que preço aparece ou é cobrado em cada linha marcada com "?". O cache usa validade de 60 segundos.

```
12:00:00  cache copia o cardápio do banco: pizza = R$ 42
12:00:20  banco: pizza passa a R$ 46
12:00:40  cliente A abre o cardápio            → vê R$ ?
12:00:50  cliente A toca em "fazer pedido"     → cobrado R$ ?
12:01:05  cliente B abre o cardápio            → vê R$ ?
```

- *Gabarito:* 12:00:40: **R$ 42** (a cópia ainda vale até 12:01:00). 12:00:50: cobrado **R$ 46**, lido do banco; antes de confirmar, o cliente A vê o preço novo. 12:01:05: **R$ 46** (a cópia venceu às 12:01:00; a nova leitura buscou o banco).
- *Erro típico:* cobrar R$ 42 do cliente A, ou dizer que o cliente B ainda vê R$ 42. A cópia vence no horário da validade, e cobrar nunca lê a cópia.

**P10 · O7 · explicar · → §3**
Explique o que foi a "crise do software" e em que o problema que o system design trata hoje é diferente do problema dos anos 1960.
- *Gabarito:* nos anos 1960, os programas cresceram mais rápido do que as equipes conseguiam controlar: projetos atrasados, caros e cheios de defeitos; em 1968, uma conferência deu nome ao problema. A resposta foi dividir a complexidade (módulos, programação estruturada, objetos). Hoje, o problema central é outro: milhões de pessoas usando o mesmo sistema ao mesmo tempo, com dados que não podem se perder.
- *Erro típico:* dizer que a crise foi "falta de computador potente". Foi o contrário: os computadores ficaram mais potentes e os programas cresceram além do controle.

**P11 · O8 · refutar · → §8**
Um colega quer copiar, para uma loja com 200 clientes, a arquitetura de uma empresa grande, com dezenas de serviços, "para já nascer pronta para crescer". Responda.
- *Gabarito:* o desenho da empresa grande resolve problemas que a loja não tem (milhões de acessos por segundo, times espalhados pelo mundo). Copiar as peças sem ter os problemas é pagar o preço (cada peça cria responsabilidade) sem levar o benefício. Comece pelas três perguntas aplicadas à loja.
- *Erro típico:* "melhor sobrar do que faltar". Cada peça a mais é mais coisa para manter certa, como o cache da seção 6.

**P12 · O8 · decidir · → §10; §6; aula 00.1 §4**
Para um app de lista de tarefas pessoal com 50 usuários, a IA devolveu o mapa com as cinco peças acesas. O que você pergunta para cada peça, e qual delas provavelmente sai primeiro?
- *Gabarito:* para cada peça: resolve o quê, e cria que responsabilidade? O banco fica (guardar as tarefas). Com 50 usuários, o cache provavelmente sai primeiro: acelera o que já é rápido e cria a responsabilidade de manter a cópia certa. A fila e o lote só ficam se houver uma tarefa que precise mesmo ser feita depois ou em volume.
- *Erro típico:* manter todas "porque não custa nada". Toda peça cria uma responsabilidade (§6), e a peça só entra com o problema que resolve.

**P13 · O6 · diferenciar · → §7**
Para cada situação, diga qual das três perguntas ela testa e o nome da qualidade: (a) o app passa de 1 cidade para 50; (b) daqui a dois anos, um time novo precisa mudar a regra da taxa de entrega; (c) um disco do servidor do banco queima.
- *Gabarito:* (a) cresce: escalabilidade. (b) muda: manutenibilidade. (c) falha: confiabilidade.
- *Erro típico:* chamar (b) de escalabilidade "porque o app cresceu". Mudar a regra é sobre evoluir o código, não sobre aguentar mais carga.

**P14 · O5, O8 · interpretar · → §10; A2**
A IA mapeou o app de farmácia que você usa e escreveu, para o cache dos preços: "validade (TTL) de 2 minutos; o preço novo aparece imediatamente para todos". O que está certo, o que não fecha, e o que você pergunta?
- *Gabarito:* a validade é um dos dois jeitos de manter o cache certo (A2). Mas, sozinha, ela deixa o preço velho por até quase 2 minutos, no pior caso: "imediatamente" não fecha. Para o preço novo aparecer quase na hora, o código precisa apagar a cópia na mudança, com a validade como rede de segurança. Pergunte: o código apaga a cópia quando o preço muda? E a cobrança lê o banco, não o cache?
- *Erro típico:* aceitar o "imediatamente" porque 2 minutos parece pouco. O pior caso da validade é a própria validade.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4 · O4: P6, P9 · O5: P5, P7, P9, P14 · O6: P8, P13 · O7: P10 · O8: P11, P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P4 usa a tabela de sinais do A1; P5 e P9 a conta com horários do A2; P7 o atraso e o risco de cada jeito (A2), com a frase nova do §6; P12 a regra da peça da aula 00.1 §4, anterior.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P2 (e) exige distinguir fila de lote: as duas definições estão no §4, e a diferença ("depois, sem esperar" × "de tempos em tempos, volume grande") também.
- **Contagem por tipo:** refutar 2 (P1, P11) · diferenciar 3 (P2, P7, P13) · explicar 2 (P3, P10) · achar 1 (P4) · calcular 1 (P5) · decidir 3 (P6, P8, P12) · interpretar 2 (P9, P14). **Total: 14.**
- **Teste da aula:** P1, P8 e P6 (perguntas 1, 2 e 3).

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O8;
  banco com 13 perguntas. A seção 9 ("Com a IA") mandava perguntar como o cache fica certo, e a
  aula não ensinava a resposta: entrou uma frase no §6 com os dois jeitos (1.005 → 1.033
  palavras, ~5,9 min, abaixo do teto de 6 min). Leitura nova: A1 (reconhecer as cinco peças de
  fora do app, como hipótese) e A2 (validade e apagar na mudança, com a conta do atraso). Teste
  mantido, com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- Lacunas que ficaram: as estratégias de cache com nome (cache-aside, write-through) ficam para a
  aula 6.6. A narração mudou de novo: a re-produção da 0.1, que já estava pendente, deve usar
  este texto.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 1.033 → 1.541 palavras (~5,9 → ~8,8 min).
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §10 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §10 continuam valendo. Nova P14 (interpretar, → §10): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.541 → 1.724 palavras.
