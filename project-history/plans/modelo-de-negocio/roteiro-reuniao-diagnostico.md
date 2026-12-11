# Roteiro da reunião de diagnóstico (uso ao vivo pelo owner)

> **Status:** rascunho para revisão do owner · 11/12/2026 · autor: agente `product-manager`.
> **Par deste arquivo:** `playbook-diagnostico-gratuito.md` (mesma pasta): SLA, checklist pós-reunião, preço, proposta, o diagnóstico como ativo de conhecimento.
> **Duração:** 60 min (versão de 45 min: pule as perguntas marcadas ◇).
> **Regra de ouro:** nesta reunião você **escuta e mede**. Não propõe solução, não dá preço, não promete resultado. A única promessa é a data da apresentação.
> **Três coisas a descobrir, além dos números:** (1) o **caso da operação** (bloco 2B); (2) os **quatro tipos de necessidade** (bloco 9); (3) o que esta empresa ensina sobre o **mercado** (blocos 8B e 9.7).

## Antes da reunião (10 min)

- Ler o card no Core: origem, respostas do formulário, utm.
- Olhar o que é público: site, Instagram, quantos imóveis anunciados nos portais, se anuncia na Meta. Anotar 2–3 hipóteses (elas viram perguntas, nunca afirmações).
- Abrir o registro de oportunidades (`project-history/consultoria/oportunidades.md`): que dores do mercado já vimos? Usar como perguntas de checagem na 9.7.
- Gravador pronto. Calendário aberto para marcar a apresentação.

## Legenda: para onde vai cada resposta

| Código | Artefato interno (privado, `~/.noctusai/private/consultor-de-erp/<org>/diagnostico/<data>/`, salvo OP e MM) |
|---|---|
| **T** | transcrição |
| **CN** | caso da operação (estruturada/parcial/inexistente) e tipos de necessidade (a/b/c/d) com a objeção |
| **F** | fichas de achado (`consultor-de-erp`) |
| **AS** | mapa AS-IS (papéis, nunca nomes) |
| **V** | lista de valor (impacto × esforço) |
| **G** | matriz fit-gap |
| **B** | linha de base (o "antes") |
| **P$** | entradas de preço (custo-para-servir, faixa, capacidade de pagar) |
| **PI** | plano interno de implantação |
| **PE** | mapa de pessoas (`implantador`) |
| **OP** | registro de oportunidades do mercado (`project-history/consultoria/oportunidades.md`, público, **anonimizado**) |
| **MM** | entrada para o mapa de mercado (segmentos, concorrentes, fornecedores; só dado de empresa) |
| **K** | card do funil no Core (decisor, data prometida, oferta) |
| **PR** | o que aparece na proposta ao cliente |

Pergunte; anote o **número** sempre que houver um. Se a pessoa não souber, anote "não sabe": isso já é um achado (tipo a).

---

## Bloco 0 — Abertura e consentimento (3 min)

**Fala:**
> "Obrigado por separar esse tempo. Hoje eu quero entender como a sua imobiliária funciona por dentro: atendimento, vendas, contratos, o dia a dia. Eu não vou te vender nada nesta conversa. No fim eu te digo em que dia te mostro o plano, com o antes e depois, o escopo, o preço e o prazo. Aí você decide."

**Consentimento (obrigatório, LGPD):**
> "Antes de começar: posso gravar e transcrever esta conversa? A gravação serve para eu preparar o seu plano sem perder detalhe e, sem o nome da sua empresa, para a gente melhorar a solução para imobiliárias. O arquivo fica guardado num local privado da NoctusAI, não é compartilhado com ninguém, e você pode pedir para apagar a qualquer momento. Se preferir que eu não grave, eu só anoto."

- Ligou o gravador? **Repita a pergunta com ele ligado** e ouça o "sim" de **cada** pessoa presente.
- Alguém disse não: não grave; anote à mão.
- Peça: "Se for falar de algum cliente seu, não precisa dizer o nome."

| Pergunta | Por que perguntamos | Alimenta |
|---|---|---|
| "Quem está aqui hoje, e qual o papel de cada um?" | saber se o decisor está; registrar papéis, não pessoas | K, PE |

---

