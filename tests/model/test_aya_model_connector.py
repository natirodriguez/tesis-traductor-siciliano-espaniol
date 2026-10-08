from conector_aya_model import AyaModelConnector


def test_aya_model():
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