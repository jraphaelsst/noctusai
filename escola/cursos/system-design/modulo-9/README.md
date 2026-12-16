# Módulo 9 — Evolução: mudar sem quebrar

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam (último módulo do nível) |
| Objetivo do módulo | Ao final, o aluno trata a capacidade de mudar como requisito: mede a manutenibilidade, muda formatos e banco sem derrubar quem usa a versão antiga (incluindo faixas de valor e premissas), registra a dívida que escolhe e paga a que herdou com técnicas que têm nome, e começa pelo monólito modular sabendo quando extrair um serviço. |
| Pré-requisito | Aula 0.5 (KISS, YAGNI, registrar atalhos) · Aula 2.4 (versionamento de API) · Aula 7.7 (deploy sem parar o sistema) · Módulo 8 |
| Aulas | 4 |
| Duração total de narração | ≈ 42,3 min de roteiro (soma das fichas: 1.959 + 1.876 + 1.766 + 1.807 = 7.408 palavras a ~175 palavras/min, sem teto de tempo por aula), mais as pausas de interação; antes da seção narrada "Aprofundando" (2026-12-15), ≈ 19,4 min; antes da demonstração "Com a IA" (2026-12-15), ≈ 39,2 min |
| Aplicações de referência | sistema interno de comissões, simulado (9.1) · app antigo no celular × API nova e o Ariane 5 (9.2) · sistema central de um banco × app novo (9.3) · Shopify, Netflix e Prime Video (9.4) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1 (manutenibilidade) e cap. 4 (codificação e evolução) · Robert C. Martin (2000) · relatório do Ariane 5 (Lions, 1996) · Cunningham (1992) · Feathers (2004) · Fowler: StranglerFigApplication (2004), MonolithFirst (2015) · Tilkov (2015) · blogs públicos do Shopify (2019–2020) e do Prime Video (2023) · documentação do Protocol Buffers · especificação do Avro · *Accelerate* (2018, números de entrega) · Tornhill (2015, pontos quentes) · Conway (1968) · vídeos do especialista (E1) (lista abaixo) |
| Fio condutor | o Ariane 5 atravessa o módulo: dado novo num componente velho (9.2), decisão sem registro (9.3); e o sistema de comissões que ninguém quer tocar (9.1) é o tipo de legado que a 9.3 ensina a pagar |
| Fios que atravessam módulos | "decida por números" (extrair serviço quando um número ou um time pedir, 9.4) · escala na ordem certa (monólito modular primeiro) · registro de decisão (0.5 → 8.5 → 9.3) |
| Projeto-espinha | capacidade nova no exercício da 9.4: fronteiras de módulo verificadas automaticamente, com a porta pública de cada módulo, registro de dívida e uma mudança de esquema por expandir e contrair; fecha com uma frase de decisão e violações de fronteira = 0. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | Prova do Nível 2; depois, Módulo 10 · Decompor sistemas: domínio e fronteiras |
| Status | roteiros v0 das 4 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [9.1](aula-9.1-manutenibilidade/roteiro.md) | Manutenibilidade: operar, simplificar, evoluir | os três pilares; os quatro sintomas (viscosidade do desenho e do ambiente) como vocabulário de revisão; requisito de manutenibilidade com número (tempo de entrega e taxa de falha de mudança) | ~11,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [9.2](aula-9.2-formatos-de-dados-e-compatibilidade/roteiro.md) | Formatos de dados e compatibilidade | para trás e para frente; regras de formato (número × nome × sem esquema); código antigo que regrava e apaga o campo novo; valor novo em lista fechada; expandir e contrair; faixa de valor e premissa como contrato (Ariane 5) | ~10,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [9.3](aula-9.3-divida-tecnica-e-sistemas-legados/roteiro.md) | Dívida técnica e sistemas legados | dívida intencional registrada × apodrecimento (a metáfora original); caracterização, costuras, estrangulamento; biblioteca antes de serviço; pague a dívida que cobra juros (pontos quentes) | ~10,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [9.4](aula-9.4-monolito-monolito-modular-microsservicos/roteiro.md) | Monólito, monólito modular, microsserviços | monólito modular primeiro; lei de Conway; monólito distribuído; o preço da rede em números; Prime Video na versão precisa; quando e como extrair | ~10,3 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

