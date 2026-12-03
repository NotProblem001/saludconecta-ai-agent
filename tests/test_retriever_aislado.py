"""
Funciones del sesgo léxico de scripts/retriever_aislado.py: tokens, Jaccard y terciles.
"""

from scripts.retriever_aislado import jaccard, terciles, tokens


def test_tokens_normaliza_mayusculas_y_tildes():
    assert tokens("¿Preparación del HEMOGRAMA?") == {"preparacion", "del", "hemograma"}


def test_jaccard():
    assert jaccard({"a", "b"}, {"b", "c"}) == 1 / 3 and jaccard(set(), set()) == 0.0


def test_terciles_cubren_todo_sin_solaparse():
    for n in (6, 7, 8, 21):
        grupos = terciles(list(range(n)))
        assert sum(grupos, []) == list(range(n)) and max(map(len, grupos)) - min(map(len, grupos)) <= 1
