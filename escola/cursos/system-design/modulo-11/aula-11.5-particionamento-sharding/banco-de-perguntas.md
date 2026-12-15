# Banco de perguntas — Aula 11.5 — Particionamento (sharding)

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("dividir dados entre máquinas, escolher a chave de partição e gerar identificadores sem o contador do banco") e com a ficha do módulo 11.

**1. Conceitos**
- partição (shard); nenhum banco guarda tudo → §1
- chave de partição; três qualidades (cardinalidade, espalhar, junto o que se lê junto) → §2
- consulta entre partições (perguntar a todos) → §2, §5
- faixa × hash; módulo (`%`); a mesma chave sempre no mesmo pedaço → §3
- chave composta canal + janela; multi-tenant (empresa como chave) → §4
- identificador fora do contador: UUID v4, UUID v7, 64 bits com o pedaço dentro; gerado na aplicação → §6
- hash estável × hash embutido → §9, A1
- índice secundário local × global → A2
- colocalização; tabela de referência → A3

**2. Números e contas**
- partição = hash % N (10 % 3 = 1) → §3
- janela de tempo = dias ÷ tamanho da janela, parte inteira → A4
- 16 × 8 bytes; 2⁴¹ ms ≈ 69 anos, 2¹³ = 8.192 pedaços, 2¹⁰ = 1.024 por ms → A4
- cardinalidade em ordem de grandeza (meia dúzia × milhões) → §2

**3. Como fazer**
- escrever o roteador com hash estável (`md5` → inteiro → `% n`) → A1
- pedir o particionamento ao banco: Citus `create_distributed_table`, `create_reference_table`; MongoDB `sh.shardCollection` → A3
- gerar UUID v7 (função do banco ou biblioteca) → A4
- conferir o hash que a IA usou → §9

**4. Julgamento**
- escolher pela consulta que mais importa (faixa × hash) → §3, §7
- a chave vem da entidade mais importante; o que se relaciona vai junto → §7
- índice local × global: custo da busca × custo da escrita → A2
- aumentar partições num log quebra a ordem por chave → §7
- UUID v7 como padrão para sistema novo; v7 revela a hora → §6, A4

**5. Crenças erradas (e o que as refuta)**
- "hash é o padrão e faixa é raridade" → refuta: partir por tempo é muito comum (§7)
- "`hash()` da linguagem serve para o roteador" → refuta: o hash de texto do Python muda a cada execução (§9, A1)
- "o contador automático continua servindo" → refuta: dois pedaços criam o pedido 1001 (§6)
- "UUID v4 é sempre a melhor escolha" → refuta: inserções espalhadas incham o índice (§6)
- "SaaS precisa virar microsserviços para ter uma boa chave" → refuta: empresa_id já está em quase todas as tabelas (§4)
- "particionar por ano é uma boa chave" → refuta: cardinalidade de meia dúzia (§2)
- "MD5 é inseguro, então não serve" → refuta: para espalhar chaves, só estabilidade e distribuição importam (A1)

**6. Casos reais**
- Discord (post público de 2017): canal + janela de 10 dias → §4, A4
- Instagram (2012): id de 64 bits com o pedaço dentro → §6, A4
- Twitter Snowflake (2010) → A4
- Kafka: hash da chave % partições (MurmurHash) → §7, A1

**7. Ligações**
- vem de: 11.1 (o degrau do sharding; partição na mesma máquina), 3.2 (chaves), 3.4 (índices em árvore), 11.3 A4 (contador e troca de primária)
- vai para: 11.6 (pontos quentes, mudar o N), módulo 12 (transação entre pedaços), módulo 13 (log particionado), 15.4a (placar)
- confunde-se com: partição na mesma máquina (11.1); réplica (11.1 §3)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é particionar e como a chave decide onde cada linha mora.
- **O2** diferenciar faixa de hash, índice local de global, e UUID v4 de v7 e de 64 bits.
- **O3** calcular a partição de uma chave, a janela de tempo e a capacidade de um id de 64 bits.
- **O4** decidir a chave e o tipo de particionamento pela consulta que mais importa.
- **O5** escrever um roteador com hash estável e pedir o particionamento a um banco real.
- **O6** criticar roteadores e geradores de id (de colegas ou da IA) com hash instável ou contador do banco.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Explique por que a chave de partição é "a decisão mais difícil de mudar depois", usando um exemplo.
- *Gabarito:* a chave decide onde cada linha mora; mudá-la significa mover quase todas as linhas para outros pedaços e reescrever as consultas que dependem dela. Ex.: uma loja partida por id do pedido que passa a querer tudo por cliente terá de mover os pedidos de cada cliente para um pedaço só, com o sistema no ar.
- *Erro típico:* "é difícil porque precisa mudar a configuração". A configuração é uma linha; o caro é mover os dados.

