# Metodologia NoctusAI de especificação de projeto — do primeiro contato ao sistema rodando

> **Status:** proposta para revisão do owner e do tech-lead · 11/12/2026 · recomenda; quem decide é o owner.
> **Pares desta pasta:** `playbook-diagnostico-gratuito.md` (funil e proposta) · `roteiro-reuniao-diagnostico.md` (a reunião ao vivo).
> **Como ler:** 🟢 confirmado (arquivo citado) · 🟡 proposta ou inferência minha · 🔴 lacuna (não temos nada hoje).
> **Inspiração:** Renato Augusto, *ARQUITETANDO O YOUTUBE NA PRÁTICA | SYSTEM DESIGN*, YouTube, 16/02/2026, https://www.youtube.com/watch?v=JBivKeZVex0 (acesso em 11/12/2026). O vídeo inspirou a **forma** (etapas numeradas num quadro único, cada uma com campos fixos e alimentando a seguinte); o conteúdo abaixo é nosso.

---

## 0. A ideia em cinco linhas

1. **Um projeto, um dossiê.** Do primeiro contato ao go-live, tudo é preenchido num documento só, com etapas numeradas na ordem; cada etapa tem campos fixos, um responsável e um critério de saída. 🟡
2. **Nenhuma etapa começa sem a saída da anterior.** O critério de saída é um portão, não uma sugestão. 🟡
3. **Adjetivo vira número.** "Rápido", "muitos leads", "seguro" só entram com número, data e fonte; sem número, é pergunta ao owner ou ao cliente. 🟢 (`product-manager`: "adjectives become numbers"; `system-design-process.md` §1 passo 1)
4. **O difícil primeiro, o resto assumido por escrito.** Cada projeto nomeia os 2–3 requisitos que um CRUD simples não atende; só eles ganham desenho técnico. 🟢 (`system-design-process.md` §1 passo 2)
5. **Reaproveitar antes de construir.** Cada etapa aponta para a skill ou agente que já a cobre; o dossiê é a espinha, não um processo novo. 🟡

