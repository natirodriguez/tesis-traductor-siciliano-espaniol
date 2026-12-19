import csv
import logging
import os
import sys
import unicodedata
import re

from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError

from queries import QUERIES

logger = logging.getLogger("sicesp")

# Importamos tu configuración desde el archivo config.py que mencionaste
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
import config


class GraphRetriever:
    def __init__(self):
        self.driver = None
        try:
            self.driver = GraphDatabase.driver(
                config.NEO4J_URI,
                auth=(config.NEO4J_USER, config.NEO4J_PASSWORD),
                max_connection_lifetime=30,
                max_connection_pool_size=50,
                connection_acquisition_timeout=60,
            )
            self.driver.verify_connectivity()
            logger.info("Neo4j: conexión establecida correctamente.")
            print("--- Conectado a Neo4j correctamente ---")
        except Exception:
            logger.exception("Neo4j no disponible; se usará el corpus CSV local.")
            print("Neo4j no disponible; se usará el corpus CSV local.")
            if self.driver is not None:
                self.driver.close()
            self.driver = None

    def close(self):
        if self.driver is not None:
            self.driver.close()

    def _pasos_normalizacion(self, termino):
        if not termino:
            return [
                ("Entrada", termino or ""),
                ("Minúsculas y recorte de bordes", ""),
                ("Eliminación de apóstrofos y normalización de ç", ""),
                ("Eliminación de puntuación", ""),
                ("Descomposición Unicode (NFD) y eliminación de marcas", ""),
                ("Normalización de espacios", ""),
            ]

        termino_limpio = termino.strip().lower()
        despues_de_apostrofos = termino_limpio
        for apotrofe in ["'", "’", "`"]:
            despues_de_apostrofos = despues_de_apostrofos.replace(apotrofe, "")

        despues_de_apostrofos = despues_de_apostrofos.replace("ç", "c")
        sin_puntuacion = re.sub(r'[.,;?!¿¡:]', '', despues_de_apostrofos)
        sin_marcas = ''.join(
            c for c in unicodedata.normalize('NFD', sin_puntuacion)
            if unicodedata.category(c) != 'Mn'
        )
        normalizado = " ".join(sin_marcas.split())

        return [
            ("Entrada", termino),
            ("Minúsculas y recorte de bordes", termino_limpio),
            ("Eliminación de apóstrofos y normalización de ç", despues_de_apostrofos),
            ("Eliminación de puntuación", sin_puntuacion),
            ("Descomposición Unicode (NFD) y eliminación de marcas", sin_marcas),
            ("Normalización de espacios", normalizado),
        ]

    def normalizar_termino(self, termino):
        """Normaliza un término para las búsquedas."""
        return self._pasos_normalizacion(termino)[-1][1]

    def mostrar_pasos_normalizacion(self, termino):
        """Imprime las etapas aplicadas a un término y devuelve su forma final."""
        pasos = self._pasos_normalizacion(termino)
        print("--- Pasos de normalización ---")
        print(f"Entrada cruda: {pasos[0][1]!r}")
        for indice, (etapa, forma) in enumerate(pasos[1:], start=1):
            print(f"{indice}. {etapa}: {forma!r}")
        return pasos[-1][1]

    def buscar_en_csv(self, termino_norm):
        """
        Recuperación de respaldo desde los archivos CSV locales.
        """
        carpeta = os.path.join(os.path.dirname(__file__), "corpus_csv_depurado")
        archivos = [
            os.path.join(carpeta, "Adjetivo_Neo4j.csv"),
            os.path.join(carpeta, "Sustantivo_Neo4j.csv"),
            os.path.join(carpeta, "Verbo_Neo4j.csv"),
            os.path.join(carpeta, "Adverbio_Neo4j.csv"),
            os.path.join(carpeta, "Articulo_Neo4j.csv"),
            os.path.join(carpeta, "Pronombre_Neo4j.csv"),
            os.path.join(os.path.dirname(__file__), "corpus_csv", "Proverbios_manual.csv"),
        ]

        resultados = []
        for ruta in archivos:
            if not os.path.exists(ruta):
                continue
            with open(ruta, encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    palabra_csv = self.normalizar_termino(row.get("Palabra", ""))
                    traduccion_csv = self.normalizar_termino(row.get("Traduccion", ""))
                    relacionados = [
                        valor.strip()
                        for columna, valor in row.items()
                        if columna and columna.startswith("Relacion_")
                        and valor and valor.strip()
                    ]
                    
                    if termino_norm == palabra_csv:
                        resultados.append({
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": relacionados,
                            "Coincidencias": [{
                                "token_entrada": termino_norm,
                                "texto_buscado": termino_norm,
                                "campo": "Palabra",
                                "metodo": "igualdad",
                            }],
                        })
                    elif termino_norm in traduccion_csv:
                        resultados.append({
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": relacionados,
                            "Coincidencias": [{
                                "token_entrada": termino_norm,
                                "texto_buscado": termino_norm,
                                "campo": "Traduccion",
                                "metodo": "CONTAINS",
                            }],
                        })
        return resultados

    def ejecutar_busqueda(self, tipo_query, termino):
        """Orquestador central del flujo RAG."""
        termino_norm = self.normalizar_termino(termino)
        query = QUERIES.get(tipo_query)
        if not query:
            raise ValueError(f"La consulta '{tipo_query}' no existe.")

        # Usar el CSV local si Neo4j no está disponible.
        if self.driver is None:
            resultados = self.buscar_en_csv(termino_norm)
            if tipo_query != "buscar_modismo":
                return resultados
            candidatos = resultados + self.buscar_modismo_en_csv_por_tokens(
                termino
            )
            return self.combinar_resultados_modismo(candidatos)

        # 1. Recuperación en Neo4j
        datos = self.buscar_en_neo4j(query, termino, termino_norm, tipo_query)

        # 2. Filtrar los resultados recuperados
        if tipo_query == "buscar_modismo":
            candidatos = (
                datos
                + self.buscar_en_csv(termino_norm)
                + self.buscar_modismo_en_csv_por_tokens(termino)
            )
            datos_filtrados = self.combinar_resultados_modismo(candidatos)
        else:
            datos_filtrados = self.filtrar_resultados(datos, termino_norm, tipo_query)
        return datos_filtrados

    @staticmethod
    def combinar_resultados_modismo(candidatos):
        """Deduplica los hallazgos y conserva todas sus relaciones."""
        resultados = []
        indices_por_clave = {}
        for resultado in candidatos:
            clave = (resultado.get("Termino"), resultado.get("Traduccion"))
            if clave not in indices_por_clave:
                indices_por_clave[clave] = len(resultados)
                resultados.append(resultado)
                continue

            existentes = resultados[indices_por_clave[clave]].setdefault(
                "Relacionados", []
            )
            for relacionado in resultado.get("Relacionados") or []:
                if relacionado not in existentes:
                    existentes.append(relacionado)

            coincidencias_existentes = resultados[indices_por_clave[clave]].setdefault(
                "Coincidencias", []
            )
            for coincidencia in resultado.get("Coincidencias") or []:
                if coincidencia not in coincidencias_existentes:
                    coincidencias_existentes.append(coincidencia)
        return resultados

    def buscar_en_neo4j(self, query, termino_raw, termino_norm, tipo_query):
        """Ejecuta la lógica específica de consulta al grafo."""
        if self.driver is None:
            return []

        # Intentar variantes de texto
        variantes = self.generar_variantes(termino_raw, termino_norm)
        with self.driver.session() as session:
            for var in variantes:
                resultado = session.run(query, termino=var).data()
                if resultado:
                    if (
                        tipo_query == "buscar_modismo"
                        and self._candidatos_tokens_modismo(termino_raw, solo_cliticos=True)
                    ):
                        resultado.extend(
                            self.buscar_modismo_por_tokens(
                                termino_raw, solo_cliticos=True
                            )
                        )
                    return resultado

        # Si es un proverbio, intenta buscar por tokens como último recurso
        if tipo_query == 'buscar_modismo':
            return self.buscar_modismo_por_tokens(termino_raw)
        
        return []

    def filtrar_resultados(self, datos, termino_norm, tipo_query):
        """Valida los resultados con el criterio de la consulta ejecutada."""
        resultados_filtrados = []
        for d in datos:
            term_res_norm = self.normalizar_termino(d.get('Termino', ''))
            trad_res_norm = self.normalizar_termino(d.get('Traduccion', ''))

            if tipo_query == 'siciliano_a_espanol':
                coincide = termino_norm == term_res_norm
            else:
                coincide = termino_norm in trad_res_norm or termino_norm in term_res_norm

            if coincide:
                resultados_filtrados.append(d)
                
        return resultados_filtrados

    def generar_variantes(self, raw, norm):
        """Encapsula la generación de strings para consulta."""
        variantes = [
            raw.strip(), raw.strip().lower(), norm, 
            norm.replace("'", ""), raw.strip().lstrip("'")
        ]

        diacriticos = {
            "a": "áàä",
            "e": "éèë",
            "i": "íìï",
            "o": "óòö",
            "u": "úùü",
            "n": "ñ",
            "c": "ç",
        }
        for indice, caracter in enumerate(norm):
            for reemplazo in diacriticos.get(caracter, ""):
                variante = norm[:indice] + reemplazo + norm[indice + 1:]
                if variante not in variantes:
                    variantes.append(variante)

        return variantes

    def _candidatos_tokens_modismo(self, termino, solo_cliticos=False):
        tokens = sorted(
            (token for token in set(re.findall(
                r"\w+", self.normalizar_termino(termino)
            )) if len(token) >= 2),
            key=lambda token: -len(token),
        )
        tokens_originales = re.findall(r"\w+(?:['’`]\w+)?", termino)
        candidatos = [
            {
                "token_entrada": token,
                "token_original": next(
                    (
                        original
                        for original in tokens_originales
                        if self.normalizar_termino(original) == token
                    ),
                    token,
                ),
                "forma_normalizada": token,
                "texto_buscado": token,
                "es_clitico": False,
                "desdoblamiento_clitico": "",
            }
            for token in tokens
        ]
        if solo_cliticos:
            candidatos = []

        for coincidencia in re.finditer(
            r"(?<!\w)([ltsmncd])['’`](\w+)", termino, re.IGNORECASE
        ):
            parte_derecha = self.normalizar_termino(coincidencia.group(2))
            if len(parte_derecha) < 2:
                continue
            token_clitico = coincidencia.group(0)
            candidatos.append(
                {
                    "token_entrada": token_clitico,
                    "token_original": token_clitico,
                    "forma_normalizada": self.normalizar_termino(token_clitico),
                    "texto_buscado": parte_derecha,
                    "es_clitico": True,
                    "desdoblamiento_clitico": parte_derecha,
                }
            )

        candidatos_unicos = []
        vistos = set()
        for candidato in candidatos:
            clave = (
                candidato["token_entrada"].lower(),
                candidato["texto_buscado"],
                candidato["es_clitico"],
            )
            if clave not in vistos:
                vistos.add(clave)
                candidatos_unicos.append(candidato)
        return candidatos_unicos

    def buscar_modismo_por_tokens(self, termino, solo_cliticos=False):
        """Busca tokens completos y formas conjugadas sin coincidencias parciales."""
        candidatos = self._candidatos_tokens_modismo(
            termino, solo_cliticos=solo_cliticos
        )
        query = QUERIES["buscar_modismo_por_tokens"]
        resultados = {}
        with self.driver.session() as session:
            for candidato in candidatos:
                tok = candidato["texto_buscado"]
                for variante in self.generar_variantes(tok, tok):
                    coincidencias = session.run(query, termino=variante).data()
                    for resultado in coincidencias:
                        clave = (resultado.get("Termino"), resultado.get("Traduccion"))
                        detalle = {
                            "token_entrada": candidato["token_entrada"],
                            "texto_buscado": resultado.get(
                                "TextoCoincidente", variante
                            ),
                            "campo": resultado.get("CampoCoincidencia", ""),
                            "metodo": resultado.get("MetodoCoincidencia", "EXACTO"),
                        }
                        if candidato["es_clitico"]:
                            detalle["metodo"] += " (desdoblamiento de clítico)"
                        if clave not in resultados:
                            resultados[clave] = dict(resultado)
                            resultados[clave]["Coincidencias"] = [detalle]
                        else:
                            relacionados = resultados[clave].get("Relacionados", [])
                            relacionados.extend(resultado.get("Relacionados", []))
                            resultados[clave]["Relacionados"] = list(dict.fromkeys(relacionados))
                            coincidencias_existentes = resultados[clave].setdefault(
                                "Coincidencias", []
                            )
                            if detalle not in coincidencias_existentes:
                                coincidencias_existentes.append(detalle)
                    if coincidencias:
                        break
        return list(resultados.values())

    def buscar_modismo_en_csv_por_tokens(self, termino):
        """Busca palabras completas en el corpus local para completar el grafo."""
        candidatos = self._candidatos_tokens_modismo(termino)
        tokens = {candidato["texto_buscado"] for candidato in candidatos}
        carpeta = os.path.join(os.path.dirname(__file__), "corpus_csv_depurado")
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
        tokens_siciliano = set()
        tokens_espanol = set()
        vistos = set()
        rutas_gramaticales = [
            os.path.join(carpeta, "Articulo_Neo4j.csv"),
            os.path.join(carpeta, "Pronombre_Neo4j.csv"),
            os.path.join(
                os.path.dirname(__file__), "corpus_csv_1", "Pronombre_Neo4j.csv"
            ),
        ]
        for ruta in rutas_gramaticales:
            if not os.path.exists(ruta):
                continue
            with open(ruta, encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    palabra = self.normalizar_termino(row.get("Palabra", ""))
                    traduccion = self.normalizar_termino(row.get("Traduccion", ""))
                    palabras_traduccion = set(re.findall(r"\w+", traduccion))
                    tokens_palabra = tokens.intersection({palabra})
                    tokens_traduccion = tokens.intersection(palabras_traduccion)
                    if tokens_palabra:
                        tokens_siciliano.update(tokens_palabra)
                        self._agregar_resultado_csv(
                            resultados_siciliano,
                            vistos,
                            row,
                            detalles_para(tokens_palabra, "Palabra"),
                        )
                    if tokens_traduccion:
                        tokens_espanol.update(tokens_traduccion)
                        self._agregar_resultado_csv(
                            resultados_espanol,
                            vistos,
                            row,
                            detalles_para(tokens_traduccion, "Traduccion"),
                        )

        ruta_verbos = os.path.join(carpeta, "Verbo_Conjugado_Neo4j.csv")
        if os.path.exists(ruta_verbos):
            with open(ruta_verbos, encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    formas = {
                        self.normalizar_termino(forma.split(":", 1)[-1])
                        for forma in row.get("Conjugaciones", "").split(";")
                        if forma.strip()
                    }
                    palabra = self.normalizar_termino(row.get("Palabra", ""))
                    coincidencias = tokens.intersection(formas | {palabra})
                    if coincidencias:
                        tokens_siciliano.update(coincidencias)
                        self._agregar_resultado_csv(
                            resultados_siciliano,
                            vistos,
                            row,
                            [
                                detalle
                                for token in coincidencias
                                for detalle in detalles_para(
                                    {token},
                                    "Palabra" if token == palabra else "Conjugaciones",
                                )
                            ],
                        )

        if (
            len(tokens_espanol) >= 2
            and len(tokens_espanol) > len(tokens_siciliano)
        ):
            return resultados_espanol + resultados_siciliano
        return resultados_siciliano

    @staticmethod
    def _agregar_resultado_csv(resultados, vistos, row, coincidencias=None):
        resultado = {
            "Termino": row.get("Palabra", ""),
            "Traduccion": row.get("Traduccion", ""),
            "Coincidencias": coincidencias or [],
            "Relacionados": [
                valor.strip()
                for columna, valor in row.items()
                if columna
                and columna.startswith("Relacion_")
                and valor
                and valor.strip()
            ],
        }
        clave = (resultado["Termino"], resultado["Traduccion"])
        if clave not in vistos:
            vistos.add(clave)
            resultados.append(resultado)