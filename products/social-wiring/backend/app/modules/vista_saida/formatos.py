"""Our value -> the text Vista receives, and "is this the same value?". One place, next to the rules the inbound sync already has."""
from __future__ import annotations

import re
from typing import Any, Iterable, Optional

from app.modules.leads.services import vista_clientes_sync as entrada

ROTULOS: dict[str, str] = {
    "nome_completo": "Nome completo", "celular": "Celular", "email": "E-mail", "data_nascimento": "Data de nascimento", "estado_civil": "Estado civil",
    "profissao": "Profissão", "endereco_logradouro": "Endereço", "endereco_numero": "Número", "endereco_complemento": "Complemento",
    "endereco_bairro": "Bairro", "endereco_cidade": "Cidade", "endereco_uf": "Estado (UF)", "endereco_cep": "CEP",
}
assert set(ROTULOS) == set(entrada.CAMPOS_EXPORTAVEIS)

#: our token -> the label written in Vista. "Casado" was written and read back live (2026-12-21); the others are UNPROVEN.
_ESTADO_CIVIL = {
    "solteiro": "Solteiro", "casado": "Casado", "divorciado": "Divorciado", "viuvo": "Viúvo", "separado_judicialmente": "Separado judicialmente",
    "uniao_estavel": "União estável",
}


def telefone_para_vista(valor: Any) -> Optional[str]:
    """A Brazilian number as `11 99999.0001`, the way Vista stores it (vista.md § 4.9); any other country keeps its international digits. None when it is not a phone."""
    from noctusai_lib.primitives.phone import normalize_phone

    n = normalize_phone(str(valor or "")) or ""
    d = re.sub(r"\D", "", n)
    if not d:
        return None
    if d.startswith("55") and len(d) in (12, 13):
        ddd, numero = d[2:4], d[4:]
        return f"{ddd} {numero[:-4]}.{numero[-4:]}"
    return f"+{d}"


def para_vista(coluna: str, valor: Any) -> Optional[str]:
    """The text sent for `coluna`, or None when our value has no safe form there (it is then not sent, and that is recorded)."""
    if entrada.vazio(valor):
        return None
    if coluna == "celular":
        return telefone_para_vista(valor)
    if coluna == "estado_civil":
        return _ESTADO_CIVIL.get(str(valor).strip())
    return re.sub(r"\s+", " ", str(valor)).strip()


def igual(coluna: str, a: Any, b: Any) -> bool:
    return entrada._comparavel(coluna, a) == entrada._comparavel(coluna, b)


def em(coluna: str, valor: Any, conhecidos: Iterable[Any]) -> bool:
    return any(igual(coluna, valor, c) for c in conhecidos)


def valor_no_vista(coluna: str, registro: dict) -> Optional[str]:
    """What Vista holds in the field we would write, in our shape when it can be read, else its raw text. Raw text must survive: a value we
    cannot parse is still somebody's value, and reading it as blank would let us write over it."""
    bruto = registro.get(entrada.CAMPOS_EXPORTAVEIS[coluna])
    return entrada.normalizar(coluna, bruto) or entrada._txt(bruto)


def ja_esta_no_vista(coluna: str, valor: Any, registro: dict) -> bool:
    """The same test the inbound sync uses for "not a divergence": the field holds it, or any of the person's phones / e-mails does."""
    if igual(coluna, valor, valor_no_vista(coluna, registro)):
        return True
    if coluna in ("celular", "email"):
        pessoa = entrada.mapear_cliente(registro)
        outros = pessoa["telefones"] if coluna == "celular" else pessoa["emails"]
        return em(coluna, valor, outros)
    return False


#: the fields read before a client write: every outbound field (the address is compared as a block) + the person's other phones / e-mail.
CAMPOS_LIDOS = tuple(dict.fromkeys([*entrada.CAMPOS_EXPORTAVEIS.values(), *entrada.CAMPOS_CHAVE, "EmailComercial"]))