**O que já temos do vídeo.** O método de desenho técnico dele (requisitos → estimativas → entidades → banco → API → desenho mínimo → quebra → correção → escala) **já está no KB** desde 07/12/2026: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/system-design-process.md` §1 (13 passos, com melhorias: padrões de acesso, conta pela média, passe de falhas) e o caso trabalhado em `system-design-casebook.md` §1. 🟢 Esta proposta **não** o reescreve: ela o encaixa nas etapas E5–E8 e acrescenta o que o vídeo não cobre, o lado do cliente (descoberta, proposta, aceite, implantação, adoção, medição).

---

## 1. As etapas, em uma tabela

| # | Etapa | Responsável | Saída (portão) | Quem já cobre |
|---|---|---|---|---|
| E0 | Entrada e qualificação | owner (formulário) | lead qualificado, reunião marcada com o decisor | `playbook-diagnostico-gratuito.md` §2–3 · funil do Core 🟢 |
| E1 | Diagnóstico (a reunião) | owner | transcrição conferida + consentimento + data da proposta | `roteiro-reuniao-diagnostico.md` · `noctus.transcription.transcribe` 🟢 |
| E2 | Análise e números | `consultor-de-erp` | caso da operação, fichas de achado, linha de base, fit-gap preliminar, volumes | `consultor-de-erp` · playbook §4.2 🟢 |
| E3 | Proposta e fechamento | `implantador` rascunha; owner apresenta | proposta aceita ou perda com motivo | playbook §5–6 · `implantador` 🟢 |
| E4 | Abertura do projeto | tech-lead + owner | dossiê aberto, escopo assinado, usuários-chave nomeados | `consultor-de-erp` fase 1 (parcial) · 🔴 sem modelo de abertura |
| E5 | Descoberta completa e requisitos | `consultor-de-erp` + `product-manager` | catálogo de processos, AS-IS/TO-BE, requisitos funcionais e não funcionais com número, conjunto rotulado | `noc-operation-discovery` fases 1–2 · `consultor-de-erp` fases 0–2 · `product-manager` 🟢 |
| E6 | Estrutura, entidades e eventos | `product-architect` + `architect` | tabela de alocação (função → órgão/camada), entidades com estados e eventos | `product-architect` · EOA · `measurement-by-design.md` 🟢 · 🔴 sem modelo de entidades/eventos |
| E7 | Contrato | tech-lead (com `noc-contract-first`) | contrato por endpoint + "o que registra / que métricas" + nível de acesso | `noc-contract-first` · `ac_matrix` 🟢 |
| E8 | Desenho técnico (só se houver difícil) | `architect` | registro "temos / quebra porque / adicionamos / problema novo", passe de falhas, ADR | `system-design-process.md` §1 passos 8–13 🟢 |
| E9 | Construção | engenheiros (`noc-self-branch`, `noc-branch-dispatch`) | fatias em produção, telas no padrão, dado real | `noc-verify-seed` · `work-screen-standard.md` · `noc-wiring-audit` · `noc-cache-writes` 🟢 |
| E10 | Testes e homologação | `consultor-de-erp` + usuários-chave do cliente | aceite assinado: passa no conjunto rotulado | `consultor-de-erp` fase 4 · `noc-operation-discovery` fase 2 🟢 · 🔴 sem modelo de aceite |
| E11 | Go-live e adoção | owner (go/no-go) + `implantador` + steward | go aprovado, kit de adoção entregue | `consultor-de-erp` fases 5–6 · `noc-operation-discovery` fase 4 · `noc-ship` 🟢 · 🔴 sem checklist preenchível |
| E12 | Medição e melhoria | `product-analyst` + `consultor-de-erp` | resultado medido contra a linha de base de E2 | `product-analyst` · registro de achados (campo `resultado`) 🟢 |

**Ordem e dependências.** E0→E4 são do funil comercial e só acontecem com cliente (para a própria NoctusAI ou a One, o projeto entra direto em E4). E5→E8 são a especificação. E6 e E7 podem correr juntas depois de E5. E8 só existe se E5 marcou um "difícil"; senão o projeto vai de E7 para E9. E10 depende do conjunto rotulado de E5; E12 depende da linha de base de E2. 🟡

```
E0 ─► E1 ─► E2 ─► E3 ──(ganho)──► E4 ─► E5 ─┬─► E6 ─┐
                                             └─► E7 ─┴─► [E8 se houver difícil] ─► E9 ─► E10 ─► E11 ─► E12
