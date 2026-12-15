# Banco de perguntas — Aula 6.6 — Cache: o que guardar e como invalidar

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- cache; fonte da verdade → §2, §4
- cache-aside em três passos; acerto (*hit*) e erro (*miss*) → §2
- dado velho; TTL; invalidação por evento; contrato da entrada → §3
- apagar depois do commit; a corrida que sobra; travas de leitura e gravação com versão → §3; A3 (*lease*)
- despejo (LRU, LFU) × escrita (write-through) × invalidação → §3
- write-through × cache-aside: quando cada um → A4
- os três testes (muito pedido, aceita atraso, muda pouco) → §4
- "perder uma chave custa experiência, nunca correção" → §4
- tenant (identificador do cliente) em toda chave → §4
- avalanche; voo único; renovar antes; servir o velho; cache de negativos → §5; A3
- taxa de acerto → A1

**2. Números e contas**
- leitura no cache pela rede 0,1–0,5 ms × consulta indexada de alguns ms: ganho ~10×, não milhares → §2; memória local ~100 ns → aula 1.1 §3
- pedidos ao banco = pedidos × (1 − taxa de acerto) → A1
- tempo médio = acerto × t_cache + erro × (t_cache + t_banco + t_gravação) → A1
- pedidos na avalanche ≈ pedidos por segundo × tempo da busca → A3
- TTL de 10 s no pico = uma avalanche a cada 10 s → §5

**3. Como fazer**
- comandos do Redis: `SET … EX`, `GET`, `TTL` (−1, −2), `DEL`, `INFO stats` (hits/misses), `CONFIG GET maxmemory-policy` → A2
- apagar depois do commit no código (gancho "depois da confirmação") → §3; A2
- trava de voo único com `SET … NX EX` → A3
- provocar o dado velho e cronometrar → §7
- escrever o contrato da entrada (chave com tenant, atraso aceito, evento) → §3, §4

**4. Julgamento**
- o que vai para o cache: os três testes → §4
- decisões leem a fonte da verdade; o cache serve para mostrar → §4
- comece pela consulta mais repetida medida; não cacheie tudo → §7
- TTL curto demais na chave quente gera avalanche → §5
- write-through só onde a leitura logo depois da escrita é comum → A4
- voo único por processo costuma bastar; trava no Redis quando não → A3

**5. Crenças erradas**
- "cache é milhares de vezes mais rápido" — fica do outro lado da rede: ~10× → §2
- "LRU resolve o dado velho" — LRU é despejo → §3
- "apagar antes do commit é mais seguro" — o leitor regrava o valor antigo → §3
- "o id do relatório basta na chave" — relatório servido à empresa errada → §4
- "TTL curto resolve o dado velho sem custo" — avalanche a cada vencimento → §5
- "pode decidir pelo cache se ele estiver quente" — saldo depois do Pix → §4
- "cachear tudo acelera tudo" — memória cara e disputada; dado velho em todo lugar → §7
- "write-through dispensa invalidação" — mudança por outro caminho não passa por ele → A4

**6. Casos reais**
- vitrine de e-commerce na Black Friday (aplicação de referência) → §1, §5
- Facebook, *Scaling Memcache at Facebook*, NSDI 2013: *leases* contra a gravação de valor velho e contra a avalanche → A3
- proxy de relatório com chave sem tenant (ponte do especialista, E1) → §4

**7. Ligações**
- vem de: 1.1 (memória × disco); 3.1 (o temporário precisa ser cópia); 3.3 (commit); 6.3 (a consulta mais repetida, o halo); 6.5 (sessão num cache compartilhado); 6.2 (a cauda, para o tempo do erro)
- vai para: 6.7 (CDN, `stale-while-revalidate`); módulo 13 (fonte e idade de cada cópia)
- confunde-se com: despejo × invalidação; cache × réplica; cache-aside × write-through; TTL × contrato inteiro

**Lacunas encontradas e o que foi feito:**
- não havia a conta da taxa de acerto (quanto chega ao banco, tempo médio) → A1;
- o exercício pede provar o dado velho e contar consultas, sem ensinar a olhar o Redis → A2;
- voo único e "servir o velho" só nomeados, sem o como fazer nem a conta da avalanche → A3, com o caso do Facebook;
- write-through só definido, sem quando usar → A4;
- glossário dizia LFU = "o menos usado no total" (impreciso) → corrigido.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar o cache-aside e quanto ele ganha de verdade;
- **O2** · calcular a carga no banco e o tempo médio a partir da taxa de acerto;
- **O3** · escrever o contrato de uma entrada e pôr o apagar depois do commit, explicando a corrida que sobra;
- **O4** · diferenciar despejo, escrita e invalidação, e cache-aside de write-through;
- **O5** · decidir o que vai para o cache, com a chave certa (tenant), sabendo que o cache nunca decide;
- **O6** · prever a avalanche, calcular o tamanho dela e escolher a defesa;
- **O7** · encontrar no Redis o TTL de uma chave, a taxa de acerto e a política de despejo.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique os três passos do cache-aside e o que é um acerto e um erro.
- *Gabarito:* (1) o servidor pergunta ao cache; se está lá (acerto), devolve. (2) Se não está (erro), busca no banco. (3) Grava uma cópia no cache antes de responder; o próximo pedido acerta e o banco nem fica sabendo.
- *Erro típico:* pôr o cache "no caminho" do banco, como se o banco consultasse o cache. No cache-aside, quem fala com os dois é o servidor.

