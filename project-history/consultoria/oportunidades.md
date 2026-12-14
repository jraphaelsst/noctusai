# Registro de oportunidades da Noctus

> Mantido pelo agente `consultor-de-erp` (regra "Farejar oportunidades", 10/12/2026). Uma oportunidade é um achado que outras empresas também devem ter e que pode virar módulo, modelo de processo ou agente vendável.
>
> - **Sem dado pessoal e sem nome de cliente.** As operações aparecem anonimizadas: "Noctus (interna)" e "operação-piloto imobiliária".
> - **Status:** possível → confirmada (apareceu em 2 ou mais operações) → proposta ao dono → virou trabalho · recusada (com motivo).
> - **Uma oportunidade "possível" nunca aparece fora como produto pronto** (regra das afirmações comprovadas).
> - Quem decide se vira produto é o dono; o desenho vai para `product-manager` e `product-architect`.
> - Só se acrescenta; nada é apagado.

| id | dor em uma frase | onde apareceu (anonimizado) | solução que viraria produto | evidência | status |
|---|---|---|---|---|---|
| OP-001 | Lead de anúncio chega e ninguém responde rápido, então a verba de mídia vira lead frio. | operação-piloto imobiliária (490 leads de anúncio em 30 dias, sem atendimento do agente); Noctus interna (lead do site só gera aviso dentro do app) | Agente de primeira resposta e qualificação no WhatsApp, com tempo de primeira resposta medido por evento e devolução da qualidade à plataforma de anúncio | registro NOC-2026-015 e NOC-2026-020 | possível. Aparece em 2 operações, mas uma é a própria Noctus; confirmar num cliente externo |
| OP-002 | A venda de um imóvel, da proposta à escritura, corre em planilha, mensagem e memória: prazo perdido, documento esquecido, ninguém sabe em que pé está. | operação-piloto imobiliária | Modelo de processo "venda imobiliária" (proposta, contraproposta, aceite, documentos, contrato, assinatura, registro, chaves), com responsável e prazo por etapa, sobre o módulo Processos de venda | registro NOC-2026-023; `project-history/one-processos-venda/` | possível. Só comprovado até a aprovação do contrato; precisa do teste ponta a ponta e de um 2º cliente |
| OP-003 | O dono da empresa não vê, num lugar só, quanto gasta, quanto recebe e o que está falhando. | Noctus interna | "Painel do dono": custo, receita e desempenho por processo, montado a partir dos eventos que a plataforma já grava | registro NOC-2026-032 e NOC-2026-039 | possível. Hipótese: PMEs também têm essa dor; perguntar no diagnóstico do 2º cliente |
| OP-004 | O processo da empresa só existe na cabeça do dono, e ninguém sabe o que fazer quando ele não está. | Noctus interna (5 processos de negócio sem procedimento) | Banco de processos como entrega do Diagnóstico: catálogo numerado, "como é feito", "onde vive", responsável e lacunas, ligado às telas da plataforma | registro NOC-2026-030; `project-history/consultoria/2026-12/banco-de-processos.md` | possível. Já é parte do serviço que a Noctus quer vender; confirmar o valor percebido com o 1º cliente |
| OP-005 | Pedido de ajuda do cliente se perde em mensagem pessoal, sem registro e sem prazo. | Noctus interna | Agente de suporte de primeiro nível com fila e registro de chamados, reutilizável por qualquer cliente da plataforma | registro NOC-2026-017 | possível. Hipótese; depende de haver clientes |