E2 (linha de base) ─────────────────────────────────────────────────────────────────────────────────────┘
E5 (conjunto rotulado) ─────────────────────────────────────────────────────────► E10
```

---

## 2. As etapas, com o modelo de preenchimento

Cada etapa é uma seção do dossiê (`§3`). Campos em `código` são os que o modelo terá; "→" indica de onde vem o valor.

### E0 · Entrada e qualificação

- **Objetivo:** só gastar reunião com quem pode virar cliente.
- **Modelo:** `org` · `origem` (anúncio, indicação, utm) · `mercado` · `pessoas_que_atendem` · `leads_mes` · `decisor_participa` (s/n) · `sistema_atual` · `consentimento_marketing` · `data_reuniao`.
- **Responsável:** owner (o formulário preenche; o card no Core guarda).
- **Portão:** passa nos critérios do playbook §3 e o decisor confirmou presença. Não passou → white label com preço público.
- **Já coberto por:** playbook §2–3; `website_leads` e `pipeline_movimentos` no Core 🟢. Lacuna conhecida: origem "anúncio/agendamento" (playbook §7.1) 🔴.

### E1 · Diagnóstico (a reunião)

- **Objetivo:** entender a operação e colher os números, sem vender nada na hora.
- **Modelo:** `consentimento` (quem, quando, minuto do áudio) · `participantes` (papéis) · `transcricao` (caminho privado) · `respostas_por_bloco` (blocos 0–13 do roteiro) · `numeros_para_conferir` (bloco 11) · `data_prometida_proposta`.
- **Responsável:** owner.
- **Portão:** transcrição conferida e mascarada; data da proposta marcada no calendário.
- **Já coberto por:** `roteiro-reuniao-diagnostico.md`; transcrição pelo `noctus.transcription.transcribe` 🟢.

### E2 · Análise e números (o "entenda o problema" com evidência)

- **Objetivo:** transformar a conversa em problemas medidos e em números de volume. É o equivalente às etapas 1 e 2 do vídeo, aplicadas à operação do cliente.
- **Modelo:**
  - `caso_operacao`: estruturada · parcial · inexistente.
  - `necessidades`: tipo (a/b/c/d), frase do cliente, objeção (se c).
  - `achados`: a ficha do `consultor-de-erp` (id, tipo, evidência, impacto medido/estimado, causa, solução, impacto × esforço, linha de base, oportunidade, responsável, status).
  - `volumes` (as "estimativas"): leads/mês por canal, conversas/dia, contratos/mês, imóveis ativos, usuários por papel, pico (dia e hora), maior arquivo esperado. Cada número com fonte: **relatado** ou **medido**.
  - `fit_gap_preliminar`: atende (só comprovado) · configuração · mudança de processo · construção · fora.
  - `linha_de_base`: 3–5 números do "antes", com data e fonte.
- **Responsável:** `consultor-de-erp` (análise); `implantador` (objeções do tipo c).
- **Portão:** todo número tem fonte; todo 🔴 virou pergunta ao cliente (nunca chute); a proposta tem dado para preço e prazo.
- **Já coberto por:** `consultor-de-erp` (ficha, fit-gap, linha de base); playbook §4.2 itens 3–11 🟢. Novo aqui 🟡: o bloco `volumes` com pico e maior item, para que E5 e E8 não precisem voltar ao cliente.

### E3 · Proposta e fechamento

- **Objetivo:** vender o resultado, sem expor o método.
- **Modelo:** o modelo de proposta do playbook §5.2 (10 seções) + `preco` (playbook §6: custo-para-servir, faixa, M_custo, M_valor, implantação) + `resultado` (ganho / perda com `motivo_perda_codigo`).
- **Responsável:** `implantador` rascunha na voz do owner; owner revisa e apresenta.
- **Portão:** a proposta não promete nada fora do "comprovado"; ganho estimado aparece como estimado; owner apresentou na data prometida.
- **Já coberto por:** playbook §5–6, §8 🟢. Lacunas conhecidas: ponte ganho → assinatura (`NOC-REMEDIATE[core-funnel-ganho-bridge]`) e cobrança avulsa da implantação (E-16) 🔴 (playbook §7.1).

### E4 · Abertura do projeto

- **Objetivo:** dar ao projeto um identificador, um dono e um escopo assinado antes de qualquer trabalho pago.
- **Modelo (novo 🟡):** `projeto_id` (`<ORG>-P<nn>`) · `cliente` / `operação` (NoctusAI, One, cliente) · `patrocinador` e `decisor` (papéis) · `usuarios_chave` por área · `escopo_dentro` / `escopo_fora` (da proposta aceita) · `datas` (início, go-live alvo, fim do acompanhamento) · `produtos_envolvidos` (só ativos; lidos do catálogo) · `pasta_privada` · `riscos_iniciais` · `regras_de_mudanca` (como um pedido novo entra: registro de mudança + trade-off).
- **Responsável:** tech-lead abre; owner assina; cliente confirma usuários-chave.
- **Portão:** escopo assinado e usuários-chave nomeados (critério da fase 1 do `consultor-de-erp`).
- **Já coberto por:** `consultor-de-erp` fase 1 (catálogo de processos, matriz de papéis) 🟢 parcial. **Lacuna:** não existe um modelo de abertura nem um id de projeto que ligue diagnóstico, proposta, especificação, branches e go-live 🔴.

### E5 · Descoberta completa e requisitos

- **Objetivo:** saber exatamente o que o sistema faz e quão bem, com a equipe do cliente. É a etapa 1 do vídeo feita com gente real.
- **Modelo:**
  - `catalogo_processos` numerado; `as_is` (papéis, nunca nomes); `to_be` sobre o que a plataforma já faz (fit-to-standard, depois fit-gap fechado).
  - `requisitos_funcionais`: id `RF-nn`, job (situação, motivação, resultado, nas palavras do usuário), história, critérios de aceite numerados (`CA-nn`, Dado/Quando/Então ou limite medível), prioridade MoSCoW.
  - `requisitos_nao_funcionais`: id `RNF-nn`, atributo (tempo de resposta, disponibilidade, volume, retenção, privacidade, acessibilidade), **número**, como medir, fonte (→ `volumes` de E2). Sem número = 🔴.
  - `o_dificil`: os 2–3 requisitos que um CRUD simples não atende, e por quê; `assumido_simples`: o resto, por escrito.
  - `conjunto_rotulado`: casos reais (ids e códigos), saída esperada, papel de quem rotulou, data; inclui casos que a regra não mostrou.
  - `metrica_de_sucesso`: métrica, definição, linha de base (→ E2), meta, data de leitura.
  - `dados_pessoais`: só as categorias, com ponteiro para `lgpd.md` §3.
  - `registro_de_mudanca`: cada "ah, e também…" com o trade-off.
- **Responsável:** `consultor-de-erp` (processos, fit-gap); `product-manager` (jobs, histórias, critérios, métrica); owner conduz toda conversa com a equipe.
- **Portão:** nenhum critério de aceite com 🔴; todo RNF com número; desenho TO-BE confirmado pelo dono do processo; conjunto rotulado aprovado pelo owner.
- **Já coberto por:** `noc-operation-discovery` passos 2–5; `consultor-de-erp` fases 0–2; `product-manager` (spec, §3–§6 e §9 do canon); `noc-questionnaire` 🟢. Novo aqui 🟡: o campo `o_dificil` sai do `system-design-process.md` passo 2 e entra na especificação, para decidir se E8 existe.

### E6 · Estrutura, entidades e eventos

- **Objetivo:** dizer onde cada função mora e o que o sistema guarda e registra. É a etapa 3 do vídeo ("quem faz o quê"), mais o que o vídeo só mostrou de passagem: os **estados** do item (`pending → updated → completed`).
- **Modelo:**
  - `alocacao`: função · órgão/capacidade · camada (L0–L3) · status (existe · estender por seam · novo) · quem carrega (do `product-architect`).
  - `entidades` (novo 🟡): nome · lido de qual RF · onde mora (tabela, armazenamento de arquivos, fornecedor) · dono (produto/órgão) · nível de acesso (`platform|org|service|public`).
  - `estados_e_eventos` (novo 🟡): por entidade, os estados e, por transição, o evento no passado (`proposta_aceita`), o comando que o causa e quem emite (ator ou política). É o EventStorming do `system-design-process.md` §2.1, em forma de tabela.
  - `metricas_habilitadas`: que métricas os eventos permitem calcular (→ `metrica_de_sucesso` de E5).
  - `variantes`: o que muda por cliente vira configuração datada, depois pacote, nunca fork.
- **Responsável:** `product-architect` (alocação, variantes); `architect` ratifica camada, armazenamento e seams.
- **Portão:** toda função tem uma casa; nenhum "por produto X"; toda mudança de estado tem um evento; a métrica de E5 sai de eventos nomeados.
- **Já coberto por:** `product-architect`; `architect`; `event-oriented-architecture.md`; `measurement-by-design.md`; keeper `check_measurable_by_design` 🟢. **Lacuna:** não há um modelo preenchível de entidades + estados + eventos no nível da especificação 🔴.

### E7 · Contrato

- **Objetivo:** fixar uma vez a forma de cada endpoint, para que back e front construam a mesma coisa. É a etapa 5 do vídeo.
- **Modelo:** por endpoint: caminho + método · campos de entrada e tipos · forma da resposta (envelope ou não, nomes exatos) · códigos de status e erros tipados · nível de acesso · para endpoints com efeito: estado depois, taxonomia de erro, rigidez, o que fica obsoleto · `registra` / `métricas` · `CA` que cada endpoint satisfaz.
- **Responsável:** tech-lead (com back e front).
- **Portão:** contrato colado nos dois briefs; cada CA aponta para o teste que o prova.
- **Já coberto por:** `noc-contract-first` (passos 1–6); `noctus.dev.ac_matrix` 🟢.

### E8 · Desenho técnico (só se E5 marcou um difícil)

- **Objetivo:** provar que os requisitos difíceis aguentam o caso extremo. É o coração do vídeo.
- **Modelo:** o do `system-design-process.md` §1 passos 8–13: desenho mínimo por fluxo → registro de quatro colunas (`temos` · `quebra porque` · `adicionamos` · `problema novo`) → portão de componente (que número falha sem ele, quanto custa por mês, que falha nova traz) → passe de escala (só os degraus que os números pedem) → passe de falhas (§1.2) → ADR.
- **Responsável:** `architect`.
- **Portão:** cada RNF difícil foi atacado com o valor extremo e o desenho aguenta; passe de falhas respondido; custo mensal estimado.
- **Já coberto por:** `system-design-process.md` e `system-design-casebook.md` 🟢. Sem difícil, a etapa é pulada e o dossiê registra "CRUD assumido" (E5).

### E9 · Construção

- **Objetivo:** pôr fatias em produção, com dado real.
- **Modelo:** por fatia: `branch` · `RF/CA` cobertos · `contrato` (→ E7) · `tela` (padrão de tela de trabalho: cabeçalho com um botão primário, abas, lista com pílula de estágio, gaveta para formulários, estados de carregamento; `work-screen-standard.md` §3–§6) · `wiring` (dado real e CRUD próprio) · `commit` com `AC:` e `Spec:`.
- **Responsável:** engenheiros; tech-lead despacha e integra pela fila de merge.
- **Portão:** fatia em produção, passa no conjunto rotulado da parte que cobre, `noc-wiring-audit` sem pendência, testes citando os CA.
- **Já coberto por:** `noc-verify-seed`, `noc-self-branch`, `noc-branch-dispatch`, `noc-organ-consume-check`, `noc-cache-writes`, `noc-wiring-audit`, `ui-ux-rules`, `work-screen-standard.md` 🟢.

### E10 · Testes e homologação

- **Objetivo:** o cliente confirma que dá para operar com segurança.
- **Modelo (novo 🟡):** `casos_de_teste` ligados a processo (→ catálogo de E5) e ao conjunto rotulado · critérios de entrada e saída · `execucoes` (data, quem, resultado) · `defeitos` (gravidade, status) · `aceite` (quem assina, data, ressalvas).
- **Responsável:** `consultor-de-erp` prepara; usuários-chave executam; owner colhe o aceite.
- **Portão:** aceite assinado; nenhum defeito que bloqueia o uso real.
- **Já coberto por:** `consultor-de-erp` fase 4 (critérios); `noc-operation-discovery` fase 2 (conjunto rotulado como oráculo); `noc-iterate` para agentes de IA 🟢. **Lacuna:** modelo preenchível de homologação e termo de aceite 🔴.

### E11 · Go-live e adoção

- **Objetivo:** virar a operação para o sistema e fazer as pessoas usarem.
- **Modelo:** `checklist_prontidao` (dados migrados e reconciliados, usuários criados, treino feito, suporte combinado, plano de volta) · `go_no_go` (data, quem decidiu) · `kit_adocao` (mapa de pessoas por papel com bloqueio ADKAR, pontos de conversa honestos, vitória cedo, material de treino) · `metricas_de_adocao` (do uso real).
- **Responsável:** owner decide o go; `implantador` (adoção); `consultor-de-erp` (prontidão, dados); steward (deploy).
- **Portão:** go aprovado pelo owner; adoção revista semanalmente até estabilizar.
- **Já coberto por:** `consultor-de-erp` fases 3b, 5, 6, 7; `noc-operation-discovery` passo 7; `noc-ship` 🟢. **Lacunas:** checklist de go-live preenchível 🔴; o evento `go_live` não existe no funil do Core (playbook §7.2) 🔴.

### E12 · Medição e melhoria

- **Objetivo:** provar o resultado, com o mesmo número medido do mesmo jeito.
- **Modelo:** por métrica de E5 e por achado de E2: `linha_de_base` · `resultado` · janela · consulta · veredito (atingiu · não atingiu · inconclusivo) · próximos achados.
- **Responsável:** `product-analyst` (veredito); `consultor-de-erp` (relatório mensal do registro de achados).
- **Portão:** veredito escrito; só ganho medido aparece para fora (caso de sucesso, site).
- **Já coberto por:** `product-analyst`; ficha de achado (`resultado`); `decision_log` 🟢.

---

## 3. O dossiê do projeto (a espinha)

Inspirado no quadro único do vídeo: uma página por projeto, com as etapas empilhadas na ordem e cada uma apontando para os seus artefatos, em vez de copiá-los. 🟡

```
# Dossiê <projeto_id> — <operação>