**P2 · O1 · refutar · → §2; aula 1.1 §3**
Um colega diz: "Redis é memória e o banco é disco, então o cache é milhares de vezes mais rápido". Responda com números.
- *Gabarito:* buscar na memória **local** leva ~100 ns, mas o cache fica do outro lado da rede: uma leitura nele leva 0,1–0,5 ms. Uma consulta com índice no banco leva alguns milissegundos (e muitas vezes o banco já tem os dados quentes na memória dele). O ganho é da ordem de 10×; o maior ganho é o banco parar de repetir trabalho.
- *Erro típico:* comparar memória local com disco girando e esquecer a ida e volta pela rede.

**P3 · O2 · calcular · → A1**
Uma rota recebe 6.000 pedidos por segundo. Leitura no cache: 0,4 ms; consulta no banco: 6 ms; gravar a cópia: 0,4 ms. (a) Com 80% de acerto, quantos pedidos chegam ao banco e qual o tempo médio? (b) E com 97%?
- *Gabarito:* (a) 6.000 × 0,2 = 1.200/s no banco. Erro = 0,4 + 6 + 0,4 = 6,8 ms; média = 0,8 × 0,4 + 0,2 × 6,8 = 0,32 + 1,36 = 1,68 ms. (b) 6.000 × 0,03 = 180/s; média = 0,97 × 0,4 + 0,03 × 6,8 ≈ 0,388 + 0,204 ≈ 0,59 ms. Os últimos pontos de acerto cortam o banco em quase 7×.
- *Erro típico:* usar só 6 ms no erro (esquecer a leitura no cache e a gravação) ou achar que de 80% para 97% "melhora 17%".

**P4 · O2 · interpretar · → A1; A2**
No Redis do clone, `INFO stats` mostra `keyspace_hits:180000` e `keyspace_misses:120000`. A chave usada é `org:7:pedidos:2026-12-15T14:03:27`. O que esses números dizem, e qual a causa provável?
- *Gabarito:* taxa de acerto = 180.000 ÷ 300.000 = 60%: 40% das leituras ainda vão ao banco. A chave tem a hora exata até o segundo: cada segundo cria uma chave nova, que quase ninguém reaproveita. Tire a parte que nunca se repete da chave (e confira o TTL com `TTL`).
- *Erro típico:* "aumentar a memória do Redis". O problema não é despejo, é chave que não se repete.

**P5 · O3 · decidir · → §3, §4**
Escreva o contrato da entrada "horário de funcionamento de uma loja", mostrado na página da loja num app com várias lojas (clientes). A loja muda o horário umas duas vezes por ano.
- *Gabarito:* chave com o tenant, por exemplo `org:<id>:loja:<id>:horario`; atraso aceito: alguns minutos (um TTL de 5–15 min é razoável, porque o dado quase não muda e o atraso não causa decisão errada); evento que invalida: "horário alterado", apagando a chave **depois** do commit da alteração. Passa nos três testes: muito pedido, aceita atraso, muda pouco.
- *Erro típico:* contrato só com TTL (sem evento) ou TTL de segundos "por segurança", que só gera tráfego e avalanches.

**P6 · O3 · interpretar · → §3**
O registro de uma alteração mostra, em ordem: `t1 · escritor: DEL org:3:destaques` · `t2 · leitor: GET → (nil)` · `t3 · leitor: SELECT destaques → "verão"` · `t4 · leitor: SET org:3:destaques "verão" EX 300` · `t5 · escritor: COMMIT ("inverno")`. O que aconteceu, por quanto tempo o erro dura, e qual a ordem certa?
- *Gabarito:* o escritor apagou antes de confirmar. O leitor encontrou o cache vazio, leu o banco ainda sem a mudança ("verão") e regravou o valor velho. Ele fica até o TTL vencer: até 300 s. A ordem certa é confirmar (t5) e só depois apagar.
- *Erro típico:* culpar o leitor ou o TTL. O erro é a ordem do escritor.

