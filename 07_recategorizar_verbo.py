import re

from recategorizador_base import RecategorizadorBase


class RecategorizadorVerbo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Verbo"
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
    PRONOMBRES_PERSONALES_ES = RecategorizadorBase.PRONOMBRES_PERSONALES_ES | {
        "me",
        "te",
        "se",
        "nos",
        "os",
    }
    ADVERBIOS_DIRECTOS_ES = RecategorizadorBase.ADVERBIOS_DIRECTOS_ES | {
        "di tempo in tempo",
        "in direzione",
        "otra vez",
        "excepto",
        "(en) cuclillas",
        "en) cuclillas",
        "un tantino",
    }
    ADJETIVOS_DIRECTOS = {
        "abierto",
        "abrigado",
        "acercado",
        "agitado",
        "alegre",
        "alabado",
        "animado",
        "atento",
        "bastante",
        "blanqueado",
        "blanqueada",
        "brillante",
        "caldo",
        "caliente",
        "caduco",
        "cegado",
        "castigado",
        "comprado",
        "conocido",
        "coja",
        "cojo",
        "colérico",
        "deshecho",
        "despierto",
        "astuto",
        "artero",
        "erróneos",
        "errónea",
        "enamorado",
        "hambriento",
        "hambrientísimo",
        "enfermizo",
        "enmohecido",
        "escrito",
        "erróneo",
        "falso",
        "falsa",
        "falsas",
        "falsos",
        "faltante",
        "fingido",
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
        "svenevole",
        "sucio",
        "tonto",
        "vestido",
        "vergonzoso",
        "vuelto",
        "affettato",
    }
    SUSTANTIVOS_CONFIRMADOS = {
        "abacu",
        "abbacchiu",
        "abbagghiamentu",
        "abbagghiu",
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

    def _alternativas(self, traduccion):
        return [
            re.sub(r"^\d+\.\s*", "", alternativa.strip(" .:()[]'\""))
            for alternativa in re.split(r"[,/;|]", self._normalizar(traduccion))
            if alternativa.strip(" .:()[]'\"")
        ]

    def _es_verbo_sin_conjugaciones(self, palabra, traduccion):
        if palabra in self.VERBOS_CONFIRMADOS or palabra.endswith("risi"):
            return True

        if (
            any(
                token.endswith(("ari", "eri", "iri"))
                for token in palabra.split()
            )
            and not self._es_sustantivo(traduccion, palabra)
        ):
            return True

        if re.search(
            r"\((?:yo|t[uú]|él|ella|ello|usted|nosotros|nosotras|"
            r"vosotros|vosotras|ustedes|ellos|ellas)\b",
            traduccion,
        ):
            return True

        if re.search(r"\bhay\s*\((?:singular|plural)\)", traduccion):
            return True

        infinitivo = re.compile(
            r"^[\wáéíóúüñ'-]+(?:ar|er|ir|arse|erse|irse|are|ere|ire|arsi|ersi|irsi)$"
        )
        tiene_marcador_nominal = self._es_sustantivo(traduccion, palabra)
        return any(
            infinitivo.fullmatch(alternativa.split()[0])
            for alternativa in self._alternativas(traduccion)
            if alternativa.split()
            and not self._es_sustantivo(alternativa, palabra)
            and not (
                tiene_marcador_nominal
                and alternativa == palabra
            )
        )

    def _es_adjetivo(self, traduccion):
        alternativas = self._alternativas(traduccion)
        if any(
            self._normalizar(alternativa).startswith(
                self.MARCADORES_ADJETIVALES
            )
            for alternativa in alternativas
        ):
            return True

        terminaciones_adjetivales = (
            "able",
            "ada",
            "adas",
            "ado",
            "ados",
            "ible",
            "ida",
            "idas",
            "ido",
            "idos",
            "ivo",
            "iva",
            "ivos",
            "ivas",
            "osa",
            "osas",
            "oso",
            "osos",
        )
        for alternativa in alternativas:
            palabras = re.findall(r"[\wáéíóúüñ]+", alternativa)
            if any(
                palabra in self.ADJETIVOS_DIRECTOS
                or palabra.endswith(terminaciones_adjetivales)
                for palabra in palabras
            ):
                return True
        return False

    def _es_sustantivo(self, traduccion, palabra):
        if palabra in self.SUSTANTIVOS_CONFIRMADOS:
            return True

        alternativas = self._alternativas(traduccion)
        return any(
            alternativa.startswith(self.MARCADORES_SUSTANTIVALES)
            or any(
                alternativa == sustantivo
                or alternativa.startswith(f"{sustantivo} ")
                for sustantivo in self.SUSTANTIVOS_DIRECTOS
            )
            for alternativa in alternativas
        )

    def _detectar_categoria(self, fila):
        traduccion = self._normalizar(fila.get("Traduccion"))
        palabra = self._normalizar(fila.get("Palabra"))
        conjugaciones = fila.get("Conjugaciones")

        if self._es_verbo(traduccion, conjugaciones):
            return "Verbo"

        if self._es_verbo_sin_conjugaciones(palabra, traduccion):
            return "Verbo"

        if palabra in self.RECATEGORIZACIONES_CONFIRMADAS:
            return self.RECATEGORIZACIONES_CONFIRMADAS[palabra]

        if self._es_pronombre(traduccion) or traduccion.startswith(
            ("me ", "nos ")
        ):
            return "Pronombre"

        if self._es_articulo(traduccion):
            return "Articulo"

        if self._es_adverbio(traduccion):
            return "Adverbio"

        if self._es_sustantivo(traduccion, palabra):
            return "Sustantivo"

        if self._es_adjetivo(traduccion):
            return "Adjetivo"

        return "Sustantivo"

    def _mostrar_resumen(
        self,
        filas,
        filas_por_categoria,
        total_recategorizadas,
        cambios_por_categoria,
        agregadas_por_categoria,
    ):
        super()._mostrar_resumen(
            filas,
            filas_por_categoria,
            total_recategorizadas,
            cambios_por_categoria,
            agregadas_por_categoria,
        )
        verbos_sin_conjugaciones = sum(
            not self._normalizar(fila.get("Conjugaciones"))
            for fila in filas_por_categoria.get("Verbo", [])
        )
        print(
            "Verbos que quedan sin conjugaciones: "
            f"{verbos_sin_conjugaciones}"
        )


if __name__ == "__main__":
    RecategorizadorVerbo().procesar()
