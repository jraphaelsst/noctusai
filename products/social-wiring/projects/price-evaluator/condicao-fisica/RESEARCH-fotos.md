# Pesquisa R7: protocolo fotográfico padronizado (captação, antes e depois)

**Escopo:** só o requisito R7 do BRIEF-avaliacao-tecnica.md. Classes, Ross-Heidecke e métricas de concordância ficam com outros agentes.
**Data de leitura de todas as fontes:** 2026-12-09.
**Legenda de status:** `verified` = lido na fonte (texto extraído do PDF ou da página) · `paraphrase` = lido via WebFetch, cuja saída é paráfrase de um modelo · `unverified` = só visto em snippet de busca, sem confirmação · `unreachable` = norma paga ou site que recusa acesso · `house-proposal` = proposta da casa, sem norma por trás.

---

## 0. Resposta curta e confiança

1. **Nenhuma norma brasileira acessível define um protocolo de fotos tomada a tomada** (posição, altura, lente) para vistoria de imóvel. O que as normas acessíveis dizem é mais básico: a anomalia descrita **deve ter foto** que a explique (IBAPE Nacional 2025, Nota 1 do item 5.9), e croqui com a posição de fotos e patologias aparece na prática de vistoria cautelar do IBAPE-MG. O texto da NBR 16747 e da NBR 13752 é pago e eu não li (`unreachable`). Confiança **alta** de que a lacuna existe; **média** de que as normas pagas não tragam mais detalhe.
2. **A lista mínima de fotos** com melhor fonte primária é a do Fannie Mae/Freddie Mac: frente, fundos e rua; todas as cozinhas; todos os banheiros; áreas principais (sala, todos os quartos etc.); exemplos de deterioração física; reformas recentes; e defeitos com foto, registrados como dado discreto (local, descrição, afeta a estrutura sim/não, ação recomendada). Isso vira a base do shot list. Confiança **alta** (`verified`).
3. **A tríade para fotografar defeitos** (geral, médio com ponto de referência fixo, close-up perpendicular com escala no mesmo plano, primeiro sem a escala e depois com ela) vem do OSAC/NIST *Standard Guide for Crime Scene Photography* (2020), adaptada para patologia predial. Confiança **alta** sobre o texto; a adaptação a imóveis é proposta da casa.
4. **A re-fotografia comparável** vem do USDA Forest Service (Hall, PNW-GTR-526, 2002): o critério essencial é a **mesma distância** da câmera ao ponto fotografado, os dois pontos ficam marcados de forma permanente, leva-se a foto original a campo e refaz-se a partir dela, nunca de uma foto intermediária, e coloca-se uma placa de identificação no quadro. Em celular, a "marca permanente" vira **código de posição no croqui + sobreposição fantasma da foto anterior**. Confiança **média-alta**: o método é de monitoramento ambiental, transposto por analogia.
5. **Integridade da prova:** pelo CPC art. 422, foto digital prova o que mostra até ser impugnada; se impugnada, exige-se autenticação eletrônica ou, não sendo possível, perícia. O art. 384 prevê a ata notarial, que pode conter arquivos de imagem. Pelo art. 10 §2º da MP 2.200-2, outros meios de comprovar autoria e integridade valem se as partes os aceitarem. Por isso a proposta é: hash SHA-256 no upload, original intocado, EXIF preservado e **cláusula no contrato de captação/intermediação aceitando o registro do app**. **Um advogado precisa confirmar** (ver §4).

---

## 1. O que dizem as fontes oficiais e normativas

