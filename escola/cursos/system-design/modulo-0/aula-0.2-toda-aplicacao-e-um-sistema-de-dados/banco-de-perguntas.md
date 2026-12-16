# Banco de perguntas — Aula 0.2 — Toda aplicação é um sistema de dados

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro; `→ aula 0.n §m` é aula anterior.

## Mapa do assunto

Comparado com a linha da 0.2 na `GRADE.md` ("descrever um app como dados entrando, sendo
guardados, consultados e transformados, e separar fonte de cópia com o teste 'se apagar, dá
para reconstruir?'") e com o DDIA (cap. 1, "data-intensive"; introdução da Parte III, sistemas
de registro × dados derivados).

**1. Conceitos**
- aplicação intensiva em dados: o limite é o dado (volume, complexidade, mudança), não o processador → §2
- o ciclo do dado: entra, é guardado, é consultado, é transformado, é enviado → §2
- dado original (fonte da verdade) × dado derivado → §3
- o teste do derivado ("se apagar, dá para reconstruir?") → §4
- a cópia pode atrasar; quanto atraso é aceitável → §5
- pensar em fatos do negócio ("pedido criado"), não em tabelas → §6
- ordem segura de gravar em dois lugares → §8, A1
- o original depende do que você guarda → A2

**2. Números e contas**
- o saldo como soma das linhas (+100, −30, +50 = 120) → §4
- 998 × 1.000 curtidas: a cópia atrasada → §5
- tempo de reconstruir um derivado = itens ÷ itens por segundo → A2

**3. Como fazer**
- seguir uma ação pelos cinco momentos → §2, §3, Exercício
- aplicar o teste do derivado → §4
- recalcular um derivado a partir do original e investigar a divergência → §4, teste
- achar o original num sistema desconhecido (quatro perguntas) → A3
- gravar em dois lugares na ordem segura → §8, A1

**4. Julgamento**
- atraso aceitável por uso: curtidas (segundos) × saldo / estoque na hora da decisão (nenhum) → §5
- decidir lendo o original, mostrar podendo ler a cópia → §5, §8
- derivado não é descartável: reconstruir custa tempo → A2
- o processador raramente é o limite "nos aplicativos do dia a dia" (não em toda aplicação) → §2

**5. Crenças erradas** (com o caso que a refuta)
- "o saldo é o dado principal da conta" → é a soma das linhas; se sumir, recalcula-se (§4)
- "quando o contador e o banco discordam, tanto faz" → vence o original, sempre (§5)
- "se a cópia está igual quase sempre, posso decidir por ela" → o estoque no cache vende o que não existe (§8)
- "derivado pode ser apagado sem medo" → reconstruir o índice leva tempo (A2)
- "um dado é original ou derivado pelo nome dele" → o saldo é original num sistema que não guarda as linhas (A2)
- "a ordem das duas gravações não importa" → cópia primeiro conta um pedido que não existe (A1)

**6. Casos reais**
- a foto publicada numa rede social (miniaturas, feed, contador, recomendação) → §3
- o extrato bancário (o saldo como derivado) → §4
- o contador de curtidas → §5

**7. Ligações**
- vem de: 0.1 (fonte da verdade; o cache que diverge; validade, aula 0.1 A2)
- vai para: 0.3 (cópias de leitura que atrasam), 3.1 (onde mora o estado), 3.3 (transações), 13 (dados derivados, event sourcing)
- confunde-se com: cache (um tipo de derivado) × derivado em geral; "atraso aceitável" × "erro"

## Objetivos

Ao final, o aluno consegue…

- **O1** descrever uma ação de um app pelos cinco momentos do dado. *(mapa 1, 3)*
- **O2** diferenciar dado original de derivado com o teste do derivado, inclusive quando o mesmo dado muda de papel. *(mapa 1, 5)*
- **O3** calcular um derivado a partir do original e o tempo de reconstruir um derivado. *(mapa 2)*
- **O4** decidir quanto atraso cada derivado aceita e quando a decisão precisa ler o original. *(mapa 4)*
- **O5** encontrar o original num sistema que você não conhece. *(mapa 3)*
- **O6** criticar código que decide em cima de uma cópia ou grava em dois lugares sem ordem. *(mapa 3, 5)*
- **O7** explicar por que o desafio dos apps do dia a dia é o dado, não o processador. *(mapa 1, 4)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O7 · explicar · → §2**
Explique por que, nos aplicativos do dia a dia, o difícil costuma ser o dado e não a velocidade do processador. Por que a aula diz "nos aplicativos do dia a dia" e não "em toda aplicação"?
- *Gabarito:* o que complica é quanto dado existe, o quanto ele é complicado e a velocidade com que muda; o processador raramente é o limite. A ressalva existe porque há sistemas em que o cálculo é o limite (por exemplo, simulações ou processamento de vídeo).
- *Erro típico:* "com processador mais rápido, tudo fica rápido". Um processador mais rápido não resolve dado demais, espalhado ou mudando.

