import re

from recategorizador_base import RecategorizadorBase


class RecategorizadorVerbo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Verbo"

    # Excepciones confirmadas manualmente.
    RECATEGORIZACIONES_CONFIRMADAS = {
        "azzariatu": "Adjetivo",
        "cucìvuli": "Adjetivo",
        "invinteru": "Adjetivo",
        "mugnulusu": "Adjetivo",
    }

    VERBOS_CONFIRMADOS = {
        "abbasta",
        "c'eni",
        "c'è",
        "ci sunnu",
        "ci sunu",
        "dari li pistocchi",
        "dari",
        "fari li pistigni",
        "fari luca",
        "fari mme",
        "fari nannaraveddu",
        "iri a mittu",
        "irisinni mpaponia",
        "mora",
        "mi dispiaci",
        "sapemu",
        "talè",
        "talìa",
        "vuliri beni",
        "èssiri a lu costituisti",
        "èssiri n melissi",
    }

    PRONOMBRES_PERSONALES_ES = (
        RecategorizadorBase.PRONOMBRES_PERSONALES_ES
        | {"me", "te", "se", "nos", "os"}
    )

    ADVERBIOS_DIRECTOS_ES = (
        RecategorizadorBase.ADVERBIOS_DIRECTOS_ES
        | {
            "di tempo in tempo",
            "in direzione",
            "otra vez",
            "excepto",
            "(en) cuclillas",
            "en) cuclillas",
            "un tantino",
        }
    )

    ADJETIVOS_DIRECTOS = {
        "abierto",
        "abrigado",
        "acercado",
        "agitado",
        "alegre",
        "alabado",
        "animado",
        "atento",
        "astuto",
        "artero",
        "bastante",
        "blanqueado",
        "blanqueada",
        "brillante",
        "caldo",
        "caliente",
        "caduco",
        "cegado",
        "castigado",
        "coja",
        "cojo",
        "colérico",
        "comprado",
        "conocido",
        "deshecho",
        "despierto",
        "enamorado",
        "enfermizo",
        "enmohecido",
        "erróneo",
        "errónea",
        "erróneos",
        "escrito",
        "falso",
        "falsa",
        "falsas",
        "falsos",
        "faltante",
        "fingido",
        "hambriento",
        "hambrientísimo",
        "hirviente",
        "honrado",
        "húmedo",
        "idéntica",
        "idéntico",
        "imbécil",
        "incompetente",
        "incivil",
        "interesado",
        "interesante",
        "limpio",
        "mohoso",
        "mojado",
        "nublado",
        "ordenado",
        "orgulloso",
        "perdido",
        "picante",
        "preparado",
        "prohibido",
        "regalado",
        "reluciente",
        "roto",
        "sucio",
        "svenevole",
        "tonto",
        "vestido",
        "vergonzoso",
        "vuelto",
        "affettato",
    }

    SUSTANTIVOS_CONFIRMADOS = {
        "abacu",
        "abbacchiu",
        "abbagghiu",
        "abbagghiamentu",
        "abbagliamentu",
        "abbagliu",
        "abbagnata",
        "abbaiata",
        "abbaiu",
        "abbajata",
        "abbaju",
        "abballata",
        "abballu",
        "abbastu",
        "abbattimentu",
        "abbentu",
        "abbicinamentu",
        "abbiviratura",
        "abbonamentu",
        "abbraamentu",
        "abbragamentu",
        "abbramu",
        "abbrazzu",
        "abbriviratura",
    }

    MARCADORES_ADJETIVALES = (
        "que ",
        "chi ",
        "che ",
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

    MARCADORES_SUSTANTIVALES = (
        "acción de",
        "acto de",
        "manera de",
        "lugar de",
        "especie de",
        "tipo de",
        "adverbio ",
        "stoviglie",
        "exclamación",
        "macho ",
        "una persona ",
        "cosa ",
        "vaciador ",
        "manta ",
        "amante ",
        "niño ",
        "porteador",
        "persona ",
        "lingua franca",
        "parole derivate",
    )

    SUSTANTIVOS_DIRECTOS = {
        "despertar",
        "amante",
        "amantes",
        "arroz",
        "caída",
        "costalada",
        "latido",
        "llegada",
        "parada",
        "pecado",
        "raspadura",
        "tirada",
        "venida",
        "vuelta",
    }

    TERMINACIONES_ADJETIVALES = (
        "able", "ada", "adas", "ado", "ados",
        "ible", "ida", "idas", "ido", "idos",
        "ivo", "iva", "ivos", "ivas",
        "osa", "osas", "oso", "osos",
    )

    PATRON_INFINITIVO = re.compile(
        r"^[\wáéíóúüñ'-]+"
        r"(?:ar|er|ir|arse|erse|irse|are|ere|ire|arsi|ersi|irsi)$"
    )

    PATRON_PRONOMBRE = re.compile(
        r"\((?:yo|t[uú]|él|ella|ello|usted|nosotros|nosotras|"
        r"vosotros|vosotras|ustedes|ellos|ellas)\b"
    )

    PATRON_HABER = re.compile(r"\bhay\s*\((?:singular|plural)\)")

    def extraer_alternativas(self, traduccion):
        """Separa las traducciones y elimina numeración y signos externos."""
        return [
            re.sub(r"^\d+\.\s*", "", alternativa.strip(" .:()[]'\""))
            for alternativa in re.split(
                r"[,/;|]",
                self.normalizar(traduccion),
            )
            if alternativa.strip(" .:()[]'\"")
        ]

    def es_verbo_sin_conjugaciones(self, palabra, traduccion):
        if palabra in self.VERBOS_CONFIRMADOS or palabra.endswith("risi"):
            return True

        tiene_terminacion_verbal = any(
            token.endswith(("ari", "eri", "iri"))
            for token in palabra.split()
        )
        if tiene_terminacion_verbal and not self.es_sustantivo(
            traduccion, palabra
        ):
            return True

        if self.PATRON_PRONOMBRE.search(traduccion):
            return True

        if self.PATRON_HABER.search(traduccion):
            return True

        tiene_marcador_nominal = self.es_sustantivo(traduccion, palabra)

        for alternativa in self.extraer_alternativas(traduccion):
            palabras = alternativa.split()
            if not palabras:
                continue

            primera_palabra = palabras[0]

            if (
                self.PATRON_INFINITIVO.fullmatch(primera_palabra)
                and not self.es_sustantivo(alternativa, palabra)
                and not (
                    tiene_marcador_nominal
                    and alternativa == palabra
                )
            ):
                return True

        return False

    def es_adjetivo(self, traduccion):
        alternativas = self.extraer_alternativas(traduccion)

        if any(
            alternativa.startswith(self.MARCADORES_ADJETIVALES)
            for alternativa in alternativas
        ):
            return True

        for alternativa in alternativas:
            palabras = re.findall(r"[\wáéíóúüñ]+", alternativa)

            if any(
                palabra in self.ADJETIVOS_DIRECTOS
                or palabra.endswith(self.TERMINACIONES_ADJETIVALES)
                for palabra in palabras
            ):
                return True

        return False

    def es_sustantivo(self, traduccion, palabra):
        if palabra in self.SUSTANTIVOS_CONFIRMADOS:
            return True

        for alternativa in self.extraer_alternativas(traduccion):
            if alternativa.startswith(self.MARCADORES_SUSTANTIVALES):
                return True

            if any(
                alternativa == sustantivo
                or alternativa.startswith(f"{sustantivo} ")
                for sustantivo in self.SUSTANTIVOS_DIRECTOS
            ):
                return True

        return False

    def detectar_categoria(self, fila):
        traduccion = self.normalizar(fila.get("Traduccion"))
        palabra = self.normalizar(fila.get("Palabra"))
        conjugaciones = fila.get("Conjugaciones")

        # Se conserva el orden de evaluación del recategorizador original.
        if self.es_verbo(traduccion, conjugaciones):
            return "Verbo"

        if self.es_verbo_sin_conjugaciones(palabra, traduccion):
            return "Verbo"

        if palabra in self.RECATEGORIZACIONES_CONFIRMADAS:
            return self.RECATEGORIZACIONES_CONFIRMADAS[palabra]

        if self.es_pronombre(traduccion) or traduccion.startswith(
            ("me ", "nos ")
        ):
            return "Pronombre"

        if self.es_articulo(traduccion):
            return "Articulo"

        if self.es_adverbio(traduccion):
            return "Adverbio"

        if self.es_sustantivo(traduccion, palabra):
            return "Sustantivo"

        if self.es_adjetivo(traduccion):
            return "Adjetivo"

        return "Sustantivo"

    def mostrar_resumen(
        self,
        filas,
        filas_por_categoria,
        total_recategorizadas,
        cambios_por_categoria,
        agregadas_por_categoria,
    ):
        super().mostrar_resumen(
            filas,
            filas_por_categoria,
            total_recategorizadas,
            cambios_por_categoria,
            agregadas_por_categoria,
        )

        sin_conjugaciones = sum(
            not self.normalizar(fila.get("Conjugaciones"))
            for fila in filas_por_categoria.get("Verbo", [])
        )
        print(f"Verbos que quedan sin conjugaciones: {sin_conjugaciones}")


if __name__ == "__main__":
    RecategorizadorVerbo().procesar()