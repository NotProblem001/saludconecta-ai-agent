"""
Caché semántica para consultas de información pública (preparaciones, coberturas, horarios).

Guarda la respuesta redactada para una consulta y la reutiliza ante otra con embedding casi idéntico
(coseno >= umbral). Nunca se usa para turnos que dependen de un paciente: quien llama debe pasar
`publica=True` solo si no hay paciente en la sesión, no hubo PII en el mensaje y no hay conversación previa.
Se activa con CACHE_SEMANTICA=1.
"""

import math
import threading
from collections import OrderedDict
from typing import Any, Callable, List, Optional, Tuple

from src.observabilidad import anotar


class CacheSemantica:
    def __init__(self, embed: Callable[[str], List[float]], umbral: float = 0.95, maximo: int = 256):
        self.embed, self.umbral, self.maximo = embed, umbral, maximo
        self._entradas: "OrderedDict[str, Tuple[List[float], Any]]" = OrderedDict()
        self._lock = threading.Lock()
        self.aciertos = self.fallos = 0

    @staticmethod
    def _coseno(a: List[float], b: List[float]) -> float:
        na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
        return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0

    def buscar(self, consulta: str, publica: bool) -> Tuple[Optional[Any], Optional[List[float]]]:
        """Retorna (valor, vector). El vector se reutiliza en `guardar` para no recalcular el embedding."""
        if not publica:
            return None, None
        vector = self.embed(consulta)
        with self._lock:
            mejor, similitud = None, -1.0
            for clave, (v, valor) in self._entradas.items():
                s = self._coseno(vector, v)
                if s > similitud:
                    mejor, similitud = clave, s
            if mejor is not None and similitud >= self.umbral:
                self._entradas.move_to_end(mejor)
                self.aciertos += 1
                anotar(cache="acierto", cache_similitud=round(similitud, 4), cache_clave=mejor)
                return self._entradas[mejor][1], vector
            self.fallos += 1
            anotar(cache="fallo", cache_similitud=round(similitud, 4) if mejor else None)
            return None, vector

    def guardar(self, consulta: str, vector: Optional[List[float]], valor: Any, publica: bool) -> None:
        if not publica or vector is None:
            return
        with self._lock:
            self._entradas[consulta] = (vector, valor)
            self._entradas.move_to_end(consulta)
            while len(self._entradas) > self.maximo:
                self._entradas.popitem(last=False)