**P2 · O3 · calcular · → §3**
Com 6 partições por hash, para onde vão as chaves com hash 41, 60 e 5?
- *Gabarito:* 41 = 6 × 6 + **5** → P5; 60 = 6 × 10 + **0** → P0; 5 = 6 × 0 + **5** → P5. As partições vão de 0 a 5.
- *Erro típico:* responder P6 para algum caso, ou numerar de 1 a 6. O resto da divisão por 6 vai de 0 a 5.

**P3 · O2 · diferenciar · → §3**
Para um sistema de registros de acesso (logs) consultados sempre por período ("de 9h a 10h de ontem"), compare faixa por data e hash do id do registro: o que cada um ganha e paga?
- *Gabarito:* faixa por data: a consulta do período vai a um pedaço (ou poucos); paga com a escrita concentrada no pedaço do período atual. Hash do id: escrita espalhada por igual; paga com toda consulta de período perguntando a todos os pedaços.
- *Erro típico:* "hash sempre, porque espalha". Espalhar a escrita aqui custa a consulta que mais importa.

**P4 · O4 · decidir · → §2, §4**
Um app de academia vendido a 3.000 academias tem as tabelas alunos, treinos, check-ins e pagamentos, todas com `academia_id`. Quase toda tela mostra dados de uma academia só. Qual a chave, e que consulta passa a perguntar a todos?
- *Gabarito:* `academia_id`: milhares de valores, espalha bem (enquanto nenhuma for gigante, próxima aula) e mantém junto o que se lê junto. Passa a perguntar a todos: relatórios de toda a plataforma, como "check-ins por dia em todas as academias" (melhor calcular de vez em quando e guardar).
- *Erro típico:* escolher `aluno_id`. Espalha bem, mas a tela da academia passaria a juntar alunos de todos os pedaços.

**P5 · O4 · interpretar · → §2**
Avalie como chave de partição de uma tabela de pedidos: (a) `estado` (UF); (b) `status` do pedido; (c) `cliente_id`.
- *Gabarito:* (a) 27 valores, e São Paulo concentra muito mais carga: cardinalidade baixa e carga desigual. (b) meia dúzia de valores, e quase tudo fica em "entregue": ruim. (c) milhões de valores, espalha, e os pedidos de um cliente ficam juntos: boa, se a consulta principal é por cliente.
- *Erro típico:* aceitar `estado` porque "27 é mais que 3 partições". Cardinalidade baixa limita o número de pedaços e concentra a carga.

**P6 · O3 · calcular · → A4**
Um chat usa a chave canal + janela de 7 dias, contando os dias a partir de 1º de janeiro (dia 0). Em que janela cai uma mensagem do dia 20? E do dia 49? Quantas janelas um canal ativo há 3 anos ocupa?
- *Gabarito:* 20 ÷ 7 = 2,8 → janela **2**; 49 ÷ 7 = 7 → janela **7**. 3 anos ≈ 1.095 dias ÷ 7 ≈ **157 janelas**, cada uma um pedaço pequeno.
- *Erro típico:* arredondar 2,8 para 3. A janela é a parte inteira, sem arredondar.

**P7 · O5 · achar · → A1**
Escreva (ou descreva linha a linha) uma função que devolve a partição de uma chave de texto com hash estável, e diga por que ela não usa o `hash()` embutido do Python.
- *Gabarito:* `int(hashlib.md5(chave.encode()).hexdigest(), 16) % n`: MD5 do texto, convertido de hexadecimal para inteiro, resto por `n`. O `hash()` de texto do Python usa uma semente sorteada a cada execução (desde a 3.3), então a mesma chave cai em pedaços diferentes depois de reiniciar.
- *Erro típico:* testar `hash(42)` e concluir que é estável. Para inteiros pequenos é; para texto, não.

