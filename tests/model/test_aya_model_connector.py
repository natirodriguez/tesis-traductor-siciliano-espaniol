import shutil
from pathlib import Path

import pytest

import config
from project_module_loader import load_project_module

AyaModelConnector = load_project_module(
    "12_conector_aya_model.py"
).AyaModelConnector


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