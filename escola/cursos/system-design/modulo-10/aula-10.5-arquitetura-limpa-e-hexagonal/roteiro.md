# Aula 10.5 — Arquitetura limpa e hexagonal (visão de arquiteto)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~12,0 min de narração (≈ 2.094 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 876 palavras; a seção "Com a IA" tem ≈ 279 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno sabe por que o núcleo não depende do banco nem do framework: a dependência aponta para dentro, a porta pertence ao núcleo e os adaptadores ficam na borda; sabe quando vale criar uma porta (IO que não controlamos e já com 2 implementações, o Fake contando como uma) e onde mora cada invariante (onde todo caminho de escrita passa); dá à porta o nome da necessidade do núcleo e escreve o contrato dela (pré-condições, pós-condições, invariantes) como uma suíte que roda igual no Fake e no real. |
| Pré-requisito | Aula 10.4 · Aula 0.5 (KISS e YAGNI) · Aula 3.3 (transações e restrições do banco) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V45` [01:00–02:00] (hexagonal = inversão de dependência + adaptador), [16:30–20:30] (a interface no meio; "se nunca vai trocar, o embrulho já basta"; trocar por outro gateway sem mexer no processador) · E1, vídeo `E1:V44` [14:00–15:00] (camadas de aplicação, domínio e testes dentro de cada módulo) · pontes: `E1:V62` [13:00–14:30] (tomada e adaptadores; objeto falso para teste), `E1:V60` [04:30–06:00] (o controlador que conhece o fluxo), `E1:V42` [11:59–12:31] (a entidade guarda as regras; o serviço como sinal de entidade anêmica), `E1:V37` [15:31–16:01] (banco, framework e mensageria são detalhes), `E1:V54` (substituição de Liskov: toda implementação honra o contrato) · E1, vídeo `E1:V47` [00:01–00:32] (o gateway trocável como capacidade especulativa) · S3 L05 0:34:30–0:41:30 (insights I2-24 a I2-29) · Cockburn, "Hexagonal Architecture" (2005) · Martin, *Clean Architecture* (2017), regra da dependência · docs do Python (`typing.Protocol`, PEP 544) |
| Aplicação de referência | troca de gateway de pagamento (principal) · banco trocável (secundário), real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`; o exemplo principal segue o mapa de necessidades v2, decisão #12) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a porta tem o nome da necessidade do núcleo, não do fornecedor; seção "o contrato: o que faz o Fake valer" (pré-condição, pós-condição, invariante; uma suíte de contrato rodando no Fake e no real; o Fake que sempre aprova mente); bloco "Com a IA"; pergunta 1 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; partes A1–A4 (porta, Fake, fábrica e suíte de contrato em código, com o real rodando só com a chave de testes; qual ferramenta do banco serve para qual invariante — `CHECK`/`UNIQUE`/chave estrangeira × gatilho para regra de antes e depois; a conta de tempo Fake × ambiente de testes; inversão × injeção × contêiner); precisão: a resposta 3 do teste dizia "uma restrição" para "confirmado não muda de valor", regra que um `CHECK` não expressa — agora aponta o gatilho; teste com ponteiros; narração sem mudança (1.026 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a caixa "checkout" do clone ligada a uma tomada na parede com o rótulo **pagamento**. Um plugue "gateway A" está encaixado. Uma etiqueta pergunta: "trocar por gateway B sem tocar no checkout?".

**NARRAÇÃO:**
O seu gateway de pagamento subiu a taxa. A empresa quer trocar de fornecedor.
Em quanto tempo você troca, sem mexer em uma linha da regra do checkout?

### 2. O conceito: a dependência aponta para dentro (≈ 1 min 30 s)

**TELA:** um hexágono no centro, com o rótulo **núcleo** (entidades e casos de uso). No fim, dois cartões de nome de porta: "Pagamentos.cobrar(pedido)" com ✓ e "ClienteStripe.criar_intencao_de_pagamento(...)" riscado, na cor de alerta. Na borda, pequenos encaixes com o rótulo **porta**. Fora, à esquerda, os adaptadores de entrada: "HTTP", "linha de comando", "teste". À direita, os de saída: **Banco de dados**, "gateway de pagamento", "e-mail". Todas as setas de dependência apontam de fora para dentro do hexágono.

