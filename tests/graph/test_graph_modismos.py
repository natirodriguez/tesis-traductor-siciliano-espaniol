# test_graph_modismos.py
import pytest
from project_module_loader import load_project_module

GraphRetriever = load_project_module("11_graph_retriever.py").GraphRetriever

CASES_MODISMOS = [
    {
        "input": "A megghiu parola è chidda ca 'un si dici", 
        "esperados": {
            "A megghiu parola è chidda ca 'un si dici",
            "'A megghiu parola è chidda ca 'un si dici",
        }
    },
    {
        "input": "Cu mancia fa muddichi", 
        "esperados": {"Cu mancia fa muddichi"}
    },
    {
        "input": "Chiù scuru 'i menzannotti un pò fari",
        "esperados": {"Chiù scuru 'i menzannotti un pò fari"}
    },
    {
        "input": "En boca cerrada no entran moscas",
        "esperados": {"A megghiu parola è chidda ca 'un si dici", "'A megghiu parola è chidda ca 'un si dici"}
    }
]

@pytest.mark.parametrize("termino, esperados", [
    (c["input"], c["esperados"]) for c in CASES_MODISMOS
])
def test_busqueda_modismos(termino, esperados):
    retriever = GraphRetriever()
    try:
        resultados = retriever.ejecutar_busqueda("buscar_modismo", termino)
        recuperados = {item["Termino"] for item in resultados}
        assert esperados.intersection(recuperados), (
            f"Query: {termino} | esperados={esperados} | recuperados={recuperados}"
        )
    finally:
        retriever.close()


def test_busqueda_modismo_encuentra_lema_por_forma_conjugada_local():
    retriever = GraphRetriever.__new__(GraphRetriever)
    retriever.driver = None

    resultados = retriever.ejecutar_busqueda("buscar_modismo", "Cu manciu, arrinesci")

    assert any(item["Termino"] == "manciari" for item in resultados)


def test_busqueda_modismo_encuentra_pronombres_en_palabras_cortas_local():
    retriever = GraphRetriever.__new__(GraphRetriever)
    retriever.driver = None

    resultados = retriever.ejecutar_busqueda("buscar_modismo", "Yo tu quien")
    recuperados = {item["Termino"] for item in resultados}

    assert {"eu", "tu", "chi", "cui", "cù"}.issubset(recuperados)


def test_busqueda_modismo_combina_relacionados_de_neo4j_y_csv(monkeypatch):
    retriever = GraphRetriever.__new__(GraphRetriever)
    retriever.driver = object()
    termino = "Chiù scuru 'i menzannotti un pò fari"
    resultado_neo4j = {
        "Termino": termino,
        "Traduccion": "Más oscuro que medianoche no puede ser",
        "Relacionados": ["menzannotti", "scuru"],
    }

    monkeypatch.setattr(
        retriever,
        "buscar_en_neo4j",
        lambda *args: [resultado_neo4j],
    )
    monkeypatch.setattr(retriever, "buscar_modismo_en_csv_por_tokens", lambda _: [])

    resultados = retriever.ejecutar_busqueda("buscar_modismo", termino)

    assert resultados[0]["Relacionados"] == ["menzannotti", "scuru", "fari"]