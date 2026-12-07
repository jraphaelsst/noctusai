"""Módulo estoque, agora só um cliente de rede. Toda escrita leva o id do pedido, que serve de chave."""
from ._cliente import devolver, disponivel, preparar, reservar

__all__ = ["devolver", "disponivel", "preparar", "reservar"]
