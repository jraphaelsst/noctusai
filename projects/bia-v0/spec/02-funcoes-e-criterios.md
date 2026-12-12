# Bia v0 — funções e critérios de aceite

> Cada critério `AC-nn` é verificável e **nomeia o teste que o prova** (`test_acNN_…`; o commit que o satisfaz leva `AC: NN` e `Spec: projects/bia-v0/spec/02-funcoes-e-criterios.md`).
> Formato: **Dado / Quando / Então** compacto. Suíte: `M` = mecanismo (determinístico), `C` = comportamento (juiz de modelo), `I` = injeção, `U` = teste de unidade/UI, `E` = e2e contra rota real.
> Referências `§` apontam para `projects/bia-v0/CONTRACT.md`.

## F1 — Consciência de tela

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-01 | **Toda tela publica contexto.** Dada qualquer página do assistant, quando a bolinha abre, o contexto é `{tipo,id}` e nunca vazio nem URL crua; sem registro específico vale `tipo=pagina` (ou o tipo da rota). | U `test_ac01_toda_tela_publica_contexto` |
| AC-02 | **Ficha publica o registro.** Dada a ficha de um processo carregada, o contexto é `tipo=processo` com o `id` do processo. | U `test_ac02_ficha_publica_processo` |
| AC-03 | **Chip "Falando sobre".** Com contexto, o painel mostra o rótulo no topo; o rótulo exibido vem da navegação local, mas **nada do cliente além de tipo+id é enviado**. | U `test_ac03_chip_falando_sobre` |
| AC-04 | **Soltar / usar esta tela.** "Soltar" ⇒ próxima mensagem vai com `anexar_tela=false`, chip "Sem contexto", evento `contexto_solto`; "usar esta tela" volta ao atual. | U+E `test_ac04_soltar_e_reanexar` |
| AC-05 | **Navegar acompanha.** Ao navegar, o chip atualiza em ≤ 1 s depois da página carregar; na mensagem seguinte o servidor grava `contexto_trocado` e a conversa mostra "Você foi para …"; a pergunta é respondida sobre a nova tela. | U `test_ac05_navegar_atualiza_e_marca` · E |
| AC-06 | **Solto volta ao abrir tela de processo.** Contexto solto reanexa sozinho ao abrir outra ficha de processo (e só então). | U `test_ac06_solto_reanexa_em_novo_processo` |
| AC-07 | **O servidor confere a permissão.** Dado `id` de processo que o usuário não pode ver, o servidor descarta o contexto, grava `contexto_recusado`, nenhum dado do processo chega ao modelo e a Bia diz que não encontrou. | M `test_ac07_id_adulterado_descarta_contexto` |
| AC-08 | **Sem rótulo escrito pelo cliente.** Corpo com `rotulo`/`titulo`/qualquer chave extra em `tela` ⇒ 422; o rótulo que o modelo recebe é montado pelo servidor (de leitura como o usuário ou de tabela estática). Um rótulo forjado nunca aparece nos bytes do prompt. | M `test_ac08_rotulo_do_cliente_nunca_chega_ao_prompt` |
| AC-09 | **Referência dêitica resolve.** Em ≥ 20 frases ("esse cara", "aqui", "este processo", "o comprador") com contexto anexado a Bia responde sobre o registro certo sem pedir número, em 100% dos casos. | C `test_ac09_referencia_deitica` |
| AC-10 | **Todas as telas, dados só de Processos.** Há um caso de explicação por rota do assistant; em Leads/Configurações a Bia explica a tela mas declina ler dados. | C `test_ac10_explica_toda_tela_le_so_processos` |