## Bloco 1 — A empresa (5 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 1.1 | "Me conta em dois minutos: como a imobiliária começou e o que ela faz hoje?" | contexto e o vocabulário do cliente (a proposta usa as palavras dele) | T, PR |
| 1.2 | "Vocês trabalham mais com venda, locação ou lançamentos? Em que proporção?" | segmento; define quais módulos importam | P$, OP, MM |
| 1.3 | "Atuam em quais cidades ou bairros? Uma loja ou mais?" | tamanho e segmento de mercado | P$, MM |
| 1.4 | "Quantas vendas e locações fecham por mês, mais ou menos?" | volume de contratos e certidões; linha de base | B, P$ |
| 1.5 ◇ | "Qual o valor médio de um imóvel vendido? E a comissão média?" | calcula o valor de uma venda a mais (teto de valor do preço) | P$, B |

---

## Bloco 2 — A equipe (5 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 2.1 | "Quantas pessoas trabalham aí? Quantas atendem clientes, quantas são administrativo?" | faixa de cliente (P/M/G/XG) | P$ |
| 2.2 | "Os corretores são contratados ou parceiros? Têm WhatsApp próprio ou da empresa?" | quantas linhas de WhatsApp e quem é dono da conversa | P$, AS, PE |
| 2.3 | "Quem faz o quê com o lead: quem atende, quem leva na visita, quem cuida do contrato?" | papéis do mapa AS-IS | AS |
| 2.4 ◇ | "Alguém novo entrou recentemente? Quanto tempo levou para saber fazer as coisas?" | sinal de processo que só existe na cabeça de alguém | F, CN |

### Bloco 2B — Qual é o caso da operação (detectar, não julgar)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 2B.1 | "Se eu chegasse amanhã como corretor novo, quem me diria o que fazer com um lead que chega?" | uma pessoa só ⇒ operação inexistente ou parcial | CN |
| 2B.2 | "Esse passo a passo está escrito em algum lugar, ou num sistema?" | escrito/no sistema ⇒ estruturada | CN |
| 2B.3 | "Cada corretor faz do mesmo jeito, ou cada um tem o seu?" | cada um o seu ⇒ parcial | CN, PE |
| 2B.4 | "Quando você sai de férias, o que para?" | dependência do dono; risco e dor escondida | CN, F |

**Classifique ao fim do bloco:**

| Caso | O que muda no resto da reunião | O que a proposta vai vender |
|---|---|---|
| Estruturada | siga o roteiro: "como é hoje?" | otimizar a operação que existe |
| Parcial | pergunte também "quem faz diferente, e por quê?" | padronizar e levar para o sistema |
| Inexistente | nos blocos 3–7 pergunte também "como **deveria** ser, na sua cabeça?" | configurar o sistema com o processo padrão para imobiliárias (nunca "consultoria") |

---

## Bloco 3 — Vendas e fluxo de leads (8 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 3.1 | "De onde vêm os leads? Portais, Instagram, anúncio, indicação, placa? Quantos por mês de cada?" | volume por canal; integrações; custo de IA | B, P$, G |
| 3.2 | "Quando um lead chega, o que acontece no primeiro minuto? E na primeira hora?" | tempo de primeira resposta (número-chave do antes/depois) | B, AS, F |
| 3.3 | "Quanto tempo, em média, até alguém responder? Você sabe, ou é uma estimativa?" | "não sei" é achado tipo a; relato × medido | B, F, CN |
| 3.4 | "De cada 100 leads, quantos viram visita? E quantas visitas viram proposta? E venda?" | o funil do cliente; onde vaza | B, F, V |
| 3.5 | "O que acontece com o lead que não fecha agora? Alguém volta nele?" | reativação: dor escondida comum no mercado | F, OP |
| 3.6 ◇ | "Como você sabe hoje em que pé está cada negociação?" | visibilidade do funil; ferramenta paralela | AS, G |

---

## Bloco 4 — Atendimento no WhatsApp (6 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 4.1 | "Quantos números de WhatsApp a empresa usa? São da empresa ou dos corretores?" | linhas (custo de infra); quem é dono do contato | P$, G |
| 4.2 | "Quantas conversas por dia, mais ou menos? Em que horário chegam mais?" | volume de turnos de IA; atendimento fora do horário | P$, B |
| 4.3 | "E de noite e no fim de semana, quem responde?" | lead perdido fora do horário: dor tipo a ou d | F, B |
| 4.4 | "Quando um corretor sai da empresa, o que acontece com as conversas dele?" | perda de carteira: dor escondida frequente | F, OP |
| 4.5 ◇ | "Vocês já usaram algum robô ou resposta automática? Como foi?" | objeção "já tentei" (tipo c) | CN, PE |

---

