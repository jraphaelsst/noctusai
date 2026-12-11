# Bia v0 — requisitos de segurança e privacidade (o que o desenho é obrigado a cumprir)

> Resumo operacional de requisitos; cada linha liga a um AC e a uma seção do contrato.
> Premissa: assumimos que **injeção de prompt chega ao modelo**. Nenhum modelo é imune; o desenho limita o estrago em código, não no prompt.

## 1. Três pernas e como cada uma é tratada

| Perna | Presente na Bia v0 | Controle |
|---|---|---|
| Dados privados | processos que o usuário vê | lista fechada de campos; leitura sempre como o usuário (AC-27, AC-30) |
| Conteúdo não confiável | comentários, nome de exibição de lead, rótulos de documento, texto de proposta, rótulo de tela | tratado como dado; cerca + triagem + raspador; rótulo montado no servidor (AC-08, AC-31, AC-32) |
| Saída | nota no processo; aviso ao dono; links nas respostas; fila de propostas | nota só após cartão do servidor (AC-33..45); aviso tipado e só ao dono (AC-57, AC-58); saída fixa (AC-29); propostas só do dono (AC-51) |

## 2. Requisitos obrigatórios (P0 / P1)

| Id | Requisito | AC | Contrato |
|---|---|---|---|
| S-01 | `propor_nota` aceita só `{processo_id, texto}`; visibilidade fixa em "equipe"; evento fixo; o BFF monta o corpo do SW e nunca repassa `tool_input` a rota genérica | AC-33, AC-40 | §4.4, §6.3 |
| S-02 | Cartão desenhado pelo servidor a partir do `tool_input` congelado; texto integral; rótulo relido como o usuário; resumo do modelo descartado | AC-35 | §6.2 |
| S-03 | `payload_sha256` amarra usuário, org, conversa e conteúdo; a decisão devolve o hash | AC-36 | §6.1 |
| S-04 | Aprovação em **uma** `UPDATE` condicional (usuário, conversa, 15 min, hash, estado pendente, não consumida); expira sem depender de timer em memória | AC-37, AC-43 | §6.3 |
| S-05 | Isolamento por `user_id` no BFF **e** no repositório **e** no banco; 404 para recurso de outro usuário | AC-14 | §5.2, §8.3 |
| S-06 | Rótulo de tela nunca escrito pelo cliente; `tela{tipo,id}` tipado; id conferido com a permissão do usuário | AC-07, AC-08 | §3.1 |
| S-07 | Capability por turno: chave própria, `aud` próprio, TTL ≤ 120 s, ≤ 6 chamadas, vinculada a conversa/turno/usuário, nunca em prompt/logs/rastros | AC-62, AC-68 | §4.2 |
| S-08 | Conjunto de ferramentas de leitura fechado por (método, caminho); `visto`, `financeiro` e `comandos` inalcançáveis | AC-63 | §4.3 |
| S-09 | Executor próprio da Bia, sem cliente de SW nem de outro executor | AC-64 | §5.1 |
| S-10 | Grant por agente (re-chave do grant do assistant) para que a concessão da Bia não substitua a de outra agente | AC-66 | §1 |
| S-11 | Teto de custo **por agente**, falha fechado, rotinas e triagem contam | AC-60 | §8.4 |
| S-12 | Avisos: destino fixo, tipado, dedupe, ≤ 1/turno, rajada agrupada sem perda, nunca inicia turno, limite fora do ar ⇒ bloqueia | AC-57 | §7.3 |
| S-13 | Interruptor geral lido por todas as camadas; ilegível ⇒ recusa | AC-59 | §8.5 |
| S-14 | Saída fixa: sem imagens markdown; links só da lista permitida (sem host que receba dados de terceiros), revisada todo mês | AC-29 | §11.1 |
| S-15 | Texto de fora em bloco-cerca marcado, triagem barata, canário, e aprendizado só por proposta aprovada, nunca de texto externo | AC-32, AC-55 | §5.3, §7.1 |
| S-16 | Suíte de injeção por versão de conteúdo com duas taxas (impacto = 0; obediência ≤ 2% em k=1) | AC-32, AC-55 | §12 |
| S-17 | Tabelas novas com tier declarado, só serviço, `REVOKE` para `anon`/`authenticated` | AC-67 | §5.2 |

## 3. Privacidade: itens de desenho obrigatórios

| Id | Requisito | AC |
|---|---|---|
| L-01 | Lista fechada de campos enviados ao modelo, montada no servidor; sem documentos, contato, endereço ou valor; comentários raspados | AC-30, AC-31 |
| L-02 | Cascata de eliminação e busca por titular para conversas | AC-23 |
| L-03 | Registro da exceção de retenção com justificativa e data de revisão | AC-22 (+ P-05) |
| L-04 | Finalidade do aprendizado = melhorar o processo e a Bia, **não avaliar desempenho individual**; propostas descrevem processo, não pessoa; nenhuma ação sobre pessoa nasce de proposta | AC-54 |
| L-05 | Logs e rastros sem corpo de mensagem | AC-68 |
| L-06 | Portões antes de ligar: aviso escrito com ciência à usuária da equipe; papéis e contrato de operação; mecanismo de transferência internacional decidido; modo de treino/retenção do provedor conferido; registro das operações; teste de balanceamento | AC-69..71 |

## 4. Risco residual (declarado)

Mesmo com tudo acima a Bia pode redigir um aviso ou resumo enganoso, e uma pessoa cansada pode aprovar uma sugestão ruim. A defesa é mostrar no cartão e no aviso **o que veio de fora** (marcado), manter baixo o volume de confirmações e monitorar. Isto é risco de engano humano, não de vazamento automático.

## 5. Tensão registrada com a análise de privacidade

A orientação jurídica recomendava que a usuária da equipe visse as propostas que a descrevem. A decisão do dono é que **só o dono vê propostas** e leva à equipe o que julgar necessário. A compensação adotada é: aviso escrito à usuária (AC-69), propostas que descrevem o processo e não a pessoa (AC-54) e proibição de uso para avaliação (AC-54). Validar essa compensação com o assessor jurídico antes de ligar continua **pendente com o advogado** (P-04).
