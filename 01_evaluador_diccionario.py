
import re
import xml.etree.ElementTree as ET
import pandas as pd


class EvaluadorDiccionarioPro:
    NAMESPACE = {"mw": "http://www.mediawiki.org/xml/export-0.11/"}
    ARCHIVO_SALIDA = "Analisis_Cobertura_Final2.xlsx"

    COLUMNAS = [
        "Palabra",
        "Categoria",
        "Traduccion",
        "Idioma",
        "Conjugaciones",
        "Estado",
    ]

    CATEGORIAS_OBJETIVO = {
        "Sustantivo": [r"{{-sust-", r"sustantivu"],
        "Verbo": [r"{{-verb-", r"verbu"],
        "Adjetivo": [r"{{-adj-", r"aggittivu"],
        "Adverbio": [r"{{-adv-", r"avverbiu"],
        "Articulo": [r"{{-art-", r"artìculu"],
        "Pronombre": [r"{{-pron-", r"prunoma"],
        "Conjuncion": [r"{{-conj-", r"cungiunzioni"],
    }

    DESINENCIAS_VERBOS = {
        "ari": [
            "u", "as", "a", "amu", "ati", "anu",
            "ai", "asti", "au", "àmuru", "àstivu", "àranu",
        ],
        "eri": [
            "u", "i", "i", "emu", "iti", "inu",
            "ii", "isti", "ìu", "èmuru", "ìstivu", "èranu",
        ],
        "iri": [
            "u", "i", "i", "imu", "iti", "inu",
            "ii", "isti", "ìu", "ìmuru", "ìstivu", "ìranu",
        ],
    }

    PATRON_ESPANOL = (
        r"(?:spagnolu|{{es}})\s*:\s*"
        r"(.*?)(?=\n|{{|\[\[Category:|$)"
    )

    PATRON_ITALIANO = (
        r"(?:talianu|{{it}})\s*:\s*"
        r"(.*?)(?=\n|{{|\[\[Category:|$)"
    )

    PAGINAS_EXCLUIDAS = ("MediaWiki", "Template")

    def __init__(self, ruta_xml):
        self.ruta = ruta_xml

    # --------------------------------------------------
    # LECTURA Y LIMPIEZA
    # --------------------------------------------------

    def cargar_xml(self):
        try:
            return ET.parse(self.ruta).getroot()
        except Exception as error:
            print(f"Error al leer el archivo XML: {error}")
            return None

    @staticmethod
    def limpiar_traduccion(texto):
        if not texto:
            return "Unknown"

        limpio = re.sub(r"[\[\]{}#*]", "", texto).strip()

        lineas = [
            linea.strip()
            for linea in limpio.split("\n")
            if linea.strip()
        ]

        limpio = ", ".join(lineas)

        if len(limpio) < 2 or limpio.startswith(":"):
            return "Unknown"

        return limpio

    # --------------------------------------------------
    # IDENTIFICACIÓN DE ENTRADAS
    # --------------------------------------------------

    def es_pagina_valida(self, titulo):
        if not titulo:
            return False

        return not (
            ":" in titulo
            or "/" in titulo
            or any(elemento in titulo for elemento in self.PAGINAS_EXCLUIDAS)
        )

    def detectar_categoria(self, texto):
        if "{{-scn-}}" not in texto:
            return None

        for categoria, patrones in self.CATEGORIAS_OBJETIVO.items():
            if any(
                re.search(patron, texto, re.IGNORECASE)
                for patron in patrones
            ):
                return categoria

        return None

    # --------------------------------------------------
    # EXTRACCIÓN DE INFORMACIÓN
    # --------------------------------------------------

    def extraer_traduccion(self, texto):
        traducciones_es = re.findall(
            self.PATRON_ESPANOL,
            texto,
            re.IGNORECASE,
        )

        traducciones_it = re.findall(
            self.PATRON_ITALIANO,
            texto,
            re.IGNORECASE,
        )

        if traducciones_es:
            traduccion = self.limpiar_traduccion(
                " / ".join(traducciones_es)
            )
            return traduccion, "Español"

        if traducciones_it:
            traduccion = self.limpiar_traduccion(
                " / ".join(traducciones_it)
            )
            return traduccion, "Italiano"

        return "Unknown", "Unknown"

    def extraer_conjugaciones(self, palabra, categoria):
        if categoria != "Verbo":
            return ""

        sufijo = palabra[-3:].lower()

        if sufijo not in self.DESINENCIAS_VERBOS:
            return ""

        raiz = palabra[:-3]

        formas = [
            f"{raiz}{desinencia}"
            for desinencia in self.DESINENCIAS_VERBOS[sufijo]
        ]

        return ", ".join(formas)

    # --------------------------------------------------
    # PROCESAMIENTO
    # --------------------------------------------------

    def procesar_pagina(self, pagina):
        nodo_titulo = pagina.find("mw:title", self.NAMESPACE)

        if nodo_titulo is None:
            return None

        palabra = nodo_titulo.text

        if not self.es_pagina_valida(palabra):
            return None

        nodo = pagina.find("mw:revision/mw:text", self.NAMESPACE)
        texto = nodo.text if nodo is not None else ""

        if not texto:
            return None

        categoria = self.detectar_categoria(texto)

        if categoria is None:
            return None

        traduccion, idioma = self.extraer_traduccion(texto)
        conjugaciones = self.extraer_conjugaciones(
            palabra,
            categoria,
        )

        return {
            "Palabra": palabra,
            "Categoria": categoria,
            "Traduccion": traduccion,
            "Idioma": idioma,
            "Conjugaciones": conjugaciones,
            "Estado": "OK" if traduccion != "Unknown" else "FALTA",
        }

    def extraer_registros(self):
        raiz = self.cargar_xml()

        if raiz is None:
            return None

        registros = []

        for pagina in raiz.findall("mw:page", self.NAMESPACE):
            registro = self.procesar_pagina(pagina)

            if registro:
                registros.append(registro)

        if not registros:
            print("No se encontraron datos.")
            return None

        return pd.DataFrame(registros, columns=self.COLUMNAS)

    # --------------------------------------------------
    # ESTADÍSTICAS Y EXPORTACIÓN
    # --------------------------------------------------

    @staticmethod
    def crear_resumen(df):
        resumen = (
            df.groupby(["Categoria", "Estado"])
            .size()
            .unstack(fill_value=0)
        )

        for estado in ["OK", "FALTA"]:
            if estado not in resumen.columns:
                resumen[estado] = 0

        resumen["Total"] = resumen["OK"] + resumen["FALTA"]

        resumen["% Cobertura"] = (
            resumen["OK"] / resumen["Total"]
        ) * 100

        return resumen

    def guardar_excel(self, df, incluir_faltantes):
        resumen = self.crear_resumen(df)

        registros_ok = df[df["Estado"] == "OK"]
        registros_faltantes = df[df["Estado"] == "FALTA"]

        registros_por_categoria = (
            df if incluir_faltantes else registros_ok
        )

        with pd.ExcelWriter(
            self.ARCHIVO_SALIDA,
            engine="openpyxl",
        ) as writer:

            resumen.to_excel(
                writer,
                sheet_name="ESTADISTICAS",
            )

            for categoria in self.CATEGORIAS_OBJETIVO:
                datos = registros_por_categoria[
                    registros_por_categoria["Categoria"] == categoria
                ].sort_values("Palabra")

                if not datos.empty:
                    datos.to_excel(
                        writer,
                        sheet_name=categoria,
                        index=False,
                    )

        return resumen, registros_ok, registros_faltantes

    # --------------------------------------------------
    # EJECUCIÓN
    # --------------------------------------------------

    def ejecutar(self, incluir_faltantes=False):
        df = self.extraer_registros()

        if df is None:
            return

        resumen, registros_ok, registros_faltantes = (
            self.guardar_excel(df, incluir_faltantes)
        )

        print("\n--- RESUMEN DE PROCESAMIENTO ---")
        print(f"Total registros analizados: {len(df)}")
        print(f"Registros OK: {len(registros_ok)}")
        print(f"Registros con FALTA: {len(registros_faltantes)}")

        if not incluir_faltantes and not registros_faltantes.empty:
            print("\nRegistros excluidos de las pestañas:")
            print(
                registros_faltantes[
                    ["Palabra", "Categoria"]
                ].head(10).to_string(index=False)
            )

        print(f"\nArchivo generado: {self.ARCHIVO_SALIDA}")
        print("\n--- RESUMEN DE COBERTURA (Prioridad ES > IT) ---")
        print(resumen[["OK", "FALTA", "% Cobertura"]])


if __name__ == "__main__":
    evaluador = EvaluadorDiccionarioPro(
        "dataset/scnwiktionary-latest-pages-articles.xml"
    )

    evaluador.ejecutar()
