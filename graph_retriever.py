import logging
import os

from neo4j import GraphDatabase

import config
from queries import QUERIES
from normalizador import Normalizador
from recuperador_csv import RecuperadorCSV


logger = logging.getLogger("sicesp")


class GraphRetriever:
    """Coordina la recuperación de términos y expresiones en Neo4j y CSV."""

    def __init__(self):
        self.driver = None
        self.normalizador = Normalizador()

        directorio_base = os.path.dirname(os.path.abspath(__file__))
        self.recuperador_csv = RecuperadorCSV(
            self.normalizador,
            directorio_base,
        )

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
            logger.exception(
                "Neo4j no disponible; se utilizará el corpus CSV local."
            )
            print("Neo4j no disponible; se utilizará el corpus CSV local.")
            if self.driver is not None:
                self.driver.close()
            self.driver = None

    def close(self):
        if self.driver is not None:
            self.driver.close()
            self.driver = None

    # Métodos delegados: mantienen compatibilidad con llamadas anteriores.
    def normalizar_termino(self, termino):
        return self.normalizador.normalizar_termino(termino)

    def mostrar_pasos_normalizacion(self, termino):
        return self.normalizador.mostrar_pasos_normalizacion(termino)

    def generar_variantes(self, raw, norm):
        return self.normalizador.generar_variantes(raw, norm)

    def buscar_en_csv(self, termino_norm):
        return self.recuperador_csv.buscar_en_csv(termino_norm)

    def buscar_modismo_en_csv_por_tokens(self, termino):
        return self.recuperador_csv.buscar_modismo_en_csv_por_tokens(termino)

    def ejecutar_busqueda(self, tipo_query, termino):
        """Ejecuta la búsqueda y utiliza CSV como respaldo si hace falta."""
        termino_norm = self.normalizar_termino(termino)
        query = QUERIES.get(tipo_query)

        if not query:
            raise ValueError(f"La consulta '{tipo_query}' no existe.")

        if self.driver is None:
            return self._buscar_en_csv(termino_norm, termino, tipo_query)

        datos = self.buscar_en_neo4j(
            query, termino, termino_norm, tipo_query
        )

        if tipo_query == "buscar_modismo":
            candidatos = (
                datos
                + self.buscar_en_csv(termino_norm)
                + self.buscar_modismo_en_csv_por_tokens(termino)
            )
            return self.combinar_resultados_modismo(candidatos)

        resultados = self.filtrar_resultados(
            datos, termino_norm, tipo_query
        )

        # Respaldo adicional: Neo4j respondió, pero no encontró coincidencias.
        if not resultados:
            resultados = self.buscar_en_csv(termino_norm)

        return resultados

    def _buscar_en_csv(self, termino_norm, termino, tipo_query):
        resultados = self.buscar_en_csv(termino_norm)

        if tipo_query == "buscar_modismo":
            resultados += self.buscar_modismo_en_csv_por_tokens(termino)
            return self.combinar_resultados_modismo(resultados)

        return resultados

    @staticmethod
    def combinar_resultados_modismo(candidatos):
        """Deduplica hallazgos y conserva relaciones y detalles de coincidencia."""
        resultados = {}
        orden = []

        for candidato in candidatos:
            clave = (
                candidato.get("Termino"),
                candidato.get("Traduccion"),
            )

            if clave not in resultados:
                resultados[clave] = dict(candidato)
                resultados[clave]["Relacionados"] = list(
                    candidato.get("Relacionados") or []
                )
                resultados[clave]["Coincidencias"] = list(
                    candidato.get("Coincidencias") or []
                )
                orden.append(clave)
                continue

            existente = resultados[clave]

            for relacionado in candidato.get("Relacionados") or []:
                if relacionado not in existente["Relacionados"]:
                    existente["Relacionados"].append(relacionado)

            for coincidencia in candidato.get("Coincidencias") or []:
                if coincidencia not in existente["Coincidencias"]:
                    existente["Coincidencias"].append(coincidencia)

        return [resultados[clave] for clave in orden]

    def buscar_en_neo4j(self, query, termino_raw, termino_norm, tipo_query):
        if self.driver is None:
            return []

        variantes = self.generar_variantes(termino_raw, termino_norm)

        with self.driver.session() as session:
            for variante in variantes:
                resultados = session.run(
                    query, termino=variante
                ).data()

                if resultados:
                    if (
                        tipo_query == "buscar_modismo"
                        and self._candidatos_tokens_modismo(
                            termino_raw, solo_cliticos=True
                        )
                    ):
                        resultados.extend(
                            self.buscar_modismo_por_tokens(
                                termino_raw, solo_cliticos=True
                            )
                        )

                    return resultados

        if tipo_query == "buscar_modismo":
            return self.buscar_modismo_por_tokens(termino_raw)

        return []

    def filtrar_resultados(self, datos, termino_norm, tipo_query):
        resultados_filtrados = []

        for dato in datos:
            termino_resultado = self.normalizar_termino(
                dato.get("Termino", "")
            )
            traduccion_resultado = self.normalizar_termino(
                dato.get("Traduccion", "")
            )

            if tipo_query == "siciliano_a_espanol":
                coincide = termino_norm == termino_resultado
            else:
                coincide = (
                    termino_norm in traduccion_resultado
                    or termino_norm in termino_resultado
                )

            if coincide:
                resultados_filtrados.append(dato)

        return resultados_filtrados

    def _candidatos_tokens_modismo(self, termino, solo_cliticos=False):
        return self.recuperador_csv._candidatos_tokens(
            termino, solo_cliticos=solo_cliticos
        )

    def buscar_modismo_por_tokens(self, termino, solo_cliticos=False):
        """Busca tokens completos en Neo4j, incluyendo formas desdobladas."""
        if self.driver is None:
            return []

        candidatos = self._candidatos_tokens_modismo(
            termino, solo_cliticos=solo_cliticos
        )
        query = QUERIES["buscar_modismo_por_tokens"]
        resultados = {}

        with self.driver.session() as session:
            for candidato in candidatos:
                token = candidato["texto_buscado"]

                for variante in self.generar_variantes(token, token):
                    coincidencias = session.run(
                        query, termino=variante
                    ).data()

                    for resultado in coincidencias:
                        clave = (
                            resultado.get("Termino"),
                            resultado.get("Traduccion"),
                        )
                        detalle = {
                            "token_entrada": candidato["token_entrada"],
                            "texto_buscado": resultado.get(
                                "TextoCoincidente", variante
                            ),
                            "campo": resultado.get("CampoCoincidencia", ""),
                            "metodo": resultado.get(
                                "MetodoCoincidencia", "EXACTO"
                            ),
                        }

                        if candidato["es_clitico"]:
                            detalle["metodo"] += (
                                " (desdoblamiento de clítico)"
                            )

                        if clave not in resultados:
                            resultados[clave] = dict(resultado)
                            resultados[clave]["Coincidencias"] = [detalle]
                            resultados[clave]["Relacionados"] = list(
                                resultado.get("Relacionados") or []
                            )
                        else:
                            existente = resultados[clave]

                            for relacionado in (
                                resultado.get("Relacionados") or []
                            ):
                                if relacionado not in existente["Relacionados"]:
                                    existente["Relacionados"].append(relacionado)

                            if detalle not in existente["Coincidencias"]:
                                existente["Coincidencias"].append(detalle)

                    if coincidencias:
                        break

        return list(resultados.values())
