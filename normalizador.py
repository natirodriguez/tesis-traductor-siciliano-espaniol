import re
import unicodedata

class Normalizador:
    """Normaliza entradas y genera variantes ortográficas para las búsquedas."""

    APOSTROFOS = ("'", "’", "`")

    DIACRITICOS = {
        "a": "áàä",
        "e": "éèë",
        "i": "íìï",
        "o": "óòö",
        "u": "úùü",
        "n": "ñ",
        "c": "ç",
    }

    def normalizar_termino(self, termino):
        if not termino:
            return ""

        termino = termino.strip().lower()

        for apostrofo in self.APOSTROFOS:
            termino = termino.replace(apostrofo, "")

        termino = termino.replace("ç", "c")
        termino = re.sub(r"[.,;?!¿¡:]", "", termino)

        termino = unicodedata.normalize("NFD", termino)
        termino = "".join(
            caracter
            for caracter in termino
            if unicodedata.category(caracter) != "Mn"
        )

        return " ".join(termino.split())

    def generar_variantes(self, original, normalizado=None):
        """Genera variantes de escritura sin repetirlas."""
        normalizado = (
            self.normalizar_termino(original)
            if normalizado is None
            else normalizado
        )

        variantes = []
        vistas = set()

        def agregar(valor):
            if valor and valor not in vistas:
                vistas.add(valor)
                variantes.append(valor)

        agregar(original.strip())
        agregar(original.strip().lower())
        agregar(normalizado)
        agregar(normalizado.lstrip("'"))

        for indice, caracter in enumerate(normalizado):
            for reemplazo in self.DIACRITICOS.get(caracter, ""):
                agregar(
                    normalizado[:indice]
                    + reemplazo
                    + normalizado[indice + 1:]
                )

        return variantes

    def mostrar_pasos_normalizacion(self, termino):
        """Muestra las transformaciones aplicadas; útil para depuración."""
        if not termino:
            pasos = [
                ("Entrada", termino or ""),
                ("Minúsculas y recorte de bordes", ""),
                ("Eliminación de apóstrofos y normalización de ç", ""),
                ("Eliminación de puntuación", ""),
                ("Descomposición Unicode (NFD) y eliminación de marcas", ""),
                ("Normalización de espacios", ""),
            ]
        else:
            limpio = termino.strip().lower()
            sin_apostrofos = limpio
            for apostrofo in self.APOSTROFOS:
                sin_apostrofos = sin_apostrofos.replace(apostrofo, "")
            sin_apostrofos = sin_apostrofos.replace("ç", "c")
            sin_puntuacion = re.sub(r"[.,;?!¿¡:]", "", sin_apostrofos)
            sin_marcas = "".join(
                caracter
                for caracter in unicodedata.normalize("NFD", sin_puntuacion)
                if unicodedata.category(caracter) != "Mn"
            )
            normalizado = " ".join(sin_marcas.split())

            pasos = [
                ("Entrada", termino),
                ("Minúsculas y recorte de bordes", limpio),
                ("Eliminación de apóstrofos y normalización de ç", sin_apostrofos),
                ("Eliminación de puntuación", sin_puntuacion),
                ("Descomposición Unicode (NFD) y eliminación de marcas", sin_marcas),
                ("Normalización de espacios", normalizado),
            ]

        print("--- Pasos de normalización ---")
        print(f"Entrada cruda: {pasos[0][1]!r}")
        for indice, (etapa, forma) in enumerate(pasos[1:], start=1):
            print(f"{indice}. {etapa}: {forma!r}")

        return pasos[-1][1]
