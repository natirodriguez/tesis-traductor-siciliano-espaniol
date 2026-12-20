import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


class RecategorizadorBase:
    CATEGORIA_ENTRADA = None
    COLUMNAS_REQUERIDAS = {"Palabra", "Categoria", "Traduccion"}
    ARTICULO_TOKENS_ES = {
        "el",
        "la",
        "los",
        "las",
        "lo",
        "un",
        "una",
        "unos",
        "unas",
        "a",
        "al",
        "de",
        "del",
        "desde",
        "por",
        "en",
        "con",
        "para",
    }
    ADVERBIOS_DIRECTOS_ES = {
        "a gatas",
        "cerca",
        "como los puercos",
        "de vez en cuando",
        "de improviso",
        "de repente",
        "despacio",
        "desde mucho tiempo",
        "en el sentido inverso",
        "hacia",
        "lentamente",
        "piano piano",
        "por la mitad",
        "realmente",
        "suavemente",
    }
    MARCADORES_VERBALES = (
        "participio",
        "infinitivo",
        "gerundio",
        "tercera persona",
        "primera persona",
        "forma verbal",
    )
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
    PRONOMBRES_PERSONALES_ES = {
        "yo",
        "tú",
        "vos",
        "usted",
        "él",
        "ella",
        "ello",
        "nosotros",
        "nosotras",
        "vosotros",
        "vosotras",
        "ustedes",
        "ellos",
        "ellas",
        "mí",
        "ti",
        "sí",
        "conmigo",
        "contigo",
        "consigo",
    }
    PRONOMBRES_DEMOSTRATIVOS_ES = {
        "este",
        "esta",
        "esto",
        "estos",
        "estas",
        "ese",
        "esa",
        "eso",
        "esos",
        "esas",
        "aquel",
        "aquella",
        "aquello",
        "aquellos",
        "aquellas",
    }
    PRONOMBRES_RELATIVOS_ES = {
        "lo que",
        "la que",
        "los que",
        "las que",
        "quien",
        "quién",
        "quienes",
        "quiénes",
    }

    def __init__(self, archivo_entrada=None, carpeta_salida=None):
        if not self.CATEGORIA_ENTRADA:
            raise ValueError("La subclase debe definir CATEGORIA_ENTRADA.")

        raiz = Path(__file__).resolve().parent
        ruta_entrada = archivo_entrada or (
            Path("corpus_csv") / f"{self.CATEGORIA_ENTRADA}_Neo4j.csv"
        )
        self.archivo_entrada = self.resolver_ruta(ruta_entrada, raiz)
        self.carpeta_salida = self.resolver_ruta(
            carpeta_salida or Path("corpus_csv_depurado"),
            raiz,
        )

    @staticmethod
    def resolver_ruta(ruta, raiz):
        ruta = Path(ruta)
        return ruta if ruta.is_absolute() else raiz / ruta

    @staticmethod
    def normalizar(texto):
        return re.sub(r"\s+", " ", (texto or "").strip().lower())

    def es_pronombre(self, traduccion):
        alternativas = re.split(r"[,/;]", self.normalizar(traduccion))
        alternativas = [alternativa.strip(" .:()[]") for alternativa in alternativas]
        if any(
            alternativa in self.PRONOMBRES_PERSONALES_ES
            for alternativa in alternativas
        ):
            permitidas = (
                self.PRONOMBRES_PERSONALES_ES
                | {"un", "una", "el", "la", "los", "las"}
            )
            return all(alternativa in permitidas for alternativa in alternativas)

        demostrativos_y_relativos = (
            self.PRONOMBRES_DEMOSTRATIVOS_ES | self.PRONOMBRES_RELATIVOS_ES
        )
        return bool(alternativas) and all(
            alternativa in demostrativos_y_relativos
            for alternativa in alternativas
        )

    def es_verbo(self, traduccion, conjugaciones):
        traduccion = self.normalizar(traduccion)
        conjugaciones = self.normalizar(conjugaciones)
        return (
            bool(conjugaciones)
            or traduccion.startswith(self.MARCADORES_VERBALES)
            or " del verbo " in f" {traduccion} "
            or "conjugación de" in traduccion
            or "coniugazione di" in traduccion
        )

    def es_articulo(self, traduccion):
        tokens = re.findall(r"[a-záéíóúüñ]+", self.normalizar(traduccion))
        return bool(tokens) and all(
            token in self.ARTICULO_TOKENS_ES for token in tokens
        )

    def es_adverbio(self, traduccion):
        alternativas = re.split(r"[,/;|]", self.normalizar(traduccion))
        for alternativa in alternativas:
            alternativa = alternativa.strip(" .:()[]")
            es_adverbio = (
                re.fullmatch(r"[\wáéíóúüñ-]+mente", alternativa) is not None
                or alternativa in self.ADVERBIOS_DIRECTOS_ES
                or alternativa.startswith(
                    ("en dirección ", "de manera ", "de forma ")
                )
            )
            if not es_adverbio:
                return False
        return bool(alternativas)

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

    def detectar_categoria_generica(self, fila):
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

    def detectar_categoria(self, fila):
        raise NotImplementedError(
            "La subclase debe implementar _detectar_categoria()."
        )

    def leer_entrada(self):
        with self.archivo_entrada.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as archivo:
            lector = csv.DictReader(archivo)
            if not lector.fieldnames:
                raise ValueError(
                    f"El archivo no tiene encabezados: {self.archivo_entrada}"
                )

            campos = list(lector.fieldnames)
            faltantes = self.COLUMNAS_REQUERIDAS - set(campos)
            if faltantes:
                raise ValueError(
                    f"Faltan columnas en {self.archivo_entrada.name}: "
                    f"{', '.join(sorted(faltantes))}"
                )

            filas = [
                dict(fila)
                for fila in lector
                if (fila.get("Palabra") or "").strip()
            ]
            return campos, filas

    def clave_fila(self, fila, campos):
        return tuple(self.normalizar(fila.get(campo)) for campo in campos)

    def leer_destino(self, destino, campos):
        if not destino.exists() or destino.stat().st_size == 0:
            return [], set()

        with destino.open("r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            if lector.fieldnames != campos:
                raise ValueError(
                    f"Los encabezados de {destino.name} no coinciden con "
                    "los del archivo de entrada."
                )
            filas = [dict(fila) for fila in lector]

        claves = {self.clave_fila(fila, campos) for fila in filas}
        return filas, claves

    def clasificar_filas(self, filas):
        filas_por_categoria = defaultdict(list)
        cambios_por_categoria = Counter()
        total_recategorizadas = 0

        for fila in filas:
            categoria_original = (fila.get("Categoria") or "").strip()
            categoria_nueva = self.detectar_categoria(fila)
            fila_final = fila.copy()
            fila_final["Categoria"] = categoria_nueva
            filas_por_categoria[categoria_nueva].append(fila_final)

            if categoria_nueva != categoria_original:
                total_recategorizadas += 1
                cambios_por_categoria[(categoria_original, categoria_nueva)] += 1

        return filas_por_categoria, total_recategorizadas, cambios_por_categoria

    def leer_destinos(self, campos, filas):
        filas_existentes_categoria = {}
        claves_existentes_categoria = {}
        for categoria in filas:
            destino = self.carpeta_salida / f"{categoria}_Neo4j.csv"
            filas_existentes, claves_existentes = self.leer_destino(
                destino,
                campos,
            )
            filas_existentes_categoria[categoria] = filas_existentes
            claves_existentes_categoria[categoria] = claves_existentes
        return filas_existentes_categoria, claves_existentes_categoria

    def filas_nuevas(self, filas, campos, claves_existentes):
        nuevas = []
        for fila in filas:
            clave = self.clave_fila(fila, campos)
            if clave not in claves_existentes:
                nuevas.append(fila)
                claves_existentes.add(clave)
        return nuevas

    def guardar_destino(self, destino, campos, filas, tiene_filas_existentes):
        with destino.open(
            "a" if tiene_filas_existentes else "w",
            encoding="utf-8",
            newline="",
        ) as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=campos,
                extrasaction="ignore",
            )
            if not tiene_filas_existentes:
                escritor.writeheader()
            escritor.writerows(filas)

    def guardar_resultados(
        self,
        campos,
        filas_categoria,
        filas_existentes_categoria,
        claves_existentes_categoria,
    ):
        self.carpeta_salida.mkdir(parents=True, exist_ok=True)
        agregadas = {}

        for categoria, filas in filas_categoria.items():
            destino = self.carpeta_salida / f"{categoria}_Neo4j.csv"
            filas_existentes = filas_existentes_categoria[categoria]
            filas_nuevas = self.filas_nuevas(
                filas,
                campos,
                claves_existentes_categoria[categoria],
            )
            agregadas[categoria] = len(filas_nuevas)

            if not filas_nuevas and destino.exists():
                continue

            self.guardar_destino(
                destino,
                campos,
                filas_nuevas,
                bool(filas_existentes),
            )

        return agregadas

    def mostrar_resumen(
        self,
        filas,
        filas_por_categoria,
        total_recategorizadas,
        cambios_por_categoria,
        agregadas_por_categoria,
    ) -> None:
        print(f"Archivo procesado: {self.archivo_entrada}")
        print(f"Entradas procesadas: {len(filas)}")
        print(f"Entradas recategorizadas: {total_recategorizadas}")
        print(
            "Entradas sin cambio de categoria: "
            f"{len(filas) - total_recategorizadas}"
        )
        print("Desglose de recategorizaciones:")
        for (origen, destino), cantidad in sorted(cambios_por_categoria.items()):
            print(f"  {origen} -> {destino}: {cantidad}")
        print(f"Archivos guardados en: {self.carpeta_salida}")
        for categoria in sorted(filas_por_categoria):
            print(
                f"  {categoria}_Neo4j.csv: "
                f"{agregadas_por_categoria[categoria]} filas nuevas"
            )

    def procesar(self):
        campos, filas = self.leer_entrada()
        filas_categoria, total_recategorizadas, cambios_categoria = (
            self.clasificar_filas(filas)
        )
        filas_existentes, claves_existentes = self.leer_destinos(
            campos,
            filas_categoria,
        )
        agregadas = self.guardar_resultados(
            campos,
            filas_categoria,
            filas_existentes,
            claves_existentes,
        )
        self.mostrar_resumen(
            filas,
            filas_categoria,
            total_recategorizadas,
            cambios_categoria,
            agregadas,
        )
