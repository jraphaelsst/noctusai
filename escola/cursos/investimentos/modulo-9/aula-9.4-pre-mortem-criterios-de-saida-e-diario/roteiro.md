# Aula 9.4 — Pré-mortem, critérios de saída e diário

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Tese de investimento: um ativo por escrito |
| Duração-alvo | ~8,6 min de narração (≈ 1.498 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno faz o **pré-mortem** de um ativo (supor que, daqui a dois anos, deu errado, e listar pelo menos cinco causas), transforma cada causa num **sinal de monitoramento** e num **critério de saída** escrito **antes** de comprar, em três níveis (enfraquecida · quebrada · parar aportes), com números observáveis e fonte, e mantém um **diário de decisões** (decisão, motivo, o que espera, confiança, estado emocional, quem discordou), inclusive para as decisões de não fazer nada. |
| Pré-requisito | Aula 9.3 (o modelo de 15 campos: campos 10, 11 e 14 → aula 9.3 A1, A2) e aula 9.1 (resulting e desvio da tese → aula 9.1 A3); usa as opções de corte da renda (→ aula 8.2 A4), o quadro dos cenários (→ aula 7.13 A4), o preço justo (→ aula 7.8 A1), a pergunta 5 no MXRF11 em 2020 (→ aula 8.7 A1) e o prêmio e as quedas do mercado (→ aula 7.7 A3) |
| Fontes (internas, não narradas) | `07-tese-de-investimento.md` §5 (pré-mortem; "prospective hindsight… increases the ability to correctly identify reasons for future outcomes by 30%"; cada causa vira sinal e critério; diário de decisões: Annie Duke, "resulting", Wharton 2020, T3; campos do registro: decisão, motivo, o que espero, confiança, estado emocional — Mauboussin, fonte secundária, **[não verificado na primária]**, como em `07`; desvio da tese [análise]; Marks: "reconfirm his thesis before averaging down") e §9 campos 10, 11 e 14 ("estamos em <data + 2 anos> e deu errado: por quê? (≥ 5 causas)"; "enfraquecida se… · quebrada se… · parar aportes se preço > … Números, não adjetivos"; "quem discordou e por quê") e §3 (CFA Standard V(C), guardar a razão da decisão, inclusive revisões sem operação, T2, https://www.cfainstitute.org/standards/professionals/code-ethics-standards/standards-of-practice-v-c, via `07`) (GRADE: "9.4 ← `07` §5") · **Gary Klein, "Performing a Project Premortem", *Harvard Business Review*, set/2007**, https://hbr.org/2007/09/performing-a-project-premortem (resumo lido 2026-12-15; texto completo lido na cópia do artigo em https://comprobo24.github.io/assignments/performing_a_project_premortem.pdf, 2026-12-15): pesquisa de 1989 de Deborah J. Mitchell (Wharton), Jay Russo (Cornell) e Nancy Pennington (Univ. do Colorado): imaginar que o evento já ocorreu aumenta em 30% a capacidade de identificar corretamente as razões de resultados futuros; o procedimento (equipe informada do plano → o líder diz que o projeto fracassou → cada um escreve sozinho, em poucos minutos, todas as razões → cada um lê uma razão até esgotar → o responsável revisa a lista para fortalecer o plano) · **Howard Marks, *Selling Out*, jan/2022**, https://www.oaktreecapital.com/docs/default-source/memos/selling-out.pdf (lido 2026-12-15) · Dados do MXRF11 para o pré-mortem (todos lidos 2026-12-15, com fonte nas aulas citadas): payout 12m ≈ 100,8%, recorrente ≈ R$ 0,091 × R$ 0,095, fôlego ≈ 6 meses, corte de R$ 0,10 para R$ 0,095 com ex-data em 03/11/2026 (aulas 8.9, 7.14); renda CDI+ cai com a Selic (aula 7.13); permutas 5,8% (aula 8.5); grupo econômico dos devedores não verificado (aula 8.3); pior mês desde 2021, −22,4% (aula 7.7); em 2020, rendimento sobre o VP de 0,82% (jan) para 0,41% (mar) e 0,87% (jun) (aula 8.7); caso Gramado Parks, 29/03/2023, fundos de papel até −18% no dia (aula 7.7); PL 6.155/2026 (imposto em papéis novos) **[não verificado]**, como na aula 7.7 · causas, sinais e critérios do MXRF11: **[análise]**; os números de corte são **[exemplo]** (GRADE D8: são do investidor) · Da prática: **[análise]** |
| Caso real | O pré-mortem didático do MXRF11: "estamos em dezembro de 2028 e a tese deu errado: por quê?", com seis causas tiradas de fatos de 2020 a 2026 (renda acima do recorrente e corte de novembro de 2026; Selic em queda; crédito e permutas; grupo econômico não conferido; o pior mês de −22,4%; o corte pela metade em 2020) e uma não verificada (mudança tributária em discussão), cada uma com o sinal que a mostra e um critério de exemplo. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão (era a v0 10.6). **Decisões aplicadas por recomendação (dono avalia):** GRADE D2 (AF8), D6, D7; GRADE D8: os números dos critérios de saída são do investidor; a aula ensina a forma (três níveis, número observável, fonte) e usa números marcados [exemplo]. O "tamanho" do campo 12 e a diluição de uma posição grande continuam para a política (módulo de estratégias). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um calendário que avança dois anos: "15/12/2026 → 15/12/2028". Uma manchete em branco: "A tese do fundo deu errado porque…". O cursor pisca.

**NARRAÇÃO:**
Imagine que estamos dois anos à frente, e a sua tese deu errado. Não "pode dar". Deu. Por quê?
Essa pergunta, feita antes de comprar, é a ferramenta desta aula. Ela preenche os três campos que ficaram abertos na sua tese: o pré-mortem, os critérios de saída e o diário.

### 2. O conceito: imaginar o fracasso para escrever a saída (≈ 2 min)

**TELA:** um fluxo em quatro caixas. "Pré-mortem: 'daqui a 2 anos deu errado: por quê?' · pelo menos 5 causas" → "Sinal: o número que mostraria cada causa chegando" → "Critério de saída: o valor desse número que muda a sua decisão" → "Diário: o que você decidiu, por quê, e como se sentia". Ao lado, os três níveis do critério: "**enfraquecida** se… → parar de comprar ou reduzir" · "**quebrada** se… → sair" · "**parar aportes** se o preço passar de…". Uma regra em destaque: "escrito **antes** · número, não adjetivo".

**NARRAÇÃO:**
O **pré-mortem** é o contrário da autópsia: em vez de perguntar, depois, do que o paciente morreu, você pergunta antes. Supõe que a tese já deu errado e lista as causas. Pelo menos cinco.
Cada causa vira um **sinal**: o número que mostraria essa causa chegando. E cada sinal vira um **critério de saída**: o valor desse número que muda a sua decisão.
Os critérios têm três níveis. **Enfraquecida**: a tese ainda vale, mas pior; você para de comprar, ou reduz. **Quebrada**: a razão de ter o ativo acabou; você sai. E **parar aportes**: o preço passou do que a sua conta aceita; você não compra mais, mas não precisa vender.
Duas regras. Tudo isso é escrito **antes** de comprar, porque depois a cabeça não está fria. E é número, não adjetivo: "se a renda piorar" não é critério; "se o payout de doze meses passar de tanto" é.
Por fim, o **diário**: a cada decisão, inclusive a de não fazer nada, você anota o que decidiu, por quê, o que espera e como se sentia.

### 3. Exemplo real: o pré-mortem do MXRF11 (≈ 2 min)

**TELA:** "Estamos em 15/12/2028. A tese do MXRF11 deu errado porque…" e seis causas, cada uma com o fato de onde vem. "1 · a renda: o fundo pagava acima do recorrente (R$ 0,095 × ~R$ 0,091), a reserva acabou e veio um corte maior · fato: já cortou de R$ 0,10 para R$ 0,095 em nov/2026 (aula 7.14)". "2 · a Selic caiu e a renda dos CRIs em CDI+ caiu junto (aula 7.13)". "3 · um devedor grande atrasou; o grupo econômico nunca foi conferido (aula 8.3)". "4 · as permutas, 5,8% do fundo, tiveram problema de obra (aula 8.5)". "5 · a cota despencou e você vendeu no pior dia · fato: −22,4% no pior mês desde 2021 (aula 7.7)". "6 · uma crise como a de 2020: o provento caiu à metade em três meses (aula 8.7)". Um sétimo cartão, cinza: "mudança no imposto do FII em discussão (PL 6.155/2026) [não verificado]". Rodapé: "causas [análise] a partir de fatos com fonte · caso de estudo, não recomendação".

**NARRAÇÃO:**
O pré-mortem do fundo do curso. Estamos em dezembro de 2028, e a tese deu errado. Por quê?
Um: a renda. O fundo pagava um pouco acima do resultado recorrente, a reserva acabou e veio um corte maior. Não é imaginação: ele já cortou uma vez, de dez para nove centavos e meio, em novembro de 2026.
Dois: a Selic caiu, e a renda dos títulos atrelados ao CDI caiu junto, como você viu na aula sete treze.
Três: um devedor grande atrasou, e você descobriu que vários títulos eram do mesmo grupo, que nunca foi conferido.
Quatro: as permutas, quase seis por cento do fundo, tiveram problema de obra.
Cinco: a cota despencou, e você vendeu no pior dia. O fundo já caiu vinte e dois por cento num único mês.
Seis: uma crise como a de 2020, quando o provento caiu à metade em três meses.
E uma sétima, que ainda não conferimos: uma mudança no imposto dos fundos, em discussão.
Repare: quase todas as causas vêm de fatos que você já leu. O pré-mortem não inventa catástrofes; ele junta, num lugar só, o que você já sabe que pode dar errado.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Critérios escritos antes: às vezes você sai e o ativo se recupera" × "sem critérios: você nunca sai cedo demais, e às vezes sai tarde demais, a 20 em vez de 75".

**NARRAÇÃO:**
O que você abre mão. Com critérios escritos, às vezes você sai e o ativo se recupera depois; isso vai acontecer, e dói. Sem critérios, você nunca sai cedo demais, mas às vezes sai tarde demais: a vinte, em vez de a setenta e cinco, como no filme da aula nove um.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva o pré-mortem sozinho e antes de ler a opinião de alguém: as causas que você não quer ouvir aparecem primeiro".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: faça o pré-mortem sozinho, por escrito, antes de ler a opinião de qualquer pessoa sobre o fundo. As causas que você não quer ouvir costumam aparecer primeiro; depois de ler um elogio, elas somem.

### 6. Aprofundando (≈ 6 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o pré-mortem, passo a passo", "A2 · de causa a sinal a critério", "A3 · critérios de saída: as regras", "A4 · o diário de decisões", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: pré-mortem, sinal, critério em três níveis e diário. Agora, cinco partes: o pré-mortem passo a passo, como cada causa vira sinal e critério, as regras de um bom critério, o diário com um exemplo, e as crenças erradas.

#### A1 — O pré-mortem, passo a passo

**TELA:** o procedimento de Gary Klein (*Harvard Business Review*, set/2007), adaptado a uma pessoa. "1 · releia a tese (o plano)". "2 · escreva no topo: 'estamos em [hoje + 2 anos] e deu errado'". "3 · em 10 minutos, sozinho, escreva **todas** as razões, inclusive as constrangedoras". "4 · para cada uma: aconteceu algo parecido com este fundo ou com fundos parecidos? (fato com fonte)". "5 · releia a tese: o que você muda nela?". Um dado no canto: "pesquisa de 1989 (Mitchell, Russo e Pennington), citada por Klein: imaginar que o evento já ocorreu aumentou em 30% a capacidade de identificar corretamente as razões". Rodapé: "Klein, HBR, 2007".

**NARRAÇÃO:**
O pré-mortem foi proposto pelo psicólogo Gary Klein, num artigo de 2007 da *Harvard Business Review*, para equipes de projeto: o líder anuncia que o projeto fracassou, cada um escreve sozinho todas as razões, depois todos leem as suas, e o responsável revisa o plano.
Por que funciona? Klein cita uma pesquisa de 1989: imaginar que o evento já aconteceu aumentou em trinta por cento a capacidade de identificar corretamente as razões. "O que pode dar errado?" convida ao otimismo; "o que deu errado?" convida à explicação.
Para você, sozinho, são cinco passos. Releia a tese. Escreva no topo: "estamos daqui a dois anos e deu errado". Em dez minutos, escreva todas as razões, inclusive as constrangedoras, como "eu vendi em pânico". Para cada uma, procure se algo parecido já aconteceu com esse fundo ou com fundos parecidos, com fonte. E releia a tese: o que muda nela?

#### A2 — De causa a sinal a critério

**TELA:** uma tabela de três colunas para o MXRF11 [exemplo]. "Causa · Sinal (métrica, fonte, frequência) · Critério". "1 renda → payout 12m e fôlego (relatório, mensal) → enfraquecida se payout > 100% em 2 semestres seguidos ou fôlego < 3 meses [exemplo]". "2 Selic cai → CDI e resultado recorrente por cota (BCB, relatório) → reler a tese se o recorrente cair abaixo de R$ X [exemplo]". "3 crédito → atrasos, maior grupo econômico em % do PL (relatório, fato relevante) → quebrada se um devedor relevante entrar em default sem garantia executável [exemplo]". "4 permutas → % do PL e andamento das obras (relatório) → enfraquecida se passar de Y% [exemplo]". "5 pânico → a sua regra: não vender sem rodar as três conferências da aula 7.14 → processo, não preço". "6 crise → corte > 30% no provento → reler a tese inteira". Rodapé: "números de corte são [exemplo]: são seus (aula 8.2 A4)".

**NARRAÇÃO:**
Cada causa vira duas coisas: um sinal e um critério.
A renda: o sinal é o payout de doze meses e o fôlego, no relatório, todo mês. Um critério de exemplo: a tese fica enfraquecida se o payout passar de cem por cento em dois semestres seguidos, ou se o fôlego cair abaixo de três meses. Esses números são de exemplo; as opções você viu na aula oito dois.
A Selic: o sinal é o resultado recorrente por cota. O crédito: atrasos e o peso do maior grupo econômico, no relatório e nos fatos relevantes; quebrada se um devedor relevante der calote sem garantia que se possa executar. As permutas: o peso no patrimônio e o andamento das obras.
Repare na causa cinco, o pânico: o sinal não é um número do fundo, é o seu comportamento. O critério é um processo: antes de vender numa queda, rodar as três conferências da aula sete catorze. Às vezes a saída que você precisa escrever é a regra que impede a saída errada.

#### A3 — Critérios de saída: as regras

**TELA:** cinco regras, cada uma com um exemplo ruim ✗ e um bom ✓. "1 · número observável: ✗ 'se a gestão piorar' · ✓ 'se trocar o gestor' ou 'se a taxa subir'". "2 · com fonte e frequência: de onde vem e quando você olha". "3 · ligado à tese, não ao preço: ✗ 'vendo se cair 15%' · ✓ 'enfraquecida se o recorrente cair abaixo de R$ X'". "4 · o preço entra no 'parar aportes': ✓ 'não compro acima do preço justo com o meu prêmio (aula 7.8)'". "5 · escrito antes e datado; mudar um critério = registro novo no diário, com motivo". Embaixo, a frase de Marks: "a 75, ele decide reconfirmar a tese antes de baixar o preço médio" → "com critérios escritos, a reconfirmação já está pronta".

**NARRAÇÃO:**
Cinco regras para um bom critério.
Um: número observável. "Se a gestão piorar" não é critério; "se trocar o gestor" ou "se a taxa subir" é.
Dois: com fonte e frequência. Você sabe de onde vem o número e quando olha.
Três: ligado à tese, não ao preço. "Vendo se cair quinze por cento" é uma regra de preço; a cota cai por razões que não têm nada a ver com a sua tese, como você viu na aula sete catorze. O critério de saída fala do que faz a tese ser verdadeira: a renda, o crédito, a dívida.
Quatro: o preço tem o seu lugar, no "parar aportes". Acima do preço justo com o prêmio que você exige, você para de comprar.
Cinco: escrito antes e datado. Mudar um critério é permitido, mas vira um registro novo no diário, com o motivo. Lembra do investidor do memorando de Marks, que só a setenta e cinco decidiu reconfirmar a tese? Com critérios escritos, essa reconfirmação já está pronta antes da queda.

#### A4 — O diário de decisões

**TELA:** uma entrada de diário [exemplo]. "Data: 15/12/2026 · Decisão: não comprar mais do fundo A este mês · Motivo: preço acima do preço justo com o meu prêmio · O que espero: comprar se o preço voltar abaixo de R$ X · Confiança: 60% · Estado emocional: ansioso, o fundo subiu e eu fiquei de fora · Quem discordou: um amigo acha que 'vai subir mais'; o argumento dele é o preço, não a renda". Ao lado: "registre também as decisões de **não** fazer nada (CFA, Standard V(C): guardar a razão, inclusive em revisões sem operação)". Embaixo: "um ano depois: releia a entrada, não o gráfico → a decisão foi boa pelo que você sabia? (contra o 'resulting')".

**NARRAÇÃO:**
O diário de decisões tem seis campos: a data e a decisão; o motivo; o que você espera que aconteça; a sua confiança, em porcentagem; o seu estado emocional; e quem discordou, com o argumento.
Um exemplo: "não comprar mais do fundo A este mês. Motivo: o preço passou do preço justo com o meu prêmio. Espero comprar se voltar abaixo de tal valor. Confiança: sessenta por cento. Estado: ansioso, porque o fundo subiu e eu fiquei de fora. Quem discordou: um amigo acha que vai subir mais, mas o argumento dele é o preço, não a renda."
Duas regras. Registre também as decisões de não fazer nada; o código de conduta dos analistas CFA pede o mesmo, guardar a razão inclusive quando a revisão não gera operação. E, um ano depois, releia a entrada, não o gráfico. A pergunta é: a decisão foi boa pelo que eu sabia na hora? É assim que você escapa do "resulting" da aula nove um.

#### A5 — As crenças erradas

**TELA:** quatro frases com ✗. "'Stop de preço é critério de saída'". "'Pré-mortem é pessimismo'". "'Critério escrito me prende'". "'Diário é só para quando eu compro ou vendo'".

**NARRAÇÃO:**
Quatro crenças erradas.
"Uma ordem de venda automática por preço é o meu critério de saída." Ela fala do preço, não da tese. Pode vender um fundo bom num dia de pânico do mercado inteiro.
"Pré-mortem é pessimismo." É o contrário: é o que permite comprar com tranquilidade, porque o que pode dar errado já tem um sinal e uma resposta.
"Critério escrito me prende." Ele pode mudar, com motivo e data. O que ele impede é mudar em silêncio, no meio da queda.
"Diário é só para quando eu compro ou vendo." As decisões de não fazer nada são as que mais se esquecem, e as que mais ensinam.

### 7. Com a IA (≈ 1 min 35 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o pré-mortem. Depois, os critérios.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: a minha tese de 1 página e a tabela do checklist] Estamos em [hoje + 2 anos] e a tese deu errado. Liste 8 causas possíveis, cada uma ligada a um número ou fato dos meus documentos. Marque 'genérica' a que não tiver ligação". Confira: "causas ligadas aos documentos ✓"; "causas genéricas ('o mercado caiu') sem ligação ✗"; "esqueceu a causa comportamental (vender em pânico) ✗".

**NARRAÇÃO:**
Faça o seu pré-mortem sozinho primeiro. Depois, peça à IA oito causas, cada uma ligada a um número ou fato dos seus documentos. Compare com a sua lista. Dois erros típicos: causas genéricas, como "o mercado caiu", sem ligação com o fundo; e esquecer a causa que depende de você, vender em pânico.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Para cada causa, proponha um sinal (métrica, documento, frequência) e um critério em três níveis. Não escolha os números de corte: deixe [X] e me dê as opções com prós e contras". Confira: "sinal com documento ✓"; "critério de preço ('vende se cair 15%') no lugar de critério de tese ✗"; "escolheu os números por você ('fôlego mínimo de 3 meses é o padrão do mercado') ✗ (não há padrão com fonte, aula 8.2)".

**NARRAÇÃO:**
No aprofundamento, peça para cada causa um sinal, com documento e frequência, e um critério em três níveis, deixando os números para você escolher, com as opções. Dois erros típicos: trocar o critério de tese por um critério de preço; e escolher o número por você, dizendo que é "o padrão do mercado". Como você viu na aula oito dois, esse padrão não existe com fonte.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: quando revisar a tese".

**NARRAÇÃO:**
Resumindo: antes de comprar, imagine que deu errado e escreva por quê; cada causa vira um sinal e um critério, com número; e cada decisão, inclusive a de não fazer nada, vai para o diário.
Na próxima aula: quando revisar a tese, e o que fazer quando um critério é tocado.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo de tijolo tem um inquilino com 35% da receita e contrato vencendo em 18 meses. Escreva uma causa de pré-mortem, o sinal e um critério de saída (com número de exemplo). *(→ §2, A2)*
2. Classifique como critério de tese, critério de preço ou "parar aportes": (a) "saio se a cota cair 20%"; (b) "quebrada se o inquilino principal sair sem substituto em 6 meses"; (c) "não compro acima de R$ 104". *(→ A3)*
3. Você decidiu não vender numa queda de 12%, depois de rodar as três conferências. Que campos do diário você preenche? *(→ A4)*

<details><summary>Respostas</summary>

1. Causa: "o inquilino de 35% não renovou e a renda caiu um terço". Sinal: andamento da renovação e WALT (relatório, fato relevante; mensal). Critério [exemplo]: enfraquecida se faltarem 12 meses sem renovação assinada; quebrada se ele sair sem substituto em 6 meses. (§2, A2)
2. (a) critério de preço (não serve como saída da tese); (b) critério de tese (quebrada); (c) parar aportes. (A3)
3. Data e decisão (não vender), motivo (o resultado das três conferências), o que espera, confiança, estado emocional e quem discordou. Decisão de não fazer nada também vai para o diário. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 1 h, fora do vídeo) — o exercício do módulo, parte 2

1. Pegue a tese do exercício da aula 9.3.
2. Faça o pré-mortem sozinho, em 10 minutos: "estamos em [hoje + 2 anos] e deu errado" (A1). Pelo menos cinco causas, uma delas sobre o seu comportamento.
3. Para cada causa, um sinal (métrica, documento, frequência) e um critério em três níveis (A2, A3). Os números de corte são seus: anote de que opção da aula 8.2 (ou das outras aulas do módulo 8) eles vêm.
4. Preencha os campos 10, 11 e 14 da tese. A primeira entrada do diário é a decisão de hoje, mesmo que seja "não comprar ainda" (A4). Ponha data.

## Frase-resumo

> **Antes de comprar, imagine que deu errado e escreva por quê. Cada causa vira um sinal e um critério com número; cada decisão, inclusive a de não fazer nada, vai para o diário.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Pré-mortem | supor que a tese já deu errado, numa data futura, e listar as causas antes de comprar |
| Retrospectiva prospectiva | imaginar que o evento já aconteceu para explicar por quê; a base do pré-mortem |
| Sinal de monitoramento | o número (com documento e frequência) que mostraria uma causa chegando |
| Critério de saída | o valor do sinal que muda a decisão, escrito antes |
| Enfraquecida | a tese ainda vale, pior: parar de comprar ou reduzir |
| Quebrada | a razão de ter o ativo acabou: sair |
| Parar aportes | o preço passou do que a sua conta aceita: não comprar mais, sem precisar vender |
| Diário de decisões | registro de cada decisão: data, motivo, o que espera, confiança, estado emocional, quem discordou |
