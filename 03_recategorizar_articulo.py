import re

from recategorizador_base import RecategorizadorBase


class RecategorizadorArticulo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Articulo"

    def _detectar_categoria(self, fila):
        traduccion = self._normalizar(fila.get("Traduccion"))

        if self._es_verbo(traduccion, fila.get("Conjugaciones")):
            return "Verbo"

        if self._es_pronombre(traduccion):
            return "Pronombre"

        if re.match(r"^(me|nos)\b", traduccion):
            return "Pronombre"

        if traduccion == "noioso":
            return "Adjetivo"

        if self._es_articulo(traduccion):
            return "Articulo"

        if self._es_adverbio(traduccion):
            return "Adverbio"

        if traduccion.startswith(
            (
                "que ",
                "relativo a",
                "relativa a",
                "perteneciente",
                "dicho de",
                "dicha de",
                "natural de",
            )
        ):
            return "Adjetivo"

        return "Sustantivo"


if __name__ == "__main__":
    RecategorizadorArticulo().procesar()
