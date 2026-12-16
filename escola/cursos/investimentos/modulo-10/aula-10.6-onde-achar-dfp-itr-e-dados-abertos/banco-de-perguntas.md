# Banco de perguntas — Aula 10.6 — Onde achar: DFP, ITR e os dados abertos da CVM

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 10.n An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 10.6 da GRADE ("baixar a DFP/ITR e achar cada demonstração; consolidado × individual"; cobre AF2; vem de `03` §1 e `09` F16), com a Res. CVM 80/2022, arts. 30–31 (prazos, revisão especial, sem ITR do 4º trimestre), com a consulta de documentos da CVM e com os pacotes de dados abertos de DFP (2021, 2022, 2025) e ITR (2026). É a aula do "como fazer" do exercício do módulo.

**1. Conceitos**
- DFP × ITR; auditoria × revisão especial → §2, A1
- consulta da CVM, site de RI, release; dados abertos → §2, A2, A3
- consolidado × individual; equivalência patrimonial na holding → A4
- últimos 12 meses; versões e reapresentação → A5

**2. Números e contas**
- prazos: DFP até 3 meses; ITR em 45 dias → §2, §3, A1
- escala MIL: valor × 1.000 (LPA em reais) → A3
- 4º trimestre = ano − 9 meses; caixa do trimestre por subtração (DFC acumulada) → A1, A5
- 12 meses = acumulado do ano + (ano anterior − mesmo acumulado do ano anterior) → A5

**3. Como fazer**
- achar documentos na consulta da CVM e no RI → A2
- baixar o pacote de dados abertos, importar (";", Latin-1) e filtrar CD_CVM, ORDEM_EXERC, CD_CONTA → A3
- anotar a fonte de cada número → §5

**4. Julgamento**
- site de dados × arquivo oficial → §4
- release da empresa é texto da empresa → A2
- atraso na entrega é sinal a anotar → §3
- quando usar o individual → A4
- desconfiar quando o passado muda → A5

**5. Crenças erradas (e o caso que refuta)**
- "o ITR é auditado como a DFP" (A1, IA1)
- "existe ITR do 4º trimestre" (§2, IA1)
- "o valor do arquivo está em reais" (A3)
- "o número publicado nunca muda" → Americanas, lucro de 2021 em duas versões (A5)

**6. Casos reais**
- WEG: datas de entrega da DFP 2025 e dos ITRs de 2026 → §3
- WEG: individual × consolidado; 4º trimestre e 12 meses → A4, A5
- Americanas: lucro de 2021 publicado e refeito → A5

**7. Ligações**
- vem de: aula 10.5 (o pacote e o relatório do auditor; → aula 10.5 A4), aula 10.2 (códigos de conta, → aula 10.2 A2), aula 10.4 (DFC, → aula 10.4 §2)
- vai para: 10.7–10.9 (os indicadores calculados com esses números), 11.5 (FRE), 12.x (exercício de valuation com dado da CVM)
- confunde-se com: consolidado × individual; trimestre × acumulado; ÚLTIMO × PENÚLTIMO

## Objetivos

Ao final, o aluno consegue…
- **O1** diferenciar DFP e ITR em prazo, período e trabalho do auditor (§2, A1)
- **O2** encontrar os documentos de uma companhia na consulta da CVM, no RI e nos dados abertos (A2, A3)
- **O3** extrair um número do arquivo de dados abertos e convertê-lo da escala (A3)
- **O4** decidir entre consolidado e individual (A4)
- **O5** calcular o 4º trimestre e os últimos 12 meses (A5)
- **O6** julgar a confiabilidade da fonte (site, release, versão) (§4, A2, A5)
- **O7** conferir uma extração ou uma conta de 12 meses feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · diferenciar · → §2, A1**
Dê três diferenças entre a DFP e o ITR.
- *Gabarito:* período (ano × trimestre e acumulado); prazo (até 3 meses × 45 dias); auditor (auditoria completa com opinião × revisão especial). Também: não existe ITR do 4º trimestre.
- *Erro típico:* "o ITR é uma DFP menor, auditada igual".

**P2 · O1 · calcular · → §2, A1**
O trimestre terminou em 30 de junho. Até que dia o ITR precisa chegar à CVM? E a DFP de um exercício encerrado em 31 de dezembro?
- *Gabarito:* ITR até **14 de agosto** (45 dias); DFP até **31 de março** (3 meses), ou junto com a publicação, se antes.
- *Erro típico:* aplicar 45 dias à DFP.

**P3 · O2 · achar · → A2**
Você quer o relatório do auditor e as notas da DFP mais recente de uma empresa. Onde procura, e que filtros usa?
- *Gabarito:* na consulta de documentos da CVM: nome ou código da companhia, categoria DFP, período; abrir o documento entregue (ou o site de RI da empresa).
- *Erro típico:* procurar só no release de resultados.

**P4 · O2 · achar · → A3**
Nos dados abertos da CVM, em que arquivo do pacote da DFP você acha: (a) o caixa das operações consolidado; (b) o passivo individual; (c) a opinião do auditor?
- *Gabarito:* (a) `DFC_MI_con` (ou `DFC_MD_con`, se a empresa usa o método direto); (b) `BPP_ind`; (c) `parecer`.
- *Erro típico:* procurar a dívida no BPA.

