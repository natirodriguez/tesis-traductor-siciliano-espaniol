import csv
import os
import re


class RecuperadorCSV:
    """Realiza búsquedas de respaldo en los corpus CSV locales."""

    def __init__(self, normalizador, directorio_base):
        self.normalizador = normalizador
        self.directorio_base = directorio_base
        self.carpeta_depurado = os.path.join(
            directorio_base, "corpus_csv_depurado"
        )

    @staticmethod
    def leer_csv(ruta):
        if not os.path.exists(ruta):
            return []

        with open(ruta, encoding="utf-8-sig", newline="") as archivo:
            return list(csv.DictReader(archivo))

    @staticmethod
    def _relacionados(row):
        return [
            valor.strip()
            for columna, valor in row.items()
            if columna
            and columna.startswith("Relacion_")
            and valor
            and valor.strip()
        ]

    def _rutas_busqueda_general(self):
        nombres = [
            "Adjetivo_Neo4j.csv",
            "Sustantivo_Neo4j.csv",
            "Verbo_Neo4j.csv",
            "Adverbio_Neo4j.csv",
            "Articulo_Neo4j.csv",
            "Pronombre_Neo4j.csv",
        ]
        rutas = [
            os.path.join(self.carpeta_depurado, nombre)
            for nombre in nombres
        ]
        rutas.append(
            os.path.join(
                self.directorio_base, "corpus_csv", "Proverbios_manual.csv"
            )
        )
        return rutas

    def buscar_en_csv(self, termino_norm):
        """Busca una entrada completa o una coincidencia en su traducción."""
        resultados = []

        for ruta in self._rutas_busqueda_general():
            for row in self.leer_csv(ruta):
                palabra = self.normalizador.normalizar_termino(
                    row.get("Palabra", "")
                )
                traduccion = self.normalizador.normalizar_termino(
                    row.get("Traduccion", "")
                )
                coincidencia = None

                if termino_norm == palabra:
                    coincidencia = {
                        "token_entrada": termino_norm,
                        "texto_buscado": termino_norm,
                        "campo": "Palabra",
                        "metodo": "igualdad",
                    }
                elif termino_norm and termino_norm in traduccion:
                    coincidencia = {
                        "token_entrada": termino_norm,
                        "texto_buscado": termino_norm,
                        "campo": "Traduccion",
                        "metodo": "CONTAINS",
                    }

                if coincidencia:
                    resultados.append({
                        "Termino": row.get("Palabra", ""),
                        "Traduccion": row.get("Traduccion", ""),
                        "Relacionados": self._relacionados(row),
                        "Coincidencias": [coincidencia],
                    })

        return resultados

    def _candidatos_tokens(self, termino, solo_cliticos=False):
        normalizado = self.normalizador.normalizar_termino(termino)
        tokens = sorted(
            {
                token
                for token in re.findall(r"\w+", normalizado)
                if len(token) >= 2
            },
            key=lambda token: -len(token),
        )

        tokens_originales = re.findall(r"\w+(?:['’`]\w+)?", termino)
        candidatos = []

        if not solo_cliticos:
            for token in tokens:
                original = next(
                    (
                        elemento
                        for elemento in tokens_originales
                        if self.normalizador.normalizar_termino(elemento) == token
                    ),
                    token,
                )
                candidatos.append({
                    "token_entrada": token,
                    "token_original": original,
                    "forma_normalizada": token,
                    "texto_buscado": token,
                    "es_clitico": False,
                    "desdoblamiento_clitico": "",
                })

        # Ejemplo de forma contemplada: l'amuri -> amuri.
        patron_clitico = r"(?<!\w)([ltsmncd])['’`]([^\W\d_]\w*)"
        for coincidencia in re.finditer(patron_clitico, termino, re.IGNORECASE):
            parte_derecha = self.normalizador.normalizar_termino(
                coincidencia.group(2)
            )
            if len(parte_derecha) < 2:
                continue

            token_clitico = coincidencia.group(0)
            candidatos.append({
                "token_entrada": token_clitico,
                "token_original": token_clitico,
                "forma_normalizada": self.normalizador.normalizar_termino(
                    token_clitico
                ),
                "texto_buscado": parte_derecha,
                "es_clitico": True,
                "desdoblamiento_clitico": parte_derecha,
            })

        unicos = []
        vistos = set()
        for candidato in candidatos:
            clave = (
                candidato["token_entrada"].lower(),
                candidato["texto_buscado"],
                candidato["es_clitico"],
            )
            if clave not in vistos:
                vistos.add(clave)
                unicos.append(candidato)

        return unicos

    def agregar_resultado(self, resultados, vistos, row, coincidencias=None):
        resultado = {
            "Termino": row.get("Palabra", ""),
            "Traduccion": row.get("Traduccion", ""),
            "Coincidencias": coincidencias or [],
            "Relacionados": self._relacionados(row),
        }
        clave = (resultado["Termino"], resultado["Traduccion"])

        if clave not in vistos:
            vistos.add(clave)
            resultados.append(resultado)
        else:
            existente = next(
                (
                    item for item in resultados
                    if (item["Termino"], item["Traduccion"]) == clave
                ),
                None,
            )
            if existente is not None:
                for relacionado in resultado["Relacionados"]:
                    if relacionado not in existente["Relacionados"]:
                        existente["Relacionados"].append(relacionado)
                for detalle in resultado["Coincidencias"]:
                    if detalle not in existente["Coincidencias"]:
                        existente["Coincidencias"].append(detalle)

    def buscar_modismo_en_csv_por_tokens(self, termino):
        """Recupera entradas del corpus a partir de tokens de un proverbio."""
        candidatos = self._candidatos_tokens(termino)
        tokens = {c["texto_buscado"] for c in candidatos}
        if not tokens:
            return []

        def detalles_para(coincidencias, campo):
            return [
                {
                    "token_entrada": candidato["token_entrada"],
                    "texto_buscado": candidato["texto_buscado"],
                    "campo": campo,
                    "metodo": (
                        "token normalizado exacto (desdoblamiento de clítico)"
                        if candidato["es_clitico"]
                        else "token normalizado exacto"
                    ),
                }
                for candidato in candidatos
                if candidato["texto_buscado"] in coincidencias
            ]

        resultados_siciliano = []
        resultados_espanol = []
        vistos_siciliano = set()
        vistos_espanol = set()
        tokens_siciliano = set()
        tokens_espanol = set()

        rutas_gramaticales = [
            os.path.join(self.carpeta_depurado, "Articulo_Neo4j.csv"),
            os.path.join(self.carpeta_depurado, "Pronombre_Neo4j.csv"),
            os.path.join(
                self.directorio_base, "corpus_csv_1", "Pronombre_Neo4j.csv"
            ),
        ]

        for ruta in rutas_gramaticales:
            for row in self.leer_csv(ruta):
                palabra = self.normalizador.normalizar_termino(
                    row.get("Palabra", "")
                )
                traduccion = self.normalizador.normalizar_termino(
                    row.get("Traduccion", "")
                )
                tokens_traduccion = set(re.findall(r"\w+", traduccion))

                coincidencias_palabra = tokens.intersection({palabra})
                coincidencias_traduccion = tokens.intersection(tokens_traduccion)

                if coincidencias_palabra:
                    tokens_siciliano.update(coincidencias_palabra)
                    self.agregar_resultado(
                        resultados_siciliano,
                        vistos_siciliano,
                        row,
                        detalles_para(coincidencias_palabra, "Palabra"),
                    )

                if coincidencias_traduccion:
                    tokens_espanol.update(coincidencias_traduccion)
                    self.agregar_resultado(
                        resultados_espanol,
                        vistos_espanol,
                        row,
                        detalles_para(coincidencias_traduccion, "Traduccion"),
                    )

        ruta_verbos = os.path.join(
            self.carpeta_depurado, "Verbo_Conjugado_Neo4j.csv"
        )

        for row in self.leer_csv(ruta_verbos):
            formas = {
                self.normalizador.normalizar_termino(forma.split(":", 1)[-1])
                for forma in row.get("Conjugaciones", "").split(";")
                if forma.strip()
            }
            palabra = self.normalizador.normalizar_termino(
                row.get("Palabra", "")
            )
            coincidencias = tokens.intersection(formas | {palabra})

            if coincidencias:
                tokens_siciliano.update(coincidencias)
                detalles = []
                for token in coincidencias:
                    campo = "Palabra" if token == palabra else "Conjugaciones"
                    detalles.extend(detalles_para({token}, campo))

                self.agregar_resultado(
                    resultados_siciliano,
                    vistos_siciliano,
                    row,
                    detalles,
                )

        # Se conserva el criterio original: priorizar español solo cuando
        # aparecen al menos dos tokens españoles y superan los sicilianos.
        if (
            len(tokens_espanol) >= 2
            and len(tokens_espanol) > len(tokens_siciliano)
        ):
            return resultados_espanol + resultados_siciliano

        return resultados_siciliano
