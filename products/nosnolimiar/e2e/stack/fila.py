"""A psycopg2 pool that WAITS for a free connection (the library's own raises when all are out, which a browser sees as a 500)."""
import threading

from psycopg2.pool import ThreadedConnectionPool


class Fila(ThreadedConnectionPool):
    def __init__(self, size: int, dsn: str) -> None:
        super().__init__(1, size, dsn)
        self._free = threading.BoundedSemaphore(size)

    def getconn(self, key=None):
        self._free.acquire()
        try:
            return super().getconn(key)
        except BaseException:
            self._free.release()
            raise

    def putconn(self, conn=None, key=None, close=False):
        super().putconn(conn, key, close)
        self._free.release()