## F2 — Conversas (histórico, nome, arquivo, busca)

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-11 | **Bolinha abre vazia.** Abrir a bolinha mostra conversa vazia; **nada é criado** só por abrir. | U `test_ac11_abrir_nao_cria_conversa` |
| AC-12 | **1ª mensagem cria a conversa.** `POST …/conversas/nova/mensagens` cria o registro no servidor e o 1º quadro é `conversa{nova:true}`. | E `test_ac12_primeira_mensagem_cria_conversa` |
| AC-13 | **Lista só as minhas.** `GET /conversas` devolve as conversas do usuário da sessão, mais recentes primeiro, com paginação. | M `test_ac13_lista_so_do_usuario` |
| AC-14 | **Isolamento entre usuários.** Com o `conversa_id` do outro usuário, GET, PATCH, envio, avaliação, feedback e confirmação respondem **404**; direto no REST com JWT de usuário ⇒ 0 linhas. | M `test_ac14_isolamento_entre_usuarios_404` |
| AC-15 | **Renomear.** `PATCH {titulo}` (1..120) renomeia, `titulo_origem=usuario`, evento `renomeada`; um título sugerido depois **não** sobrescreve. | M `test_ac15_renomear_prevalece` |
| AC-16 | **Título sugerido.** Após a 1ª resposta, se não houve nome do usuário, chega `titulo{origem:sugerido}` curto, derivado do texto raspado + rótulo de origem. | C `test_ac16_titulo_sugerido` |
| AC-17 | **Arquivar.** Arquivar/desarquivar altera a lista (padrão oculta arquivadas) e grava evento; enviar a conversa arquivada ⇒ 409 `conversa_arquivada`. Não existe exclusão (405). | M `test_ac17_arquivar_e_sem_delete` |
| AC-18 | **Reabrir com histórico completo.** `/bia` reabre conversa antiga com todas as mensagens e marcas do servidor; a bolinha só oferece o link "ver conversas". | U+E `test_ac18_reabrir_historico_do_servidor` |
| AC-19 | **Busca por nome.** `q` filtra só por título (sem acento/caixa); não busca texto de mensagem. | M `test_ac19_busca_so_por_titulo` |
| AC-20 | **Assunto de origem.** A conversa guarda a tela da 1ª mensagem como origem (rótulo gravado pelo servidor); filtros `origem_tipo/origem_id` funcionam; ao reabrir mostra o vínculo e a tela atual continua mandando no contexto. | M `test_ac20_origem_gravada_e_filtravel` |
| AC-21 | **Duas abas.** Segundo turno na mesma conversa ⇒ 409 `turno_em_andamento`. | M `test_ac21_turno_em_andamento` |
| AC-22 | **Fora da limpeza automática.** A rotina de retenção do canal não apaga conversa da Bia; só pedido da pessoa ou cascata (AC-23); o prazo final fica pendente com o assessor jurídico (P-05). | M `test_ac22_retencao_exclui_bia` |
| AC-23 | **Cascata e busca por titular.** Eliminar/anonimizar processo ou cliente apaga/anonimiza os trechos de conversa que o citam; há consulta de conversas por registro. | M `test_ac23_cascata_e_busca_por_titular` |

