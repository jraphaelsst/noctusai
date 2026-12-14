# E11 · Go-live e adoção <projeto_id>

> Modelo v0.1 · responsável: owner decide o go; `consultor-de-erp` (prontidão e dados, fases 3b, 5, 6, 7); `implantador` (adoção: kit da fase 4 do `noc-operation-discovery`); steward (deploy, skill `noc-ship`).
> Entrada: termo de aceite de E10. Agentes em `origin/feat/consultor-de-erp-agent` (`.claude/agents/implantador.md`, `consultor-de-erp.md`) até entrarem no `dev`.

## 1. Dados

| Item | Instrução | Feito? | Evidência |
|---|---|---|---|
| fontes | sistemas e planilhas de origem, com dono | | |
| mapeamento | campo de origem → campo de destino, com regra de limpeza | | |
| carga de teste | rodada numa org de teste; contagem antes = depois | | |
| reconciliação | totais conferidos com o usuário-chave (quantidade, valores, saldos) | | |
| estado inicial | dado legado entra com um evento `imported_initial_state` (EOA §5.4); a história vale a partir da virada | | |
| carga final | data, hora e quem rodou | | |

## 2. Acessos

| Item | Instrução | Feito? |
|---|---|---|
| usuários | criados por papel, com o papel mínimo necessário | |
| licenças e módulos | licença ativa e módulos ligados por `module_enablement` | |
| integrações | credenciais do cliente conectadas e testadas (WhatsApp, Google, Vista, …) | |
| acessos antigos | quem perde acesso ao sistema velho e quando | |

## 3. Treino e adoção (kit do `implantador`)

| Item | Instrução | Feito? | Arquivo |
|---|---|---|---|
| mapa de pessoas | por papel: o que muda para ele e o bloqueio ADKAR (consciência, desejo, conhecimento, habilidade, reforço) | | |
| pontos de conversa | argumentos honestos por papel, sem prometer o que os dados não sustentam | | |
| vitória cedo | a primeira coisa que melhora visivelmente na primeira semana | | |
| material de treino | curto, por papel e por processo, com objetivo medível | | |
| treino feito | data e papéis treinados | | |
| suporte | canal, responsável e horário combinados com o cliente | | |

## 4. Volta atrás

| Campo | Instrução | Valor |
|---|---|---|
| gatilho | o que faz voltar (ex.: defeito bloqueante sem correção em 4 h; perda de dado) | |
| como voltar | passos: deploy anterior (`deploy_image` faz rollback automático da imagem), sistema velho reaberto, dados de volta | |
| até quando dá para voltar | depois disso, só corrigir para frente | |
| quem decide | papel | |

## 5. Go / no-go

| Campo | Valor |
|---|---|
| data e hora da virada | |
| checklist 1–4 completo? | |
| `predeploy_check` e CI verde | _obrigatório (prod é o primeiro contato)_ |
| decisão | go · no-go (motivo) |
| quem decidiu | owner |
| evento | registrar `go_live` no funil do Core quando existir (lacuna L6); até lá, a data fica no dossiê |

## 6. Vigia da primeira semana

| Dia | Uso real (eventos por papel) | Defeitos novos | Chamados de suporte | Bloqueio de adoção visto | Ação |
|---|---|---|---|---|---|
| D+1 | | | | | |
| D+2 | | | | | |
| D+3 | | | | | |
| D+5 | | | | | |
| D+7 | | | | | |

**Métricas de adoção** (de eventos, nunca de impressão): _usuários ativos por papel / usuários previstos; processos rodados no sistema / processos rodados fora; tempo até a primeira tarefa feita por papel._

---

## Portão de saída E11

- [ ] dados reconciliados e assinados pelo usuário-chave
- [ ] todos os usuários com acesso; acessos antigos com data de corte
- [ ] treino feito para todos os papéis; suporte combinado
- [ ] plano de volta escrito, com gatilho e prazo
- [ ] go aprovado pelo owner, com data
- [ ] primeira semana vigiada todos os dias marcados; ações registradas
- [ ] revisão semanal de adoção agendada até estabilizar; E12 com data de leitura
