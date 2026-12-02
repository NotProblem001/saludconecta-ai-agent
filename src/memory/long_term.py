"""
Memoria de largo plazo por paciente (SQLite) - Red SaludConecta
Persiste entre sesiones las preferencias, atenciones previas e indicaciones entregadas.
Se indexa por paciente_id simulado y no guarda transcripciones de la conversación.
"""

import threading
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol

from src.tools_agenda import get_db_connection


def _ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalizar_rut(rut: Optional[str]) -> str:
    """Quita puntos y guiones para comparar RUT escritos en formatos distintos."""
    return "".join(c for c in (rut or "") if c.isalnum()).upper()


class MemoriaLargoPlazo:
    """Interfaz de lectura y escritura de la memoria persistente de cada paciente."""

    def listar_pacientes(self) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        filas = conn.execute("SELECT paciente_id, nombre FROM pacientes ORDER BY paciente_id").fetchall()
        conn.close()
        return [dict(f) for f in filas]

    def obtener_paciente(self, paciente_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        fila = conn.execute("SELECT * FROM pacientes WHERE paciente_id = ?", (paciente_id,)).fetchone()
        conn.close()
        if not fila:
            return None
        paciente = dict(fila)
        paciente["farmacos"] = [f for f in paciente["farmacos"].split(",") if f]
        paciente["alergias"] = [a for a in paciente["alergias"].split(",") if a]
        return paciente

    def agregar_farmaco(self, paciente_id: str, farmaco: str) -> None:
        """Agrega a la ficha un fármaco declarado por el paciente, sin duplicarlo."""
        paciente = self.obtener_paciente(paciente_id)
        if not paciente or farmaco in paciente["farmacos"]:
            return
        conn = get_db_connection()
        conn.execute(
            "UPDATE pacientes SET farmacos = ? WHERE paciente_id = ?",
            (",".join(paciente["farmacos"] + [farmaco]), paciente_id),
        )
        conn.commit()
        conn.close()

    def guardar_preferencia(self, paciente_id: str, clave: str, valor: str) -> None:
        conn = get_db_connection()
        conn.execute(
            """INSERT INTO preferencias (paciente_id, clave, valor, actualizado_en) VALUES (?, ?, ?, ?)
               ON CONFLICT(paciente_id, clave) DO UPDATE SET valor = excluded.valor,
               actualizado_en = excluded.actualizado_en""",
            (paciente_id, clave, valor, _ahora()),
        )
        conn.commit()
        conn.close()

    def preferencias(self, paciente_id: str) -> Dict[str, str]:
        conn = get_db_connection()
        filas = conn.execute("SELECT clave, valor FROM preferencias WHERE paciente_id = ?", (paciente_id,)).fetchall()
        conn.close()
        return {f["clave"]: f["valor"] for f in filas}

    def registrar_atencion(self, paciente_id: str, tipo: str, resumen: str, cita_id: Optional[int] = None) -> int:
        conn = get_db_connection()
        cursor = conn.execute(
            "INSERT INTO atenciones (paciente_id, fecha, tipo, resumen, cita_id) VALUES (?, ?, ?, ?, ?)",
            (paciente_id, _ahora(), tipo, resumen, cita_id),
        )
        conn.commit()
        conn.close()
        return cursor.lastrowid

    def atenciones(self, paciente_id: str, limite: int = 5) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        filas = conn.execute(
            "SELECT * FROM atenciones WHERE paciente_id = ? ORDER BY id DESC LIMIT ?", (paciente_id, limite)
        ).fetchall()
        conn.close()
        return [dict(f) for f in filas]

    def registrar_indicacion(
        self, paciente_id: str, cita_id: Optional[int], texto: str, archivo: Optional[str] = None
    ) -> None:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO indicaciones (paciente_id, cita_id, texto, archivo, fecha) VALUES (?, ?, ?, ?, ?)",
            (paciente_id, cita_id, texto, archivo, _ahora()),
        )
        conn.commit()
        conn.close()

    def indicaciones(self, paciente_id: str, cita_id: Optional[int] = None, limite: int = 5) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        consulta = "SELECT * FROM indicaciones WHERE paciente_id = ?"
        params: List[Any] = [paciente_id]
        if cita_id is not None:
            consulta += " AND cita_id = ?"
            params.append(cita_id)
        filas = conn.execute(consulta + " ORDER BY id DESC LIMIT ?", params + [limite]).fetchall()
        conn.close()
        return [dict(f) for f in filas]

    def obtener_cita(self, cita_id: Optional[int]) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        fila = conn.execute("SELECT * FROM citas WHERE id = ?", (cita_id,)).fetchone()
        conn.close()
        return dict(fila) if fila else None

    def citas_pendientes(self, rut: Optional[str]) -> List[Dict[str, Any]]:
        """
        Citas RESERVADAS del paciente. No se compara con la fecha actual porque
        el Mock HIS es un calendario simulado: pendiente equivale a estado RESERVADA.
        """
        objetivo = normalizar_rut(rut)
        if not objetivo:
            return []
        conn = get_db_connection()
        filas = conn.execute(
            """SELECT id, especialidad, medico, sucursal, comuna, fecha, hora, prevision, paciente_rut
               FROM citas WHERE estado = 'RESERVADA' ORDER BY fecha, hora"""
        ).fetchall()
        conn.close()
        return [dict(f) for f in filas if normalizar_rut(f["paciente_rut"]) == objetivo]


