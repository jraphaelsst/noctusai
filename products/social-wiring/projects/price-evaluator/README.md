# Avaliador de preço (Sugestão de preço) — social-wiring / Imóveis

Avaliador técnico de preço de venda para os imóveis da One Consultoria (Granja Viana), a ser disparado por um botão "Sugestão de preço" na página de detalhe do imóvel (`pages/ImovelDetalhes.tsx`). Ordem acordada: **mecanismo → contexto e dados → automação**.

| Arquivo | Conteúdo |
|---|---|
| [`DECISIONS.md`](DECISIONS.md) | Decisões do dono (append-only) e pendências |
| [`RESEARCH-valuation-methods.md`](RESEARCH-valuation-methods.md) | NBR 14653, fatores IBAPE-SP, AVMs, negócios perdidos como sinal, dados públicos, PTAM/CNAI, abordagem recomendada; sondagem da API Vista; mapa do código do SW |
| [`RESEARCH-valorization-drivers.md`](RESEARCH-valorization-drivers.md) | Vetores de valorização da Granja Viana (Nova Raposo, Linha 22, Linha 4, LUOS…), evidência de efeito, macro, modelo de conhecimento e monitoramento |
| `project-history/roadmaps/sw-price-evaluator-2026-10.md` | Roadmap por fases com gatilhos |
| [`condicao-fisica/SINTESE.md`](condicao-fisica/SINTESE.md) | Avaliação técnica da condição física: padrão (8 classes VEIU 2019), conservação (9 estados A–I, Ross-Heidecke), checklist que substitui a opinião, protocolo fotográfico, métricas de concordância; apêndices `RESEARCH-*.md` com as fontes |
| [`treinamento/GRADE.md`](treinamento/GRADE.md) | Curso para formar os corretores (método da escola) + calibração que habilita o corretor |

Estado (2026-10-14): fase de entrevista; captura de histórico de preço pedido em `dev` (migração 262); botão de negócio perdido em construção; exploração do Vista aguardando login do dono.

Estado (2026-12-09): pesquisa da condição física concluída; decisões C1–C14 da síntese e a grade do curso aguardam o dono. A escala da migração 264 está fora da norma (ver síntese §8 C1–C2).