| Etapa | Status (não iniciada · em andamento · saída aprovada · pulada) | Data da saída | Quem aprovou | Artefatos (caminhos) |
|---|---|---|---|---|
| E0 … E12 | … | … | … | … |

## Decisões (só acréscimo)        | Data | Decisão | Escolhido | Quem |
## Perguntas abertas              (numeradas, com opções)
## Registro de mudança            | Data | Pedido | Trade-off | Decisão |
## Rastreio                       RF/RNF → CA → teste → commit → fatia em produção → métrica
```

- **Onde fica:** NoctusAI interna → no repositório (`project-history/<projeto>/`); One e clientes → na pasta privada da organização (fora do repositório público). 🟢 (regra "Onde ficam os resultados" do `consultor-de-erp`)
- **Por que uma espinha e não mais um processo:** cada etapa já tem dono e procedimento; o que falta é **um lugar** que diga em que etapa o projeto está, o que saiu de cada uma e o que liga o requisito ao teste e ao resultado. 🟡
- **Rastreio já parcialmente automático:** `noctus.dev.ac_matrix` liga especificação → CA → testes → commits 🟢; o dossiê só completa as pontas (diagnóstico antes, métrica depois).

---

## 4. Lacunas (onde não temos nada)

| # | Lacuna | Etapa | Efeito hoje | Sugestão |
|---|---|---|---|---|
| L1 | Não há **id de projeto** nem **dossiê** que ligue diagnóstico → proposta → especificação → branches → go-live → métrica | todas | os artefatos ficam espalhados (pasta privada, `projects/<slug>/spec/`, rascunho, cards do Core) e ninguém sabe em que etapa o projeto está | modelo de dossiê (§3) |
| L2 | Não há **modelo de abertura** (termo de abertura com escopo assinado, usuários-chave, regras de mudança) | E4 | o trabalho pago começa sem escopo escrito; pedido novo entra sem trade-off | modelo E4 |
| L3 | Requisitos **não funcionais com número** não têm campos fixos para projeto de cliente; os volumes só aparecem como entradas de preço | E2, E5 | E8 volta ao cliente para perguntar pico, maior arquivo, retenção | bloco `volumes` em E2 e tabela RNF em E5 |
| L4 | Não há **modelo de entidades + estados + eventos** no nível da especificação (EOA e EventStorming existem como padrão, não como formulário) | E6 | o evento e a métrica aparecem só na hora do código, quando o keeper reclama | modelo E6 |
| L5 | Não há **modelo de homologação nem termo de aceite** | E10 | o "aceite" do cliente não tem forma nem registro | modelo E10 |
| L6 | Não há **checklist de go-live** preenchível, e o evento `go_live` não existe no funil do Core | E11 | o tempo "ganho → go-live" não é medido (playbook §7.2) | modelo E11 + evento (decisão do tech-lead) |
| L7 | **Mudança de escopo com o cliente** (aditivo): o registro de mudança do `product-manager` é interno; não há o lado contratual | E4–E9 | pedido novo vira trabalho sem preço nem prazo | modelo de pedido de mudança + `legal-advisor` |
| L8 | **Portões não são conferidos por ferramenta**: nada impede E9 sem E5 fechada (só `ac_matrix` cobre CA ↔ teste) | todas | a ordem depende de disciplina | depois do piloto: uma checagem simples do dossiê (status das etapas anteriores); avaliar com `tooling-engineer` só se a ordem for quebrada de novo |
| L9 | **Caminho da pasta privada** em conflito (`consultor-de-erp/<org>/` × `discovery/<org>/`) | E1–E5 | dois lugares para o mesmo cliente | já é a pergunta Q6 do playbook |
| L10 | `consultor-de-erp` e `implantador` estão numa worktree, não confirmados em `origin/dev` | E2–E11 | metade das etapas depende de agentes ainda em teste | integrar os agentes antes do piloto |

---

## 5. Recomendação

1. **Modelos agora, skill no segundo uso.** 🟡 Pela nossa regra "procedimento repetido → skill em N≥2", ainda não há repetição: nenhum projeto passou pelas etapas completas. Recomendo:
   - **agora:** um conjunto de modelos — o dossiê (§3) e os quatro que faltam (abertura E4, entidades/estados/eventos E6, homologação e aceite E10, checklist de go-live E11), mais o bloco `volumes` (E2) e a tabela RNF (E5) acrescentados aos modelos que já existem;
   - **piloto:** rodar o dossiê em um projeto interno da NoctusAI e na One (as duas primeiras operações do `consultor-de-erp`), depois no primeiro cliente — três pilotos, como manda a cadência "pilot-products-first";
   - **no segundo projeto que repetir o caminho:** criar a skill.
2. **A skill, quando vier: `noc-project-spec`** (ou `noc-especificacao-projeto`). 🟡 Ela **roteia**, não refaz: abre o dossiê, diz qual é a próxima etapa, chama a skill ou agente que já cobre essa etapa e confere o portão. Gatilhos sugeridos: "especificar o projeto", "abrir projeto do cliente", "em que etapa está o projeto", "próxima etapa". Deve caber no orçamento de listagem de skills (`skill-creator`).
3. **Não mexer no que já funciona.** `noc-operation-discovery` continua sendo o procedimento de E5 (e de E11, adoção); `noc-contract-first` continua sendo E7; `system-design-process.md` continua sendo E8. A skill nova só os encadeia.
4. **Onde ficam os modelos:** proposta 🟡 — junto da skill quando ela existir (`.claude/skills/noc-project-spec/templates/`); até lá, nesta pasta de planos, para o piloto. Quem decide é o tech-lead.
5. **Antes do piloto:** resolver L9 (caminho da pasta privada) e L10 (integrar os dois agentes), senão o piloto começa com dois lugares e dois agentes que podem não estar no `dev`.

---

## 6. Perguntas para o owner

**M1. Começar pelos modelos e deixar a skill para o segundo projeto?**
a) sim, modelos agora e skill no segundo projeto **(rec.)** · b) skill v0 em teste já agora · c) só o dossiê, sem os quatro modelos novos

**M2. Qual é o primeiro piloto?**
a) um projeto interno da NoctusAI **(rec., sem dado de cliente)** · b) a One · c) o primeiro cliente do diagnóstico gratuito

**M3. O dossiê do cliente mora onde?**
a) na pasta privada da organização, igual aos outros resultados do `consultor-de-erp` **(rec.)** · b) no repositório, anonimizado

**M4. O evento `go_live` entra no funil do Core?**
a) sim, como etapa e evento, para medir "ganho → go-live" **(rec.)** · b) não por enquanto, fica no dossiê

---

## Fontes

- Inspiração: Renato Augusto, *ARQUITETANDO O YOUTUBE NA PRÁTICA | SYSTEM DESIGN*, YouTube, 16/02/2026, https://www.youtube.com/watch?v=JBivKeZVex0 (acesso em 11/12/2026).
- `project-history/plans/modelo-de-negocio/playbook-diagnostico-gratuito.md` (§2–§8) e `roteiro-reuniao-diagnostico.md` 🟢
- `.claude/worktrees/consultor-de-erp-agent/.claude/agents/consultor-de-erp.md` (fases 0–8, ficha do achado, fit-gap, oportunidades) 🟡 lido numa worktree
- `.claude/skills/noc-operation-discovery/SKILL.md` (v0.2.0) 🟢
- `.claude/skills/noc-contract-first/SKILL.md` (v1.0.0) 🟢
- `.claude/agents/product-manager.md`, `.claude/agents/product-architect.md`; `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/product-management-canon.md` §3, §9 🟢
- `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/system-design-process.md` (§1, §1.1, §1.2, §2.1) e `system-design-casebook.md` §1 🟢
- `KNOWLEDGE-BASE/CONTEXT/PATTERNS/frontend/work-screen-standard.md` (§3–§6) 🟢

**Não verificado:** se `consultor-de-erp` e `implantador` já estão em `origin/dev`; se existe em algum outro lugar do repositório um modelo de aceite ou de go-live preenchível (procurei nos canons e skills citados acima, não no repositório inteiro); a existência do `erp-consultant-canon.md` fora da worktree do agente.
