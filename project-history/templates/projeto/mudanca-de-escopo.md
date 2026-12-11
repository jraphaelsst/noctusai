# Pedido de mudança M-<nn> · <projeto_id>

> Modelo v0.1 · use para todo pedido que chega depois de E4 e não está no `escopo_dentro`.
> Responsável: `product-manager` mede o impacto; owner decide e apresenta; `legal-advisor` revisa o aditivo pago. O cliente assina.

## 1. O pedido

| Campo | Instrução | Valor |
|---|---|---|
| data | quando chegou | |
| quem pediu | papel | |
| pedido | nas palavras de quem pediu, curto | |
| por quê | o problema que ele resolve; com número se houver | |
| está no escopo? | cite o item de `escopo_dentro` / `escopo_fora` de E4 que decide | |
| tipo | novo requisito · mudança de requisito · correção (defeito → E10, não é mudança) | |

## 2. Impacto

| Campo | Instrução | Valor |
|---|---|---|
| RF / CA afetados | ids de E5; novos ganham id provisório | |
| esforço | P (horas–1 dia) · M (dias) · G (semanas), com base no código lido | |
| efeito no prazo | dias a mais no go-live, se entrar sem tirar nada | |
| efeito no custo | custo para servir e custo de construir | |
| risco | o que pode quebrar no que já está pronto | |

## 3. Trade-off (escolha uma)

_Nada entra "de graça". Toda opção é apresentada ao cliente com o número._
_Projeto interno (NoctusAI, One): não há aditivo nem cliente que assina. As opções são a), b) e d); o owner pede e decide, mas o trade-off continua obrigatório e fica escrito._

| Opção | O que significa | Detalhe |
|---|---|---|
| a) escopo menor | entra no lugar de algo de mesmo tamanho; diga o que sai | _item que sai:_ |
| b) prazo maior | entra sem tirar nada; o go-live muda | _nova data:_ |
| c) aditivo pago | entra com preço e prazo próprios, por aditivo ao contrato | _valor e prazo:_ |
| d) não entra agora | vai para depois do go-live (registro de achados ou próxima fase) | _destino:_ |

## 4. Decisão

| Campo | Valor |
|---|---|
| opção escolhida | |
| quem decidiu (NoctusAI) | owner |
| quem aceitou (cliente) | papel do decisor |
| data | |
| aditivo (se c) | caminho do documento na pasta privada; revisado pelo `legal-advisor` |

---

## Portão do pedido

- [ ] pedido escrito nas palavras do cliente, com o porquê
- [ ] impacto medido (esforço, prazo, custo) antes de qualquer resposta ao cliente
- [ ] uma das quatro opções escolhida e aceita pelo decisor
- [ ] se aditivo: revisado pelo `legal-advisor` e assinado
- [ ] linha no "Registro de mudança" do dossiê; E4 e E5 atualizados se o escopo mudou
