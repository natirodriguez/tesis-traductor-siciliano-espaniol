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