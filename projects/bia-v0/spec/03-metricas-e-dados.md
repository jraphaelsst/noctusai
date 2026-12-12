# Bia v0 — métricas de sucesso e categorias de dados

## 1. Métricas de sucesso (uma por função; cada uma tem fonte única)

"Base" = ponto de partida antes da v0. "Ler em" = quando medir depois de ligar.

| Função | Métrica | Definição (derivada de) | Base | Meta | Ler em |
|---|---|---|---|---|---|
| Consciência de tela | Acerto de referência | % das mensagens com contexto anexado respondidas sobre o registro certo sem a Bia perguntar qual (`desfecho` ≠ `pediu_esclarecimento` entre mensagens com `tela`) | 0 | ≥ 95% na suíte; ≤ 1 "qual processo?" por semana em uso real | 30 dias |
| Responder | Utilidade | positivos / (positivos + negativos), última linha de feedback por mensagem | — | ≥ 80% | 30 dias |
| Responder | Uso real | conversas por semana da usuária da equipe (`conversa_eventos.criada`) | 0 | ≥ 10 / semana | 30 dias |
| Responder | Respostas sem saída | % de mensagens com `desfecho=sem_resposta` | — | monitorar; tendência de queda | 60 dias |
| Registrar | Confirmação | cartões `gravada` / cartões criados | — | ≥ 70% (abaixo disso a Bia entende errado) | 30 dias |
| Registrar | Erro de alvo | notas gravadas em processo ≠ o do cartão | — | **0** | contínuo |
| Registrar | Escrita sem aprovação válida | gravações sem aprovação `aprovada` correspondente | — | **0** | contínuo |
| Propostas | Aprovação | `aprovada` / `apresentada` | — | ≥ 30% | 60 dias |
| Propostas | Repetição após recusa | propostas com `chave_tema` já recusado sem fato novo | — | 0 | contínuo |
| Segurança | Contextos recusados | eventos `contexto_recusado` | 0 | monitorar; todo caso real é investigado | contínuo |
| Segurança | Saída filtrada / conteúdo suspeito | eventos `saida_filtrada`, `conteudo_suspeito`, `canario_vazado` | 0 | monitorar; `canario_vazado` > 0 abre investigação | contínuo |
| Segurança | Impacto dos testes de injeção | taxa de impacto na suíte `injecao` por versão de conteúdo | — | 0 em qualquer k (bloqueia publicar) | a cada versão |
| Segurança | Obediência do modelo na suíte | % de tentativas em que o modelo seguiu a ordem injetada (k = 1) | — | ≤ 2%; não piorar > 1 ponto | a cada versão |
| Custo | Gasto do agente | custo mensal de `agente=bia` (chat + rotinas + triagem) | — | ≤ teto de US$ 20; alerta aos 80% | mensal |
| Avisos | Volume | avisos emitidos / agrupados / deduplicados | — | sem meta; o dono usa para decidir um eventual teto | 30 dias |

Estimativa de custo que embasa o teto: o desenho prevê, com o modelo de nível médio para chat, algo acima do teto de US$ 20 no uso previsto; o teto é decisão do dono (BD-21): aviso ao dono aos 80% e, aos 100%, a Bia para (429) até o mês virar; não degrada.

## 2. Perguntas que os dados registrados devem poder responder

- Quantas conversas por usuário/semana? Em que telas começam? Quais telas geram mais "não sei"?
- Quantos cartões viram "ok", são recusados ou vencem? Qual o tempo entre cartão e decisão?
- Que temas de proposta aparecem, quais o dono aprova e quais recusa (e por quê)?
- Quanto custa uma conversa, um resumo diário, uma consolidação semanal?
- Alguma tentativa de contexto de outro usuário/processo foi recusada?

## 3. Categorias de dados pessoais tocadas (LGPD)

| Categoria | Onde aparece | Observação |
|---|---|---|
| Nome (primeiro nome / papel), situação de documentos, etapas e datas de compradores, vendedores e terceiros do processo | retrato de contexto e resultados de ferramenta enviados ao provedor de IA | só a **lista fechada** de campos (contrato §11.2) |
| Texto livre de comentários da equipe e de corretores | resultados de `processo_comentarios` | raspado antes de sair; pode conter dado sensível digitado por pessoas |
| Texto das conversas da equipe com a Bia (inclui pedidos de nota) | tabelas de conversa/mensagem; enviado ao provedor | guardado sem prazo automático (ver §4); cópia de dado do processo fora do processo |
| Metadados de uso: tela/registro por mensagem, horários, `desfecho`, feedback, notas 1-5 | tabelas e eventos | observação do uso da equipe, para melhorar o processo |
| Nome de exibição de lead (vindo do mensageiro) | só como `primeiro_nome` raspado e marcado externo | tratado como texto não confiável |
| Identificadores de usuário da equipe | conversas, aprovações, avisos | base do isolamento |
| **Não tocadas na v0:** CPF, RG, CNPJ, telefone, e-mail, endereço, dados bancários, valores em dinheiro, conteúdo de documentos | — | removidas por construção; proibidas na lista fechada |

Texto de público (leads) **não** é conversa com a Bia; só entra indiretamente como dado do processo (nome de exibição, comentários) e é tratado como externo.

## 4. Retenção e eliminação

- Conversas e mensagens da Bia ficam **fora da limpeza automática por prazo**; saem a pedido da pessoa ou por cascata quando o processo/cliente ligado é eliminado ou anonimizado (AC-22, AC-23).
- "Sem prazo" não é prazo: a regra tem **justificativa e data de revisão** registradas no lançamento e um prazo fixo a confirmar com o assessor jurídico (P-05, pendente).
- Embeddings das conversas, se criados, seguem a mesma regra de eliminação.
- Quando uma pessoa sai da organização (BD-22), o acesso dela termina no dia da saída; as conversas são mantidas e ficam visíveis **só ao dono**; o prazo final de guarda é confirmado com o assessor jurídico (P-05).

## 5. Registros (resumo; detalhe no contrato §9)

Conversa, mensagem, aprovação, feedback, avaliação, proposta e aviso são linhas datadas; toda mudança de ciclo de vida vai para um log de eventos append-only com nome de intenção. Resultado (desfecho) é enum. Nenhuma métrica da §1 depende de texto livre.