**P7 · O3 · explicar · → §3; A3**
Mesmo apagando depois do commit, sobra uma corrida rara. Explique qual é e o que a fecha.
- *Gabarito:* um leitor leu o valor antigo **antes** do commit, demorou, e grava esse valor no cache **depois** do apagar. A cópia velha fica até o TTL vencer, que é a rede de segurança. Para fechar de vez: travas de leitura (a permissão de buscar, *lease*, do Facebook, que perde a validade quando a chave é apagada) ou gravações com versão.
- *Erro típico:* "depois do commit não existe mais corrida". Existe, só é rara.

**P8 · O4 · diferenciar · → §3**
Diferencie despejo, estratégia de escrita e invalidação, com um exemplo de cada.
- *Gabarito:* despejo decide o que sai quando a memória enche (LRU: o usado há mais tempo; LFU: o usado com menos frequência). Estratégia de escrita decide como se grava (write-through: cache e banco juntos). Invalidação tira o dado que ficou velho (TTL; apagar no evento). Só a invalidação trata dado velho.
- *Erro típico:* chamar LRU de "invalidação".

**P9 · O4 · refutar · → §3; A2**
Um colega diz: "configurei `maxmemory-policy allkeys-lru`, então não vamos mais ter dado velho". Responda.
- *Gabarito:* `allkeys-lru` é política de despejo: escolhe o que sai quando a memória enche, pelo uso recente. Uma entrada velha e muito pedida é justamente a que **fica**. Dado velho se trata com TTL e apagar no evento.
- *Erro típico:* concordar, porque "o LRU tira o que é antigo". Tira o que é pouco usado, não o que está desatualizado.

**P10 · O4 · diferenciar · → A4**
Quando o write-through ajuda mais que o cache-aside, e o que ele não resolve?
- *Gabarito:* ajuda quando o dado é lido logo depois de escrito (o perfil que a pessoa acabou de editar): a próxima leitura já acerta. Não resolve mudança feita por outro caminho (script, outro serviço), então TTL e invalidação continuam; e custa memória com entradas que ninguém lê. Grave o cache depois do commit.
- *Erro típico:* "write-through deixa o cache sempre igual ao banco". Só para o que passa por ele, e só se o commit deu certo.

**P11 · O5 · decidir · → §4**
Para cada dado, diga se vai para o cache e por quê: (a) o cardápio de um restaurante no app de entrega; (b) o limite de crédito usado para aprovar uma compra; (c) o número de curtidas mostrado num post; (d) o estoque usado para confirmar a reserva de um produto.
- *Gabarito:* (a) sim: muito pedido, aceita atraso, muda pouco. (b) não para decidir: aprovar compra é decisão e lê a fonte da verdade. (c) sim: muito pedido, um atraso de segundos não muda nada. (d) não para decidir: reservar estoque lê a fonte da verdade (o estoque **mostrado** na vitrine pode vir do cache). Regra: perder ou atrasar a chave pode custar experiência, nunca correção.
- *Erro típico:* recusar (d) e (b) "porque mudam muito". O motivo é que são decisões.

**P12 · O5 · decidir · → §4**
Num sistema com muitas empresas clientes, a chave do relatório mensal é `relatorio:mensal:2026-11`. O que pode dar errado, e como você reescreve?
- *Gabarito:* a primeira empresa que pedir grava o relatório dela nessa chave, e todas as outras recebem o relatório dela: vazamento de dados entre clientes. A chave leva o identificador do cliente: `org:<id>:relatorio:mensal:2026-11`.
- *Erro típico:* tratar como problema de dado velho ("põe TTL curto"). É problema de isolamento.

**P13 · O5 · explicar · → §4**
O que quer dizer "perder uma chave do cache pode custar experiência, nunca correção"? Como você testa se o seu sistema segue a regra?
- *Gabarito:* o cache é só cópia para mostrar; decisões leem a fonte da verdade. Se o cache for apagado inteiro, o sistema fica mais lento, mas continua certo. Teste: apague o cache (num ambiente de teste) e confira que nenhuma decisão muda e nenhum dado se perde, só o tempo de resposta sobe.
- *Erro típico:* "o cache precisa ter backup". Se ele precisa de backup, está guardando o que deveria estar no banco.

**P14 · O6 · calcular · → A3; §5**
A chave `org:2:vitrine` recebe 8.000 pedidos por segundo, tem TTL de 20 s e a busca no banco leva 60 ms. (a) Sem defesa, quantos pedidos vão ao banco quando ela vence, e quantas vezes por minuto isso acontece? (b) Com voo único por processo, em 4 cópias do app?
- *Gabarito:* (a) ≈ 8.000 × 0,06 = 480 consultas iguais de uma vez; a cada 20 s, 3 vezes por minuto. (b) até 4 (uma por cópia), o que costuma bastar; uma trava no Redis (`SET … NX EX`) reduz a 1.
- *Erro típico:* responder "8.000" (todos os pedidos do segundo) ou "1" sem lembrar que a trava em memória é por processo.