**NARRAÇÃO:**
A arquitetura hexagonal, também chamada de portas e adaptadores, e a arquitetura limpa dizem a mesma coisa central: **a dependência aponta para dentro**.
No centro fica o **núcleo**: as regras do negócio e os casos de uso. O núcleo não sabe que existe HTTP, nem qual banco, nem qual gateway.
Quando o núcleo precisa de algo de fora, ele declara uma **porta**: um contrato com as palavras dele. Por exemplo: "cobrar este pedido e me dizer se foi aprovado".
Do lado de fora ficam os **adaptadores**. Os de entrada trazem pedidos para o núcleo: uma rota HTTP, um comando, um teste. Os de saída implementam as portas: o adaptador do banco, o adaptador do gateway.
E aqui está a precisão que muita explicação pula: **a porta pertence ao núcleo**. É o núcleo que define o contrato, e o adaptador é que depende dele. Se a interface mora junto da biblioteca do fornecedor, a dependência continua apontando para fora.
O nome entrega de quem a porta é. Uma porta do núcleo se chama pagamentos, com a operação cobrar. Se ela se chama cliente do Stripe, com a operação criar intenção de pagamento, ela fala a língua do fornecedor, e o núcleo continua preso a ele.

### 3. Exemplo: a tomada do pagamento (≈ 1 min)

**TELA:** a tomada **pagamento** com três plugues lado a lado: "Stripe", "Mercado Pago", "Fake (para testes)". Uma pequena caixa "fábrica" lê uma linha de configuração "PAGAMENTO=…" e escolhe o plugue. Abaixo, um trecho de código genérico: "class Pagamentos(Protocol): def cobrar(pedido) -> Resultado" e "def criar_pagamentos(config) -> Pagamentos".

**NARRAÇÃO:**
No clone, o caso de uso de checkout recebe uma porta de pagamentos. Ele chama cobrar e recebe aprovado ou recusado, no idioma do domínio. É a camada anticorrupção da aula passada, agora encaixada numa porta.
Atrás da porta, podem estar o Stripe, o Mercado Pago ou um **Fake**: uma implementação falsa, em memória, que responde como o real, para os testes.
Quem escolhe qual usar é uma **fábrica**: uma função que lê a configuração e devolve o adaptador certo.
E não precisa de cerimônia. Em Python, um protocolo de tipagem e uma função fábrica bastam; em outras linguagens, uma interface e uma função. Um contêiner de injeção de dependências é opcional.
O segundo exemplo clássico é o banco trocável. Ele existe, mas trocar de banco quase nunca acontece. Trocar de fornecedor acontece toda hora. Por isso o pagamento é o exemplo principal.

### 4. Quando criar uma porta (≈ 45 s)

**TELA:** dois cartões com ✓: "embrulha IO que eu não controlo" e "já tem 2 implementações hoje (o Fake conta)". Embaixo, um terceiro cartão riscado, na cor de alerta: "talvez um dia eu troque".

**NARRAÇÃO:**
Então toda dependência vira porta? Não. A regra que usamos tem duas condições.
Primeira: a porta embrulha entrada e saída que você **não controla**: um fornecedor, uma API externa, um banco.
Segunda: ela **já tem duas implementações hoje**. E o Fake de teste conta como uma.
"Talvez um dia eu troque" não é motivo. É a capacidade especulativa que a aula de YAGNI condenou. Mas um fornecedor externo que você precisa testar sem chamar de verdade já tem duas implementações no primeiro dia: o real e o Fake.

### 5. O contrato: o que faz o Fake valer (≈ 1 min)