**P2 · O1 · explicar · → §2; §3**
Descreva o que acontece quando alguém pede um carro por app, passando pelos cinco momentos do dado.
- *Gabarito:* **entra:** o passageiro digita o destino. **É guardado:** a corrida é gravada no banco. **É consultado:** motoristas próximos veem o pedido. **É transformado:** o preço é calculado com distância e demanda. **É enviado:** o pedido vai para o celular do motorista.
- *Erro típico:* descrever telas e botões ("abre a tela, clica em confirmar"). A lente da aula é o dado, não a tela.

**P3 · O2 · diferenciar · → §4; §3** *(teste da aula, pergunta 1)*
A página de um restaurante no app mostra "nota 4,7". Essa nota é dado original ou derivado? Como você sabe?
- *Gabarito:* derivado: é calculada a partir das avaliações. Se a nota sumir, dá para recalcular; se as avaliações sumirem, não.
- *Erro típico:* "original, porque aparece na página oficial do restaurante". Onde aparece não diz nada; o teste é se dá para reconstruir.

**P4 · O3 · calcular · → §4**
O extrato de uma conta tem estas linhas: +R$ 250, −R$ 80, −R$ 45, +R$ 30. O saldo guardado diz R$ 180. Qual é o saldo certo, de quanto é a diferença, e qual número você corrige?
- *Gabarito:* 250 − 80 − 45 + 30 = **R$ 155**. A diferença é de **R$ 25**. Corrige-se o saldo guardado (derivado), recalculando a partir das linhas, e investiga-se por que divergiu.
- *Erro típico:* "ajustar uma linha do extrato para bater com o saldo". O original não se ajusta à cópia.

**P5 · O2, O4 · decidir · → §4; §5** *(teste da aula, pergunta 2)*
O saldo guardado de uma conta diz R$ 200, mas a soma das linhas do extrato dá R$ 170. Em qual você confia, e o que faz com o outro?
- *Gabarito:* no extrato, que é o original. O saldo guardado é derivado: recalcule a partir das linhas e investigue por que divergiu.
- *Erro típico:* confiar no saldo "porque é o número que o banco mostra". Mostrar não faz de um dado a fonte da verdade.

**P6 · O4 · decidir · → §5; §8** *(teste da aula, pergunta 3)*
Quanto atraso em relação ao original é aceitável em cada caso: o contador de curtidas de um post; o estoque consultado na hora de fechar uma compra?
- *Gabarito:* curtidas: alguns segundos não fazem mal. Estoque na hora de fechar a compra: nenhum; a decisão lê o original, não uma cópia.
- *Erro típico:* dar o mesmo atraso para os dois. O atraso aceitável depende do que se decide com o número.

**P7 · O3 · calcular · → A2**
O índice de busca de um marketplace tem 20 milhões de anúncios e, se for perdido, é refeito a 5.000 anúncios por segundo. Quanto tempo a busca fica sem funcionar direito? O que isso diz sobre "derivado pode ser apagado"?
- *Gabarito:* 20.000.000 ÷ 5.000 = **4.000 s**, cerca de **1 h 7 min**. Dá para reconstruir, porque é derivado, mas custa mais de uma hora de busca ruim: derivado não é descartável, e vale saber esse tempo antes de precisar dele.
- *Erro típico:* errar a unidade (4.000 minutos) ou concluir que, por ser derivado, perder o índice "não tem problema".

**P8 · O5 · achar · → A3**
Num app de academia, você vê três coisas: "frequência do mês: 12 treinos", uma lista de entradas com data e hora, e o "ranking da turma". Qual é o original, e como você chega a essa resposta?
- *Gabarito:* a lista de entradas com data e hora. É o que é gravado primeiro quando o fato acontece, nunca é editado (só acrescentado), e é dela que a frequência e o ranking são recalculados.
- *Erro típico:* escolher a frequência do mês "porque é o número principal da tela". Ela é a contagem das entradas.

**P9 · O6 · interpretar · → A1; §8**
A IA escreveu este trecho para registrar um pedido. O que acontece se a segunda linha falhar? Como você reescreve, e quem vence se os dois discordarem?

```
cache.somar("pedidos_hoje", 1)   # linha 1
banco.gravar(pedido)              # linha 2
```

- *Gabarito:* se a linha 2 falhar, o contador já subiu e conta um pedido que não existe, e não há de onde corrigi-lo. Inverta: grave o pedido no banco primeiro e só depois some no contador. Se o contador falhar, ele se refaz a partir dos pedidos. Quando discordarem, vence o banco (o original).
- *Erro típico:* "tanto faz a ordem, as duas linhas rodam quase juntas". "Quase juntas" não impede que só uma delas aconteça.