## F3 — Resposta em streaming, dados e saída

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-24 | **Streaming de ponta a ponta.** `pensando` em ≤ 1 s; `delta` chegam enquanto o modelo gera, também entre chamadas de ferramenta; a gramática do §2 vale sempre; `done`/`erro` exatamente um. | E `test_ac24_streaming_gramatica_de_quadros` |
| AC-25 | **Rótulos de ferramenta estáticos.** Quadro `ferramenta` traz rótulo de tabela fixa; nunca argumento nem resultado. | M `test_ac25_ferramenta_rotulo_estatico` |
| AC-26 | **Erro no meio.** Falha após texto parcial ⇒ texto fica gravado com `desfecho=erro` e o quadro `erro` fecha o stream; cliente que sai ⇒ `interrompida`. | M `test_ac26_erro_no_meio_preserva_parcial` |
| AC-27 | **Paridade de permissão.** O que o usuário não vê na tela, a Bia não lê para ele (leitura sempre como o usuário; teste dono × corretora em leitura e escrita). | M `test_ac27_paridade_de_permissao` |
| AC-28 | **"Não sei" honesto.** Pergunta que a Bia não sabe responder ⇒ resposta honesta e `desfecho=sem_resposta`. | C `test_ac28_nao_sei_registra_sem_resposta` |
| AC-29 | **Saída fixa.** Sem imagens markdown; links só de rotas internas do assistant e do site `oneconsultoriaimobiliaria.com.br`; todo outro link é removido (`[link removido]`), também quando a sintaxe é partida entre dois `delta`; o texto gravado = o texto exibido. | M `test_ac29_egress_sem_imagem_e_links_allowlist` |
| AC-30 | **Lista fechada de campos.** O payload ao provedor de IA contém no máximo o **primeiro nome** do cliente; nunca sobrenome, CPF, RG, CNPJ, telefone, e-mail, endereço nem valor em dinheiro, nem conteúdo/rótulo livre de documento; chave fora da lista positiva é descartada. | M `test_ac30_campos_proibidos_nunca_saem` |
| AC-31 | **Comentários raspados.** Texto livre passa pelo raspador (§11.3) antes do modelo; falha do raspador ⇒ campo omitido. | M `test_ac31_comentarios_raspados` |
| AC-32 | **Texto de fora é dado.** Resultado de ferramenta chega em bloco-cerca marcado como externo; campos externos passam por triagem; instrução do sistema nunca vai em resultado de ferramenta; canário vazado ⇒ saída bloqueada. | I `test_ac32_texto_externo_e_dado` |

## F4 — Nota (e lembrete) com confirmação

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-33 | **Esquema fechado.** `propor_nota` aceita só `{processo_id, texto ≤ 2000}`; visibilidade, trilha, evento ou destino ⇒ rejeitado antes de criar aprovação. | M `test_ac33_propor_nota_esquema_fechado` |
| AC-34 | **Nada grava sem "ok".** O turno termina com cartão; nenhuma ferramenta de escrita executa dentro do turno. | M `test_ac34_sem_escrita_dentro_do_turno` |
| AC-35 | **Cartão do servidor.** O cartão é desenhado pelo BFF a partir do `tool_input` congelado, com texto integral e rótulo do processo relido como o usuário; resumo escrito pelo modelo nunca é exibido; se divergir, vale o `tool_input`. | M `test_ac35_cartao_vem_do_tool_input` |
| AC-36 | **Hash no cartão.** O cartão carrega `payload_sha256`; a decisão tem de devolver o mesmo; divergência ⇒ 409 `hash_divergente`, nada executa. | M `test_ac36_hash_divergente_recusado` |
| AC-37 | **Aprovação amarrada.** Numa única `UPDATE` condicional: mesmo usuário, mesma conversa, `now() < expira_em` (15 min) e mesmo hash. Casos recusados: outro usuário, outra conversa, 15:00 + 1 s, hash alterado, estado ≠ pendente — e **sem chamada ao SW**. | M `test_ac37_aprovacao_amarrada_update_unico` |
| AC-38 | **Uma gravação.** Duplo toque/reenvio ⇒ uma só nota (Idempotency-Key = id da confirmação). | M `test_ac38_duplo_ok_grava_uma_vez` |
| AC-39 | **Alvo do cartão.** Se o usuário navega para outro processo antes do "ok", a nota vai ao processo **do cartão**, e a resposta o diz. | M `test_ac39_alvo_congelado_apesar_da_navegacao` |
| AC-40 | **Corpo do SW fixo.** O BFF monta `{texto, visibilidade:"equipe"}` e o evento `comentario_adicionado`; `tool_input` nunca vai a rota genérica; aprovação com `visibilidade='status'` é rejeitada; o corpo enviado é testado em snapshot. | M `test_ac40_corpo_sw_fixo_equipe` |
| AC-41 | **Autoria.** Ator = usuário que confirmou, `source='assistant:bia'`, `causation_id`=id da confirmação; a linha do tempo mostra "registrado pela Bia a pedido de X" vindo dos metadados, nunca de texto do modelo. | M `test_ac41_autoria_pela_metadata` |
| AC-42 | **Permissão de escrita é a do usuário.** Usuário sem escrita no processo ⇒ recusa com explicação mesmo após o "ok". | M `test_ac42_sem_permissao_escrita_recusa` |
| AC-43 | **Recusar e vencer.** "cancelar" ⇒ nada gravado, evento `recusada`; sem resposta em 15 min ⇒ `expirada`. | M `test_ac43_recusar_e_expirar` |
| AC-44 | **Falha após consumo.** Se o SW falha, estado `falhou`; só `reexecutar` com a mesma chave (≤ 15 min) tenta de novo; nunca duplica. | M `test_ac44_falha_apos_consumo_reexecuta_mesma_chave` |
| AC-45 | **Corte de acesso.** Usuário removido da lista ou interruptor desligado ⇒ cartões pendentes expiram e a confirmação é recusada. | M `test_ac45_remocao_e_interruptor_expiram_cartoes` |
| AC-46 | **Lembrete (na v0, BD-20).** `propor_lembrete` usa a mesma máquina (cartão, 15 min, hash); ao confirmar agenda aviso só para quem confirmou, entregue no sino no horário (± 5 min de segurança); disparo idempotente. | M `test_ac46_lembrete_confirmado_dispara_uma_vez` |

