# Banco de perguntas — Aula 11.2 — Réplicas de leitura e atraso de replicação

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("explicar réplicas e o dado velho que elas causam") e com a ficha do módulo 11.

**1. Conceitos**
- primária, réplica, log de mudanças → §2
- atraso de replicação; consistência eventual → §2
- leitura de decisão × leitura de exibição → §3
- ler as próprias escritas; posição no log (LSN) → §4, A2
- leituras monotônicas → §4, A4
- roteamento automático de leitura; a armadilha da mesma requisição → §6
- réplica × CQRS → §7
- réplica × backup → A4

**2. Números e contas**
- atraso normal (milissegundos a poucos segundos) × problema (minutos) → §2
- mudanças devidas = atraso × taxa de escrita → A3
- tempo para alcançar = fila ÷ (taxa de aplicação − taxa de escrita) → A3
- leitura somada das réplicas → A3
- réplica fixa por usuário = id % nº de réplicas → A4

**3. Como fazer**
- medir o atraso: `pg_stat_replication` (`replay_lag`, bytes), `now() − pg_last_xact_replay_timestamp()`, `SHOW REPLICA STATUS` (`Seconds_Behind_Source`) → A1
- implementar ler as próprias escritas com `pg_current_wal_lsn()` e `pg_last_wal_replay_lsn()` → A2
- separar conexão de escrita e lista de leitura → §7
- prender a requisição que escreveu à primária → §6

**4. Julgamento**
- "o que acontece se esta leitura vier alguns segundos atrasada?" → §3
- decisão à primária, dentro da transação; regra no banco quando der → §3
- réplica atrasada sai do rodízio; alarme → §5
- qual leitura aceita atraso é decisão de produto → §5, §7

**5. Crenças erradas (e o que as refuta)**
- "toda leitura pode ir à réplica" → refuta: saldo de R$ 1.000 na réplica permite transferir duas vezes (§3)
- "esperar alguns segundos resolve o próprio post" → refuta: com atraso de minutos falha; a posição no log funciona com qualquer atraso (§4, A2)
- "o roteamento automático é seguro" → refuta: criar e buscar na mesma requisição devolve "não encontrado" (§6)
- "réplica = CQRS" → refuta: réplica copia o mesmo modelo (§7)
- "atraso `NULL` no MySQL = zero" → refuta: é replicação parada (A1)
- "atraso que cresce de madrugada = réplica com problema" → refuta: sem escritas na primária, o relógio da última transação envelhece sozinho (A1)
- "réplica é backup" → refuta: o `DELETE` errado replica em milissegundos (A4)

**6. Casos reais**
- "postei e não apareceu no meu perfil" (comportamento observável; a técnica é comum, não o desenho interno do app) → §1, §4

**7. Ligações**
- vem de: 11.1 (réplicas aliviam leitura), 3.3 (transação), 6.6 (cache e dado velho), 7.8 (restaurar backup)
- vai para: 11.3 (esperar ou não a réplica), 11.4 (nível de consistência por operação), 13.6 (CQRS), módulo 12 (consistência)
- confunde-se com: cache (também é cópia velha), CQRS, backup

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar como primária, réplicas e log funcionam e de onde vem o atraso.
- **O2** diferenciar leitura de decisão de leitura de exibição, ler as próprias escritas de leituras monotônicas, e réplica de backup.
- **O3** decidir para onde vai cada leitura, inclusive dentro de uma requisição que escreveu.
- **O4** medir o atraso numa réplica real e interpretar a saída.
- **O5** calcular quanto a réplica está devendo e quanto demora para alcançar.
- **O6** criticar configurações (de colegas ou da IA) que mandam leituras de decisão para a réplica.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Explique, com as palavras "log de mudanças" e "ordem", como uma réplica vira uma cópia completa da primária, e por que ela fica atrás.
- *Gabarito:* cada mudança que a primária grava entra num registro em ordem; a réplica lê esse registro e aplica as mesmas mudanças, na mesma ordem. Como ler e aplicar leva tempo, existe uma janela entre a primária confirmar e a réplica mostrar: o atraso.
- *Erro típico:* "a réplica copia o banco inteiro de tempos em tempos". Ela aplica mudança por mudança, continuamente.

**P2 · O2 · diferenciar · → §3**
Classifique cada leitura como decisão ou exibição: (a) quantidade de seguidores no perfil; (b) "este cupom ainda tem uso disponível?" antes de aplicar; (c) lista de produtos da categoria; (d) "o usuário é administrador?" antes de liberar a exclusão.
- *Gabarito:* (a) exibição; (b) decisão; (c) exibição; (d) decisão. A pergunta que decide: o que acontece se vier alguns segundos atrasada? Em (b) o cupom é usado além do limite; em (d) alguém recém-rebaixado ainda apaga.
- *Erro típico:* marcar (d) como exibição porque "é só uma leitura do perfil". Ler para permitir uma ação é decisão.