**P8 · O6 · interpretar · → §9, A1**
Depois de um deploy, o suporte recebe reclamações de clientes que "perderam o carrinho". O roteador é `hash(cliente_id_texto) % 8`, em Python, e o deploy reiniciou os processos. O que aconteceu?
- *Gabarito:* o hash embutido de texto mudou com a nova semente da execução: cada cliente passou a ser roteado para outro pedaço, onde o carrinho dele não existe. O dado não sumiu; está no pedaço antigo. Correção: hash estável (MD5, MurmurHash) e, para os carrinhos, migrar ou consultar o pedaço antigo.
- *Erro típico:* "o deploy apagou os dados". Nada foi apagado; o roteador perdeu o endereço.

**P9 · O2 · diferenciar · → A2**
As mensagens estão partidas por canal. Para a busca "mensagens do autor X", compare índice local e índice global.
- *Gabarito:* local: cada partição indexa os autores das próprias mensagens; gravar é simples, mas a busca pergunta a todas as partições. Global: um índice por autor, particionado por autor; a busca vai a uma partição, mas cada mensagem gravada mexe em dois lugares, e o índice costuma ser atualizado depois (a busca pode não ver a mensagem nova por um instante).
- *Erro típico:* "global é sempre melhor porque a busca é rápida". Paga na escrita e no atraso.

**P10 · O5 · achar · → A3**
Você usa PostgreSQL com Citus e quer que `pedidos` e `itens_do_pedido` fiquem distribuídos por empresa, com o JOIN entre eles local, e que `categorias` (200 linhas, lida por todos) esteja em toda máquina. Quais comandos?
- *Gabarito:* `SELECT create_distributed_table('pedidos', 'empresa_id');` e `SELECT create_distributed_table('itens_do_pedido', 'empresa_id');` (mesma coluna → colocalizadas, JOIN local); `SELECT create_reference_table('categorias');`.
- *Erro típico:* distribuir `itens_do_pedido` por `pedido_id`. As linhas da mesma empresa iriam para máquinas diferentes e o JOIN atravessaria a rede.

**P11 · O3 · calcular · → A4**
Um esquema de id de 64 bits reserva 42 bits para o horário em milissegundos, 12 para o número do pedaço e 10 para a sequência. Quantos anos de ids, quantos pedaços e quantos ids por pedaço por milissegundo?
- *Gabarito:* 2⁴² ms ≈ 4,4 × 10¹² ms ≈ **139 anos**; 2¹² = **4.096** pedaços; 2¹⁰ = **1.024** por pedaço por milissegundo (≈ 1 milhão por segundo por pedaço).
- *Erro típico:* esquecer que um bit a mais dobra (2⁴¹ ≈ 69 anos → 2⁴² ≈ 139), ou somar em vez de dobrar.

**P12 · O2 · diferenciar · → §6, A4**
Compare UUID v4, UUID v7 e o id de 64 bits com o pedaço dentro em: tamanho, coordenação, efeito no índice e o que o id revela.
- *Gabarito:* v4: 128 bits, sem coordenação, inserções espalhadas pelo índice, não revela nada. v7: 128 bits, sem coordenação, inserções em ordem no fim do índice, revela a hora de criação. 64 bits: metade do tamanho, precisa saber o número do pedaço (alguma coordenação), em ordem de tempo, revela hora e pedaço.
- *Erro típico:* "v7 é um v4 mais novo e melhor em tudo". Ele expõe a hora, o que pode ser sensível.

**P13 · O4 · decidir · → §7**
O placar de partidas usa um log com 6 partições, com a chave = id da partida. No meio de um campeonato, alguém quer subir para 10 partições "para aguentar mais". O que pode dar errado, e o que você propõe?
- *Gabarito:* hash % 6 vira hash % 10: as partidas em andamento mudam de partição, e eventos da mesma partida podem ser lidos fora de ordem (parte na partição velha, parte na nova). Propor: aumentar entre campeonatos, com o log drenado, ou criar desde o início partições de sobra.
- *Erro típico:* "mais partições, mais vazão, sem efeito colateral". A ordem por chave depende do número de partições ficar igual.