**P5 · O3 · calcular · → A3**
Linha do arquivo: CD_CONTA 2.03, VL_CONTA 15.432.100, ESCALA_MOEDA MIL. Quanto é, em reais, e que conta é essa?
- *Gabarito:* **R$ 15,43 bilhões**; 2.03 é o patrimônio líquido consolidado.
- *Erro típico:* ler R$ 15,4 milhões.

**P6 · O3 · interpretar · → A3**
Você filtrou a empresa e o código 3.11 e achou duas linhas com valores diferentes. O que provavelmente aconteceu?
- *Gabarito:* uma é ORDEM_EXERC "ÚLTIMO" (o ano) e a outra "PENÚLTIMO" (o comparativo); ou há duas versões (coluna VERSAO). Filtrar o exercício e usar a versão mais recente.
- *Erro típico:* somar as duas.

**P7 · O4 · diferenciar · → A4**
Numa holding, por que o individual mostra receita quase zero e lucro alto?
- *Gabarito:* a holding não vende; o lucro dela vem da equivalência patrimonial (a parte no lucro das controladas). O consolidado mostra a receita do grupo.
- *Erro típico:* "o individual está errado".

**P8 · O4 · decidir · → A4**
Você quer calcular a margem operacional de um grupo industrial. Usa o consolidado ou o individual? E o que confere entre os dois?
- *Gabarito:* o consolidado; conferir que o lucro do individual é igual ao lucro dos controladores do consolidado.
- *Erro típico:* usar o individual.

**P9 · O5 · calcular · → A5**
Lucro do ano R$ 1.180 mi; 9 meses R$ 870 mi. Qual o lucro do 4º trimestre?
- *Gabarito:* 1.180 − 870 = **R$ 310 mi**.
- *Erro típico:* procurar um ITR do 4º trimestre.

**P10 · O5 · calcular · → A5**
Em março de 2027, você tem: lucro do 1º trimestre de 2027 R$ 140 mi; lucro de 2026 R$ 600 mi; lucro do 1º trimestre de 2026 R$ 120 mi. Qual o lucro dos últimos 12 meses?
- *Gabarito:* 140 + 600 − 120 = **R$ 620 mi**.
- *Erro típico:* 140 + 600 = 740.

**P11 · O5 · calcular · → A1, A5**
No ITR de junho, o caixa operacional acumulado é R$ 900 mi; no de março, R$ 350 mi. Qual o caixa operacional do 2º trimestre?
- *Gabarito:* 900 − 350 = **R$ 550 mi** (a DFC do ITR vem só acumulada).
- *Erro típico:* usar R$ 900 mi como o do trimestre.

**P12 · O6 · decidir · → §4, §5**
Dois sites mostram lucros diferentes para a mesma empresa no mesmo ano. O que você faz?
- *Gabarito:* ir ao arquivo da CVM, ver a conta (total × controladores), o período (ano × 12 meses) e a versão; anotar a fonte.
- *Erro típico:* escolher o número mais bonito.

**P13 · O6 · interpretar · → A2**
O release de resultados destaca "EBITDA ajustado recorde". O que você vai conferir e onde?
- *Gabarito:* na DFP/ITR (e na conciliação): o EBITDA pela regra e os ajustes; o release é texto da empresa (→ aula 10.3 A3).
- *Erro típico:* tomar o release como a demonstração.

**P14 · O6 · refutar · → A5**
"Número publicado é número final." Responda com o caso da aula.
- *Gabarito:* a Americanas publicou lucro de R$ 0,54 bi para 2021; no comparativo da DFP seguinte, o mesmo ano virou prejuízo de R$ 6,24 bi. Documentos podem ser reapresentados; o passado pode mudar.
- *Erro típico:* aceitar.

**P15 · O7 · refutar · → IA2, A3**
A IA leu VL_CONTA = 3.210.000 numa linha de lucro e respondeu "lucro de R$ 3,2 milhões". O que está errado?
- *Gabarito:* a escala é MIL: são R$ 3,21 bilhões.
- *Erro típico:* aceitar.

**P16 · O7 · refutar · → IA2, A5**
Para os 12 meses até junho, a IA somou "6 meses deste ano + o ano passado inteiro". Corrija.
- *Gabarito:* falta tirar os 6 primeiros meses do ano passado, senão conta 18 meses.
- *Erro típico:* aceitar.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8 · O5: P9, P10, P11 · O6: P12, P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** DFP × ITR e prazos em §2 e A1; fonte oficial × sites em §4; anotar a fonte em §5; consulta e RI em A2; arquivos, colunas, escala, versões e exercício em A3; consolidado × individual em A4; 4º trimestre, 12 meses, DFC acumulada e Americanas em A5 (e A1); IA2 (escala; 12 meses). A P13 aponta também a aula 10.3 A3, já escrita.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** calcular 5 · achar 2 · diferenciar 2 · decidir 2 · refutar 3 · interpretar 2 · explicar 0 (aula de procedimento; o "explicar" está coberto nos diferenciar). **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Fatos conferidos com a página aberta (lidos 2026-12-15): Res. CVM 80/2022, arts. 30–31 (PDF consolidado da CVM); listagens e pacotes de dados abertos da CVM (DFP 2021, 2022, 2025; ITR 2026). **A conferir na tela antes de gravar:** nomes de campos e menus da consulta de documentos da CVM (A2).