**P15 · O6 · decidir · → §5; A3**
Robôs pedem produtos com ids que não existem (`produto:999999`, `produto:999998`…), umas 2.000 vezes por segundo, e cada pedido vai ao banco. Qual defesa da aula resolve, e que cuidado ela pede?
- *Gabarito:* cache de negativos: guardar também "não existe", com TTL **curto**, para esses pedidos pararem no cache. O cuidado é o TTL curto: se o produto for criado depois, o "não existe" some logo (ou é apagado no evento de criação). Para ids sempre diferentes, combine com um limite de pedidos por origem.
- *Erro típico:* "não dá para cachear o que não existe". Dá, e é o que protege o banco.

**P16 · O7 · achar · → A2**
No clone, você quer saber (a) quanto falta para a chave `org:1:destaques` vencer, (b) a taxa de acerto do cache e (c) o que o Redis faz quando a memória enche. Que comando usa para cada um e o que lê na saída? O que significa `TTL` responder `-1`?
- *Gabarito:* (a) `TTL org:1:destaques` → segundos que faltam (`-2` se não existe). (b) `INFO stats` → `keyspace_hits ÷ (keyspace_hits + keyspace_misses)`. (c) `CONFIG GET maxmemory-policy` → por exemplo `allkeys-lru`. `-1` significa que a chave **não tem** TTL: nunca vence sozinha, e o dado velho só sai por evento ou despejo; é um contrato faltando.
- *Erro típico:* ler `-1` como "venceu". Vencida/inexistente é `-2`.

**P17 · O3 · interpretar · → §9, A2**
O contrato da entrada diz "atraso aceito: 2 min · invalida em: pedido alterado · sistema com várias organizações". A IA escreveu `cache.set(f"pedidos:{cliente_id}", dados)` e, ao salvar, `with db.transaction(): salvar(pedido); cache.delete(chave)`. No `redis-cli`, `TTL pedidos:42` devolve `-1`. Quais são os três erros?
- *Gabarito:* (1) a chave não tem o identificador da organização: `org:{org_id}:pedidos:{cliente_id}`, senão o dado de uma organização pode ser servido a outra; (2) a gravação saiu sem TTL (`TTL` = −1, a chave nunca vence): faltou `EX 120`; (3) o apagar está dentro da transação: vai para depois do commit (no gancho do framework), senão um rollback apaga à toa e outro pedido pode reler o valor antigo antes da confirmação.
- *Erro típico:* conferir só se o cache "funciona" (acerta) e não se cumpre o contrato.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2 · O2: P3, P4 · O3: P5, P6, P7, P17 · O4: P8, P9, P10 · O5: P11, P12, P13 · O6: P14, P15 · O7: P16 (e P4).
- Tipo → perguntas: explicar P1, P7, P13 · calcular P3, P14 · achar P16 · diferenciar P8, P10 · decidir P5, P11, P12, P15 · refutar P2, P9 · interpretar P4, P6, P17. Total: 17.
- Ponteiros externos: aula 1.1 §3 (memória ~100 ns × SSD × HD; conferida). Anterior à 6.6. A 6.2 (cauda) é citada no A1 como ligação, sem cobrança.
- Teste da aula: mantidas as 3 perguntas do roteiro, agora com ponteiro (→ §3; → §3; → §4); equivalem a P6, P9 e P13.
- Item do mapa sem seção: nenhum. Releitura como aluno: P3, P4 dependem de A1; P14 de A3 (conta ensinada com outros números); P16 de A2.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): narração sem mudança (840 palavras antes e depois). Criado o "Para aprofundar" com A1 (taxa de acerto: carga no banco, tempo médio, por que fica baixa), A2 (comandos do Redis; apagar depois do commit no código), A3 (conta da avalanche, voo único por processo × trava no Redis, servir o velho; caso do Facebook, NSDI 2013) e A4 (cache-aside × write-through). Correção de precisão: glossário dizia que o LFU tira "o menos usado no total"; agora "o usado com menos frequência (no Redis, contagem que decai com o tempo)". Glossário com taxa de acerto, trava de voo único e *lease*. Teste da aula com ponteiros. Lacunas que ficaram: gravação com versão (§3) é só nomeada, sem o como fazer; não é cobrada além do nome (destino: módulo 13, fonte e idade das cópias, se o dono quiser aprofundar).
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.824 palavras (Aprofundando: 984).
- 2026-12-15 (Com a IA como demonstração): a seção §9 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §9 continuam valendo; +1 pergunta de interpretar a saída da IA (P17, → §9).
