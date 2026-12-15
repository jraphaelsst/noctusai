# Banco de perguntas — Aula 3.8 — Onde achar a taxa do dia

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula (§5 Da prática, §6 Aprofundando, §7 Com a IA); `→ An` = parte do Aprofundando; `→ IAn` = parte do Com a IA; `→ aula 1.4 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 3.8 da GRADE ("abrir a planilha oficial do Tesouro, ler coluna por coluna e achar a taxa real da NTN-B"; cobre C-Pro I 1.7; vem de C-M3 §6, §6.1, §6.2 e `03` §4), com `08` §2 (M3, exercício: "achar a taxa real da NTN-B do dia (dado oficial)") e com o C-Pro I v1.2 item 1.7 (Tesouro Direto; nomenclatura LTN/LFT/NTN-B).

**1. Conceitos**
- duas fontes oficiais: site do Tesouro Direto (agora) × planilha do Tesouro Transparente (histórico) → §2, A1, A2
- número de mercado tem data; página oficial também envelhece → §2, A1
- "Manhã": a planilha registra a abertura do dia → §4, A2
- taxa real da NTN-B: real e bruta → A4
- Selic, CDI e IPCA oficiais no SGS → A5

**2. Números e contas**
- variação entre duas datas: PU novo ÷ PU antigo − 1; taxa em pontos → A3
- real bruta → nominal → líquida → real líquida (IPCA+ 2045: 7,12% → 12,28% → 10,44% → 5,36%) → A4

**3. Como fazer**
- achar e abrir o CSV (separador `;`, vírgula decimal) → A2
- ler as colunas `Tipo Titulo`, `Data Vencimento`, `Data Base`, `Taxa Compra/Venda Manha`, `PU Compra/Venda Manha`, `PU Base Manha` → A2
- filtrar tipo e vencimento, ordenar por data, comparar duas datas; montar a curva de um dia → A3
- ler o site: lado de investir × de resgatar → A1
- consultar o SGS pelo endereço da API com "últimos" → A5
- usar a IA com o arquivo e conferir → IA1, IA2

**4. Julgamento**
- qual vencimento usar (prazo parecido com o horizonte) → A4
- duas fontes oficiais discordam: vale a mais nova, com data → A1
- inflação passada como estimativa da futura: aproximação [análise] → A4
- taxa da manhã serve para julgar; a da tela, para comprar → §4

**5. Crenças erradas (e o caso que refuta)**
- "a taxa da notícia serve" → três taxas sem data na abertura (§1, A5)
- "o PU é a taxa" (A5)
- "a taxa de venda é a de compra" (A5)
- "a taxa real da NTN-B é o que sobra no bolso" → 7,12% × 5,36% (A4, A5)
- "página oficial está sempre certa" → B3 "a partir de R$ 30" em 15/12/2026 (A1)

**6. Casos reais**
- a eleição de 2026 refeita na planilha → §3, A3
- IPCA+ 2045 em 14/12/2026 → §3, A4
- página da B3 desatualizada → A1
- IPCA 12m pela API: 4,58 / 4,63 / 4,82 → A5

**7. Ligações**
- vem de: aula 0.1 (número tem data, → aula 0.1 A2), aula 1.2 (pontos, → aula 1.2 §2), aula 1.3 (IPCA no SGS, → aula 1.3 A5), aula 1.4 (caminho de volta, → aula 1.4 A1; IR come a inflação, → aula 1.4 A4), aula 2.2 e 2.3 (códigos do SGS, → aula 2.2 A5, aula 2.3 A5), aula 3.2 (IR de 15%, → aula 3.2 A1), aula 3.3 (nomes e PU, → aula 3.3 A1, A2), aula 3.5 (curva, → aula 3.5 A4), aula 3.7 (compra × resgate, → aula 3.7 A4)
- vai para: 3.10 (a taxa real líquida como régua) — só menção
- confunde-se com: taxa × PU; compra × venda; Tesouro IPCA+ × IPCA+ com Juros Semestrais; real bruta × real líquida

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar para que serve cada fonte oficial e por que todo número precisa de data (§2, A1)
- **O2** encontrar a planilha e ler as colunas certas (A2)
- **O3** filtrar um título, ordenar por data e comparar duas datas (A3)
- **O4** encontrar a taxa real da NTN-B do dia e calcular a taxa real líquida (A4)
- **O5** encontrar Selic, CDI e IPCA oficiais no SGS (A5)
- **O6** diferenciar taxa × PU, compra × venda e os dois tipos de IPCA+ na planilha (A2, A5)
- **O7** decidir entre fontes que discordam e refutar as crenças erradas (A1, A5)
- **O8** criticar o trabalho de uma IA com a planilha (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Qual a diferença de uso entre o site do Tesouro Direto e a planilha do Tesouro Transparente?
- *Gabarito:* o site mostra as taxas e preços do momento (para comprar ou resgatar agora); a planilha tem todos os dias e todos os títulos (para ver uma data passada, comparar datas, montar séries).
- *Erro típico:* "são a mesma coisa" ou "a planilha é a de hoje".

**P2 · O2 · achar · → A2, A3** *(do caderno, P24 adaptada)*
Em que arquivo e em que coluna você encontra a taxa real do Tesouro IPCA+ 2050 de hoje? Como isola a linha certa?
- *Gabarito:* `PrecoTaxaTesouroDireto.csv` (Tesouro Transparente); coluna `Taxa Compra Manha`; filtrar `Tipo Titulo` = Tesouro IPCA+ e `Data Vencimento` de 2050, ordenar por `Data Base` e pegar a mais recente.
- *Erro típico:* usar `PU Compra Manha` (preço, não taxa) ou a `Taxa Venda Manha` como se fosse a de compra.

**P3 · O5 · achar · → A5** *(do caderno, P25 adaptada)*
Onde você acha o IPCA de 12 meses e o CDI ao ano oficiais? Diga a série de cada um.
- *Gabarito:* Banco Central, SGS: IPCA 12 meses série 13522; CDI ao ano série 4389 (consultáveis pelo endereço da API com "últimos").
- *Erro típico:* usar o número de uma notícia sem data.

**P4 · O2 · diferenciar · → A2**
Na planilha, qual a diferença entre `Data Base` e `Data Vencimento`?
- *Gabarito:* `Data Base` é o dia daquele preço e taxa; `Data Vencimento` é quando o título vence (e, com o tipo, identifica o título).
- *Erro típico:* ordenar por `Data Vencimento` achando que pega a taxa mais recente.

**P5 · O3 · calcular · → A3**
Na planilha, o Tesouro IPCA+ 2040 tinha `PU Venda Manha` R$ 1.950,00 num dia e R$ 1.872,00 três dias depois; a `Taxa Venda Manha` foi de 6,70 para 7,05. Qual a variação do preço e da taxa?
- *Gabarito:* 1.872 ÷ 1.950 − 1 = **−4,0%**; taxa +0,35 **ponto** (não "+0,35%").
- *Erro típico:* dizer "a taxa subiu 0,35%" ou calcular 1.950 ÷ 1.872.

**P6 · O4 · calcular · → A4** *(do caderno, Exercício 1 adaptado)*
A `Taxa Compra Manha` do Tesouro IPCA+ 2035 de hoje é 6,60 e o IPCA de 12 meses é 4,0%. Qual a taxa real líquida, levando até o vencimento?
- *Gabarito:* nominal 1,066 × 1,04 − 1 = 10,86%; líquida × 0,85 = 9,23%; real líquida 1,0923 ÷ 1,04 − 1 = **5,03%**.
- *Erro típico:* 6,60 × 0,85 = 5,61% — tirar o IR direto da taxa real, esquecendo que ele incide sobre o ganho nominal, inclusive a parte da inflação.

**P7 · O4 · explicar · → A4**
"A taxa real da NTN-B é real e bruta." Explique as duas palavras.
- *Gabarito:* real = já está acima da inflação (é a taxa depois do "IPCA +"); bruta = antes do imposto de renda. Para saber o que sobra, transforma-se em real líquida.
- *Erro típico:* achar que "real" quer dizer "líquida", ou que "bruta" quer dizer "nominal".

**P8 · O4 · decidir · → A4**
Você quer uma régua de ganho real para um dinheiro de muito longo prazo. Na planilha há IPCA+ 2029, 2035 e 2050. Qual vencimento usa, e por quê?
- *Gabarito:* um longo (2035 ou 2050): a régua precisa ter prazo parecido com o horizonte; o 2029 mede outro prazo.
- *Erro típico:* pegar o de maior taxa ou o mais curto "porque é mais seguro".

**P9 · O6 · diferenciar · → A2, A5**
Na mesma linha da planilha, a `Taxa Compra Manha` é 7,30 e a `Taxa Venda Manha` é 7,42. O `PU Venda Manha` é maior ou menor que o `PU Compra Manha`? E qual taxa você trava ao comprar?
- *Gabarito:* menor (taxa maior → preço menor); ao comprar, trava a de compra, 7,30.
- *Erro típico:* achar que o PU de venda é maior porque a taxa é maior.

**P10 · O6 · diferenciar · → A2**
Na planilha aparecem "Tesouro IPCA+" e "Tesouro IPCA+ com Juros Semestrais" com o mesmo ano de vencimento. Posso tratar como o mesmo título?
- *Gabarito:* não: são títulos diferentes (NTN-B Principal e NTN-B), com preços diferentes e, em geral, taxas um pouco diferentes; filtra-se pelo tipo exato.
- *Erro típico:* filtrar só por "IPCA" e misturar as linhas.

**P11 · O7 · decidir · → A1**
Um site oficial diz uma coisa sobre uma regra do Tesouro, e um ofício oficial mais novo diz outra. Em qual você confia, e o que faz?
- *Gabarito:* no mais novo, com data (como o OC B3 133/2024 contra a página que ainda dizia "R$ 30" em 15/12/2026); anota a data de cada um.
- *Erro típico:* confiar no que está no site "porque é o oficial", sem olhar a data.

**P12 · O7 · refutar · → §1, A5**
Um amigo diz: "vi num vídeo que o Tesouro IPCA+ paga IPCA + 8%, então é isso que vou ganhar se comprar hoje". Responda.
- *Gabarito:* sem data, o número não serve: a taxa muda todo dia; confira a taxa de compra de hoje no site do Tesouro ou na planilha; e lembre que é real e bruta, antes do IR.
- *Erro típico:* aceitar a taxa do vídeo.

**P13 · O1 · interpretar · → §4, A2**
Você abre a planilha à noite e vê `Taxa Compra Manha` 7,20 para um título. No site, no mesmo dia, à tarde, aparecia 7,35. Por que a diferença, e qual usar?
- *Gabarito:* a planilha registra a abertura do dia ("Manhã"); a taxa da tela muda ao longo do dia. Para julgar ou montar série, a da planilha serve; para comprar, vale a da tela na hora.
- *Erro típico:* achar que uma das duas está errada.

**P14 · O3 · achar · → A3**
Como você monta, com a planilha, a curva de juros dos prefixados de um dia?
- *Gabarito:* filtrar `Data Base` naquele dia e `Tipo Titulo` = Tesouro Prefixado; ler a taxa de cada `Data Vencimento`, do mais curto ao mais longo.
- *Erro típico:* filtrar um vencimento só e ordenar por data (isso dá a série de um título, não a curva de um dia).

**P15 · O8 · refutar · → §7, IA2**
Você anexou a planilha e a IA respondeu: "a taxa real líquida do Tesouro IPCA+ 2045 é 712% × 0,85". Aponte os erros.
- *Gabarito:* (1) leu a vírgula decimal como milhar (7,12 → 712); (2) tirou o IR da taxa real, em vez de voltar para a nominal, tirar 15% e tirar a inflação de novo.
- *Erro típico:* corrigir só a vírgula e aceitar 7,12 × 0,85.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P2, P4 · O3: P5, P14 · O4: P6, P7, P8 · O5: P3 · O6: P9, P10 · O7: P11, P12 · O8: P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** fontes em §2; site e página desatualizada em A1; arquivo, separador e colunas em A2 (inclusive os dois tipos de IPCA+); filtro, ordenação, comparação de datas e curva de um dia em A3 (pontos: aula 1.2); taxa real líquida em três passos e escolha do vencimento em A4 (com a aula 1.4 A1 e a aula 3.2 A1); séries do SGS e consulta pela API em A5; "Manhã" em §4 e A2; erros da IA em IA1 e IA2.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P2, P3 e P14 são o "como fazer" ensinado passo a passo em A2, A3 e A5; P6 repete os três passos de A4 com números novos.
- **Contagem por tipo:** explicar 2 (P1, P7) · calcular 2 (P5, P6) · achar 3 (P2, P3, P14) · diferenciar 3 (P4, P9, P10) · decidir 2 (P8, P11) · refutar 2 (P12, P15) · interpretar 1 (P13). **Total: 15.**

## Revisão

- **2026-12-15 (v1):** primeira versão no formato aula. Reescrita do caderno C-M3 §6, §6.1, §6.2, com o Exercício 1 e as perguntas P24 e P25 do banco antigo adaptadas (números novos). Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Seções no formato novo do dono (§5 Da prática, §6 Aprofundando, §7 Com a IA). Fatos novos conferidos: página "Informações técnicas" da B3 ainda com "R$ 30" e o OC B3 133/2024 (lidos 2026-12-15); API do SGS com "últimos" (lida 2026-12-15). Não verificado: o layout atual do site do Tesouro Direto (403 na leitura automática).
