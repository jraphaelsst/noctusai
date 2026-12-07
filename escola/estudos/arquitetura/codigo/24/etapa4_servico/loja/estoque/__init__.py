"""Módulo estoque, agora só um cliente de rede. A interface perdeu o `con`: transação não atravessa a rede."""
from ._cliente import devolver, disponivel, preparar, reservar

__all__ = ["devolver", "disponivel", "preparar", "reservar"]