## Bloco 5 — Carteira de imóveis (4 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 5.1 | "Quantos imóveis ativos na carteira hoje?" | tamanho da carteira; migração de dados | P$, PI |
| 5.2 | "Onde eles estão cadastrados? O mesmo imóvel é digitado em mais de um lugar?" | integração (Vista ou outro); retrabalho | G, F |
| 5.3 ◇ | "Quem capta e quem atualiza fotos, preço e status?" | papéis; dado desatualizado | AS |

---

## Bloco 6 — Contratos e documentos (5 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 6.1 | "Do 'fechamos' até o contrato assinado, quais são os passos?" | processo de contrato (módulo forte do SW) | AS, G |
| 6.2 | "Quanto tempo leva para montar um contrato? Quem faz?" | horas por contrato (antes/depois) | B, F |
| 6.3 | "Quantas certidões puxam por negócio? Quem puxa, e como?" | custo de certidões; horas manuais | P$, B |
| 6.4 | "Já saiu contrato com erro? O que aconteceu?" | retrabalho e risco: achado com custo | F |

---

## Bloco 7 — Financeiro (4 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 7.1 | "Como vocês controlam comissões e repasses? Planilha, sistema, contador?" | ferramenta paralela; fit-gap | AS, G |
| 7.2 | "Você sabe, no fim do mês, quanto cada canal de lead trouxe de venda?" | ROI por canal; dor tipo a | F, B |
| 7.3 | "O faturamento mensal (ou a comissão) fica mais perto de 50 mil, 250 mil ou acima de 1 milhão?" | capacidade de pagar; faixa de preço (perguntar por faixa, nunca o número exato) | P$ |

---

## Bloco 8 — Ferramentas de hoje (4 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 8.1 | "Que sistemas vocês usam hoje? Vista, Jetimob, Kenlo, outro? E planilhas?" | integrações; migração; P17 (Vista) | G, PI, P$, MM |
| 8.2 | "Quanto pagam por mês, somando tudo?" | referência de orçamento (sinal de capacidade de pagar) | P$ |
| 8.3 | "O que você gosta e o que não gosta no que usa?" | o que não pode piorar; objeções | G, CN, MM |
| 8.4 ◇ | "Vocês têm um contrato com prazo com algum desses sistemas?" | data possível de virada | PI, K |

### Bloco 8B — O mercado (2 min)

O diagnóstico também é uma porta para o mercado. Pergunte só sobre **empresas**, nunca sobre pessoas.

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 8B.1 | "Quem são as imobiliárias da região que você vê como concorrentes ou referência? O que elas fazem melhor?" | players e o que o mercado valoriza | MM |
| 8B.2 ◇ | "Você acha que elas têm os mesmos problemas que vocês?" | sinal de dor comum ao mercado (oportunidade "possível") | OP, MM |

---

## Bloco 9 — Dores: os quatro tipos de necessidade (5 min)

Comece pela dor que ele trouxe; depois procure as outras. Marque o tipo de cada uma em **CN**.

| # | Pergunta | Tipo que faz aparecer | Por que perguntamos | Alimenta |
|---|---|---|---|---|
| 9.1 | "O que te fez clicar no anúncio e marcar esta conversa?" | **(d)** dor explícita | a primeira linha da proposta | CN, PR |
| 9.2 | "Se você pudesse resolver uma coisa só amanhã, qual seria?" | (d) | prioridade do cliente; primeiro ganho rápido | V, PR |
| 9.3 | "Tem alguma coisa que vocês sabem que trava, mas não sabem como resolver?" | **(b)** sabe, não sabe como | problema conhecido sem solução | CN, F |
| 9.4 | "Tem algo que vocês já sabem o que fazer, mas ainda não fizeram? O que impediu?" | **(c)** sabe e não faz | descobrir a objeção | CN, PE |
| 9.5 | Se 9.4 trouxe algo, investigue a objeção: "Foi tempo, dinheiro, gente, confiança, outra prioridade, ou já tentaram e não deu certo?" | (c) objeção | a seção "Por que agora" da proposta responde cada uma | CN, PE, PR |
| 9.6 | Confronte números dos blocos 3–6 que não fecham (ex.: "você disse 300 leads e 8 vendas; e os outros 292?") | **(a)** não sabe | problema escondido, com o custo calculado depois | F, CN, B |
| 9.7 ◇ | Use uma dor do registro de oportunidades: "Outras imobiliárias contam que [dor]. Acontece aí?" | (a) | confirma uma oportunidade "possível" (2º cliente = confirmada) | OP, F |