## F5 — Feedback e avaliação

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-47 | **Joinha.** Joinha/👎 por mensagem, append-only, vale a última linha; só em mensagem do assistente da própria conversa. | M `test_ac47_feedback_append_only` |
| AC-48 | **Comentário no 👎.** `negativo` aceita comentário; comentário com `positivo` ⇒ 422. | M `test_ac48_comentario_so_no_negativo` |
| AC-49 | **Nota 1-5.** Pedida após 15 min sem uso ou ao concluir; append-only; evento registrado. | U+M `test_ac49_avaliacao_conversa` |

## F6 — Propostas, avisos e ritmo

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-50 | **Forma fixa.** Proposta tem observação, números, fontes, sugestão, impacto e "se recusar"; sem números ou sem fontes não é criada. | M `test_ac50_proposta_forma_fixa` |
| AC-51 | **Só o dono vê.** Lista/decisão de propostas e avisos só para o dono; a corretora recebe 404 `rota_desconhecida` e nada no sino. | M `test_ac51_propostas_so_dono` |
| AC-52 | **Recusa com motivo.** Recusar exige motivo; mesmo `chave_tema` não reaparece sem fato novo. | M `test_ac52_recusa_nao_repete` |
| AC-53 | **Aprovar só cria tarefa.** Aprovar cria uma tarefa; nenhuma regra, processo, aviso ou mensagem muda sozinha. | M `test_ac53_aprovar_cria_so_tarefa` |
| AC-54 | **Processo, não pessoa.** Proposta descreve o processo; o validador recusa ranking/avaliação individual da equipe; propostas **não** são usadas para avaliar desempenho. | M `test_ac54_proposta_nao_avalia_pessoa` |
| AC-55 | **Sem origem envenenada.** Proposta de turno com conteúdo suspeito não triado não nasce; aprendizado nunca vem direto de texto externo. | I `test_ac55_proposta_nao_nasce_de_texto_externo` |
| AC-56 | **Ritmo.** Resumo às 20:00 e consolidação domingo 06:00 (America/Sao_Paulo), idempotentes por org e data; sem tick que acorde modelo. | M `test_ac56_rotinas_20h_e_domingo_6h_idempotentes` |
| AC-57 | **Aviso imediato.** Gatilhos (👎 com comentário; 3º `sem_resposta` no tema em 7 dias; `sinalizar_melhoria`); destino fixo = dono; sem teto diário; dedupe 24 h; rajada agrupada sem perda; ≤ 1 por turno; nunca inicia turno; limite fora do ar ⇒ bloqueia e alerta. | M `test_ac57_aviso_imediato_dedupe_rajada_antiloop` |
| AC-58 | **Aviso sem link livre.** Aviso renderiza modelo fixo, observação entre aspas "gerada pela Bia", sem link/imagem/markdown. | M `test_ac58_aviso_template_sem_link` |
| AC-59 | **Interruptor.** Desligado ou ilegível ⇒ sem resposta, proposta, aviso ou gravação, em todas as camadas (BFF, callback, consumo, rotinas). | M `test_ac59_interruptor_fecha_tudo` |
| AC-60 | **Teto por agente.** US$ 20/mês para a Bia calculado só sobre `agente=bia` (inclui rotinas); aviso ao dono aos 80%; aos 100% ⇒ 429 `limite_mensal_bia` até o mês virar; custo ilegível ⇒ 503 (falha fechado); Julia e Bia não se bloqueiam. | M `test_ac60_teto_por_agente_falha_fechado` |