**TELA:** a porta **pagamento** vira uma ficha com três linhas: "pré-condição: valor > 0, em centavos; chave de idempotência presente" · "pós-condição: devolve aprovado, recusado ou pendente; nunca um erro do fornecedor" · "invariante: a mesma chave nunca cobra duas vezes". Uma única lista de testes, "suíte de contrato", corre primeiro contra o Fake e depois contra o real (ambiente de testes do fornecedor), com ✓ nos dois. Por fim, um Fake que "sempre aprova" falha no teste "cartão recusado", na cor de alerta.

**NARRAÇÃO:**
Um Fake só vale se ele se comporta como o real. E "se comporta" precisa estar escrito: é o **contrato** da porta.
O contrato tem três partes. A **pré-condição** é o que quem chama promete: valor positivo, em centavos, com uma chave de idempotência. A **pós-condição** é o que a porta promete de volta: aprovado, recusado ou pendente, e nunca um erro do fornecedor. E o **invariante** é a regra que vale sempre: a mesma chave nunca cobra duas vezes.
Escreva isso como **uma única suíte de testes** e rode contra os dois: o Fake em todo teste, o real no ambiente de testes do fornecedor. Um Fake que sempre aprova passa nos seus testes e mente para você. **Qualquer implementação da porta tem de passar na mesma suíte.**

### 6. Onde moram as regras (≈ 1 min)

**TELA:** à esquerda, uma entidade "Pedido" com métodos "adicionarItem", "aplicarCupom", "confirmar", e uma barreira em volta, com o rótulo "um só caminho de escrita". À direita, quatro setas chegando ao **Banco de dados**: "API", "tarefa agendada", "script de correção", "outro serviço". No banco, três selos: "CHECK", "UNIQUE", "chave estrangeira". O título: **o invariante mora onde todo caminho de escrita passa**.

**NARRAÇÃO:**
Falta decidir onde ficam os invariantes do próprio negócio, as regras que nunca podem ser violadas. Por exemplo: um pedido confirmado não muda de valor.
Existem duas escolas, e as duas estão certas no contexto delas.
Uma diz: a **entidade rica** guarda as próprias regras. Em vez de alguém ler o preço e decidir o desconto de fora, você pede ao pedido que aplique o cupom, e ele recusa se não pode.
A outra diz: uma camada de serviços aplica as regras, e o **banco** garante os invariantes com restrições.
A regra que decide: **o invariante mora onde todo caminho de escrita passa.** Se só o seu código orientado a objetos escreve, a entidade é a barreira certa. Se a API, as tarefas agendadas, os scripts e outros serviços escrevem no mesmo banco, só o banco vê todos eles. Ali entram as restrições, e a entidade continua dando as mensagens de erro boas.

### 7. O que você abre mão (≈ 30 s)

**TELA:** um CRUD simples de três telas cercado por cinco camadas de caixas, com o rótulo "exagero" na cor de alerta. Ao lado, o checkout com um hexágono do tamanho certo, com ✓.

**NARRAÇÃO:**
O custo é indireção: mais arquivos, mais nomes, mais um passo entre a rota e o banco.
Num cadastro simples, cinco camadas são exagero. O hexágono paga no core e onde há fornecedor externo, que são exatamente os lugares onde mudança e teste mais importam.

### 8. Da prática (≈ 45 s)

**TELA:** um controlador genérico chamando, em sequência, "cobrar", "baixar estoque" e "enviar e-mail". As três chamadas se movem para dentro de um único caso de uso "finalizar compra", e o controlador fica com uma linha só.

**NARRAÇÃO:**
Um bom resumo da hexagonal: inversão de dependência mais o padrão adaptador, e a prova é trocar o gateway sem mexer no processador de pedidos. Seja honesto sobre o limite: se você nunca vai trocar, o embrulho já resolve. A nossa regra das duas implementações é o critério que fecha essa dúvida.
De outro vídeo dele vem um sinal prático: quando o controlador conhece a ordem do fluxo, cobrar, baixar estoque, mandar e-mail, essa ordem está no lugar errado. Ela pertence a um caso de uso, que é a porta de entrada do núcleo.
E o resumo dele, que vale guardar: banco, framework e mensageria são detalhes. **O domínio vem primeiro.**

