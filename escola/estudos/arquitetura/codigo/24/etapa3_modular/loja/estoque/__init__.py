"""Módulo estoque. Interface pública: o que está em __all__. Dono da tabela estoque_saldos."""
from ._interno import devolver, disponivel, preparar, reservar

__all__ = ["devolver", "disponivel", "preparar", "reservar"]