class AlmacenMemoria(Protocol):
    """Operaciones de memoria del paciente que un almacén externo debe implementar para escalar a varias instancias."""

    def guardar_preferencia(self, paciente_id: str, clave: str, valor: str) -> None: ...
    def preferencias(self, paciente_id: str) -> Dict[str, str]: ...
    def registrar_atencion(self, paciente_id: str, tipo: str, resumen: str, cita_id: Optional[int] = None) -> int: ...
    def atenciones(self, paciente_id: str, limite: int = 5) -> List[Dict[str, Any]]: ...
    def registrar_indicacion(self, paciente_id: str, cita_id: Optional[int], texto: str, archivo: Optional[str] = None) -> None: ...
    def indicaciones(self, paciente_id: str, cita_id: Optional[int] = None, limite: int = 5) -> List[Dict[str, Any]]: ...


class MemoriaEnProceso(MemoriaLargoPlazo):
    """
    Implementación alternativa de AlmacenMemoria en un diccionario compartido por el proceso.
    Las lecturas del HIS (pacientes, citas) siguen en SQLite: solo cambia dónde vive la memoria del paciente.
    shortcut: no sobrevive a un reinicio ni se comparte entre procesos; un Redis o Postgres implementaría esta misma interfaz.
    """

    _lock = threading.Lock()
    _preferencias: Dict[str, Dict[str, str]] = defaultdict(dict)
    _atenciones: List[Dict[str, Any]] = []
    _indicaciones: List[Dict[str, Any]] = []

    @classmethod
    def vaciar(cls) -> None:
        with cls._lock:
            cls._preferencias.clear()
            cls._atenciones.clear()
            cls._indicaciones.clear()

    def guardar_preferencia(self, paciente_id: str, clave: str, valor: str) -> None:
        with self._lock:
            self._preferencias[paciente_id][clave] = valor

    def preferencias(self, paciente_id: str) -> Dict[str, str]:
        with self._lock:
            return dict(self._preferencias.get(paciente_id, {}))

    def registrar_atencion(self, paciente_id: str, tipo: str, resumen: str, cita_id: Optional[int] = None) -> int:
        with self._lock:
            fila = {"id": len(self._atenciones) + 1, "paciente_id": paciente_id, "fecha": _ahora(), "tipo": tipo,
                    "resumen": resumen, "cita_id": cita_id}
            self._atenciones.append(fila)
            return fila["id"]

    def atenciones(self, paciente_id: str, limite: int = 5) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(f) for f in reversed(self._atenciones) if f["paciente_id"] == paciente_id][:limite]

    def registrar_indicacion(self, paciente_id: str, cita_id: Optional[int], texto: str, archivo: Optional[str] = None) -> None:
        with self._lock:
            self._indicaciones.append({"id": len(self._indicaciones) + 1, "paciente_id": paciente_id, "cita_id": cita_id,
                                       "texto": texto, "archivo": archivo, "fecha": _ahora()})

    def indicaciones(self, paciente_id: str, cita_id: Optional[int] = None, limite: int = 5) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(f) for f in reversed(self._indicaciones)
                    if f["paciente_id"] == paciente_id and (cita_id is None or f["cita_id"] == cita_id)][:limite]


def memoria_largo_plazo() -> MemoriaLargoPlazo:
    """Fábrica según MEMORIA_BACKEND: 'sqlite' (por defecto) o 'proceso'."""
    from src import config
    return MemoriaEnProceso() if config.MEMORIA_BACKEND == "proceso" else MemoriaLargoPlazo()