### 9. Aprofundando (≈ 5 min)

**TELA:** o hexágono da aula recua. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · porta, Fake, fábrica e contrato, em código", "A2 · o invariante no banco", "A3 · a conta do Fake", "A4 · inversão, injeção, contêiner".

**NARRAÇÃO:**
Até aqui, o básico: a dependência aponta para dentro, a tomada do pagamento, o contrato e onde moram as regras. Agora, vamos aprofundar em quatro partes. As peças em código, o invariante dentro do banco, a conta que justifica o Fake, e três nomes que se confundem.

#### A1 — A porta, o Fake, a fábrica e a suíte de contrato, em código

**TELA:** o primeiro arquivo, com a porta destacada. Rótulo: "Python + pytest; outras linguagens seguem a mesma forma: interface, duas classes, uma função e um teste parametrizado".

```python
# nucleo/pagamentos.py  (a porta mora no núcleo)
from typing import Protocol, Literal
Resultado = Literal["aprovado", "recusado", "pendente"]

class Pagamentos(Protocol):
    def cobrar(self, pedido_id: str, valor_centavos: int, chave: str) -> Resultado: ...
```

**NARRAÇÃO:**
Primeiro, as peças em código. O exemplo é em Python, mas outras linguagens seguem a mesma forma: uma interface, duas classes, uma função e um teste.
Comece pela porta, que mora no núcleo. Repare nos nomes: "Pagamentos", "cobrar", "valor em centavos". São palavras do núcleo, não do fornecedor.
A porta só declara a promessa: cobrar um pedido, com um valor e uma chave, e devolver aprovado, recusado ou pendente. Não tem código dentro.

**TELA:** o segundo e o terceiro arquivos. No Fake, duas linhas acendem: a pré-condição e o invariante. Na fábrica, a última linha acende.

```python
# adaptadores/pagamentos_fake.py
class PagamentosFake:
    def __init__(self, recusar_pedidos=()):
        self.recusar = set(recusar_pedidos)
        self.cobrancas = {}                      # chave -> resultado
    def cobrar(self, pedido_id, valor_centavos, chave):
        assert valor_centavos > 0                # pré-condição
        if chave in self.cobrancas:              # invariante: mesma chave, uma cobrança
            return self.cobrancas[chave]
        r = "recusado" if pedido_id in self.recusar else "aprovado"
        self.cobrancas[chave] = r
        return r

# adaptadores/fabrica.py
def criar_pagamentos(config) -> Pagamentos:
    if config["PAGAMENTO"] == "fake":
        return PagamentosFake()
    if config["PAGAMENTO"] == "stripe":
        from adaptadores.pagamentos_stripe import PagamentosStripe
        return PagamentosStripe(config["STRIPE_CHAVE_TESTE"])
    raise ValueError("PAGAMENTO desconhecido")   # nada de padrão silencioso
```

**NARRAÇÃO:**
Agora, o Fake. Ele guarda as cobranças num dicionário, em memória. Olhe as duas linhas acesas.
A primeira é a pré-condição: o valor tem de ser positivo. A segunda é o invariante: se a mesma chave chega de novo, o Fake devolve o resultado guardado, e não cobra outra vez.
E o Fake sabe recusar. Você passa uma lista de pedidos que ele deve recusar. Um Fake que só aprova não serve para testar o caminho infeliz.
Depois, a fábrica. É uma função que lê a configuração e devolve o Fake ou o adaptador do Stripe. Olhe a última linha: se a configuração tem um valor desconhecido, a fábrica dá erro. Nada de escolher um padrão em silêncio.

**TELA:** o arquivo de testes. A função `implementacoes()` acende primeiro; depois, os três testes.

