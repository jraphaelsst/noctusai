"""Ajudantes do capítulo 13. Só conecta no banco descartável criado por cluster.sh (socket local)."""
import os
import queue
import threading
from concurrent.futures import Future, TimeoutError as Esgotou

import psycopg2

RAIZ = os.environ.get("CAP13_DIR", "/tmp/cap13")
DSN = f"host={RAIZ}/sock port={os.environ.get('CAP13_PORTA', '55413')} user=postgres dbname=postgres"


def conectar(autocommit=True):
    c = psycopg2.connect(DSN)
    c.autocommit = autocommit
    return c


def sql(texto, *args):
    """Roda um ou mais comandos numa conexão própria e devolve as linhas do último."""
    c = conectar()
    try:
        cur = c.cursor()
        cur.execute(texto, args or None)
        return cur.fetchall() if cur.description else None
    finally:
        c.close()


class Sessao:
    """Uma conexão com a própria thread: um comando que espera trava não congela o roteiro."""

    def __init__(self, nome):
        self.nome, self._fila, self._conn = nome, queue.Queue(), conectar()
        self._pendente = None
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        cur = self._conn.cursor()
        while True:
            texto, fut = self._fila.get()
            if texto is None:
                self._conn.close()
                fut.set_result(None)
                return
            try:
                cur.execute(texto)
                fut.set_result(cur.fetchall() if cur.description else cur.statusmessage)
            except psycopg2.Error as e:
                fut.set_exception(e)

    def _mostrar(self, fut, prazo, prefixo):
        try:
            r = fut.result(prazo)
        except Esgotou:
            self._pendente = fut
            print(f"{prefixo}... ESPERANDO")
            return "ESPERANDO"
        except psycopg2.Error as e:
            print(f"{prefixo}ERRO {e.pgcode}: {e.diag.message_primary}")
            return e.pgcode
        print(f"{prefixo}{r}")
        return r

    def faz(self, texto, prazo=0.4):
        fut = Future()
        self._fila.put((texto, fut))
        print(f"  {self.nome:<6}| {texto}")
        return self._mostrar(fut, prazo, f"  {'':<6}|   -> ")

    def termina(self, prazo=5):
        """Resultado do comando que tinha ficado esperando."""
        fut, self._pendente = self._pendente, None
        return self._mostrar(fut, prazo, f"  {self.nome:<6}|   (destravou) -> ")

    def fecha(self):
        fut = Future()
        self._fila.put((None, fut))
        fut.result(5)
