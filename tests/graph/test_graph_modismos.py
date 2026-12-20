# test_graph_modismos.py
from pathlib import Path

import pytest
from project_module_loader import load_project_module
from queries import QUERIES

GraphRetrieverModule = load_project_module("11_graph_retriever.py")
GraphRetriever = GraphRetrieverModule.GraphRetriever


def crear_retriever(driver=None):
    retriever = GraphRetriever.__new__(GraphRetriever)
    retriever.driver = driver
    retriever.normalizador = GraphRetrieverModule.Normalizador()
    retriever.recuperador_csv = GraphRetrieverModule.RecuperadorCSV(
        retriever.normalizador,
        str(Path(__file__).resolve().parents[2]),
    )
    return retriever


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
    retriever = crear_retriever()

    resultados = retriever.ejecutar_busqueda("buscar_modismo", "Cu manciu, arrinesci")

    assert any(item["Termino"] == "manciari" for item in resultados)


def test_busqueda_modismo_encuentra_pronombres_en_palabras_cortas_local():
    retriever = crear_retriever()

    resultados = retriever.ejecutar_busqueda("buscar_modismo", "Yo tu quien")
    recuperados = {item["Termino"] for item in resultados}

    assert {"eu", "tu", "chi", "cui", "cù"}.issubset(recuperados)


def test_busqueda_modismo_con_neo4j_no_consulta_csv(monkeypatch):
    retriever = crear_retriever(driver=object())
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
    monkeypatch.setattr(
        retriever,
        "buscar_en_csv",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )
    monkeypatch.setattr(
        retriever,
        "buscar_modismo_en_csv_por_tokens",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )

    resultados = retriever.ejecutar_busqueda("buscar_modismo", termino)

    assert resultados[0]["Relacionados"] == ["menzannotti", "scuru"]
    assert resultados[0]["FuenteRecuperacion"] == "Neo4j"


class ResultadoFalso:
    def __init__(self, filas):
        self.filas = filas

    def data(self):
        return self.filas


class SesionFalsa:
    def __init__(self, driver):
        self.driver = driver

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traceback):
        return False

    def run(self, query, termino):
        self.driver.llamadas.append((query, termino))
        return ResultadoFalso(self.driver.responder(query, termino))


class DriverFalso:
    def __init__(self, responder):
        self.responder = responder
        self.llamadas = []

    def session(self):
        return SesionFalsa(self)


def test_busqueda_con_clitico_conserva_forma_original_y_busca_parte_derecha():
    retriever = crear_retriever(driver=DriverFalso(
        lambda query, termino: (
            [{
                "Termino": "larma",
                "Traduccion": "lágrima",
                "Relacionados": [],
                "CampoCoincidencia": "Palabra",
                "MetodoCoincidencia": "CONTAINS",
                "TextoCoincidente": "l'arma",
            }]
            if query == QUERIES["buscar_modismo"] and termino == "l'arma"
            else (
                [{
                    "Termino": "arma",
                    "Traduccion": "arma / alma",
                    "Relacionados": [],
                    "CampoCoincidencia": "Palabra",
                    "MetodoCoincidencia": "EXACTO",
                    "TextoCoincidente": "arma",
                }]
                if query == QUERIES["buscar_modismo_por_tokens"]
                and termino == "arma"
                else []
            )
        ))
    )

    resultados = retriever.buscar_en_neo4j(
        QUERIES["buscar_modismo"], "l'arma", "larma", "buscar_modismo"
    )

    assert {resultado["Termino"] for resultado in resultados} == {
        "larma",
        "arma",
    }
    assert (QUERIES["buscar_modismo"], "l'arma") in retriever.driver.llamadas
    assert (QUERIES["buscar_modismo_por_tokens"], "arma") in retriever.driver.llamadas
    arma = next(resultado for resultado in resultados if resultado["Termino"] == "arma")
    assert arma["Coincidencias"][0]["token_entrada"] == "l'arma"
    assert "desdoblamiento de clítico" in arma["Coincidencias"][0]["metodo"]
    larma = next(resultado for resultado in resultados if resultado["Termino"] == "larma")
    assert larma["CampoCoincidencia"] == "Palabra"
    assert larma["MetodoCoincidencia"] == "CONTAINS"
    assert larma["TextoCoincidente"] == "l'arma"