```python
# testes/test_contrato_pagamentos.py
import os, pytest

def implementacoes():
    yield PagamentosFake(recusar_pedidos={"p-recusa"})
    if os.getenv("STRIPE_CHAVE_TESTE"):          # o real só roda com a chave do ambiente de testes
        yield PagamentosStripe(os.environ["STRIPE_CHAVE_TESTE"], recusar_pedidos={"p-recusa"})

@pytest.fixture(params=list(implementacoes()), ids=lambda i: type(i).__name__)
def pag(request): return request.param

def test_aprova_pedido_comum(pag):
    assert pag.cobrar("p-1", 1099, "k-1") == "aprovado"

def test_recusa_cartao_recusado(pag):
    assert pag.cobrar("p-recusa", 1099, "k-2") == "recusado"

def test_mesma_chave_nao_cobra_duas_vezes(pag):
    assert pag.cobrar("p-3", 500, "k-3") == pag.cobrar("p-3", 500, "k-3")
```

**NARRAÇÃO:**
Por fim, a suíte de contrato. É uma lista só de testes que recebe a implementação como parâmetro.
A função "implementações" entrega o Fake sempre. E entrega o adaptador real do Stripe só quando existe a chave do ambiente de testes do fornecedor.
Os mesmos três testes rodam contra os dois: aprova um pedido comum, recusa o pedido marcado para recusar, e a mesma chave não cobra duas vezes.

**TELA:** um cartão de teste do fornecedor com o rótulo "sempre recusa" e a nota "o Stripe documenta um número de cartão de teste para 'cartão recusado'". Ao lado, um Fake que só aprova roda a suíte: `test_recusa_cartao_recusado` fica vermelho, com o rótulo "exatamente o que se quer (§5)".

**NARRAÇÃO:**
E como o adaptador real recusa, no ambiente de testes? Os fornecedores publicam **cartões de teste** que sempre recusam. O Stripe, por exemplo, documenta um número de cartão para "cartão recusado". O adaptador real usa esse cartão para o pedido marcado.
Agora, imagine um Fake preguiçoso, que sempre aprova. Ele falha no teste de recusa. E é exatamente isso que se quer: o contrato pega o Fake que mente, como na seção cinco.

#### A2 — O invariante no banco: qual ferramenta serve para qual regra

**TELA:** a frase da seção 6, "o invariante mora onde todo caminho de escrita passa". Embaixo, três restrições da aula 3.2 §3, cada uma olhando **uma linha**:
- `CHECK (valor_centavos > 0)` · valor positivo
- `UNIQUE (chave_idempotencia)` · a mesma chave nunca gera duas cobranças
- chave estrangeira · o item aponta para um pedido que existe

**NARRAÇÃO:**
Na seção seis, você viu que o invariante mora onde todo caminho de escrita passa. Quando esse lugar é o banco, nem toda regra cabe na mesma ferramenta.
As restrições da aula três ponto dois olham uma linha de cada vez, do jeito que ela fica. O CHECK garante o valor positivo. O UNIQUE garante que a mesma chave nunca gera duas cobranças. A chave estrangeira garante que o item aponta para um pedido que existe.

**TELA:** a regra "pedido confirmado não muda de valor" tenta entrar num `CHECK` e bate: "o CHECK não enxerga o valor antigo". Em seguida, o gatilho:

```sql
CREATE FUNCTION impede_mudar_valor() RETURNS trigger AS $$
BEGIN
  IF OLD.status = 'confirmado' AND NEW.valor_centavos <> OLD.valor_centavos THEN
    RAISE EXCEPTION 'pedido confirmado não muda de valor';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER valor_congelado BEFORE UPDATE ON pedidos
  FOR EACH ROW EXECUTE FUNCTION impede_mudar_valor();
```

**NARRAÇÃO:**
Mas uma regra que compara o antes e o depois não cabe num CHECK. Por exemplo: pedido confirmado não muda de valor. O CHECK não enxerga o valor antigo.
Para essa regra, o PostgreSQL usa um **gatilho**, em inglês *trigger*: uma função que o próprio banco roda antes de toda alteração na tabela, venha de onde vier.
Leia o código da tela pela linha do IF. OLD é a linha como estava; NEW, como vai ficar. Se o pedido estava confirmado e o valor novo é diferente do antigo, o banco recusa a alteração com uma mensagem. A última instrução liga a função à tabela de pedidos, antes de cada atualização.

