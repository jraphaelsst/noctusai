# Aula 6.6 — Cache: o que guardar e como invalidar

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~11,6 min de narração (≈ 2.034 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 775 · Aprofundando 984 · Com a IA 275 |
| Objetivo | Ao final, o aluno usa cache-aside, sabe o que é write-through e TTL, e escreve o contrato de cada entrada do cache: quanto atraso ela aceita e que evento a invalida; protege o banco contra a avalanche; põe o tenant (`org_id`) em toda chave; e sabe que perder uma chave do cache pode custar experiência, nunca correção. |
| Pré-requisito | Aulas 6.3 e 6.5 · Aula 1.1 (memória × disco) · Aula 3.3 (transações) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V33` (vídeo inteiro, vira o laboratório do exercício: o fluxo em três passos [08:31–11:02], o dado velho [12:32–14:31], o TTL [24:00–26:32], os três testes antes de cachear [27:31–29:31]) · `E1:V17` [19:30–21:01] (cache na frente da página do evento) · `E1:V27` [43:00–44:30] (os links mais acessados em cache) · ponte `E1:V49` [08:00–17:01] (cache de relatório por um proxy, chave sem tenant) · S3 L04, L05 (G6); insights I1-78, I1-79 · docs do Redis (`SET` com `EX`, despejo `allkeys-lru`/`allkeys-lfu`) · RFC 5861 (`stale-while-revalidate`) · Nishtala et al., *Scaling Memcache at Facebook*, NSDI 2013 (a corrida do apagar e os *leases*) |
| Precisão (⚠ do mapa) | LRU/LFU é **despejo**, não invalidação; write-through é estratégia de **escrita**; invalidação é TTL ou apagar no evento · apagar a chave **depois do commit**, que não fecha toda corrida (um leitor que buscou o valor antigo antes do commit pode gravá-lo depois do apagar): o TTL é a rede de segurança; *leases* ou gravação com versão fecham a corrida · avalanche (*stampede*) e a trava de voo único · velocidade: um `GET` no cache pela rede leva tipicamente 0,1–0,5 ms (RAM local é ~100 ns, mas o cache fica do outro lado da rede); o ganho contra uma consulta indexada é da ordem de 10×, mais o alívio do banco; o protocolo do Redis é mais leve que o HTTP, mas a ida e volta pela rede continua existindo |
| Aplicação de referência | vitrine de e-commerce na Black Friday (as "categorias em destaque") · perfil de uma conta muito seguida, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro para a seção que ensina. Banco completo (16 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" com A1 (a conta da taxa de acerto), A2 (comandos do Redis que o exercício pede; apagar depois do commit no código), A3 (voo único com trava, conta da avalanche, servir o velho; caso do Facebook, NSDI 2013) e A4 (cache-aside × write-through); glossário: LFU corrigido (frequência, não total); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a "arquitetura atual" (P1): **Cliente** → **Balanceador** → três **Servidor (API)** → **Banco de dados**. Uma vitrine genérica de loja mostra "Categorias em destaque". Milhares de pontos pedem a mesma coisa; o Banco ganha o halo de alerta (P2), com a mesma consulta repetida em volta dele: "SELECT … destaque" × 5.000/s (valores de exemplo).

**NARRAÇÃO:**
Black Friday. Cada pessoa que abre a loja vê a mesma vitrine, com as mesmas categorias em destaque. E, para cada uma, o servidor pergunta ao banco a mesma coisa, milhares de vezes por segundo.
O banco está fazendo o mesmo trabalho de novo e de novo. É para isso que existe o **cache**.

### 2. Cache-aside em três passos (≈ 1 min)

**TELA:** o fluxo numerado. A peça **Cache** entra ao lado do Servidor, fora do caminho do banco. (1) Servidor → Cache: "tem 'destaques'?" → "não" (miss). (2) Servidor → Banco: busca. (3) Servidor → Cache: grava a cópia, com um anel de contagem regressiva em volta da chave (P21). Segundo pedido: (1) → "sim" (hit), e o banco fica apagado. Embaixo, duas réguas: "cache pela rede: 0,1–0,5 ms" e "consulta indexada no banco: alguns ms" (valores típicos).

**NARRAÇÃO:**
O cache é uma memória rápida, guardada fora do banco, com cópias de respostas prontas. O padrão mais usado se chama **cache-aside**, o cache ao lado, e tem três passos.
Um: o servidor pergunta ao cache se a resposta já está lá. Se está, devolve e acabou.
Dois: se não está, o servidor busca no banco.
Três: antes de responder, ele grava uma cópia no cache. O próximo pedido encontra a cópia, e o banco nem fica sabendo.
Quanto se ganha? Muita gente diz que é milhares de vezes. Não é. O cache fica em memória, mas do outro lado da rede: uma leitura nele costuma levar uma fração de milissegundo. Uma consulta com índice no banco leva alguns milissegundos. O ganho é da ordem de dez vezes, e o maior ganho é outro: **o banco para de repetir trabalho**.

### 3. O dado velho e o contrato de cada entrada (≈ 1 min 20 s)

**TELA:** a equipe de produto troca os destaques na tela de cadastro. O Banco muda para "inverno"; o Cache ainda mostra "verão", na cor de alerta. Então um cartão de contrato se prende à chave: "atraso aceito: 5 min (TTL)" e "invalida em: evento 'destaques alterados'". O evento acontece: a moldura de transação (P20) fecha no Banco, e só **depois** dela uma seta apaga a chave no Cache. Por fim, três caixas separadas: "despejo: LRU, LFU (o que sai quando a memória enche)", "escrita: write-through (grava no cache e no banco juntos)", "invalidação: TTL, apagar no evento".

**NARRAÇÃO:**
O preço do cache é o **dado velho**. A equipe troca as categorias em destaque, o banco muda, e o cache continua mostrando as antigas.
Por isso toda entrada do cache precisa de um contrato com duas linhas.
Primeira: **quanto atraso ela aceita**. Isso é o **TTL**, o tempo de vida: depois dele, a cópia some sozinha e o próximo pedido busca de novo.
Segunda: **que evento a invalida**. Quando os destaques mudam, quem muda apaga a chave. E apaga **depois** de a transação confirmar. Se apagar antes, outro pedido pode reler o valor antigo e colocá-lo de volta no cache. Depois do commit ainda sobra uma corrida rara: alguém leu o valor antigo antes e o grava no cache logo após o apagar. O TTL é a rede de segurança; para fechar de vez, existem travas de leitura ou gravações com versão.
Três famílias que costumam ser confundidas. O **despejo**, como o LRU, decide o que sai quando a memória enche; não tem nada a ver com dado velho. A estratégia de **escrita**, como o write-through, grava no cache e no banco ao mesmo tempo. E a **invalidação**, com TTL ou apagando no evento, é o que tira o dado velho.

### 4. O que pode ir para o cache (≈ 1 min)

**TELA:** três testes como portões: "muito pedido?", "aceita atraso?", "muda pouco?". A vitrine passa pelos três. Um cartão "saldo da conta" para no segundo portão com um ✗. Embaixo, o Cache se esvazia de repente: o sistema fica mais lento, mas a resposta continua certa. Depois, duas chaves lado a lado: "relatorio:42" com um ✗ na cor de alerta e "org:7:relatorio:42" com ✓.

**NARRAÇÃO:**
Um dado vai bem no cache quando passa em três testes: é muito pedido, aceita algum atraso e muda pouco. A vitrine passa nos três. O saldo de uma conta, não: ninguém aceita ver o saldo antigo depois de um Pix.
Daí sai a regra mais importante da aula: **perder uma chave do cache pode custar experiência, nunca correção.** Decisões, como aprovar um pagamento ou reservar um estoque, leem a fonte da verdade. O cache serve para mostrar. Se ele for apagado inteiro, o sistema fica mais lento, mas continua certo.
E num sistema com vários clientes, **toda chave leva o identificador do cliente**. Um relatório guardado como "relatório quarenta e dois" pode ser servido à empresa errada. Guardado como "organização sete, relatório quarenta e dois", não.

### 5. A avalanche (≈ 55 s)

**TELA:** o anel de contagem regressiva da chave "destaques" chega a zero no meio do pico. No mesmo instante, cinco mil pontos (valores de exemplo) encontram o cache vazio e correm juntos para o Banco, que ganha o halo. Rebobina: agora só um ponto vai ao Banco com uma etiqueta "voo único", e os outros esperam na frente do Cache e recebem a mesma resposta. Por fim, pontos pedindo "produto 999999", que não existe, atravessam o cache vazio e batem no Banco; uma chave "produto 999999: não existe" entra no Cache com um anel curto, e os pontos param nela.

**NARRAÇÃO:**
Um risco que quase ninguém conta. A chave mais pedida vence no meio do pico. Milhares de pedidos chegam ao mesmo tempo, não encontram nada no cache e vão todos juntos ao banco. É a **avalanche**. Um TTL de dez segundos numa Black Friday gera uma avalanche a cada dez segundos.
As defesas: deixar só um pedido buscar no banco enquanto os outros esperam o resultado dele, o chamado **voo único**. Renovar a chave um pouco antes de ela vencer. Ou servir a cópia velha por alguns segundos enquanto uma nova é buscada.
E guarde também o "não existe", com um tempo de vida curto. Senão, quem pede o que não existe passa direto pelo cache e vai sempre ao banco.

### 6. O que você abre mão (≈ 15 s)

**TELA:** uma balança: "banco aliviado, resposta rápida" × "dado velho, memória paga, mais uma peça".

**NARRAÇÃO:**
A troca: você alivia o banco e responde mais rápido, e paga com dado velho, com memória e com mais uma peça para operar.

### 7. Da prática (≈ 30 s)

**TELA:** um Servidor e o Cache disputando uma mesma barra de memória. Depois, um cronômetro ao lado da vitrine: o banco muda e o cronômetro conta até a tela mudar também.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não saia colocando cache em tudo. Memória é cara e disputada. Comece pela consulta mais repetida que você mediu, escreva o contrato e só então ligue o cache.
E provoque o dado velho de propósito: mude o banco por fora e cronometre quanto tempo a tela leva para mudar. É o jeito mais rápido de entender o seu TTL.

### 8. Aprofundando (≈ 5 min 35 s)

**TELA:** o título "Aprofundando" entra, com quatro cartões numerados: "A1 · a conta da taxa de acerto", "A2 · o cache por dentro (Redis)", "A3 · como fazer o voo único", "A4 · cache-aside × write-through".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o como fazer.
A conta da taxa de acerto. Como olhar o cache por dentro. Como fazer o voo único, e quanto ele economiza. E quando gravar no cache junto com o banco.

#### A1 — A conta da taxa de acerto

**TELA:** um contador com dois lados: "acertos" e "erros". A fórmula: "taxa de acerto = acertos ÷ (acertos + erros)". Depois, a conta do banco (valores de exemplo): "4.000/s × (1 − 0,90) = 400/s ao banco" e, embaixo, "4.000/s × (1 − 0,99) = 40/s". Uma seta entre as duas: "÷ 10".

**NARRAÇÃO:**
A **taxa de acerto**, em inglês *hit rate*, é a fração dos pedidos que encontram a resposta no cache. Acertos divididos pelo total.
Ela decide duas coisas.
A primeira é quanto chega ao banco: os pedidos vezes um menos a taxa de acerto.
Com quatro mil pedidos por segundo e noventa por cento de acerto, chegam quatrocentos por segundo ao banco. Subindo para noventa e nove por cento, chegam quarenta.
Repare: os últimos pontos valem mais. De noventa para noventa e nove, o banco recebe dez vezes menos.

**TELA:** dois caminhos lado a lado (valores de exemplo). "acerto: cache 0,3 ms". "erro: cache 0,3 + banco 4 + gravar 0,3 = 4,6 ms". A média se monta: "0,9 × 0,3 + 0,1 × 4,6 = 0,27 + 0,46 ≈ 0,73 ms". Ao lado, o histograma da aula 6.2 com os pedidos de 4,6 ms acesos na cauda.

**NARRAÇÃO:**
A segunda é o tempo médio. No acerto, você paga só a leitura no cache. No erro, paga três coisas: a leitura no cache, a consulta no banco e a gravação da cópia.
Com valores de exemplo: o acerto custa zero vírgula três milissegundo. O erro, quatro vírgula seis.
Com noventa por cento de acerto, a média fica perto de zero vírgula setenta e três milissegundo.
A média melhora. Mas lembre da aula seis ponto dois: quem cai no erro continua esperando os quatro vírgula seis milissegundos, e eles aparecem na cauda.

**TELA:** três cartões, "por que a taxa fica baixa": "TTL curto para a frequência dos pedidos" · "chave com uma parte que nunca se repete (ex.: `destaques:2026-12-15T10:31:07`)" · "memória pequena: o despejo tira antes de reaproveitar".

**NARRAÇÃO:**
E por que uma taxa de acerto fica baixa? Três motivos comuns.
O TTL é curto demais para a frequência dos pedidos.
A chave tem uma parte que nunca se repete, como a hora exata ou o identificador da requisição. Cada pedido cria uma chave nova, que ninguém reaproveita.
Ou a memória é pequena, e o despejo tira as chaves antes de elas serem reaproveitadas.

#### A2 — Olhar o cache por dentro: comandos do Redis

**TELA:** um terminal: `docker exec -it <nome do contêiner> redis-cli`. Uma tabela se monta, uma linha por comando, e cada comando roda no terminal com a saída ao lado:

| Comando | O que faz | O que ler na saída |
|---|---|---|
| `SET org:7:destaques "<json>" EX 300` | grava a chave com TTL de 300 s | `OK` |
| `GET org:7:destaques` | lê a chave | o valor, ou `(nil)` se não existe (um erro do cache) |
| `TTL org:7:destaques` | quanto falta para a chave vencer | segundos; `-1` = sem TTL (perigo: nunca vence sozinha); `-2` = não existe |
| `DEL org:7:destaques` | apaga a chave (a invalidação por evento) | `1` se apagou, `0` se não existia |
| `INFO stats` | estatísticas | `keyspace_hits` e `keyspace_misses`: a taxa de acerto é hits ÷ (hits + misses) |
| `CONFIG GET maxmemory-policy` | a política de **despejo** | por exemplo `allkeys-lru`; `noeviction` faz o Redis recusar gravações quando a memória enche |

**NARRAÇÃO:**
O Redis é o cache em memória mais usado. Para falar com ele direto, use o `redis-cli`. Num contêiner, pelo `docker exec`, como na tela.
`SET` grava a chave. O `EX trezentos` no fim é o TTL, em segundos.
`GET` lê a chave. Se ela não existe, volta `nil`: é um erro do cache.
`TTL` diz quanto falta para a chave vencer. Dois valores especiais: menos um quer dizer que a chave não tem TTL. Isso é perigoso: ela nunca vence sozinha. Menos dois quer dizer que a chave não existe.
`DEL` apaga a chave. É a invalidação por evento.
`INFO stats` traz as estatísticas. Procure duas linhas: os acertos, `keyspace_hits`, e os erros, `keyspace_misses`. Com elas, você calcula a taxa de acerto.
E `CONFIG GET maxmemory-policy` mostra a política de despejo. Por exemplo, `allkeys-lru`. Cuidado com `noeviction`: com ela, o Redis recusa gravações quando a memória enche.

**TELA:** um trecho de código em três linhas, numeradas: "1 · salva os destaques no banco", "2 · confirma a transação (commit)", "3 · apaga a chave do cache". A linha 3 tem ✓. Ao lado, a mesma linha 3 movida para dentro da transação, com ✗ na cor de alerta. Embaixo, um cartão: "gancho do framework: *depois da confirmação, rode isto*".

**NARRAÇÃO:**
No código, "apagar depois do commit" quer dizer uma coisa concreta. A linha que apaga a chave vem **depois** da linha que confirma a transação, e não dentro dela.
Muitos frameworks têm um gancho para isso, algo como "depois da confirmação, rode isto". Use-o. Se a transação for desfeita, o que se chama *rollback*, a chave não é apagada à toa.

#### A3 — Como fazer o voo único, e quanto ele economiza

**TELA:** a chave "destaques" vence. Uma linha do tempo mostra a primeira busca ao banco levando "80 ms"; durante esse intervalo, pedidos continuam chegando a "5.000/s" e cada um também vai ao banco (valores de exemplo). A conta: "5.000/s × 0,08 s ≈ 400 buscas iguais". Depois, com voo único: "1".

**NARRAÇÃO:**
A conta da avalanche. Quando a chave vence, todo pedido que chega **enquanto a primeira busca ainda não voltou** também vai ao banco.
São, mais ou menos, os pedidos por segundo vezes o tempo da busca. Com cinco mil pedidos por segundo e uma busca de oitenta milissegundos, são uns quatrocentos pedidos iguais no banco de uma vez. E isso a cada vez que a chave vence.
Com voo único, é um.

**TELA:** dois jeitos de fazer. À esquerda, "dentro de um processo": três cópias do app, cada uma com uma trava em memória; chegam "até 3 buscas" ao banco. À direita, "entre todas as cópias": a trava no Redis:

```
SET trava:org:7:destaques 1 NX EX 5
→ OK      (você busca no banco e grava a cópia)
→ (nil)   (outro já está buscando: espere e leia o cache de novo)
```

**NARRAÇÃO:**
Existem dois jeitos de fazer o voo único.
O primeiro é dentro de um processo. Uma trava em memória faz os pedidos daquele processo esperarem o primeiro. É simples, mas cada cópia do app tem a sua: com três cópias, chegam até três buscas ao banco. Normalmente, isso basta.
O segundo vale entre todas as cópias: uma trava no próprio Redis. O comando da tela só grava se a chave não existir, por causa do `NX`, e vence sozinho em cinco segundos, pelo `EX cinco`. Assim, a trava não fica presa se o processo morrer.
Quem recebe `OK` busca no banco e grava a cópia. Quem recebe `nil` espera um pouco e lê o cache de novo.

**TELA:** um valor no cache com duas marcas de tempo: "fica velho em" e, mais adiante, "TTL real". Um pedido chega entre as duas: recebe o valor velho na hora (✓) e, em paralelo, dispara uma renovação com a trava. Um rótulo: "mesma ideia do `stale-while-revalidate` do HTTP (RFC 5861) → aula 6.7".

**NARRAÇÃO:**
E dá para servir o velho enquanto renova. Guarde, junto do valor, a hora em que ele fica velho, um pouco antes do TTL real.
Quem lê um valor velho, mas ainda presente, devolve esse valor na hora e dispara a renovação, com a trava, para só um renovar.
É a mesma ideia de um recurso do HTTP chamado *stale-while-revalidate*, que volta na aula de CDN.

**TELA:** um cartão de caso real: "*Scaling Memcache at Facebook* · NSDI, 2013". Dois problemas: "gravação de valor velho depois do apagar" e "avalanche". Uma peça para os dois: "permissão de buscar (*lease*)". O servidor de cache entrega a permissão a um cliente só; os outros esperam. Depois, a chave é apagada antes de o cliente gravar: a permissão fica riscada e a gravação do valor velho é recusada.

**NARRAÇÃO:**
Um caso real. O Facebook descreveu, num artigo de 2013, os dois problemas desta aula na escala dele: a gravação de valor velho depois do apagar, e a avalanche.
E usou a mesma peça para os dois: a **permissão de buscar**, em inglês *lease*.
No erro do cache, o servidor de cache entrega uma permissão a um cliente só. Os outros esperam e leem de novo.
E, se a chave for apagada antes de o cliente gravar, a permissão perde a validade, e a gravação do valor velho é recusada.

#### A4 — Cache-aside × write-through: quando cada um

**TELA:** lado a lado de estados (P7). À esquerda, "cache-aside": quem **lê** enche o cache, no erro. À direita, "write-through": quem **escreve** atualiza o banco e, depois do commit, o cache. Embaixo, três cartões: "ajuda: ler logo depois de escrever (o perfil editado)" ✓ · "custa: memória com o que ninguém lê; gravar antes do commit pode deixar no cache um valor que nunca existiu no banco" · "não dispensa TTL nem invalidação: script ou outro serviço não passam por ele".

**NARRAÇÃO:**
No **cache-aside**, quem lê enche o cache, quando dá erro. No **write-through**, quem escreve atualiza o cache junto com o banco.
O write-through ajuda quando o dado é lido logo depois de escrito, como o perfil que a pessoa acabou de editar. A próxima leitura já acerta.
Mas ele custa. Grava no cache coisas que talvez ninguém leia, ocupando memória. E, se o banco falhar depois de o cache ser gravado, o cache fica com um valor que nunca existiu no banco. Por isso, grave o cache **depois** do commit, como no apagar.
E ele não dispensa o TTL nem a invalidação. Um dado mudado por outro caminho, um script ou outro serviço, não passa pelo write-through.
A regra prática: comece com cache-aside, TTL e apagar no evento. Acrescente write-through só nas entradas em que ler logo depois de escrever é o caso comum.

### 9. Com a IA (≈ 1 min 35 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> Quero pôr cache na vitrine de destaques e no saldo da conta do cliente.
> Explique o cache-aside, quanto ele ganha e como evitar dado velho.
```

A resposta entra (exemplo plausível, resumido):

```
Cache-aside: procure no cache; se não houver, busque no banco e grave a cópia.
Ganho: o cache é memória, milhares de vezes mais rápido que o banco.
Dado velho: use a política LRU, que tira as entradas antigas.
O saldo também pode ir para o cache, com TTL de 1 minuto.
```

O cartão "confira" marca: a primeira linha com ✓; a segunda com ✗ na cor de alerta, "≈ 10×: o cache fica do outro lado da rede (§2)"; a terceira com ✗, "LRU é despejo, não invalidação (§3)"; a quarta com ✗, "o saldo não aceita atraso: experiência, nunca correção (§4)".

**NARRAÇÃO:**
Comece pelo básico. Peça o cache-aside, o ganho e como evitar dado velho, para a vitrine e para o saldo.
Os três passos estão certos.
O ganho está exagerado. O cache fica do outro lado da rede: o ganho é da ordem de dez vezes, e o maior é o banco parar de repetir trabalho.
A terceira linha confunde as famílias. LRU decide o que sai quando a memória enche. O que tira o dado velho é o TTL e o apagar no evento.
E o saldo reprova no teste do atraso. Ninguém aceita ver o saldo antigo depois de um Pix. O cache serve para mostrar; decisões leem a fonte da verdade.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido, com o contrato colado: "atraso aceito: 5 min · invalida em: relatório alterado · sistema com várias organizações". "> Implemente o cache-aside desta rota com Redis." A resposta (trecho):

```
chave = f"relatorio:{relatorio_id}"
cache.set(chave, json.dumps(dados))

with db.transaction():
    salvar(relatorio)
    cache.delete(chave)
```

O cartão "confira" acende três itens, um de cada vez: "chave sem o identificador do cliente? ✗ → `org:{org_id}:relatorio:{id}` (§4)"; "`set` sem `EX` → `TTL` = −1, nunca vence (A2)"; "apaga dentro da transação? ✗ → depois do commit, no gancho do framework (A2)". Embaixo, o terminal do `redis-cli` confirma o segundo item: `TTL relatorio:42` → `(integer) -1`.

**NARRAÇÃO:**
Agora, o Aprofundando. Entregue o contrato escrito e peça o código. Ela escreve os três passos sem dificuldade. Confira três coisas, que ela erra com frequência.
A chave. Falta o identificador do cliente com mais frequência do que parece. Assim, o relatório quarenta e dois de uma empresa pode ser servido a outra.
O TTL. O contrato pedia cinco minutos, e a gravação saiu sem o `EX`. No `redis-cli`, o comando `TTL` devolve menos um: a chave nunca vence sozinha.
E o momento de apagar: aqui, dentro da transação. Se ela for desfeita, a chave sumiu à toa; e outro pedido pode reler o valor antigo antes da confirmação. Leve o apagar para depois do commit.
A IA escreveu o cache em segundos. Quem conferiu o contrato foi você.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cache-aside em três passos, um contrato por entrada, proteção contra a avalanche e o cliente em toda chave. O cache acelera a experiência; a correção mora no banco.
Na próxima aula: o cache levado para perto do usuário, a CDN.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega implementou assim: ao salvar os destaques, o código apaga a chave do cache e, em seguida, faz o commit. De vez em quando, a vitrine fica com os destaques antigos até o TTL vencer. Por quê, e qual é a ordem certa? (→ §3)
2. O LRU resolve o problema do dado velho? Por quê? (→ §3)
3. Por que o saldo de uma conta não deve ser decidido a partir do cache, e o que acontece com o sistema se o cache for apagado inteiro? (→ §4)

<details><summary>Respostas</summary>

1. Entre o apagar e o commit, outro pedido encontra o cache vazio, lê o valor antigo no banco (a transação ainda não confirmou) e grava esse valor de volta no cache, onde ele fica até o TTL vencer. A ordem certa é confirmar primeiro e apagar depois. O contrato da entrada tem as duas linhas: quanto atraso ela aceita (o TTL, a rede de segurança) e que evento a invalida (ver §3).
2. Não. O LRU é despejo: decide o que sai quando a memória enche. Uma entrada velha e muito pedida continua lá. Quem tira o dado velho é a invalidação (TTL ou apagar no evento) (ver §3).
3. Porque o cache pode estar atrasado, e decisões leem a fonte da verdade. Se o cache for apagado, o sistema fica mais lento (a experiência piora), mas continua correto (ver §4).
</details>

---

## Exercício (≈ 30 min, fora do vídeo)

Laboratório: o cache-aside no clone.

1. Escolha a consulta mais repetida que você mediu na aula 6.3. Escreva o contrato dela: chave (com o identificador do cliente, se o clone tiver vários), atraso aceito e evento que invalida.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar o cache-aside nessa rota, com um cache em memória (por exemplo, um Redis num contêiner). Antes de aceitar, explique você mesmo os três passos no código e confira se a chave é apagada **depois** do commit.
3. Prove o dado velho: mude o dado direto no banco e veja o cache mostrar o antigo até o TTL vencer. Depois, mude pela tela do clone e veja o evento apagar a chave.
4. Rode o teste de carga de novo. O halo saiu do banco? Para onde foi?
5. Bônus: faça a chave vencer no meio do teste e conte quantas consultas chegam ao banco nesse segundo. Depois ligue a trava de voo único e conte de novo.

## Frase-resumo

> **Cache-aside em três passos, um contrato por entrada (atraso aceito e evento que invalida), defesa contra a avalanche e o cliente em toda chave. Perder o cache custa experiência, nunca correção.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cache | memória rápida com cópias de respostas prontas, fora da fonte da verdade |
| Cache-aside | o servidor consulta o cache; se não acha, busca no banco e grava a cópia |
| Hit / miss | achou no cache / não achou |
| TTL (*time to live*) | tempo de vida de uma entrada; depois dele, ela some sozinha |
| Invalidação | tirar do cache a cópia que ficou velha: por TTL ou apagando no evento de escrita |
| Write-through | estratégia de escrita: grava no cache e no banco ao mesmo tempo |
| Despejo (LRU, LFU) | o que sai quando a memória enche: o usado há mais tempo (LRU), ou o usado com menos frequência (LFU; no Redis, uma contagem que vai decaindo com o tempo) |
| Cache de negativos | guardar também a resposta "não existe", com TTL curto, para pedidos de coisas inexistentes não irem sempre ao banco |
| Avalanche (*cache stampede*) | muitos pedidos encontram a mesma chave vencida e vão juntos ao banco |
| Voo único (*single flight*) | só um pedido busca no banco; os outros esperam o resultado dele |
| Contrato da entrada | as duas linhas de cada chave: quanto atraso aceita e que evento a invalida |
| Fonte da verdade | onde o dado original mora e onde as decisões leem; o cache é só cópia |
| Taxa de acerto (*hit rate*) | acertos ÷ (acertos + erros); o banco recebe pedidos × (1 − taxa de acerto) (A1) |
| Trava de voo único | chave gravada só se não existir (`SET … NX EX`), para uma única cópia buscar no banco (A3) |
| Permissão de buscar (*lease*) | a peça do cache do Facebook que deixa um cliente só buscar a chave e recusa a gravação de valor velho (A3) |