manutenibilidade · operabilidade · complexidade acidental · evolutividade · rigidez ·
fragilidade · imobilidade · viscosidade · tempo de entrega da mudança · taxa de falha de mudança ·
tempo para restaurar · compatibilidade para trás · compatibilidade para
frente · publicação gradual (*rolling deploy*) · Protocol Buffers / Avro · número de campo · lista fechada (*enum*) ·
expandir e contrair (retomado da 7.7) · estouro (*overflow*) · premissa · sistema legado · dívida técnica ·
dívida intencional · apodrecimento · ponto quente (*hotspot*) · teste de caracterização · costura (*seam*) ·
estrangulamento (*strangler fig*) · monólito · monólito modular · microsserviços ·
monólito distribuído · lei de Conway · porta pública · granularidade · extrair um serviço · monólito
primeiro (*MonolithFirst*). A definição de cada um está no glossário da aula que o
apresenta.

## Decisões do módulo

- 2026-12-04: a 9.2 ensina os dois (decisão #15 do mapa): evolução de esquema (DDIA cap. 4) **e** compatibilidade de faixas de valor e premissas (Ariane 5). A compatibilidade de contrato de API já foi coberta na 2.4; a 9.2 trata do formato do dado (o que se grava, o que vai para a fila, o que fica no banco) e do banco em etapas.
- 2026-12-04: o Ariane 5 entra na versão precisa do relatório oficial: o estouro na conversão de 64 bits de ponto flutuante para inteiro de 16 bits com sinal; o valor crescia cerca de cinco vezes mais rápido no começo do voo (não "cinco vezes a velocidade"); a exceção desligou a unidade; a reserva, com o mesmo software, já tinha caído; o computador de bordo leu o diagnóstico como dado de voo. A redundância de modo comum é da aula 7.2 e não é repetida aqui.
- 2026-12-04: a 9.3 ensina os dois (decisão #38): dívida intencional registrada (a nossa) × apodrecimento diagnosticado pelos quatro sintomas (a dele). Flag ensinado: reuso primeiro por módulo ou biblioteca, serviço só por necessidade de execução; as saídas dele ganham os nomes das técnicas (caracterização, costuras, estrangulamento). Os quatro sintomas são creditados a Robert Martin (2000).
- 2026-12-04: a 9.4 mantém o nosso: monólito modular primeiro (decisão §2.6). Flags ensinados: microsserviço se define por publicação e manutenção independentes, não pela contagem; o Prime Video foi um componente com granularidade errada (decisão #14); o mesmo programa escala por papel. A exceção do especialista ("sistema que já nasce grande") vira regra: carga grande medida no dia 1 + domínio conhecido + time que já opera sistemas distribuídos, as três juntas (soma com o contraponto de Tilkov). Particionar não exige quebrar em microsserviços antes (decisão #15 da seção (d) do estudo).
- 2026-12-04: o "Da prática" da 9.4 soma ao dele o portão automático de importações ("pasta não impede importação").
- 2026-12-04: a 9.4 fecha o Nível 2 e aponta para a prova do nível, como diz a `GRADE.md`. O exercício dela carrega a capacidade do projeto-espinha deste módulo (G14).
- 2026-12-04: pré-requisito "deploy sem parar o sistema" referido como 7.7, pela renumeração G4 (idempotência entra como 7.5 e o resto do módulo 7 desce uma posição).
- 2026-12-04: **S5**: "expandir e contrair" é da 7.7 (deploy sem parar o sistema); a 9.2 o retoma para formatos de dados, e o glossário da 9.2 aponta para a 7.7.
- 2026-12-04: **O7, variante "Monólito modular"** (aplicada por recomendação (dono avalia)): o Servidor (API) com compartimentos e uma linha de cerca vira variante registrada na linha de design v1.5, com estreia na 9.4.

- 2026-12-05 (revisão de conteúdo e enriquecimento, aplicada por recomendação, dono avalia): as 4 aulas ganham o bloco **"Com a IA"** (≈ 35 s, entre "Da prática" e o fechamento): o que pedir à IA e os 2 erros típicos de um assistente (regra copiada para mais um lugar × abstração para um futuro que não vem; renomear/apagar coluna na mesma publicação × coluna obrigatória sem padrão; teste de caracterização que opina × reescrever do zero; microsserviços para um cadastro simples × importação que fura a porta pública). Os testes da aula foram reescritos como cenários de decisão. Aulas ficaram entre 4,6 e 5,3 min.
- 2026-12-05: correções de precisão: (9.2) JSON, Protocol Buffers e Avro compartilham os princípios, não o mecanismo (número de campo × nome, com esquema de escrita e de leitura × sem esquema), e há bibliotecas que rejeitam campo desconhecido por padrão; (9.3) a metáfora original de Cunningham não é licença para código mal feito; (9.4) o Shopify é uma plataforma com um monólito modular no centro, não "uma loja". Acréscimos de profundidade: viscosidade do desenho × do ambiente e os três números de entrega (pesquisa DORA) (9.1); regravação que apaga o campo novo e valor novo em lista fechada (9.2); pague a dívida que cobra juros, frequência de mudança × complexidade (9.3); lei de Conway e disponibilidade em série, 0,999¹⁰ ≈ 99,0% (9.4).
- 2026-12-15 (revisão 2, destrinchar antes de perguntar; skill `escola-conteudo-e-perguntas`): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com gabarito e erro típico: 9.1 15 perguntas, 9.2 14, 9.3 14, 9.4 14) e a seção "Para aprofundar" (9.1 A1–A4, 9.2 A1–A4, 9.3 A1–A4, 9.4 A1–A3). Lacunas de "como fazer" fechadas: medir os números de entrega (9.1), migração que trava a tabela, que o exercício da 9.2 pedia sem ensinar, achar pontos quentes e criar costuras (9.3), montar a verificação de fronteiras, que o exercício da 9.4 pedia sem ensinar, e escalar por papel (9.4). Testes da aula com ponteiro em cada pergunta; em cada aula, uma pergunta de memória trocada por uma de decidir ou interpretar. Narração sem mudança nas quatro aulas; objetivos das aulas sem mudança.
- 2026-12-15 (decisão do dono): o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada **"Aprofundando"** em cada aula (partes A1, A2… com TELA e NARRAÇÃO, antes de "Da prática"); não existe mais teto de 6 min por aula; nada de produção de mídia nesta fase (só esqueleto e conteúdo). Durações novas na tabela e na ficha.
- 2026-12-15: **ordem da aula: Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3). Em cada aula, a seção "Com a IA" passou a duas partes com TELA + NARRAÇÃO: **IA1, o básico com a IA** (o pedido na tela, a resposta da IA e o que conferir contra a aula) e **IA2, aprofundando com a IA** (partes do Aprofundando aplicadas com a IA, com os erros típicos de antes mantidos e um novo por aula). Exemplo de assistente: Claude Code; a IA executa, o aluno julga. Nenhuma parte A usava algo que só o Com a IA antigo apresentava. Cada banco ganhou uma pergunta de interpretar a saída da IA (→ §n, IA2). Narração total 6.860 → 7.408 palavras (≈ 39,2 → ≈ 42,3 min).

## Peças novas propostas

Nenhuma. O módulo usa **Servidor (API)** (o monólito com compartimentos, os serviços
separados, a camada de estrangulamento), **Banco de dados** (inteiro ou dividido em esquemas
coloridos por módulo), **Fila** e **Cliente**.

Elementos de cena que **não** são peças: o quadro de luz (9.1), os foguetes genéricos sem
marca e as dezesseis caixinhas de bit (9.2, P6), as ferramentas de pagar dívida (9.3), o mapa
com dois caminhos e o portão de importações (9.4). O "compartimento de módulo" dentro do
Servidor (API) agora é a variante **Monólito modular** do Servidor (API), registrada na
linha de design v1.5 (compartimentos com uma linha de cerca; estreia na 9.4).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 9.1 | sistema interno de comissões que ninguém quer tocar | sim | os três pilares e os quatro sintomas com casos de desconto, frete e impostos |
| 9.2 | app antigo no celular × API nova · Ariane 5 (1996) | real | versões que convivem; o componente reaproveitado que recebeu uma faixa de entrada nova |
| 9.3 | sistema central de um banco × app novo | real | o legado que fatura; estrangulamento por uma API na frente do sistema central |
| 9.4 | Shopify · Netflix · Prime Video | real | monólito modular em escala; microsserviços com centenas de times; granularidade errada num componente |

Nenhuma marca, logo ou tela real é desenhada: os apps e o foguete aparecem só na narração, e a TELA usa formas genéricas.

## Fontes do especialista (E1)

Vídeos usados no módulo (crédito só nas fichas, nunca narrado nem citado):
`E1:V46` (9.1, 9.3, 9.4) · `E1:V45` (9.1) · `E1:V30` (9.2, 9.3) · `E1:V24` (9.3) · `E1:V44` (9.4) · `E1:V21` (9.4) · `E1:V26` (9.4).
O mapa também aponta `E1:V34` (PRAZO) e `E1:V36` (COLAPSO) para a 9.3; não foram usados nesta versão, porque a aula ficou no ponto sem eles.
