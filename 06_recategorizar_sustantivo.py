import re

from recategorizador_base import RecategorizadorBase


class RecategorizadorSustantivo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Sustantivo"

    MARCADORES_ADJETIVALES = (
        "que ",
        "relativo a",
        "relativa a",
        "perteneciente",
        "dicho de",
        "dicha de",
        "natural de",
    )

    ADJETIVOS_DIRECTOS = {
        "aburrido",
        "ausente",
        "blanco",
        "desecado",
        "gandul",
        "grasa",
        "haragán",
        "holgazán",
        "mecánico",
        "mentiroso",
        "morena",
        "obediente",
        "oscuro",
        "profundo",
        "vergonzoso",
    }

    def es_adjetivo_directo(self, traduccion):
        alternativas = re.split(r"[,/;|]", self.normalizar(traduccion))
        alternativas = [
            re.sub(r"^\d+\.\s*", "", alternativa.strip(" .:()[]"))
            for alternativa in alternativas
        ]

        return bool(alternativas) and all(
            alternativa in self.ADJETIVOS_DIRECTOS
            for alternativa in alternativas
        )

    def detectar_categoria(self, fila):
        traduccion = self.normalizar(fila.get("Traduccion"))

        if self.es_verbo(traduccion, fila.get("Conjugaciones")):
            return "Verbo"

        if self.es_pronombre(traduccion):
            return "Pronombre"

        if self.es_articulo(traduccion):
            return "Articulo"

        if traduccion.startswith(self.MARCADORES_ADJETIVALES):
            return "Adjetivo"

        if self.es_adjetivo_directo(traduccion):
            return "Adjetivo"

        if self.es_adverbio(traduccion):
            return "Adverbio"

        return "Sustantivo"


if __name__ == "__main__":
    RecategorizadorSustantivo().procesar()