| # | Fonte | Camada | URL | Status | Regra concreta extraída |
|---|---|---|---|---|---|
| F1 | IBAPE Nacional, **Norma de Inspeção Predial**, 30/06/2025, item 5.9 (conteúdo mínimo do laudo), Nota 1 | T2 (norma de entidade técnica) | https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2025/06/norma-de-inspecao-predial-ibape-2025-1.pdf | verified (texto extraído do PDF) | Literal: "no item (h) do laudo sobre as descrições das anomalias, falhas de uso, operações e manutenção e irregularidades com documentações, **deverão constar fotografias e imagens que elucidem os fatos apresentados**." O item (c) exige "Datas das vistorias e composição das equipes participantes" e o item (g) a "Lista dos sistemas, elementos, componentes construtivos e equipamentos inspecionados e não inspecionados". |
| F1b | Mesma norma, item 4 | T2 | (mesma URL) | verified | Literal: "Inspeção Predial não deve ser aplicada em vistorias de recebimento e entrega de obras, como também não se presta para a constatação e apuração de nexo causal de vícios construtivos. Para tanto, deve-se aplicar a ABNT NBR 13752 e não a Norma de Inspeção Predial do IBAPE, do IBAPE/SP e a ABNT NBR 16747." Além disso, a vistoria é "predominantemente sensorial" e não envolve ensaios (item 5.3). **Consequência:** o registro do corretor não é inspeção predial nem perícia; ele toma emprestado o método de registro, mas não deve se chamar "laudo". |
| F2 | **ABNT NBR 16747:2020**, Inspeção predial | T1 | https://www.abntcatalogo.com.br (catálogo, pago) | **unreachable** | Não li a cláusula sobre registro fotográfico. Os TCCs abertos só dizem que os laudos conformes trazem "relatório fotográfico" e não reproduzem a cláusula (ex.: de Paula et al., IBAPE: https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2021/11/42-A-INSPE%c3%87%c3%83O-PREDIAL-CONFORME-A-ABNT-NBR-167472020-E-SUA-IMPORT%c3%82NCIA-NA-PREVEN%c3%87%c3%83O-DE-ACIDENTES.pdf, T3, verified: o texto descreve um estudo de caso com "registros fotográficos" e um "armazenamento do registro fotográfico comprobatório"). **Fallback:** F1, que é a norma irmã do IBAPE e cita a NBR 16747. **Pendência para o dono:** comprar a NBR 16747 e conferir o conteúdo mínimo do laudo. |
| F3 | **ABNT NBR 13752**, Perícias de engenharia na construção civil | T1 | catálogo ABNT (pago) | **unreachable** | Pela F1b, é a norma aplicável a recebimento/entrega e a nexo causal, ou seja, ao cenário "antes × depois". Não li. **Pendência:** comprar e conferir se traz regras de registro fotográfico. |
| F4 | IBAPE-MG, painel "Vistoria Cautelar de Vizinhança" (José Fidelis A. Sarno, set/2015) | T3 (apresentação técnica sobre a Norma de Vistoria Cautelar IBAPE-MG) | https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2015/11/Painel_VistoriaCautelar_IBAPEMG_JoseFidelis.pdf | verified (texto extraído) | Na vistoria de poucos imóveis, são "Fotografados todos os locais vistoriados (com ou sem anomalias)". Na vistoria em massa: "Fotos com identificação dos locais com patologias", "Danos, anomalias ou patologias construtivas encontradas são codificados", "Croqui com a identificação das fotos e das patologias mediante codificações". O manual de vistoria em massa traz "normas: acesso, fotos, croquis" e uma tabela de codificação de patologias. Anexos do relatório: "fotografias, croquis, ART". **É o precedente brasileiro mais próximo** de "equipe numerosa, com qualificação [...] distintos" produzindo resultado uniforme, exatamente o problema de vários corretores. A Norma IBAPE-SP de Vistoria de Vizinhança (2013) foi citada em snippet e não foi aberta (`unverified`). |
| F5 | **Lei 8.245/1991**, art. 22, V e art. 23, III | T1 | https://www.planalto.gov.br/ccivil_03/leis/l8245.htm | paraphrase/verified | Art. 22, V: o locador deve "fornecer ao locatário, caso este solicite, descrição minuciosa do estado do imóvel, quando de sua entrega, com expressa referência aos eventuais defeitos existentes". Art. 23, III: o locatário deve "restituir o imóvel, finda a locação, no estado em que o recebeu, salvo as deteriorações decorrentes do seu uso normal". **A lei não fala em foto nem em "laudo de vistoria".** A vistoria de entrada e saída com fotos é **prática de mercado** construída em cima desses dois artigos. A lição para nós: o "depois" só se compara se o "antes" for **minucioso e citar expressamente os defeitos**. (Locação está fora do escopo do produto; usamos só como precedente de método.) |
| F6 | Fannie Mae **Selling Guide B4-1.2-01**, Appraisal Report Forms and Exhibits (tópico datado de 03/09/2025) | T1 (guia oficial do GSE) | https://guide-selling.fanniemae.com/sel/b4-1.2-01/appraisal-report-forms-and-exhibits | paraphrase (WebFetch, com citações) | "Clear, descriptive color photographs showing the front, back, and a street scene of the subject property". Mínimo interno: "the kitchen; all bathrooms; main living areas of the property (such as living room, family room, dining room, all bedrooms, etc.); below-grade areas(s), including all finished and unfinished rooms; examples of physical deterioration, if present; and examples of recent updates, such as restoration, remodeling, and renovation, if present." Na atualização (1004D), no mínimo "a photograph of the front of the subject property". |
| F7 | Fannie Mae/Freddie Mac, **UAD 3.6 Job Aid, Photo and Image Requirements**, v1.0, 23/06/2026 | T1 | https://sf.freddiemac.com/docs/pdf/uad-photo-and-image-job-aid.pdf (a cópia da Fannie, https://singlefamily.fanniemae.com/media/document/pdf/uad-36-photo-and-image-requirements, deu 403) | verified (texto extraído) | Três classes de foto: **Required** ("If a required photo is missing, the report is considered incomplete"), **Conditionally Required** e **Optional**. Required: Dwelling Front, Dwelling Rear, Property Access (Street Scene), All kitchens, All bathrooms, Main living areas. Condicionais: Below-grade, reformas recentes, View ("required of all views that impact value or marketability"), ADU, Outbuilding, Vehicle Storage, Amenity ("must be included in the specific instance"). Sketch ou planta é exigido quando declarado. DDD (Defects, Damages, Deficiencies) não é seção própria: cada um é associado à seção certa (Site, Dwelling Exterior, Unit Interior, Outbuilding, Vehicle Storage, Amenities). "A caption may be provided". |
| F8 | Fannie Mae/Freddie Mac, **UAD Inspection and Reporting Tips for Appraisers**, v1.0, 21/10/2025 | T1 | https://sf.freddiemac.com/docs/pdf/uad-inspection-and-reporting-tips.pdf | verified (texto extraído) | "Defects, Damages, and Deficiencies are captured as discrete data [...] **including photos of physical defects**". Campos de cada DDD: "Feature \| Location \| Description \| Affects Soundness or Structural Integrity (Yes/No) \| Recommended Action (Completion, Inspection, Repair, None)". **Esse é o modelo de dado para a nossa "foto de defeito".** |
| F9 | ANSI Z765 e RICS | — | — | não pesquisado a fundo | Não encontrei regra de foto em fonte aberta dentro do tempo disponível. A Z765 trata de medição de área, então provavelmente é irrelevante para fotos (`unverified`). |

