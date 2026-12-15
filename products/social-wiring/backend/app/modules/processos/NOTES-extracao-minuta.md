# Extração de documentos e minuta gerada no processo de venda — notas da fase 0 (2026-12-11)

Contexto: o Assistant conduz o `processo_venda` (stream `processo_venda/<id>`). A extração de documentos e o gerador de
contrato já existem no `card_hub` (card do atendimento). Estas notas registram como os dois se encaixam, sem reimplementar nada.

## 1. Processo x card_hub

- **Não há vínculo** entre um `processo_venda` e um atendimento / cliente / negociação do card_hub. O processo guarda:
  `imovel_codigo` (código Vista), a composição aceita (valor, sinal, entradas, FGTS, saldo por financiamento ou escritura,
  banco), modalidade, corretor, o comprador como texto livre (`comprador_texto_id`) e documentos por `parte`
  (`comprador` / `vendedor` / `imovel` / `venda`) com `categoria` (chaves de `documentos_etapas.catalogo()`).
- O card_hub guarda a qualificação das partes em `clientes` (colunas `nome_oficial`, `cpf`, `rg`, `estado_civil`,
  `endereco_*` ...), termos, intermediação, imobiliária, matrícula selecionada e certidões, tudo escopado por atendimento/contrato.

## 2. Extração (o que entra, o que sai, quem paga)

- Entrada: bytes + mimetype + `tipo_documento` + `titular` opcional. Fábrica: `card_hub.deps._build_identity_extractor(org_id, tipo)`
  → seed `make_identity_extractor(real=True, org_id=..., provider=resolve_vision_provider(org_id))`. O `org_id` chega até a entrada
  LLM do seed, que resolve a chave da org e registra o uso (`ai_usage`): **é o caminho de cobrança**, reaproveitado sem alteração.
- Saída: `IdentityFields` (valor + confiança + rótulo por campo, `error`, `tipo_provavel`, `roteamento.modelo_primario`).
  `identidade_extracao_service._valores_lidos(fields)` converte para as chaves das colunas de `clientes`; endereço vem em `fields.endereco`.
- `extrair_identidade(...)` do card não serve aqui: está presa a `cliente_documentos` / `clientes` (preenche colunas do cliente).

## 3. Gerador de contrato

- `contrato_gerador.carregar(client, org, cliente_id, contrato_id)` monta `DadosContrato` só a partir do card. As peças puras são
  reaproveitáveis: `derivar_switches` → `avaliar` (lista `faltando` em pt-BR) → `renderizar` → `lint`.
- Do processo saem: partes (comprador/vendedor com a qualificação confirmada), valor negociado, parcelas (sinal → `sinal`,
  entradas → `intermediaria`, saldo financiado → `financiamento` com FGTS, escritura → `saldo`), financiamento, imóvel por código.
- **Faltam no processo** (sem lugar hoje): matrícula selecionada e comarca, termos do negócio (posse, itens, ad corpus, ônus),
  intermediários/comissão, imobiliária signatária, testemunhas, favorecidos das parcelas, certidões das partes, cônjuge de parte casada,
  mais de um comprador/vendedor por lado.

## 4. Costura escolhida (a menor correta)

- **Extração:** ao confirmar um documento de categoria extraível (`identidade_*`, `cpf_*`, `certidao_estado_civil_*`,
  `comprovante_endereco_*`), roda em segundo plano o mesmo extrator do card sobre os bytes do mesmo bucket. O resultado vai para uma
  tabela do tenant (`processo_documento_extracoes`, tier org); o stream recebe só ids/enums
  (`documento_extracao_solicitada|concluida|falhou`). A equipe confirma ou corrige: `processo_dados_confirmados` (append-only,
  nunca sobrescreve a extração) + evento `dados_da_parte_confirmados` (nomes de campos, nunca valores).
- **Minuta:** `POST /{pid}/minuta/gerar` monta `DadosContrato` com o que o processo tem + os dados confirmados, roda
  `avaliar`; incompleto → 422 com a lista pt-BR do que falta, sem versão; pronto → `renderizar` + `lint`, grava as cláusulas
  como a próxima versão (`contrato_versao_gerada{origem: gerada}`), editável e aprovada como hoje.
- Matrícula (transcritor próprio) fica fora desta fatia.

## 5. Perguntas ao dono

1. Ligar o processo a um atendimento do card (e herdar termos/matrícula/imobiliária de lá) ou dar ao processo esses dados próprios?
   Até decidir, "Gerar minuta" responde com a lista do que falta.
2. Partes múltiplas e cônjuges: o processo tem um comprador e um vendedor por lado; a qualificação confirmada cobre uma pessoa por lado.

## Atualização 2026-12-12: o órgão de extração da seed

Cada leitura do processo passa pelo órgão `noctusai_lib.domain.document_extraction` (KB § PATTERNS/backend/document-extraction-organ.md):
`executar_sob_orcamento` com o orçamento mensal por imobiliária do produto (o mesmo do card_hub, `card_hub.extracao.orcamento`) e uma linha por
transição em `document_extraction_events` (alvo `processo_documentos`). Passar do limite do mês só avisa o dono: a leitura continua
(decisão do dono, 2026-12-14). Se o gasto do mês não puder ser conferido, não há leitura paga, a leitura fica `adiada` (`orcamento_esgotado`) e a
equipe pede de novo depois; não há varredura para os documentos do processo, inclusive os que ficaram `adiada` antes dessa decisão. O leitor continua o mesmo (`_build_identity_extractor`); não existe segundo mecanismo.