**P14 · O6 · refutar · → §6**
Depois de particionar, um colega propõe: "cada pedaço continua com o seu `SERIAL`; para não colidir, o pedaço 0 começa em 1 e o pedaço 1 começa em 1 bilhão". Responda.
- *Gabarito:* funciona até um pedaço passar de 1 bilhão ou até criar um terceiro pedaço; é um combinado frágil, escondido na configuração. E continua sem saber o id antes de gravar (uma nova tentativa pode duplicar o pedido). Melhor um id gerado na aplicação: UUID v7, ou 64 bits com o número do pedaço dentro.
- *Erro típico:* aceitar porque "1 bilhão é muito". O problema não é só o limite, é depender de um contador por pedaço que alguém precisa lembrar de separar.

**P15 · O6 · refutar · → §7**
Um colega diz: "particionamento por faixa é coisa do passado; todo banco moderno usa hash". Responda.
- *Gabarito:* faixa é comum, principalmente por tempo (pedidos, métricas, registros de acesso), porque a busca por intervalo vai direto a um pedaço. Hash espalha a carga e perde a ordem. Escolha pela consulta que mais importa.
- *Erro típico:* concordar porque o exemplo da aula (Discord) usa hash. A chave do Discord junta hash com uma janela de tempo.

**P16 · O6 · interpretar · → §9, A1, §6**
A IA escreveu o roteador e disse que testou:

```python
def particao(loja_id: str, n: int) -> int:
    return hash(loja_id) % n

# teste: particao(42, 4) deu 2 nas duas execuções → estável
# ids: BIGSERIAL em cada pedaço
```

As chaves reais são textos como "loja-abc". Você pode confiar no teste? O que mais você corrige?
- *Gabarito:* não. O teste usou um inteiro, e o hash de inteiro pequeno no Python dá o próprio número em toda execução; para texto, o Python sorteia uma semente a cada início, e a mesma loja cai noutro pedaço depois de reiniciar (A1). Use um hash estável (MD5, MurmurHash) e teste com chaves de texto, em duas execuções. E o `BIGSERIAL` em cada pedaço faz dois pedaços criarem o mesmo número; o id precisa nascer fora do contador (UUID v7 ou 64 bits com o pedaço dentro) (§6).
- *Erro típico:* aceitar o "testei em duas execuções". O teste não usou o tipo real da chave.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§9, A1–A4); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1), O2 (P3, P9, P12), O3 (P2, P6, P11), O4 (P4, P5, P13), O5 (P7, P10), O6 (P8, P14, P15, P16).
- Tipos: explicar (P1), calcular (P2, P6, P11), achar (P7, P10), diferenciar (P3, P9, P12), decidir (P4, P13), refutar (P14, P15), interpretar (P5, P8, P16).
- Exercício: o passo 3 (script com hash estável) tem o "como" em A1.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. A aula ganhou as partes A1 (roteador com hash estável em Python; a semente do `hash()` de texto; MD5 serve para espalhar), A2 (índice secundário local × global; nomes no DynamoDB), A3 (Citus com colocalização e tabelas de referência; MongoDB `sh.shardCollection`; Vitess) e A4 (16 × 8 bytes; o horário dentro do UUID v7; contas do id do Instagram; Snowflake; a janela de 10 dias do Discord). Glossário: índice secundário local × global, colocalização. Teste com ponteiros. Narração sem mudança (1.038 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Pontos não verificados:** nenhum. `uuidv7()` do PostgreSQL 18, RFC 9562, o id do Instagram, o Snowflake e a janela de 10 dias do Discord foram conferidos em 2026-12-15 (fontes na ficha).
- 2026-12-15 — checagem de fatos: 5 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — `uuidv7()` no PostgreSQL 18, UUIDv7 na RFC 9562, id do Instagram, Snowflake 2010, janela do Discord 2017; marca tirada da tela de A4
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P16 (interpretar a saída da IA no nível aprofundado). Banco com 16 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