## 2. Técnica de documentação de defeitos (sub-questão 2)

| # | Fonte | Camada | URL | Status | Regras |
|---|---|---|---|---|---|
| F10 | OSAC (NIST), **Standard Guide for Crime Scene Photography**, Version 1.0, jun/2020 (OSAC Proposed Standard) | T2 (consenso técnico federal; é *proposed*, não norma SDO) | https://www.nist.gov/document/standard-guide-crime-scene-photography | verified (texto extraído) | **9.2** A primeira imagem é um identificador com organização, número do caso, nome do fotógrafo, local e data ("a photograph of any document containing the above information satisfies this requirement"). **9.3** Overall: endereço, fachada, "all rooms of interest and transitions to and from rooms"; fotos "as-is" antes de colocar marcadores ou escalas. **9.4** Mid-range: mostra a relação espacial, "frame the location of the evidence with a known landmark (i.e., fixed object...)", com assunto e referências "at an equal distance from the camera to avoid or minimize [...] perspective distortion". **9.5** Close-up: "should fill the frame"; com escala "anytime the relative size of an item is in question", mas "a photograph is first captured without the scale"; "Avoid or minimize obscuring portions of the subject with the scale". **9.6** (qualidade de exame): "Place the camera lens perpendicular to the subject"; "highest resolution and least compression"; "native ISO"; escala "(millimeters recommended), traceable to a known standard"; "The entire scale shall be on the same plane as the subject"; "The length of the scale should be oriented along the length of the photograph". **7.1** "Original [...] images should not be deleted by the operator. All photographs, including poor quality images [...] should remain part of the case file", inclusive as de celular (7.2). **8.3** backup. |
| F11 | Patologia predial no Brasil (fissurômetro, mapa de danos) | T3 | só snippets (UEMASUL, UnB 2018, CIC-AR) | **unverified** (não abertos) | Os snippets indicam que o mapa de danos é um "documento gráfico-fotográfico" e que falta padronizar a representação, e que a medição de fissura com fissurômetro está associada ao registro fotográfico. **Não achei, em fonte aberta, regra brasileira sobre a posição da régua ou a perpendicularidade da foto.** Fallback: F10. |

## 3. Re-fotografia (antes e depois, sub-questão 3)