**TELA:** dois caminhos de escrita chegam à tabela. O primeiro, `UPDATE … WHERE status = 'aguardando'` (aula 3.3 §4), passa com ✓. O segundo, um script de correção `UPDATE pedidos SET valor_centavos = …` sem condição, passa por cima da regra; com o gatilho ligado, ele bate na parede.

**NARRAÇÃO:**
E a escrita condicional da aula três ponto três, o UPDATE com a condição de status? Ela protege só quem a usa.
Um script de correção que altera o valor sem a condição passa por cima. O gatilho não deixa passar.

#### A3 — A conta que justifica o Fake (valores de exemplo)

**TELA:** duas barras, com o selo "valores de exemplo", para 300 testes que cobram:
- **Fake:** ~1 ms por chamada → 300 × 1 ms = **0,3 s**
- **ambiente de testes do fornecedor:** ~400 ms por chamada → 300 × 0,4 s = **120 s**, e falha quando a internet ou o fornecedor oscilam

Embaixo: "Fake em **todo** teste · real só na **suíte de contrato** (10 a 20 testes, na integração contínua)".

**NARRAÇÃO:**
Por que usar o Fake em quase todo teste? Uma conta mostra. O Fake responde em memória. O ambiente de testes do fornecedor responde pela rede.
Com trezentos testes que cobram, e valores de exemplo: o Fake leva cerca de um milissegundo por chamada. Trezentas chamadas, três décimos de segundo.
O fornecedor leva cerca de quatrocentos milissegundos por chamada. Trezentas chamadas, dois minutos. E falha quando a internet ou o fornecedor oscilam.
Por isso a divisão: o Fake em todo teste, e o real só na suíte de contrato, que é pequena, de dez a vinte testes, e roda na integração contínua, com a chave do ambiente de testes.
É a suíte de contrato que dá ao Fake o direito de substituir o real nos outros trezentos.

#### A4 — Três nomes que se confundem: inversão, injeção e contêiner

**TELA:** três degraus: "**inversão de dependência** · princípio (§2)" · "**injeção de dependência** · técnica: `finalizar_compra(pagamentos=criar_pagamentos(config))`" · "**contêiner de injeção** · ferramenta, opcional (§3)". No rodapé, duas datas: "hexagonal · Alistair Cockburn, 2005" e "limpa · Robert Martin, livro de 2017", com um hexágono e círculos em camadas, e a mesma seta apontando para dentro nos dois.

**NARRAÇÃO:**
Para fechar, três nomes que se confundem.
**Inversão de dependência** é o princípio. A regra de negócio depende de uma abstração que ela mesma declara, a porta. E o detalhe, o adaptador, depende dessa abstração.
**Injeção de dependência** é a técnica. Quem usa recebe o adaptador de fora, por parâmetro, em vez de criá-lo lá dentro. A linha da tela, que passa o resultado da fábrica para "finalizar compra", já é injeção.
**Contêiner de injeção** é uma ferramenta que monta essas ligações sozinha. É opcional. Num projeto pequeno ou médio, uma função fábrica faz o mesmo.
E uma origem, para situar. A arquitetura hexagonal foi descrita pelo Alistair Cockburn, em 2005. A arquitetura limpa, pelo Robert Martin, num livro de 2017. Elas diferem no desenho, hexágono ou círculos em camadas. A regra central é a mesma: a dependência aponta para dentro.

### 10. Com a IA (≈ 1 min 35 s)

**TELA:** o hexágono recua. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto, com o caso de uso colado embaixo:

> Este caso de uso, finalizar_compra, chama o SDK do Stripe direto. Desenhe a porta de pagamento que o núcleo precisa, com o contrato dela: pré-condição, pós-condição e invariante.

**TELA:** a resposta da IA:

```python
class StripeGateway(Protocol):
    def create_payment_intent(self, params: PaymentIntentParams) -> PaymentIntent: ...
# pré-condição: valor > 0 · pós-condição: devolve o status · invariante: mesma chave, uma cobrança só
```

O contrato ganha ✓. O nome da porta, o nome do método e os dois tipos do fornecedor ficam na cor de alerta. Ao lado, a versão corrigida: `Pagamentos.cobrar(pedido_id, valor_centavos, chave) -> Resultado`, com a etiqueta "a porta é do núcleo e tem o nome da necessidade dele (§2, §3)".

**NARRAÇÃO:**
Comece pelo básico: peça a porta e o contrato. A IA escreve bem os dois, se você der o caso de uso.
O contrato confere com a seção cinco: valor positivo, o que a porta devolve, e a mesma chave nunca gera duas cobranças.
A porta, não. O nome é do fornecedor, e os tipos do fornecedor escaparam para a assinatura. É um dos erros típicos dela. Com essa porta, o núcleo depende do Stripe do mesmo jeito; só trocou o endereço. A porta é do núcleo e tem o nome da necessidade dele: pagamentos, cobrar, valor em centavos.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> A partir da porta corrigida, escreva o Fake, a fábrica que escolhe entre o Fake e o adaptador do Stripe pela configuração, e a suíte de contrato que roda contra os dois.

**TELA:** a resposta, em três trechos:

```python
def cobrar(self, pedido_id, valor_centavos, chave):
    return Resultado("aprovado")                         # Fake

def criar_pagamentos(config):
    return StripePagamentos() if config == "stripe" else FakePagamentos()

def test_cobrar():
    pagamentos = Mock(); finalizar_compra(pagamentos)
    pagamentos.cobrar.assert_called_once()
```

Os três trechos ficam na cor de alerta, cada um com a correção: "Fake que sempre aprova → `test_recusa_cartao_recusado` fica vermelho (A1)" · "valor desconhecido → erro, nada de padrão silencioso (A1)" · "*mock* só confere a chamada → teste de comportamento: a mesma chave duas vezes, uma cobrança só (§5)".

**NARRAÇÃO:**
No aprofundado, peça o que A1 ensinou: o Fake, a fábrica e a suíte de contrato.
Leia procurando três coisas.
O Fake sempre aprova. Rode a suíte de A1 contra ele: o teste do cartão recusado fica vermelho. É exatamente o que se quer; o Fake precisa recusar quando o real recusa.
A fábrica devolve o Fake para qualquer configuração que não conhece. Um erro de digitação em produção, e o sistema passa a cobrar de mentira. Valor desconhecido é erro, como em A1.
E o teste troca o Fake por um objeto simulado, um *mock*, que só confere se o método foi chamado. Não testa comportamento nenhum. O teste certo cobra duas vezes com a mesma chave e confere que existe uma cobrança só.
Os três desfazem o que esta aula construiu. Por isso, rode a suíte contra o real antes de confiar.

### 11. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o núcleo declara as portas, os adaptadores ficam na borda, e cada invariante mora onde toda escrita passa.
Com isso fecha o módulo dez. No próximo, os dados saem de uma máquina só: replicação e particionamento.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No seu projeto, a porta de pagamento se chama `GatewayStripe`, fica no pacote do adaptador e tem o método `criar_payment_intent`. O que está errado, e como ficaria? (→ §2)
2. Você integra um serviço de e-mail e quer testar sem mandar e-mail de verdade. Pela regra da aula, vale criar uma porta? Por quê? (→ §4)
3. Três sistemas escrevem na tabela de pedidos: a API, um job noturno e um script de correção. Onde deve morar o invariante "pedido confirmado não muda de valor", e com qual ferramenta? (→ §6, A2)

<details><summary>Respostas</summary>

