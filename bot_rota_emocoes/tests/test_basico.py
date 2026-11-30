import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import dados  # noqa: E402
import lugares  # noqa: E402
from mapas import link_maps  # noqa: E402


def place(nome, nota, avaliacoes, status="OPERATIONAL"):
    """Lugar no formato devolvido pela Places API (New)."""
    return {
        "id": f"id-{nome}",
        "displayName": {"text": nome},
        "formattedAddress": "Parnaíba - PI",
        "location": {"latitude": -2.9, "longitude": -41.7},
        "rating": nota,
        "userRatingCount": avaliacoes,
        "businessStatus": status,
    }


def test_selecionar_ordena_por_nota_e_avaliacoes():
    resultado = lugares.selecionar([
        place("B", 4.5, 300),
        place("A", 4.8, 100),
        place("C", 4.8, 900),
    ])
    assert [l["nome"] for l in resultado] == ["C", "A", "B"]


def test_selecionar_descarta_poucas_avaliacoes_e_fechados():
    resultado = lugares.selecionar([
        place("Poucas", 5.0, 2),
        place("Fechado", 4.9, 500, status="CLOSED_PERMANENTLY"),
        place("Ok", 4.2, 50),
    ])
    assert [l["nome"] for l in resultado] == ["Ok"]


def test_selecionar_limita_quantidade():
    resultado = lugares.selecionar([place(str(i), 4.5, 100) for i in range(20)])
    assert len(resultado) == lugares.MAX_RESULTADOS


def test_selecionar_sem_foto_nem_contato():
    lugar = lugares.selecionar([place("A", 4.5, 100)])[0]
    assert lugar["foto"] is None and lugar["telefone"] is None and lugar["site"] is None


def test_callbacks_de_menu_cabem_no_limite_do_telegram():
    for categoria in lugares.CATEGORIAS:
        assert len(f"cid:{categoria}:{len(lugares.CIDADES) - 1}".encode()) <= 64


def test_roteiros_tem_passos():
    for roteiro in dados.ROTEIROS:
        assert roteiro["titulo"] and roteiro["passos"], roteiro.get("id")


def test_link_maps():
    assert link_maps(-2.9036, -41.7735) == \
        "https://www.google.com/maps/search/?api=1&query=-2.9036%2C-41.7735"