def test_busqueda_sin_apostrofo_no_agrega_consulta_de_clitico():
    retriever = crear_retriever(driver=DriverFalso(
        lambda query, termino: (
            [{"Termino": "beddu", "Traduccion": "lindo"}]
            if query == QUERIES["siciliano_a_espanol"] and termino == "beddu"
            else []
        )
    ))

    resultados = retriever.buscar_en_neo4j(
        QUERIES["siciliano_a_espanol"], "beddu", "beddu", "siciliano_a_espanol"
    )

    assert resultados[0]["Termino"] == "beddu"
    assert retriever.driver.llamadas == [
        (QUERIES["siciliano_a_espanol"], "beddu")
    ]


@pytest.mark.parametrize(
    "termino, token_normalizado, parte_derecha",
    [
        ("l'arma", "larma", "arma"),
        ("t'alliscia", "talliscia", "alliscia"),
        ("s'assumigghia", "sassumigghia", "assumigghia"),
        ("m'arma", "marma", "arma"),
        ("n'arma", "narma", "arma"),
        ("c'arma", "carma", "arma"),
        ("d'arma", "darma", "arma"),
        ("t’alliscia", "talliscia", "alliscia"),
    ],
)
def test_desdobla_los_cliticos_admitidos(
    termino, token_normalizado, parte_derecha
):
    retriever = crear_retriever()

    candidatos = retriever._candidatos_tokens_modismo(termino)

    assert any(
        candidato["forma_normalizada"] == token_normalizado
        and not candidato["es_clitico"]
        for candidato in candidatos
    )
    assert any(
        candidato["forma_normalizada"] == token_normalizado
        and candidato["texto_buscado"] == parte_derecha
        and candidato["desdoblamiento_clitico"] == parte_derecha
        and candidato["es_clitico"]
        for candidato in candidatos
    )


def test_conexion_neo4j_imprime_estado_breve(monkeypatch, capsys):
    class DriverFalso:
        def verify_connectivity(self):
            pass

        def close(self):
            pass

    class GraphDatabaseFalsa:
        @staticmethod
        def driver(*args, **kwargs):
            return DriverFalso()

    monkeypatch.setattr(GraphRetrieverModule, "GraphDatabase", GraphDatabaseFalsa)

    retriever = GraphRetriever()

    assert retriever.driver is not None
    assert capsys.readouterr().out.strip() == (
        "--- Conectado a Neo4j correctamente ---"
    )


def test_consulta_de_modismo_expone_metodos_y_campos_de_coincidencia():
    consulta_frase = QUERIES["buscar_modismo"]
    consulta_tokens = QUERIES["buscar_modismo_por_tokens"]

    assert "'CONTAINS' AS MetodoCoincidencia" in consulta_frase
    assert "THEN 'Palabra'" in consulta_frase
    assert "ELSE 'Conjugaciones'" in consulta_frase
    assert "toLower(n.Palabra) = toLower($termino)" in consulta_tokens
    assert "size($termino) >= 3" in consulta_tokens
    assert "'EXACTO' AS MetodoCoincidencia" in consulta_tokens
    assert "CONTAINS" not in consulta_tokens