| # | Fonte | Camada | URL | Status | Regras |
|---|---|---|---|---|---|
| F12 | Hall, F. C., **Photo Point Monitoring Handbook, Part A: Field Procedures**, USDA Forest Service PNW-GTR-526, mar/2002 (cópia hospedada pelo California Water Boards; a URL fs.usda.gov deu 403) | T1 (publicação técnica oficial de agência federal) | https://www.waterboards.ca.gov/water_issues/programs/swamp/docs/cwt/guidance/4214a.pdf | verified (texto extraído) | "There is one essential criteria if repeat photography is used to document change. **Distance from camera to photo point must remain the same** [...]. For this reason, both the camera location and photo point require permanent markers." "Camera format also may change, such as first pictures with a 50mm lens and next pictures with a 35mm lens, but distance must remain the same." A cartela de campo carrega as fotos originais: "a copy of the original photograph is very important. **Rephotograph from the original and not from any misoriented intervening views.**" Reorientação exata: "uses the '1M' of the meter board as the photographic center". Equipamento: "Compass and 100-foot (30-m) measuring tape", "Previous photographs for orientation of the camera". "once the distance is established, it must remain fixed." *(Nota: o snippet de busca atribuía a Hall uma frase sobre a dificuldade com lente zoom; não a encontrei no texto lido, portanto fica `unverified`.)* |
| F13 | USDA Forest Service RSAC, **Photo Point Monitoring** (A Weed Manager's Guide to Remote Sensing and GIS), sem data visível, cita Hall 2001/2002 | T1/T2 | https://www.deq.nd.gov/publications/WQ/3_WM/NPS/SWCBinder/Riparian/Photopoint_monitoringUSFS.pdf | verified (texto extraído) | Repetição "from the same location and with the same field of view as the original photo". "Measure the distance and direction from camera points to photo points." Usar uma cartela de identificação no quadro, com local, ponto, ponto de câmera e data. "original and repeat photographs be taken using a tripod at a designated height. For repeat photography, point the camera toward the photo point and **compare the view through the camera to a copy of the original photograph. Adjust the camera until the view through the camera is the same as the original**." "Repeat photographs should be taken using the same format camera [...]. If a different format camera is used, adjustments must be made to ensure that the view [...] matches the original". "If a particular photo point is photographed from more than one camera point, the distance [...] must be the same." Manter backup em local separado. |
| F14 | Re-fotografia com sobreposição ou guia de AR em câmera de mão | T4 (patente) e T3 (guia UCT) | USPTO 8803992 (snippet); https://ibali.uct.ac.za/s/rephotosa/page/repeat-guidelines (conexão recusada) | **unverified** | O snippet da patente diz que "it is not easy to take pictures of an object twice from the same camera angle when using a handheld camera" e descreve guia em tempo real. **Não achei protocolo publicado com tolerância numérica de alinhamento**: a tolerância da §5.7 é proposta da casa. |

## 4. Metadados e integridade da prova (sub-questão 4, curta)

| # | Fonte | Camada | URL | Status | Regra |
|---|---|---|---|---|---|
| F15 | **CPC (Lei 13.105/2015), art. 422** | T1 | https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13105.htm | paraphrase (WebFetch com citações) | Caput: reprodução fotográfica "tem aptidão para fazer prova dos fatos ou das coisas representadas" se a conformidade não for impugnada. §1º: "As fotografias digitais e as extraídas da rede mundial de computadores fazem prova das imagens que reproduzem"; impugnadas, exige-se "autenticação eletrônica" ou, não sendo possível, perícia. |
| F16 | **CPC, art. 384** | T1 | (mesma URL) | paraphrase | Ata notarial atesta "a existência e o modo de existir de algum fato"; parágrafo único: "Dados representados por imagem ou som gravados em arquivos eletrônicos poderão constar da ata notarial." |
| F17 | **MP 2.200-2/2001, art. 10** | T1 | https://www.planalto.gov.br/ccivil_03/mpv/antigas_2001/2200-2.htm | paraphrase | §1º: documentos com certificação ICP-Brasil presumem-se verdadeiros quanto aos signatários. §2º: outro meio de comprovar "autoria e integridade" é válido "desde que admitido pelas partes como válido ou aceito pela pessoa a quem for oposto o documento". |
| F18 | Comentário sobre ata notarial como faculdade (julgado resumido) | T3/T4 | https://juris.damasio.com.br/jurisprudencia/julgado/911/condenacao-por-danos-morais-fundamentada-em-capturas-de-tela-print-screen-de-aplicativo-de-mensagens | **unverified** (só snippet) | Segundo o snippet, a falta de ata notarial não torna o print inadmissível. Não abri a página. |

**O que o advogado precisa confirmar** (pendência D2):
(a) se hash SHA-256 com carimbo de tempo do servidor e EXIF original bastam como "autenticação eletrônica" do art. 422 §1º, ou se é preciso carimbo de tempo ICP-Brasil;
(b) a redação da cláusula de aceite (MP 2.200-2 art. 10 §2º) no contrato de intermediação e no termo de entrega das chaves;
(c) a base legal LGPD e o aviso ao proprietário e ao ocupante, porque as fotos internas podem mostrar pessoas, documentos e objetos pessoais, e o GPS é dado de localização;
(d) quando vale lavrar ata notarial (casos de alto valor ou litígio provável).

---

## 5. Protocolo recomendado (house-proposal ancorada nas fontes)

Na coluna "Base", F# indica fonte e **HP** indica proposta da casa.

### 5.1 Princípios
| Regra | Base |
|---|---|
| Uma foto por item do checklist marcado como "crítico"; anomalia sem foto não entra na nota. | F1 Nota 1, F8 |
| Toda foto pertence a uma **posição codificada** do croqui do imóvel; o "depois" refaz as mesmas posições. | F4 (croqui com códigos), F12, F13 |
| Nada se apaga: foto ruim fica arquivada e marcada como rejeitada, e a nova entra como substituta. | F10 §7.1 |
| O registro do corretor chama-se "**Registro Fotográfico de Condição**", nunca "laudo", "inspeção predial" ou "perícia". | F1b |

### 5.2 Requisitos mínimos do aparelho e configuração (HP, com âncora em F10 §9.6)
- Câmera principal **1x**. **Proibido zoom digital, lente ultra-wide (0,5x) e lente tele** no shot list; o app trava a lente principal. Motivo: manter o mesmo campo de visão no antes e no depois (F13, "same format camera").
- **Desligar** filtros, modo retrato, "embelezamento", correção de distorção opcional e moldura. HDR automático do sistema é tolerado, porque não dá para desligar em todos os aparelhos; filtros e edição não são.
- Resolução ≥ 12 MP; formato de maior qualidade (HEIC/JPEG original, sem recompressão no upload; F10 §9.6.4). O app guarda o original e gera a miniatura à parte.
- Grade 3×3 e **nível** (horizonte) ligados. Orientação: **paisagem** para ambientes e fachadas; retrato só para elementos verticais (porta, coluna, quadro elétrico).
- Data e hora automáticas e GPS ligado. Aparelho sem giroscópio ou acelerômetro não passa (o app precisa deles para o nível e o registro de pose).
- **Captura só pelo app** (câmera interna). Foto importada da galeria é aceita só como "complementar", sem valor para a nota.

### 5.3 Abertura da sessão (F10 §9.2, F13 cartela)
1. Foto 000 = **cartela de identificação**: código do imóvel, data, nome do corretor, tipo de sessão (CAPTACAO / ENTREGA / PRE_REFORMA / POS_REFORMA). Na prática o app pode gerar a cartela na tela e fotografá-la, ou carimbá-la em metadado.
2. Foto 001 = fachada com o número da casa ou do lote visível (F6, F10 §9.3.2).
3. Corretor desenha ou confirma o **croqui** com os ambientes; o app sugere as posições-padrão por ambiente (§5.4).

### 5.4 Shot list obrigatório (F6/F7 como base, ampliado pela casa para o checklist)
Código de posição = `AMB-NN-P#`, onde AMB é o ambiente, NN o número dele e P# a posição.

| Grupo | Tomadas obrigatórias | Base |
|---|---|---|
| **EXT** Fachada | P1 frente (eixo da fachada, de onde se vê a fachada inteira); P2 fundos; P3 cena da rua (da calçada, olhando ao longo da rua, nos dois sentidos se possível) | F6, F7 (Front, Rear, Street Scene) |
| EXT Laterais / cobertura visível | P4/P5 laterais; P6 cobertura (só o que se vê do chão: telhado, calha, rufos) | HP (F10 overall) |
| **SIT** Terreno/área externa | muros e divisas, piscina, área gourmet, garagem/vagas, jardim: 1 foto overall de cada um que existir | F7 (Amenity, Vehicle Storage, Outbuilding = foto da instância) |
| **Cada ambiente interno** (sala, cozinha, banheiros, quartos, serviço, escritório) | **P1 = do vão da porta de entrada, olhando para o canto oposto** (diagonal maior); **P2 = do canto oposto, olhando de volta para a porta**. Duas fotos cobrem as 4 paredes, o piso e boa parte do teto. | F6/F7 exigem todas as cozinhas, todos os banheiros e as áreas principais; regra das 2 diagonais = HP |
| Cozinha e banheiros (extra) | P3 bancada e cuba com o registro/torneira; P4 box/chuveiro (banho); P5 abaixo da pia, com a porta aberta (umidade) | HP (itens críticos de conservação) |
| **SIS** Sistemas | quadro elétrico aberto (disjuntores visíveis); aquecedor/boiler; caixa d'água (se acessível sem risco); hidrômetro; esquadria mais exposta à chuva | HP (sustenta itens do checklist R5) |
| Teto / forro | 1 foto de teto em cada ambiente molhado (banho, cozinha, serviço) e em qualquer ambiente com mancha | HP |
| Vista | se a vista afeta valor: 1 foto da janela principal | F7 (View) |
| Reformas recentes | 1 foto de cada elemento reformado e declarado | F6, F7 |

Estimativa (HP): casa média com 8 a 10 ambientes dá cerca de 30 a 40 tomadas-base mais os defeitos, cerca de 10 a 12 minutos. Cabe no orçamento de ≤ 15 min da §6 do brief se a visita já percorre os ambientes; **testar no piloto**.

### 5.5 Enquadramento repetível de ambiente (HP, ancorado em F12/F13)
- **Altura da câmera: 1,50 m do piso** (na altura do peito; um corretor de qualquer estatura alcança). O app mostra a altura estimada pelo barômetro ou ARKit/ARCore quando disponível e, nos outros casos, pede "celular na altura do peito".
- **Câmera nivelada** (inclinação ≤ ±3° no nível do app) e vertical das paredes paralela às bordas da foto. O app bloqueia o disparo fora do nível.
- **Posição no chão:** ficar **encostado no batente/parede** (P1 na soleira, P2 no canto). Isso é o "marcador permanente" de Hall, porque a distância fica fixa pelo próprio ambiente (F12: a distância é o critério essencial).
- Luz: acender **todas as luzes** do ambiente e abrir cortinas e persianas. Registrar no metadado o horário e se as luzes estavam acesas. Flash **desligado** nas fotos de ambiente e permitido no close-up de defeito em canto escuro.
- Sem pessoas no quadro; objetos pessoais e documentos ficam fora (LGPD, HP).

### 5.6 Foto de defeito: tríade obrigatória (F10 §9.3–9.6 + F8)
Para cada item do checklist marcado como anomalia:
1. **D1 geral**: o defeito no contexto do ambiente, com um elemento fixo como referência (porta, janela, tomada). Pode ser a P1/P2 do ambiente com o defeito marcado na tela (F10 §9.4.2).
2. **D2 médio**: cerca de 1 a 1,5 m, defeito ao centro, mais um ponto fixo no quadro (F10 §9.4).
3. **D3 close-up**: câmera **perpendicular** à superfície, o defeito preenchendo o quadro; **primeiro sem escala, depois com escala** (F10 §9.5.3, §9.6.10).
   - Escala: régua ou **cartão-escala da casa** em milímetros, **no mesmo plano** do defeito, **ao lado e sem cobrir** (F10 §9.5.4, §9.6.10.3), alinhada ao comprimento maior da foto (§9.6.10.5). Fissura: régua ao longo dela e, se houver, cartão fissurômetro (comparador de abertura) na abertura máxima (HP; F11 unverified).
   - Sugestão HP: um **cartão-escala padronizado da One** (régua em mm, cartela de cinza e comparador de fissuras de 0,1 a 2 mm), igual para todos os corretores. Isso padroniza escala e cor ao mesmo tempo.
4. **Dado estruturado** (F8): `sistema`, `local` (código da posição), `descrição` (lista fechada do checklist), `afeta_estrutura` (sim/não), `ação_recomendada` (nenhuma / reparo / inspeção por profissional). A dimensão lida na escala vai como número, quando aplicável.

### 5.7 Re-fotografia (antes e depois)
| Passo | Base |
|---|---|
| O app abre a sessão "depois" **listando as posições da sessão-mãe** (mesmo croqui, mesmos códigos). Posições novas são permitidas e marcadas como "sem par". | F12 (cartela com as originais) |
| Em cada posição, a câmera mostra a **foto original em sobreposição semitransparente** (ghost, cerca de 40% de opacidade) e o corretor alinha as bordas fixas (cantos, batentes, janelas). | F13 ("compare the view through the camera to a copy of the original photograph. Adjust the camera until [...] the same") |
| Mesma lente (1x principal), mesma altura e mesmo ponto no chão (soleira ou canto). | F12 (mesma distância), F13 (mesmo formato e altura) |
| **Sempre alinhar contra a foto ORIGINAL** da primeira sessão, nunca contra a foto intermediária. | F12 literal |
| **Tolerância de aceite (HP, calibrar no piloto):** diferença de rumo da bússola ≤ 10°, inclinação ≤ 3°, e sobreposição de pontos-chave (feature matching no servidor) ≥ 60% da área. Abaixo disso, o app pede para refazer. Rumo e inclinação vêm dos sensores do aparelho e ficam salvos na foto original. | HP, sem fonte com tolerância numérica (F14) |
| Defeitos do "antes": refazer a **tríade completa**, inclusive a D3 com escala, na mesma posição. O app mostra a D3 antiga em sobreposição. | F10 + F12 |
| Saída: um **par lado a lado** por posição e a lista de itens do checklist que mudaram de estado. | HP |
| Horário: preferir o mesmo período do dia da sessão original (luz natural parecida); registrar a diferença. | HP (F12 trata estação e época só de forma geral) |

### 5.8 Nomenclatura (HP)
`{imovel_id}_{AAAAMMDD}_{sessao}_{AMB}-{NN}-{P#}[_D{n}{1|2|3}[s]]_{seq}.heic`
Exemplo: `IM2041_20261209_CAPTACAO_BAN-02-P1_D1-3s_0047.heic` = imóvel IM2041, 09/12/2026, captação, banheiro 2, posição 1, defeito 1, close-up com escala, foto 47 da sessão. Códigos de ambiente fechados: EXT, SIT, SAL, COZ, BAN, QUA, SER, ESC, GAR, PIS, GOU, SIS. **O nome é derivado pelo app, nunca digitado.**

### 5.9 Metadados que o app captura (HP; integridade ancorada em F15–F17)
| Campo | Origem |
|---|---|
| EXIF original completo (DateTimeOriginal, modelo do aparelho, lente/focal equivalente, exposição, GPS) | arquivo intocado (F10 §7, §9.6.4) |
| Carimbo de tempo do **servidor** no recebimento + diferença para o relógio do aparelho | HP |
| GPS do aparelho + precisão (m); alerta se > 50 m do endereço do imóvel | HP |
| Rumo da bússola, inclinação (pitch/roll), altura estimada | HP (sensores) |
| Autor = usuário logado (corretor), id do aparelho | HP |
| **SHA-256 do arquivo original** calculado no aparelho antes do envio e recalculado no servidor; os dois têm que bater | HP, para a "autenticação eletrônica" do art. 422 §1º (advogado confirma) |
| Código de posição, sessão, sessão-mãe (no "depois"), item do checklist vinculado | HP |
| Log imutável de eventos (capturada, enviada, rejeitada, substituída), alinhado à arquitetura EOA da casa | HP |

Armazenamento: o original fica imutável (bucket privado, sem sobrescrita), mais uma cópia de backup em outro local (F10 §8.3, F13).

### 5.10 QA: rejeições automáticas e manuais (HP)
| Regra | Ação |
|---|---|
| Desfocada (variância do Laplaciano abaixo do limiar, a calibrar) | rejeita e pede para refazer |
| Escura (luminância média baixa ou histograma cortado) | rejeita e sugere acender as luzes |
| Fora do nível (> 3°) | bloqueia o disparo |
| Lente ≠ principal 1x ou zoom digital (EXIF focal/digital zoom ratio) | rejeita |
| D3 sem a variante com escala | item fica incompleto e não entra na nota |
| Posição obrigatória do shot list faltando | sessão incompleta, sem nota (como no F7: "report is considered incomplete") |
| GPS fora do raio, horário divergente do servidor, EXIF ausente (foto editada ou importada) | marca "integridade baixa" e exige revisão humana |
| Pessoas ou documentos identificáveis no quadro | revisão manual e desfoque na **cópia** de exibição (o original fica restrito) |
| "Depois" abaixo da tolerância de alinhamento | pede para refazer; depois de 2 tentativas, aceita com o selo "alinhamento fraco" |

### 5.11 Treino e verificação de consistência entre corretores (HP)
Montar um imóvel-gabarito: 2 ou 3 corretores fotografam a mesma casa, comparam a cobertura por posição e o alinhamento das P1/P2 e verificam se cada item crítico tem foto. A concordância nas **classes** fica com o agente de métricas (R4); aqui mede-se só **cobertura** (% de posições obrigatórias com foto aprovada, meta HP ≥ 95%) e **repetibilidade** (alinhamento entre corretores na mesma posição dentro da tolerância da §5.7).

---

## 5A. Como ensinar (R8): proposta da casa, ancorada nas fontes da §1–§4

Toda esta seção é **house-proposal**. A fonte de cada regra aparece entre parênteses; nenhuma fonte lida traz um currículo de treino para corretores.

### 5A.1 As 7 regras que o iniciante precisa dominar
1. **Só a lente 1x, nunca zoom.** Para mudar o enquadramento, o corretor se move; o zoom do celular não entra. (F13: mesmo formato e mesmo campo de visão)
2. **Cada foto tem um lugar no croqui.** Fotografar a partir da posição marcada (P1 encostado no batente da porta, P2 no canto oposto) e nunca "de onde ficou bonito". (F4, F12: marcadores fixos e distância fixa)
3. **Celular na altura do peito, em pé e nivelado.** Paisagem, linhas das paredes retas, nível do app no verde. (F12/F13: altura designada)
4. **Acender tudo e abrir tudo antes de fotografar.** Todas as luzes, cortinas e persianas; sem flash no ambiente. (HP; F10 §9.6 qualidade)
5. **Defeito são três fotos: longe, perto e colado, e no colado vai uma sem e outra com a régua.** Na colada, câmera de frente para a superfície e régua ao lado do defeito, no mesmo plano, sem cobri-lo. (F10 §9.3–9.6)
6. **Não se apaga nada e não se edita nada.** Nada de filtro, corte ou foto importada da galeria; quando a foto sai ruim, tira-se outra e a ruim fica no arquivo. (F10 §7.1; F15 art. 422)
7. **No "depois", alinhar a foto fantasma da ORIGINAL antes de disparar.** Encaixar cantos, batentes e janelas; nunca alinhar pela foto intermediária. (F12, F13)

### 5A.2 Erros típicos e como o revisor percebe cada um
| Erro | Como o revisor (ou o app) detecta |
|---|---|
| Usou 0,5x (grande-angular) ou zoom digital | EXIF com focal equivalente diferente da principal ou DigitalZoomRatio > 1; na imagem, paredes curvas nas bordas |
| Fotografou de um lugar qualquer, sem usar a posição do croqui | a P1 não mostra o batente nem a soleira na borda; o rumo da bússola diverge do padrão do ambiente; o par antes/depois não alinha |
| Câmera inclinada para cima ou para baixo (paredes "caindo") | verticais convergentes; pitch > 3° no metadado |
| Ambiente escuro, luz apagada ou contra a janela | histograma escuro ou estourado na janela; flag de luminância |
| Foto tremida | flag de desfoque (variância do Laplaciano); texto e rejuntes borrados no zoom |
| Defeito só com a foto de perto, sem contexto | tríade incompleta: falta D1 ou D2; não dá para saber em que parede fica |
| Close-up em ângulo ou régua fora do plano/cobrindo o defeito | régua em trapézio ou desfocada; parte da fissura escondida |
| Faltou a versão sem escala, ou só existe a sem escala | o app acusa D3 sem o par `s` / sem escala |
| Ambiente esquecido (ex.: 2º banheiro, área de serviço) | posição obrigatória vazia no croqui; sessão incompleta |
| Foto editada, importada ou reenviada por WhatsApp | EXIF ausente ou recomprimido; hash diferente; GPS ou horário fora do raio |
| Pessoa, documento ou foto de família no quadro | revisão manual (LGPD) |
| No "depois", alinhou pela foto intermediária ou não alinhou | sobreposição de pontos-chave < limiar contra a ORIGINAL; deriva acumulada entre sessões |

### 5A.3 Exercício prático (cerca de 40 min, numa sala de verdade)
1. **Briefing (5 min):** as 7 regras, mais o cartão-escala na mão.
2. **Rodada A, o "antes" (10 min):** cada aluno fotografa o mesmo cômodo pelo app: P1, P2, P3 e um "defeito" plantado pelo instrutor (fita adesiva simulando uma fissura de comprimento conhecido), com a tríade completa.
3. **Mudança (5 min):** o instrutor muda 2 ou 3 coisas (move um objeto, cola uma segunda "fissura", apaga uma luz) e os alunos saem da sala.
4. **Rodada B, o "depois" (10 min):** cada aluno refaz as mesmas posições usando a sobreposição da **sua** foto da rodada A. Variante avançada: refazer a partir da foto de **outro** aluno, que testa a repetibilidade entre corretores.
5. **Correção (10 min), com critérios objetivos:**
   - cobertura: todas as posições e a tríade completa (meta 100%);
   - alinhamento: pares A/B dentro da tolerância da §5.7;
   - escala: a medida lida na D3 com régua bate com o comprimento real da fita (± 2 mm, HP);
   - detecção: o aluno encontrou as mudanças comparando os pares lado a lado;
   - zero rejeições por desfoque, escuridão ou lente.
6. **Aprovação (HP):** passar em todos os critérios em 2 cômodos diferentes. Quem não passar repete só o critério em que falhou.
7. **Reciclagem:** o revisor amostra 1 sessão real por corretor por mês. Os erros da tabela 5A.2 viram feedback individual e a taxa de rejeição por corretor vira métrica de acompanhamento.

## 6. Pendências e decisões em aberto (para D2)
1. **Comprar a NBR 16747:2020 e a NBR 13752** e conferir as cláusulas de registro fotográfico. Elas podem acrescentar requisitos. *Recomendação:* comprar antes de congelar o protocolo.
2. **Advogado:** validar a suficiência probatória (hash, EXIF, carimbo do servidor × carimbo de tempo ICP-Brasil), a cláusula de aceite das partes (MP 2.200-2 art. 10 §2º) no contrato de captação e no termo de entrega, LGPD (fotos internas e GPS) e o critério para ata notarial. *Recomendação:* hash e carimbo do servidor como padrão, ata notarial só por exceção.
3. **Cartão-escala padronizado da One** (régua em mm, cartela de cinza e comparador de fissuras): *recomendo sim*. Custo baixo, e resolve escala e cor ao mesmo tempo.
4. **Tolerâncias numéricas** (rumo 10°, nível 3°, sobreposição 60%, desfoque e luminância): são proposta da casa sem fonte. *Recomendação:* calibrar num piloto com 3 imóveis e 3 corretores antes de virar bloqueio rígido.
5. **Nome do produto:** "Registro Fotográfico de Condição", e não "laudo" nem "vistoria técnica", pela F1b e para não sugerir exercício de engenharia sem ART. *Recomendação:* adotar.

## 7. O que mudaria a resposta
- Se a NBR 16747 ou a NBR 13752 trouxerem uma regra explícita de registro fotográfico (quantidade, legenda, escala), ela **substitui** a proposta da casa no ponto correspondente.
- Se o advogado exigir carimbo de tempo ICP-Brasil, muda a §5.9 (custo por foto e integração).
- Se o piloto mostrar que a altura de 1,50 m e as 2 diagonais não sustentam os itens do checklist R5, o shot list ganha posições.

## 8. Checklist contra os critérios de aceite do brief (§6) que se aplicam ao R7
- [x] **Protocolo fotográfico executável por um corretor com celular, que produz fotos comparáveis antes/depois do mesmo ponto de vista:** §5.2 a §5.7. Celular com a lente 1x travada, posições codificadas no croqui, altura e nível fixos, sobreposição fantasma da foto original e tolerância de alinhamento. As tolerâncias ainda precisam de calibração em piloto.
- [~] **Rubric aplicável em ≤ 15 min, com fotos:** a estimativa de cerca de 10 a 12 min para 30 a 40 tomadas é proposta da casa, sem medição; validar no piloto (§5.4).
- [x] **Nenhuma etapa depende de julgamento livre** (na parte de foto): posições, enquadramento, nome do arquivo e rejeições são determinísticos e derivados pelo app; a tríade de defeito tem regra fechada.
- [~] **Fonte primária para cada regra:** a lista mínima (F6/F7/F8), a tríade (F10), a re-fotografia (F12/F13), a exigência de foto na anomalia (F1) e a base legal (F15–F17) têm fonte; NBR 16747 e NBR 13752 estão `unreachable`, com fallback e pendência de compra. Todos os números de tolerância são proposta da casa (marcados).
- [x] **Separação entre norma e proposta da casa:** coluna "Base" nas tabelas da §5.
- [x] **R8 (ensino):** §5A traz 7 regras, 12 erros típicos com o sinal de detecção de cada um, e um exercício "antes/depois" com critérios objetivos de aprovação. Tudo é proposta da casa.
- n/a: coeficientes, exemplo resolvido, métrica kappa e escala da migração 264 (cobertos por outros agentes).