| Tipo | Sinal típico | Como a proposta responde (playbook §8) |
|---|---|---|
| (a) | "não sei", números que não fecham | "O que encontramos", com o custo do problema |
| (b) | "sei que trava, não tem jeito" | "Como a sua empresa vai funcionar", o antes/depois |
| (c) | "já tentamos", "um dia a gente faz" | "Por que agora", uma resposta por objeção |
| (d) | o motivo do clique | primeira linha da proposta e primeiro ganho rápido |

Nunca afirme a solução aqui. Para a 9.6, faça a pergunta e deixe o número falar.

---

## Bloco 10 — Objetivos (3 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 10.1 | "Daqui a 12 meses, como você quer que a imobiliária esteja? Em números, se possível." | a meta do antes/depois | B, PR |
| 10.2 | "Quer crescer em equipe ou crescer sem contratar?" | argumento "pessoas" (agentes fazem parte do trabalho) | CN, PR |
| 10.3 ◇ | "O que faria você dizer, em seis meses, que valeu a pena?" | o critério de sucesso dele; vira métrica pós go-live | B, PR |

---

## Bloco 11 — Números para conferir (2 min)

Antes de fechar, confirme o que faltou (é a base do preço e do antes/depois). Diga: "Deixa eu conferir uns números para o plano sair certo."

| Número | Se não veio ainda | Alimenta |
|---|---|---|
| Leads por mês (por canal) | 3.1 | B, P$ |
| Tempo da primeira resposta | 3.2–3.3 | B |
| Conversão lead → visita → venda | 3.4 | B |
| Vendas/locações por mês | 1.4 | B, P$ |
| Pessoas que atendem | 2.1 | P$ |
| Números de WhatsApp | 4.1 | P$ |
| Horas por contrato | 6.2 | B |
| Gasto mensal em ferramentas | 8.2 | P$ |

Faltou e ele não sabe? "Você consegue me mandar isso até amanhã?" e anote em **K** como pendência.

---

## Bloco 12 — Decisor e orçamento (4 min)

| # | Pergunta | Por que perguntamos | Alimenta |
|---|---|---|---|
| 12.1 | "Além de você, quem participa da decisão de trocar ou contratar um sistema?" | todos os decisores na apresentação | K, PE |
| 12.2 | "Quando vocês decidem uma coisa dessas, quanto tempo costuma levar?" | ciclo de venda previsto | K |
| 12.3 | "Para resolver isso, vocês já pensaram em quanto investir por mês? Mais perto do que pagam hoje em ferramentas, ou de um salário de um atendente?" | sinal de orçamento, com âncoras (nunca um preço nosso) | P$, K |
| 12.4 ◇ | "Existe alguma data que importa? Fim de contrato, temporada, contratação?" | urgência real (nunca inventada) | K, PI |

---

## Bloco 13 — Fechamento e próximo passo (3 min)

**Fala:**
> "Obrigado, foi muito bom. Agora a gente vai estudar tudo o que você contou e montar o plano da sua imobiliária: o que encontramos, como ela vai funcionar num sistema só, o antes e depois, o escopo, o preço e o prazo. Eu te apresento em [dia, até 5 dias úteis], às [hora]. Leva uns 30 minutos. [Decisores] conseguem estar?"

- **Marque a apresentação no calendário ali mesmo**, com todos os decisores. Grave a data em **K** (`proxima_acao_em`).
- Confirme as pendências do bloco 11.
- Repita o que vale: "É sem compromisso. Se fizer sentido, você segue; se não, você não deve nada."
- Desligue o gravador. Mova o card para "Diagnóstico feito".

**Não diga:** preço, "a IA resolve", "consultoria", nenhum resultado em número que não foi medido.

---

## Depois de desligar (5 min, no mesmo dia)

1. Subir o áudio e transcrever: `noctus.transcription.transcribe` (`segmentos=True`), salvar em `transcricao.md` na pasta privada, com a linha do consentimento no topo.
2. Escrever quatro linhas: a dor explícita (d), o caso da operação, a principal objeção (c), e uma dor que parece comum ao mercado (vai para OP, sem nome).
3. Seguir o checklist pós-reunião (`playbook-diagnostico-gratuito.md` §4.2).

## Notas

Este roteiro não afirma fatos sobre a plataforma; os fatos e as marcas estão no playbook. A versão de 45 min corta as 10 perguntas marcadas ◇ e encurta os blocos 3 e 9 (cerca de 15 min).
