from recategorizador_base import RecategorizadorBase


class RecategorizadorAdverbio(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Adverbio"
    MARCADORES_ADJETIVALES = (
        "dicho de",
        "dicha de",
        "dicho del",
        "dicha del",
        "detto di",
        "detta di",
        "detto del",
        "detta del",
        "relativo a",
        "relativa a",
        "perteneciente",
        "natural de",
    )
    MARCADORES_PRONOMINALES = (
        "lo que",
        "la que",
        "los que",
        "las que",
        "quien",
        "quién",
        "quienes",
        "quiénes",
    )

    def _detectar_categoria(self, fila):
        traduccion = self._normalizar(fila.get("Traduccion"))

        if self._es_verbo(traduccion, fila.get("Conjugaciones")):
            return "Verbo"

        if self._es_pronombre(traduccion) or traduccion.startswith(
            self.MARCADORES_PRONOMINALES
        ):
            return "Pronombre"

        if self._es_articulo(traduccion):
            return "Articulo"

        if traduccion.startswith(self.MARCADORES_ADJETIVALES) or traduccion.startswith(
            "chi "
        ):
            return "Adjetivo"

        if traduccion.startswith("anello di ferro") or traduccion.startswith(
            "anello di pietra"
        ):
            return "Sustantivo"

        return "Adverbio"


if __name__ == "__main__":
    RecategorizadorAdverbio().procesar()