def test_proverbio_con_neo4j_no_consulta_tokens_csv(monkeypatch):
    retriever = crear_retriever(driver=object())
    proverbio = "Cu mancia fa muddichi"
    resultado_frase = {
        "Termino": proverbio,
        "Traduccion": "Quien come hace migas",
        "Relacionados": [],
        "CampoCoincidencia": "Palabra",
        "MetodoCoincidencia": "CONTAINS",
        "TextoCoincidente": proverbio,
    }
    monkeypatch.setattr(retriever, "buscar_en_neo4j", lambda *args: [resultado_frase])
    monkeypatch.setattr(
        retriever,
        "buscar_en_csv",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )
    monkeypatch.setattr(
        retriever,
        "buscar_modismo_en_csv_por_tokens",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )

    resultados = retriever.ejecutar_busqueda("buscar_modismo", proverbio)

    assert len(resultados) == 1
    assert resultados[0]["FuenteRecuperacion"] == "Neo4j"
    detalles = resultados[0]["Coincidencias"]
    assert {
        (detalle["token_entrada"], detalle["campo"], detalle["metodo"])
        for detalle in detalles
    } == {(proverbio, "Palabra", "CONTAINS")}


def test_coincidencias_neo4j_se_conservan_sin_consultar_csv(
    monkeypatch,
):
    retriever = crear_retriever(driver=object())
    proverbio = "Unni cari, u sceccu si suse"
    resultado_neo4j = [
        {
            "Termino": "unni",
            "Traduccion": "dónde",
            "Relacionados": [],
            "Coincidencias": [{
                "token_entrada": "unni",
                "texto_buscado": "unni",
                "campo": "Palabra",
                "metodo": "EXACTO",
            }],
        },
        {
            "Termino": "càriri",
            "Traduccion": "caer",
            "Relacionados": [],
            "Coincidencias": [{
                "token_entrada": "cari",
                "texto_buscado": "cari",
                "campo": "Conjugaciones",
                "metodo": "EXACTO",
            }],
        },
    ]
    monkeypatch.setattr(
        retriever, "buscar_en_neo4j", lambda *args: resultado_neo4j
    )
    monkeypatch.setattr(
        retriever,
        "buscar_en_csv",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )
    monkeypatch.setattr(
        retriever,
        "buscar_modismo_en_csv_por_tokens",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )

    resultados = retriever.ejecutar_busqueda("buscar_modismo", proverbio)

    por_termino = {resultado["Termino"]: resultado for resultado in resultados}
    assert set(por_termino) == {"unni", "càriri"}
    assert {
        (detalle["token_entrada"], detalle["campo"], detalle["metodo"])
        for detalle in por_termino["unni"]["Coincidencias"]
    } == {("unni", "Palabra", "EXACTO")}
    assert por_termino["unni"]["FuenteRecuperacion"] == "Neo4j"
    assert por_termino["càriri"]["Coincidencias"][0]["campo"] == "Conjugaciones"
    assert por_termino["càriri"]["FuenteRecuperacion"] == "Neo4j"


def test_palabra_ausente_en_neo4j_no_consulta_csv_si_hay_conexion(monkeypatch):
    retriever = crear_retriever(
        driver=DriverFalso(lambda query, termino: [])
    )
    monkeypatch.setattr(
        retriever,
        "buscar_en_csv",
        lambda _: pytest.fail("No debe consultar CSV con Neo4j conectado."),
    )

    resultados = retriever.ejecutar_busqueda("siciliano_a_espanol", "beddu")

    assert resultados == []


def test_busqueda_sin_conexion_recupera_y_marca_resultados_csv(monkeypatch):
    retriever = crear_retriever()
    fila_csv = {
        "Termino": "beddu",
        "Traduccion": "guapo",
        "Coincidencias": [{
            "token_entrada": "beddu",
            "texto_buscado": "beddu",
            "campo": "Palabra",
            "metodo": "igualdad",
        }],
    }
    monkeypatch.setattr(retriever, "buscar_en_csv", lambda _: [fila_csv])

    resultados = retriever.ejecutar_busqueda("siciliano_a_espanol", "beddu")

    assert resultados == [{**fila_csv, "FuenteRecuperacion": "CSV"}]