**P3 · O3 · decidir · → §3**
O saldo de uma carteira digital é R$ 600. O cliente paga R$ 400 e, um segundo depois, tenta pagar mais R$ 400. O sistema confere o saldo numa réplica com 2 s de atraso. O que acontece, e como fica o certo?
- *Gabarito:* a réplica ainda mostra R$ 600, e o segundo pagamento passa: saldo −R$ 200. O certo: a conferência do saldo vai à primária, dentro da mesma transação do débito, e uma restrição no banco recusa saldo negativo.
- *Erro típico:* "diminuir o atraso para 100 ms resolve". Reduz a chance, não elimina; decisão não lê de cópia.

**P4 · O3 · decidir · → §6**
Uma rota "criar endereço" grava o endereço e, na linha seguinte, busca a lista de endereços do cliente para devolver na resposta. Com roteamento automático ligado, o endereço novo às vezes não aparece. O que está acontecendo, e qual a regra?
- *Gabarito:* a busca da lista cai na réplica, que ainda não recebeu a escrita feita milissegundos antes. Regra: depois que uma requisição escreve, o resto dela fica na primária (e leituras dentro de transação vão junto com ela).
- *Erro típico:* "pôr um `sleep` de 1 segundo antes da busca". Chute de tempo falha com atraso maior e deixa toda resposta mais lenta.

**P5 · O2 · diferenciar · → §4, A4**
Qual a diferença entre "ler as próprias escritas" e "leituras monotônicas"? Dê o sintoma que cada uma corrige.
- *Gabarito:* ler as próprias escritas: quem escreveu vê a própria escrita logo em seguida (sintoma: "postei e não apareceu"). Leituras monotônicas: o usuário nunca vê o dado voltar no tempo entre duas leituras (sintoma: aparece, some, aparece, porque cada leitura caiu numa réplica diferente).
- *Erro típico:* tratar as duas como a mesma garantia. A primeira é sobre a própria escrita; a segunda vale até para o que os outros escreveram.

**P6 · O4 · achar · → A1**
Você quer saber, na primária do PostgreSQL, quanto cada réplica está atrasada para aplicar. Que visão você consulta, e qual coluna lê?
- *Gabarito:* `pg_stat_replication`, uma linha por réplica; a coluna `replay_lag` (tempo até aplicar) e, se quiser em bytes, `pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)`.
- *Erro típico:* olhar `write_lag`. Gravar o log na réplica não é aplicá-lo; quem lê da réplica depende do `replay`.

**P7 · O4 · interpretar · → A1**
Às 4h, o alarme disparou: `now() − pg_last_xact_replay_timestamp()` numa réplica marca 25 minutos. A primária não recebeu nenhuma escrita desde 3h35, e a diferença de posição no log entre primária e réplica é zero. A réplica tem problema?
- *Gabarito:* não. Sem escritas na primária, não há transação nova para aplicar, e o relógio da última transação aplicada envelhece sozinho. Posição no log igual = réplica em dia. Corrija o alarme: compare posições ou use uma batida periódica.
- *Erro típico:* tirar a réplica do rodízio e acordar alguém. O número mede outra coisa quando não há escrita.

**P8 · O4 · interpretar · → A1**
`SHOW REPLICA STATUS\G` numa réplica MySQL mostra `Seconds_Behind_Source: NULL`. O painel exibe isso como "0 s". Está tudo bem?
- *Gabarito:* não: `NULL` quer dizer que a replicação está parada (as linhas de execução de replicação não estão rodando). A réplica está congelada e vai ficando cada vez mais velha. O painel precisa tratar `NULL` como o pior caso.
- *Erro típico:* ler `NULL` como zero. Ausência de número não é atraso nenhum; é ausência de replicação.

**P9 · O5 · calcular · → A3**
Uma réplica está 45 s atrás. A primária escreve 800 mudanças por segundo, e a réplica consegue aplicar 1.100 por segundo. Quantas mudanças ela está devendo, e em quanto tempo alcança, se a carga não mudar?
- *Gabarito:* dívida = 45 × 800 = **36.000 mudanças**. Ela recupera 1.100 − 800 = 300 por segundo: 36.000 ÷ 300 = **120 s** (2 minutos).
- *Erro típico:* dividir a dívida pela taxa de aplicação inteira (36.000 ÷ 1.100 ≈ 33 s). Enquanto alcança, a primária continua escrevendo; só a diferença reduz a fila.

**P10 · O5 · calcular · → A3**
Agora a primária escreve 1.200 por segundo, e a mesma réplica aplica 1.100. O que acontece com o atraso ao longo de 10 minutos, e o que você faz?
- *Gabarito:* a fila cresce 100 mudanças por segundo: em 600 s, mais 60.000 mudanças de atraso, e o atraso em tempo só aumenta. Tirar a réplica do rodízio de leitura e investigar (máquina mais fraca, consulta longa nela, disco).
- *Erro típico:* "ela alcança quando o pico passar". Pode alcançar, mas enquanto isso serve dado cada vez mais velho; e se o pico durar, nunca alcança.

