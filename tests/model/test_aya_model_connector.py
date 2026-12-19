import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import config
import main
from project_module_loader import load_project_module

AyaModelModule = load_project_module("12_conector_aya_model.py")
AyaModelConnector = AyaModelModule.AyaModelConnector


def test_cargar_modelo_muestra_solo_modelo_configurado(capsys):
    connector = AyaModelConnector()

    connector.cargar_modelo()

    salida = capsys.readouterr().out.strip()
    assert salida == f"--- Modelo configurado: {connector.model_path} ---"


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


def test_generar_extrae_respuesta_y_registra_tiempos_y_rendimiento(
    monkeypatch, daily_log_dir
):
    connector = AyaModelConnector()
    rutas_temporales = []

    def ejecutar_falso(comando, **kwargs):
        ruta_salida = Path(comando[comando.index("--output") + 1])
        rutas_temporales.append(ruta_salida)
        ruta_salida.write_text(
            "User:\nPrompt echo\n\nAssistant:\nAnswer <|END_OF_TURN_TOKEN|>\n",
            encoding="utf-8",
        )
        return SimpleNamespace(
            returncode=0,
            stdout=(
                "build : fake\n"
                "[ Prompt: 23.5 t/s | Generation: 7.1 t/s ]"
            ),
            stderr="stderr diagnostic",
        )

    monkeypatch.setattr(AyaModelModule.subprocess, "run", ejecutar_falso)
    main.configurar_logging()

    respuesta = connector.generar("prompt completo")

    assert respuesta == "Answer <|END_OF_TURN_TOKEN|>"
    assert len(rutas_temporales) == 1
    assert not rutas_temporales[0].exists()

    log = (
        daily_log_dir / f"{main.date.today().isoformat()}.log"
    ).read_text(encoding="utf-8")
    assert "finalizó en" in log
    assert "prompt=23.5 t/s, generación=7.1 t/s" in log
    assert "llama-cli stdout crudo:\nbuild : fake" in log
    assert "llama-cli stderr crudo:\nstderr diagnostic" in log
    assert (
        "llama-cli salida de generación:\nUser:\nPrompt echo\n\nAssistant:\n"
        "Answer <|END_OF_TURN_TOKEN|>"
    ) in log
    assert "prompt completo" not in log


def test_generar_informa_error_cli_y_limpia_archivo_temporal(
    monkeypatch, daily_log_dir
):
    connector = AyaModelConnector()
    rutas_temporales = []

    def ejecutar_falso(comando, **kwargs):
        ruta_salida = Path(comando[comando.index("--output") + 1])
        rutas_temporales.append(ruta_salida)
        return SimpleNamespace(
            returncode=2,
            stdout="stdout diagnostic",
            stderr="stderr diagnostic",
        )

    monkeypatch.setattr(AyaModelModule.subprocess, "run", ejecutar_falso)
    main.configurar_logging()

    with pytest.raises(RuntimeError, match="stderr diagnostic"):
        connector.generar("prompt")

    assert len(rutas_temporales) == 1
    assert not rutas_temporales[0].exists()
    log = (
        daily_log_dir / f"{main.date.today().isoformat()}.log"
    ).read_text(encoding="utf-8")
    assert "stdout diagnostic" in log
    assert "stderr diagnostic" in log
    assert "código 2" in log


def test_generar_rechaza_salida_sin_bloque_assistant_y_limpia_temporal(
    monkeypatch
):
    connector = AyaModelConnector()
    rutas_temporales = []

    def ejecutar_falso(comando, **kwargs):
        ruta_salida = Path(comando[comando.index("--output") + 1])
        rutas_temporales.append(ruta_salida)
        ruta_salida.write_text("salida inesperada", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(AyaModelModule.subprocess, "run", ejecutar_falso)

    with pytest.raises(RuntimeError, match="No se pudo extraer"):
        connector.generar("prompt")

    assert len(rutas_temporales) == 1
    assert not rutas_temporales[0].exists()


def test_aya_model():
    model_path = Path(config.AYA_MODEL_PATH)
    if not model_path.is_absolute():
        model_path = Path(__file__).resolve().parents[2] / model_path

    if not shutil.which(config.LLAMA_CLI_PATH) and not Path(
        config.LLAMA_CLI_PATH
    ).is_file():
        pytest.skip(
            f"No se encontró {config.LLAMA_CLI_PATH}; hace falta llama.cpp para "
            "ejecutar la prueba de integración de Aya."
        )
    if not model_path.is_file():
        pytest.skip(f"No se encontró el modelo Aya: {model_path}")

    aya = AyaModelConnector()

    aya.cargar_modelo()

    pregunta = (
        "¿Qué significa la palabra italiana 'Buongiorno'? "
        "Responde brevemente en español."
    )

    respuesta = aya.generar(pregunta)

    print("\nRespuesta de Aya:")
    print(respuesta)

    assert respuesta