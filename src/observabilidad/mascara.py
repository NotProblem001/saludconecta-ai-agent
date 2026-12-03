"""
Enmascarador central de PII. Todo lo que se escribe en trazas, logs, dashboard o evidence/ pasa por aquí.
Cubre RUT (con y sin puntos), teléfonos, correos, nombres de la ficha y nombres declarados en la sesión.
"""

import csv
import re
from typing import Any, Set

from src.config import PACIENTES_CSV_PATH
from src.security_guardrails import PIIAnonymizer

NOMBRE_PROTEGIDO = "[NOMBRE_PROTEGIDO]"
CAMPOS_SENSIBLES = {"paciente_rut", "paciente_nombre", "paciente_telefono", "rut", "nombre", "telefono", "email", "correo"}
# El anonimizador exige guion; aquí también se cubre el RUT pegado al dígito verificador (11222333K)
_RUT_SIN_GUION = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}[0-9kK]\b")

_anonimizador = PIIAnonymizer()
_nombres: Set[str] = set()
_patron_nombres = None  # una sola regex con todos los nombres; se recompila cuando se agrega uno


def _cargar_ficha() -> None:
    try:
        with open(PACIENTES_CSV_PATH, encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                registrar_nombre(fila["nombre"])
    except OSError:
        pass


def registrar_nombre(nombre: str) -> None:
    """Agrega un nombre declarado; también su forma corta "Nombre Apellido"."""
    global _patron_nombres
    partes = (nombre or "").split()
    if len(partes) >= 2 and " ".join(partes) not in _nombres:
        _nombres.add(" ".join(partes))
        _nombres.add(" ".join(partes[:2]))
        alternativas = "|".join(re.escape(n) for n in sorted(_nombres, key=len, reverse=True))
        _patron_nombres = re.compile(alternativas, re.IGNORECASE)


def enmascarar_texto(texto: str) -> str:
    if not texto:
        return texto
    if not _nombres:
        _cargar_ficha()
    limpio = texto
    # RUT, teléfono y correo necesitan dígitos o "@": sin ellos no hay nada que buscar
    if "@" in texto or any(c.isdigit() for c in texto):
        limpio = _anonimizador.anonymize(texto).sanitized_text
        limpio = _RUT_SIN_GUION.sub("[RUT_PROTEGIDO]", limpio)
    return _patron_nombres.sub(NOMBRE_PROTEGIDO, limpio) if _patron_nombres else limpio


def enmascarar(valor: Any) -> Any:
    """Recorre dicts, listas y textos; los campos personales por nombre de clave se reemplazan completos."""
    if isinstance(valor, str):
        return enmascarar_texto(valor)
    if isinstance(valor, dict):
        return {k: ("***" if k in CAMPOS_SENSIBLES and v else enmascarar(v)) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [enmascarar(v) for v in valor]
    return valor