**P11 · O3 · achar · → A2**
Descreva os passos para que o autor de um comentário o veja logo em seguida, usando a posição no log no PostgreSQL, sem mandar todas as leituras dele para a primária.
- *Gabarito:* depois de gravar, pegar `pg_current_wal_lsn()` na primária e guardar na sessão do usuário; na leitura seguinte, perguntar à réplica `pg_last_wal_replay_lsn() >= '<posição>'::pg_lsn`; se for verdade, ler da réplica; se não, outra réplica ou a primária.
- *Erro típico:* guardar a hora da escrita e mandar à primária "por 5 segundos". Chute de tempo falha com atraso maior; a posição funciona com qualquer atraso.

**P12 · O2 · refutar · → A4**
Um colega diz: "temos três réplicas, então não precisamos mais de backup". Responda.
- *Gabarito:* a réplica copia tudo, inclusive o erro: um `DELETE` sem `WHERE` na primária chega às réplicas em milissegundos. Réplica protege contra a máquina que cai; contra o erro de quem escreve, só o backup e a restauração testada.
- *Erro típico:* "basta parar a réplica a tempo". O atraso normal é de milissegundos; ninguém para a réplica a tempo.

**P13 · O6 · interpretar · → §9, §3, §6**
A IA gerou: `def pode_sacar(conta, valor): return conn_leitura.query("SELECT saldo FROM contas WHERE id=%s", conta) >= valor`, e, na rota de cadastro, `conn_escrita.insert(cliente)` seguido de `conn_leitura.get(cliente.id)`. Aponte os dois problemas.
- *Gabarito:* (1) `pode_sacar` é leitura de decisão feita na conexão de leitura (réplica): tem de ir à primária, dentro da transação do saque. (2) No cadastro, a busca logo após a escrita cai na réplica: a requisição que escreveu deve ficar na primária até o fim.
- *Erro típico:* corrigir só o saldo e deixar o "criar e buscar". Os dois são os vícios que a aula manda conferir.

**P14 · O6 · refutar · → §7**
Um colega diz: "com réplicas de leitura já estamos fazendo CQRS". Responda.
- *Gabarito:* réplica é o mesmo modelo de dados copiado. CQRS separa modelos diferentes para escrever e para ler (assunto do módulo 13). A réplica é só a porta de entrada da ideia.
- *Erro típico:* concordar porque "leitura e escrita estão separadas". Separar máquinas não é separar modelos.

**P15 · O6 · interpretar · → §9, A1, A2**
A IA configurou: "na réplica, alarme quando `now() - pg_last_xact_replay_timestamp()` passar de 10 s" e "depois de salvar um pedido, espere 1 s e leia da réplica". Na primeira semana, o alarme tocou toda madrugada, entre 3h e 5h, quando quase não há pedidos; e, numa tarde de pico, clientes viram "pedido não encontrado" logo depois de comprar. Explique os dois sintomas e corrija.
- *Gabarito:* madrugada: sem escrita na primária, esse número sobe sem parar com a réplica em dia; é falso alarme. Compare as posições no log, ou grave uma batida na primária a cada poucos segundos (A1). Pico: esperar 1 s é chutar um tempo; no pico o atraso passou de 1 s. Guarde o LSN depois de gravar e só leia da réplica que já passou dele; se não passou, outra réplica ou a primária (A2).
- *Erro típico:* subir o limite do alarme para uma hora. O alarme deixa de tocar de madrugada e também deixa de avisar o atraso de verdade.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§9, A1–A4); nenhuma aponta aula posterior. P14 cita o módulo 13 só como "onde aprofunda"; a resposta se apoia em §7.
- Objetivos cobertos: O1 (P1), O2 (P2, P5, P12), O3 (P3, P4, P11), O4 (P6, P7, P8), O5 (P9, P10), O6 (P13, P14, P15).
- Tipos: explicar (P1), calcular (P9, P10), achar (P6, P11), diferenciar (P2, P5), decidir (P3, P4), refutar (P12, P14), interpretar (P7, P8, P13, P15).
- Exercício: os passos 1 a 3 usam §3–§4 (e A2 para o "como" de ler as próprias escritas); o passo 4 é simulação guiada pela IA.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (medir o atraso: `pg_stat_replication`, `pg_last_xact_replay_timestamp()` e a armadilha sem escrita, `Seconds_Behind_Source` e o `NULL`), A2 (ler as próprias escritas pela posição no log, com `pg_current_wal_lsn()` e `pg_last_wal_replay_lsn()`), A3 (contas: dívida, tempo para alcançar, leitura somada) e A4 (réplica fixa por usuário; réplica não é backup). Glossário: LSN, batida. Teste com ponteiros; a resposta 3 passou a mencionar a posição no log, como §4 ensina. Narração sem mudança (939 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhuma.
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
