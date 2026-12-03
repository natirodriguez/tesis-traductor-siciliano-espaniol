from recategorizador_base import RecategorizadorBase


class RecategorizadorAdjetivo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Adjetivo"
    MARCADORES_ADJETIVALES = (
        "que ",
        "relativo a",
        "relativa a",
        "perteneciente",
        "dicho de",
        "dicha de",
        "dicho del",
        "dicha del",
        "detto di",
        "detta di",
        "detto del",
        "detta del",
        "natural de",
        "chi ",
    )
    SUSTANTIVOS_DIRECTOS = {
        "-ismu",
        "acitizza",
        "aggittivu",
        "apache uccidintali",
        "calabbrisi centru-miridiunali",
        "calabbrisi sittintriunali",
        "cilintanu miridiunali",
        "grecu anticu",
        "lingua siciliana",
        "prunomi",
        "prunomu",
        "puddara",
        "siculish",
        "sìculu-argintinu",
        "sìculu-australianu",
        "sìculu-belga",
        "sìculu-canadisi",
        "sìculu-francisi",
    }
    ADVERBIOS_DIRECTOS = {"cutulinu", "veru"}

    def detectar_categoria(self, fila):
        traduccion = self.normalizar(fila.get("Traduccion"))

        if self.es_verbo(traduccion, fila.get("Conjugaciones")):
            return "Verbo"

        if self.es_pronombre(traduccion):
            return "Pronombre"

        if self.es_articulo(traduccion):
            return "Articulo"

        if self.normalizar(fila.get("Palabra")) in self.SUSTANTIVOS_DIRECTOS:
            return "Sustantivo"

        if (
            self.normalizar(fila.get("Palabra")) in self.ADVERBIOS_DIRECTOS
            or self.es_adverbio(traduccion)
        ):
            return "Adverbio"

        if traduccion.startswith(self.MARCADORES_ADJETIVALES):
            return "Adjetivo"

        return "Adjetivo"


if __name__ == "__main__":
    RecategorizadorAdjetivo().procesar()
