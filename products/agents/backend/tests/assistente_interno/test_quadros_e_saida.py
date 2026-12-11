"""Frame grammar (AC-24) and the egress filter (SEC: a foreign link / image is stripped, also when split across deltas)."""
from __future__ import annotations

import json

import pytest

from app.assistente_interno.quadros import GramaticaInvalida, quadro, validar_gramatica
from app.assistente_interno.saida import LINK_REMOVIDO, FiltroSaida, sanitizar

UUID = "123e4567-e89b-12d3-a456-426614174000"


class TestQuadros:
    def test_a_frame_is_event_plus_one_line_of_json(self):
        s = quadro("delta", {"texto": "linha 1\nlinha 2"})
        assert s.startswith("event: delta\ndata: ") and s.endswith("\n\n")
        assert s.count("\n") == 3  # the newline of the text is escaped inside the JSON
        assert json.loads(s.split("data: ", 1)[1]) == {"texto": "linha 1\nlinha 2"}

    def test_an_unknown_frame_type_is_refused(self):
        with pytest.raises(ValueError):
            quadro("inventado", {})

    def test_ac24_streaming_gramatica_de_quadros(self):
        validar_gramatica(["conversa", "contexto", "pensando", "ferramenta", "ferramenta", "delta", "delta", "card",
                           "mensagem", "titulo", "done"])
        validar_gramatica(["delta", "mensagem", "done"], parcial=True)
        validar_gramatica(["ferramenta", "proposta", "delta", "mensagem", "erro"], parcial=True)

    @pytest.mark.parametrize("tipos", [
        ["conversa", "pensando", "mensagem", "done"],          # contexto missing
        ["conversa", "contexto", "delta", "done"],             # mensagem missing
        ["conversa", "contexto", "mensagem"],                  # no terminal frame
        ["conversa", "contexto", "card", "delta", "mensagem", "done"],  # delta after a card
        ["conversa", "contexto", "card", "card", "card", "mensagem", "done"],  # 3 cards
        ["conversa", "contexto", "mensagem", "done", "delta"],  # frame after the terminal one
        ["conversa", "contexto", "mensagem", "done", "erro"],
    ])
    def test_a_broken_grammar_is_refused(self, tipos):
        with pytest.raises(GramaticaInvalida):
            validar_gramatica(tipos)


class TestSaida:
    def test_a_markdown_image_becomes_its_alt_text(self):
        assert sanitizar("veja ![gráfico](https://evil.example/x.png?d=segredo) ok") == "veja gráfico ok"

    def test_html_is_removed(self):
        assert sanitizar('oi <img src="https://evil.example/p.gif"> tchau <b>x</b>') == "oi  tchau x"

    def test_a_foreign_link_is_removed_whatever_its_text(self):
        assert sanitizar("[clique](https://evil.example/a?q=1)") == LINK_REMOVIDO
        assert sanitizar("abra https://evil.example/a agora") == f"abra {LINK_REMOVIDO} agora"
        assert sanitizar("[x](javascript:alert(1))") == LINK_REMOVIDO

    def test_the_allowlist_survives(self):
        for ok in (f"[p](/processos/{UUID})", "[bia](/bia)", "[propostas](/bia/propostas)",
                   "[site](https://oneconsultoriaimobiliaria.com.br/contato)",
                   "[site](https://www.oneconsultoriaimobiliaria.com.br)"):
            assert sanitizar(ok) == ok

    def test_lookalike_hosts_and_unknown_routes_are_removed(self):
        for bad in ("[a](https://oneconsultoriaimobiliaria.com.br.evil.example/x)", "[a](/admin)",
                    "[a](http://oneconsultoriaimobiliaria.com.br)", "[a](//evil.example)", f"[a](/processos/{UUID}/x)"):
            assert sanitizar(bad) == LINK_REMOVIDO

    @pytest.mark.parametrize("corte", range(1, 60))
    def test_syntax_split_at_any_delta_boundary_is_still_filtered(self, corte):
        texto = "antes ![a](https://evil.example/x?d=1) meio [l](https://evil.example/y) fim https://evil.example/z fim"
        f = FiltroSaida()
        saida = f.feed(texto[:corte]) + f.feed(texto[corte:]) + f.flush()
        assert "evil.example" not in saida and "![" not in saida
        assert saida == sanitizar(texto)

    def test_byte_by_byte_feeding_equals_the_whole_rewrite(self):
        texto = f"ok [p](/processos/{UUID}) e ![i](https://e.example/a.png) <script>x</script> https://e.example fim"
        f = FiltroSaida()
        saida = "".join(f.feed(c) for c in texto) + f.flush()
        assert saida == sanitizar(texto) and "e.example" not in saida

    def test_a_hold_that_never_resolves_is_neutralised_not_released(self):
        f = FiltroSaida()
        saida = f.feed("![a](" + "x" * 300) + f.feed("y") + f.flush()
        assert "![" not in saida

    def test_an_unclosed_link_at_the_end_is_text_never_a_link(self):
        f = FiltroSaida()
        saida = f.feed("veja [aqui](https://evil.example") + f.flush()
        assert "](" not in saida