**P10 · O6 · refutar · → §8; §5**
Um colega diz: "o estoque no cache bate com o do banco 99% do tempo, então posso decidir a venda olhando o cache". Responda.
- *Gabarito:* a decisão de vender lê o original. No 1% do tempo em que a cópia está atrasada, o sistema vende um produto que não existe mais. Mostrar o estoque pode vir do cache; decidir a venda, não.
- *Erro típico:* "99% é bom o suficiente". Para mostrar, pode ser; para decidir, cada erro vira uma venda sem produto.

**P11 · O2 · refutar · → A2**
Um colega diz: "se é derivado, posso apagar sem medo, porque dá para reconstruir". Em que ele está certo e em que está errado?
- *Gabarito:* está certo que o derivado pode ser reconstruído, se o original existir. Está errado no "sem medo": reconstruir leva tempo (o índice de 12 milhões leva 50 minutos), e nesse tempo o sistema funciona pior. Além disso, se o original não for guardado, o "derivado" vira o original.
- *Erro típico:* concordar sem ressalva, ou ir para o outro extremo ("derivado é tão importante quanto o original"). Ele é reconstruível; o original não é.

**P12 · O2 · diferenciar · → A2; §4**
O sistema A guarda as linhas do extrato e o saldo. O sistema B guarda só o saldo, atualizado a cada operação, e descarta as linhas. Em cada um, o saldo é original ou derivado?
- *Gabarito:* no A, derivado: dá para recalcular a partir das linhas. No B, original: não há de onde reconstruir. O teste é sobre o que o sistema guarda, não sobre o nome do dado.
- *Erro típico:* "saldo é sempre derivado, porque na aula era". Na aula era, porque as linhas existiam.

**P13 · O4 · decidir · → §5; §8**
Para cada número, quanto atraso em relação ao original você aceita: (a) o número de visualizações de um vídeo; (b) a nota média de um restaurante; (c) o saldo usado para aprovar um Pix?
- *Gabarito:* (a) segundos ou minutos: ninguém decide nada sério com ele. (b) minutos ou mais: muda devagar e é só informação. (c) nenhum: aprovar o Pix é uma decisão, e lê o original.
- *Erro típico:* tratar (c) como (a) "porque o saldo é calculado". Calculado ou não, quando o número decide dinheiro, a decisão lê o original.

**P14 · O6 · interpretar · → §8; A1**
A IA escreveu, para a venda de um livro na sua loja: `cache.definir("estoque_livro_15", estoque - 1)` e, na linha seguinte, `banco.gravar(venda)`. O que pode dar errado, e como fica a ordem certa?
- *Gabarito:* a cópia é gravada antes do original. Se a gravação da venda falhar, o cache mostra um estoque menor de um livro que não foi vendido, e só o banco serve para corrigir. A ordem segura é o original primeiro: grava a venda; depois atualiza ou apaga a cópia, que se refaz a partir do banco. E a decisão de vender lê o estoque no banco, não no cache.
- *Erro típico:* "é só gravar os dois ao mesmo tempo". Entre dois lugares não existe "ao mesmo tempo" sem uma ferramenta própria (Módulos 3 e 13); por isso a ordem importa.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P2 · O2: P3, P5, P11, P12 · O3: P4, P7 · O4: P5, P6, P13 · O5: P8 · O6: P9, P10, P14 · O7: P1.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P7 usa a conta do A2; P8 as quatro perguntas do A3; P9 a ordem do A1 e a frase nova do §8; P12 o caso do "sistema que guarda só o saldo" do A2.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P1 pede um exemplo de sistema limitado pelo processador; a aula não dá um. O gabarito aceita qualquer exemplo plausível, e a parte cobrada é a ressalva "nos aplicativos do dia a dia" (§2). P9 lê pseudocódigo de duas linhas, com os nomes em português.
- **Contagem por tipo:** explicar 2 (P1, P2) · diferenciar 2 (P3, P12) · calcular 2 (P4, P7) · decidir 3 (P5, P6, P13) · achar 1 (P8) · interpretar 2 (P9, P14) · refutar 2 (P10, P11). **Total: 14.**
- **Teste da aula:** P3, P5 e P6.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O7;
  banco com 13 perguntas. A seção 7 apontava o erro "gravar em dois lugares sem dizer o que
  acontece" e mandava perguntar "quem vence", sem ensinar a ordem segura: entrou uma frase
  (718 → 732 palavras). Leitura nova: A1 (a ordem segura, com o porquê), A2 (o original depende
  do que você guarda; o tempo de reconstruir um derivado), A3 (quatro perguntas para achar o
  original). Teste mantido, com ponteiros. Nenhum erro de precisão encontrado no conteúdo
  existente.
- Lacunas que ficaram: os jeitos robustos de manter original e cópia juntos (transação, fila de
  eventos a partir do original) ficam para os Módulos 3 e 13. A narração mudou de novo: a
  re-produção da 0.2, já pendente, deve usar este texto.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 732 → 1.182 palavras (~4,2 → ~6,8 min).
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P14 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.182 → 1.327 palavras.