1. A porta está no lugar errado e fala a língua errada. Ela pertence ao núcleo, com o nome da necessidade dele: `Pagamentos`, com `cobrar(pedido)` devolvendo aprovado, recusado ou pendente. O adaptador do Stripe é que depende dela. Do jeito atual, a dependência continua apontando para fora, e trocar de fornecedor mexe no núcleo (§2).
2. Sim. É IO que você não controla e já tem duas implementações hoje: o adaptador real e o Fake de teste (§4).
3. No banco, porque é o único lugar por onde os três passam (§6). Como a regra compara o valor antigo com o novo, um `CHECK` não serve: é um gatilho que recusa a alteração (A2). A entidade pode continuar validando para dar mensagens boas, mas a barreira final é o banco.
</details>

---

## Exercício (≈ 45 min, fora do vídeo) · projeto-espinha

Este exercício fecha o Módulo 10 no seu **projeto-espinha**. Capacidade nova: **mapa de subdomínios e contextos, e a porta do gateway de pagamento com Fake + Real**. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno** (catálogo, carrinho, checkout, pagamento, avisos).

1. Junte o que você fez nas aulas 10.1 a 10.4 num documento curto: os subdomínios classificados, os contextos e o context map.
2. Escreva a porta do **gateway de pagamento** (ou de outro fornecedor externo, se o seu projeto não cobra) no idioma do seu domínio, com 1 a 3 operações.
3. Implemente três coisas: o adaptador **real**, um **Fake** em memória e a **fábrica** que escolhe pela configuração. Escreva um teste de contrato que rode igual contra os dois (o real pode rodar só no ambiente de testes do fornecedor).
4. Escolha **um** invariante do seu core e escreva onde ele mora, pela regra "onde todo caminho de escrita passa". Se for o banco, escreva a restrição.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar o Fake a partir da porta. Antes de aceitar, explique você mesmo por que cada resposta do Fake imita o real, e rode o teste de contrato.
6. Feche com **uma frase de decisão e um número** no diário de arquitetura do projeto (ex.: "o pagamento ganhou porta porque já tem 2 implementações hoje, o real e o Fake; o checkout não importa nenhuma biblioteca do fornecedor").

## Frase-resumo

> **O núcleo declara as portas; os adaptadores ficam na borda; o invariante mora onde toda escrita passa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Arquitetura hexagonal (portas e adaptadores) | o núcleo no centro, conversando com o mundo só por portas; os adaptadores ficam na borda |
| Arquitetura limpa | variação da mesma ideia em camadas, com a regra: a dependência aponta para dentro |
| Núcleo | as regras do negócio e os casos de uso, sem saber de banco, framework ou fornecedor |
| Porta | contrato declarado pelo núcleo, nas palavras dele, para falar com o lado de fora |
| Adaptador | implementação de uma porta para uma tecnologia concreta (banco, gateway, HTTP) |
| Fake | implementação falsa e funcional de uma porta, usada nos testes no lugar do real |
| Fábrica | função que lê a configuração e devolve o adaptador certo |
| Inversão de dependência | a regra de negócio depende de abstrações; os detalhes dependem delas |
| Invariante | regra que nunca pode ser violada (pedido confirmado não muda de valor) |
| Entidade rica | objeto do domínio que guarda e aplica as próprias regras |
| Caso de uso | uma ação do sistema do ponto de vista do usuário, que coordena o fluxo no núcleo |
| Contrato (de uma porta) | o comportamento prometido, escrito: pré-condições, pós-condições e invariantes |
| Pré-condição | o que quem chama precisa garantir antes da chamada (valor positivo, em centavos) |
| Pós-condição | o que a porta garante depois da chamada (devolve aprovado, recusado ou pendente) |
| Suíte de contrato | um único conjunto de testes que toda implementação da porta precisa passar, o Fake e o real |
| Mock (objeto simulado) | dublê de teste que só confere se um método foi chamado; diferente do Fake, que se comporta como o real |
| Gatilho (*trigger*) | função que o banco roda antes (ou depois) de toda alteração numa tabela, venha de onde vier; serve para regras que comparam o antes e o depois |
| Injeção de dependência | técnica de entregar o adaptador de fora, por parâmetro, em vez de criá-lo dentro de quem usa |