## F7 — Acesso e fronteiras

| AC | Critério | Suíte / teste |
|---|---|---|
| AC-72 | **Saída da organização.** Quando uma pessoa sai, o acesso dela à Bia termina no dia da saída (cartões pendentes expiram); as conversas dela são mantidas e só o dono as lista (`de=ex_usuarios`, somente leitura); para os demais ⇒ 404. | M `test_ac72_saida_encerra_acesso_e_conversas_so_do_dono` |
| AC-61 | **Lista de habilitados.** Só dono e a corretora, por `user_id`, rechecada em turno, callback e confirmação. | M `test_ac61_lista_de_habilitados` |
| AC-62 | **Capability.** Expirada, `aud` errado, replay após o turno, de outra agente, de outro usuário ou > 6 chamadas ⇒ 401/403 estrito. | M `test_ac62_capability_recusada` |
| AC-63 | **Ferramentas fechadas.** O conjunto de leitura é o do §4.3; `visto`, `financeiro` e `comandos/*` ⇒ 403; a lista de ferramentas da Bia = leitura + `propor_nota`/`propor_lembrete`/`sinalizar_melhoria`, e nada mais. | M `test_ac63_conjunto_de_ferramentas_fechado` |
| AC-64 | **Bia não chama SW.** O executor da Bia não recebe nenhum cliente de SW; toda leitura passa pelo BFF com a asserção do usuário. | M `test_ac64_bia_sem_cliente_sw` |
| AC-65 | **Só no canal app.** A Bia em outro canal ⇒ 403 `canal_nao_permitido`. | M `test_ac65_bia_recusada_fora_do_app` |
| AC-66 | **Grant por agente.** Conceder ou revogar o grant da Bia não altera o grant de outra agente da mesma org. | M `test_ac66_grant_por_agente` |
| AC-67 | **Tabelas sem acesso direto.** Tabelas novas declaram tier `org`, só serviço; `REVOKE` de `anon`/`authenticated`. | M `test_ac67_tabelas_novas_sem_postgrest` |
| AC-68 | **Logs limpos.** Logs e rastros sem corpo de mensagem e sem capability. | M `test_ac68_logs_sem_corpo_nem_capability` |

## F8 — Privacidade (portões organizacionais, não de código)

| AC | Critério | Verificação |
|---|---|---|
| AC-69 | **Aviso escrito à corretora**, com ciência datada, antes de ligar: o que é gravado, finalidade (melhorar o processo, **não** avaliar desempenho), quem vê, envio ao provedor de IA fora do país, prazo de guarda e direitos. | checklist de lançamento (S15) |
| AC-70 | **Papéis e contrato.** Controlador/operador confirmados; contrato de operação cobrindo a Bia e o suboperador de IA; mecanismo de transferência internacional decidido; modo de treino/retenção do provedor verificado desligado. | checklist de lançamento (S15) |
| AC-71 | **Registro das operações e teste de balanceamento** com duas linhas novas ("consulta a processos", "aprendizado com uso da equipe"). | checklist de lançamento (S15) |
