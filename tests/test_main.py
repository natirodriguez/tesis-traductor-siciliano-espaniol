import re
from pathlib import Path

import pytest

import main
from project_module_loader import load_project_module


GraphRetrieverModule = load_project_module("11_graph_retriever.py")
GraphRetriever = GraphRetrieverModule.GraphRetriever


def crear_retriever():
    retriever = GraphRetriever.__new__(GraphRetriever)
    retriever.driver = None
    retriever.normalizador = GraphRetrieverModule.Normalizador()
    retriever.recuperador_csv = GraphRetrieverModule.RecuperadorCSV(
        retriever.normalizador,
        str(Path(__file__).resolve().parents[1]),
    )
    return retriever


@pytest.fixture
def daily_log_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "LOG_DIR", tmp_path)
    for handler in list(main.logger.handlers):
        if handler.get_name() == "sicesp-diario":
            main.logger.removeHandler(handler)
            handler.close()

    yield tmp_path

    for handler in list(main.logger.handlers):
        if handler.get_name() == "sicesp-diario":
            main.logger.removeHandler(handler)
            handler.close()


def test_console_resumen_y_log_diario_registran_traza_completa(
    daily_log_dir, capsys, monkeypatch
):
    retriever = crear_retriever()
    resultados = [{
        "Termino": "arma",
        "Traduccion": "arma / alma",
        "Relacionados": [],
        "Coincidencias": [{
            "token_entrada": "l'arma",
            "texto_buscado": "arma",
            "campo": "Palabra",
            "metodo": "token normalizado exacto (desdoblamiento de clítico)",
        }],
    }]
    monkeypatch.setattr(
        retriever,
        "ejecutar_busqueda",
        lambda tipo, termino: resultados,
    )

    class ModeloFalso:
        def generar(self, prompt):
            assert "Texto de entrada:\nl'arma suse" in prompt
            assert (
                "Traducí el texto de entrada desde el siciliano hacia el\n"
                "español."
            ) in prompt
            return "alma <|END_OF_TURN_TOKEN|> </s>"

    integrador = main.AyaIntegrator(retriever=retriever, modelo=ModeloFalso())
    interfaz = main.InterfazConsola(integrador)

    interfaz.procesar_consulta("que quiere decir l'arma suse")

    consola = capsys.readouterr().out
    assert "Consulta: l'arma suse" in consola
    assert "Dirección: siciliano -> español" in consola
    assert "arma: arma / alma" in consola
    assert "Tokens sin coincidencia: suse" in consola
    assert "Respuesta: alma" in consola
    assert "END_OF_TURN_TOKEN" not in consola
    assert "campo=Palabra" not in consola

    ruta_log = daily_log_dir / f"{main.date.today().isoformat()}.log"
    log = ruta_log.read_text(encoding="utf-8")
    assert re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[INFO\]", log)
    assert "dirección_detectada=siciliano_a_espanol" in log
    assert "desdoblamiento_clítico='arma'" in log
    assert "forma_buscada='arma'; campo=Palabra" in log
    assert "tipo_coincidencia=token normalizado exacto" in log
    assert "campo=ninguno; tipo_coincidencia=sin coincidencia" in log
    assert 'Nueva corrida: consulta="l\'arma suse"' in log
    assert "Prompt completo enviado a Aya:" in log
    assert "Texto de entrada:\nl'arma suse" in log
    assert "estrategia=" not in log
    assert "Respuesta limpia: 'alma'" in log


def test_resumen_de_consola_limita_hallazgos_y_indica_el_restante(capsys):
    resultados = [
        {"Termino": f"palabra-{indice}", "Traduccion": "traducción"}
        for indice in range(10)
    ]

    main.InterfazConsola._mostrar_resumen_recuperacion(resultados)

    consola = capsys.readouterr().out
    assert "Recuperación: 10 hallazgo(s)" in consola
    assert "palabra-7: traducción" in consola
    assert "palabra-8: traducción" not in consola
    assert "... y 2 más (detalle en el .log)" in consola


def test_limpia_tokens_residuales_sin_alterar_la_respuesta():
    respuesta = "  Traducción <|END_OF_TURN_TOKEN|> </s>  "

    assert main.limpiar_respuesta(respuesta) == "Traducción"
