# Extração de documentos e minuta gerada no processo de venda — notas da fase 0 (2026-12-11)

Contexto: o Assistant conduz o `processo_venda` (stream `processo_venda/<id>`). A extração de documentos e o gerador de
contrato já existem no `card_hub` (card do atendimento). Estas notas registram como os dois se encaixam, sem reimplementar nada.

## 1. Processo x card_hub

- Uma venda pode estar **ligada a um atendimento** do card_hub (§ 6, decisão do dono de 2026-12-14). O processo guarda:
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
- **O processo não guarda** (vem do atendimento ligado, § 6): matrícula selecionada e comarca, termos do negócio (posse, itens, ad corpus, ônus),
  intermediários/comissão, imobiliária signatária, testemunhas, favorecidos das parcelas, certidões das partes, cônjuge de parte casada,
  mais de um comprador/vendedor por lado.

## 4. Costura escolhida (a menor correta)

- **Extração:** ao confirmar um documento de categoria extraível (`identidade_*`, `cpf_*`, `certidao_estado_civil_*`,
  `comprovante_endereco_*`), roda em segundo plano o mesmo extrator do card sobre os bytes do mesmo bucket. O resultado vai para uma
  tabela do tenant (`processo_documento_extracoes`, tier org); o stream recebe só ids/enums
  (`documento_extracao_solicitada|concluida|falhou`). A equipe confirma ou corrige: `processo_dados_confirmados` (append-only,
  nunca sobrescreve a extração) + evento `dados_da_parte_confirmados` (nomes de campos, nunca valores).
- **Minuta:** `POST /{pid}/minuta/gerar` monta `DadosContrato` com o que o processo tem + os dados confirmados, roda
  `avaliar`; incompleto → 422 com as listas pt-BR do que falta (documentos e dados, § 7), sem versão; pronto → `renderizar` + `lint`, grava as cláusulas
  como a próxima versão (`contrato_versao_gerada{origem: gerada}`), editável e aprovada como hoje.
- Matrícula (transcritor próprio) fica fora desta fatia.

## 5. Perguntas ao dono

1. **Respondida em 2026-12-14:** a venda é ligada ao atendimento do card e lê de lá o que não tem (§ 6). Sem ligação, "Gerar minuta" continua
   respondendo com a lista do que falta.
2. Partes múltiplas e cônjuges: o processo tem um comprador e um vendedor por lado; a qualificação confirmada cobre uma pessoa por lado.
   Com o atendimento ligado, as demais pessoas do lado vêm do card.
3. Holerite, imposto de renda ou carteira de trabalho guardados no card valem como "Comprovante de renda do comprador"? Hoje não contam.
4. A linha "FGTS" das certidões do vendedor é obrigatória no checklist, mas a regra do contrato só a pede de empresas (§ 8). Ela deve ser opcional?

## 6. A venda ligada ao atendimento (2026-12-14)

- **É um fato da venda**, no stream dela: `atendimento_vinculado` e `vinculo_do_atendimento_corrigido` (`atendimento_id: null` tira a ligação),
  com `atendimento_id`, `contrato_id`, `como` (`automatico` | `escolha_da_equipe`), `anterior_atendimento_id` e quem fez. Só ids e enums. Nunca é
  recalculado numa leitura.
- **Sozinho, só quando há exatamente um**: entre os atendimentos abertos do lead do caso, o único que trata do imóvel da venda, no registro da
  proposta, quando o imóvel é vinculado ou quando a proposta é aceita. Nenhum ou vários: a equipe escolhe entre os candidatos (`GET /{pid}/atendimentos?q=`), também nas vendas
  antigas sem caso. Não há carga em massa.
- **Porta única**: `atendimentos.py` (`Atendimentos`: Fake + Supabase), sempre por org. De outra org e inexistente são a mesma resposta.
- **Precedência** (`minuta_atendimento.combinar`): a composição aceita é o preço e o pagamento; o que a equipe confirmou na venda vence nas partes;
  o card só completa. Valores diferentes nos dois lados aparecem em `diferencas`. Pessoa ou imóvel que não é o mesmo para a geração pelo nome.
- **Nada é copiado**: o card é lido na hora, pelo carregador dele (`contrato_gerador.carregar`), e validado pelo `avaliar` e pela conferência dele.

## 7. O contrato só existe com a documentação completa (2026-12-14)

- Regra: `documentos_etapas.faltando_para_gerar`, sobre o mesmo checklist, até a etapa `contrato`. Linha de arquivo exige arquivo confirmado: a marca
  "recebido" sem arquivo não basta. Opcionais, linhas de outra modalidade e "não se aplica" não travam. Nas outras etapas um documento que falta
  continua só avisando.
- Vale para os três jeitos de um contrato entrar: gerado (`minuta/gerar`), enviado como arquivo (`minuta/versoes`) e escrito do zero (a primeira
  `minuta_redigida`). Editar uma versão que já existe continua livre, e versões antigas continuam legíveis.
- **O que está no card conta.** `documentos_etapas.DO_CARD` é a única tabela tipo do card → linha do checklist; tipo fora dela não satisfaz nada.
  `documentos_card.py` aplica a tabela só às pessoas que assinam esta venda e ao imóvel dela: documento de outro cliente do card nunca é lido. Todas as
  pessoas do lado precisam do documento (`falta_de` diz de quem falta); certidão de casamento, pacto e comprovante de endereço valem para o casal.
  Certidão só conta com o arquivo no nosso armazenamento (link do emissor não conta).
- `GET /{pid}/documentos-do-atendimento` mostra as linhas que o card responde; fica fora da ficha para não deixá-la lenta.

## 8. Onde o checklist e a regra do contrato (`avaliar`) não dizem a mesma coisa

Os dois valem ao mesmo tempo; nenhum foi mudado. Casos em aberto, para o dono decidir:

- **FGTS:** o checklist exige `certidao_fgts_regularidade` de todo vendedor; o `avaliar` só a conhece para empresas, e opcional. Nenhuma pessoa do card
  consegue satisfazê-la: a equipe precisa enviar o arquivo ou marcar "não se aplica" em cada venda.
- **Só no `avaliar`:** certidões do comprador em permuta, de antigos donos e de empresas ligadas ao vendedor. Aparecem como dado que falta, não como
  linha do checklist.
- **Vendedor empresa:** não há linha do checklist ligada a documentos de empresa do card.

## Atualização 2026-12-12: o órgão de extração da seed

Cada leitura do processo passa pelo órgão `noctusai_lib.domain.document_extraction` (KB § PATTERNS/backend/document-extraction-organ.md):
`executar_sob_orcamento` com o orçamento mensal por imobiliária do produto (o mesmo do card_hub, `card_hub.extracao.orcamento`) e uma linha por
transição em `document_extraction_events` (alvo `processo_documentos`). Passar do limite do mês só avisa o dono: a leitura continua
(decisão do dono, 2026-12-14). Se o gasto do mês não puder ser conferido, não há leitura paga, a leitura fica `adiada` (`orcamento_esgotado`) e a
equipe pede de novo depois; não há varredura para os documentos do processo, inclusive os que ficaram `adiada` antes dessa decisão. O leitor continua o mesmo (`_build_identity_extractor`); não existe segundo mecanismo.
