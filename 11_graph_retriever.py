import csv
import os
import sys
import unicodedata
import re

from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError

from queries import QUERIES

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
            print("--- Conectado a Neo4j correctamente ---")
        except Exception as exc:
            print(f"Neo4j no disponible, se usará CSV local: {exc}")
            if self.driver is not None:
                self.driver.close()
            self.driver = None

    def close(self):
        if self.driver is not None:
            self.driver.close()

    def normalizar_termino(self, termino):
        """
        [ETAPA DE PROCESAMIENTO INTERMEDIO]
        Normalización previa del término: limpieza de espacios, 
        estandarización a minúsculas, remoción de tildes, apóstrofes 
        y signos de puntuación (puntos, comas, etc.).
        """
        if not termino:
            return ""
        
        # 1. Estandarizar a minúsculas y quitar espacios extremos
        termino_limpio = termino.strip().lower()
        
        # 2. Normalizar distintos tipos de apóstrofes o comillas simples comunes (' ’ `)
        for apotrofe in ["'", "’", "`"]:
            termino_limpio = termino_limpio.replace(apotrofe, "")

        termino_limpio = termino_limpio.replace("ç", "c")
            
        # 3. Remover signos de puntuación comunes (puntos, comas, exclamaciones, interrogaciones)
        termino_limpio = re.sub(r'[.,;?!¿¡:]', '', termino_limpio)
        
        # 4. Remover tildes para robustecer la búsqueda
        termino_sin_tildes = ''.join(
            c for c in unicodedata.normalize('NFD', termino_limpio)
            if unicodedata.category(c) != 'Mn'
        )
        
        # Limpiar espacios múltiples que puedan haber quedado tras remover puntuación
        return " ".join(termino_sin_tildes.split())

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
                    
                    if termino_norm == palabra_csv:
                        resultados.append({
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": []
                        })
                    elif termino_norm in traduccion_csv:
                        resultados.append({
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": []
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
            if resultados or tipo_query != "buscar_modismo":
                return resultados
            return self.buscar_modismo_en_csv_por_tokens(termino_norm)

        # 1. Recuperación en Neo4j
        datos = self.buscar_en_neo4j(query, termino, termino_norm, tipo_query)

        # 2. Filtrar los resultados recuperados
        if tipo_query == "buscar_modismo":
            datos_filtrados = []
            vistos = set()
            candidatos = (
                datos
                + self.buscar_en_csv(termino_norm)
                + self.buscar_modismo_en_csv_por_tokens(termino_norm)
            )
            for resultado in candidatos:
                clave = (resultado.get("Termino"), resultado.get("Traduccion"))
                if clave not in vistos:
                    vistos.add(clave)
                    datos_filtrados.append(resultado)
        else:
            datos_filtrados = self.filtrar_resultados(datos, termino_norm, tipo_query)
        return datos_filtrados

    def buscar_en_neo4j(self, query, termino_raw, termino_norm, tipo_query):
        """Ejecuta la lógica específica de consulta al grafo."""
        if self.driver is None:
            return []

        # Intentar variantes de texto
        variantes = self.generar_variantes(termino_raw, termino_norm)
        with self.driver.session() as session:
            for var in variantes:
                resultado = session.run(query, termino=var).data()
                if resultado: return resultado

        # Si es un proverbio, intenta buscar por tokens como último recurso
        if tipo_query == 'buscar_modismo':
            return self.buscar_modismo_por_tokens(query, termino_norm)
        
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

    def buscar_modismo_por_tokens(self, query, termino_norm):
        """Lógica especializada para proverbios."""
        tokens = sorted(set(re.findall(r"\w+", termino_norm)), key=lambda x: -len(x))
        resultados = {}
        with self.driver.session() as session:
            for tok in tokens:
                if len(tok) >= 3:
                    for resultado in session.run(query, termino=tok).data():
                        clave = (resultado.get("Termino"), resultado.get("Traduccion"))
                        if clave not in resultados:
                            resultados[clave] = resultado
                        else:
                            relacionados = resultados[clave].get("Relacionados", [])
                            relacionados.extend(resultado.get("Relacionados", []))
                            resultados[clave]["Relacionados"] = list(dict.fromkeys(relacionados))
        return list(resultados.values())

    def buscar_modismo_en_csv_por_tokens(self, termino_norm):
        """Busca tokens en artículos, pronombres y formas verbales locales."""
        tokens = set(re.findall(r"\w+", termino_norm))
        carpeta = os.path.join(os.path.dirname(__file__), "corpus_csv_depurado")
        if not tokens:
            return []

        resultados = []
        vistos = set()
        rutas_gramaticales = [
            os.path.join(carpeta, "Articulo_Neo4j.csv"),
            os.path.join(carpeta, "Pronombre_Neo4j.csv"),
        ]
        for ruta in rutas_gramaticales:
            if not os.path.exists(ruta):
                continue
            with open(ruta, encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    palabra = self.normalizar_termino(row.get("Palabra", ""))
                    traduccion = self.normalizar_termino(row.get("Traduccion", ""))
                    palabras_traduccion = set(re.findall(r"\w+", traduccion))
                    if tokens.intersection({palabra} | palabras_traduccion):
                        resultado = {
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": [],
                        }
                        clave = (resultado["Termino"], resultado["Traduccion"])
                        if clave not in vistos:
                            vistos.add(clave)
                            resultados.append(resultado)

        ruta_verbos = os.path.join(carpeta, "Verbo_Conjugado_Neo4j.csv")
        if os.path.exists(ruta_verbos):
            tokens_verbales = {token for token in tokens if len(token) >= 3}
            with open(ruta_verbos, encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    formas = {
                        self.normalizar_termino(forma.split(":", 1)[-1])
                        for forma in row.get("Conjugaciones", "").split(";")
                        if forma.strip()
                    }
                    palabra = self.normalizar_termino(row.get("Palabra", ""))
                    if tokens_verbales.intersection(formas | {palabra}):
                        resultado = {
                            "Termino": row.get("Palabra", ""),
                            "Traduccion": row.get("Traduccion", ""),
                            "Relacionados": [],
                        }
                        clave = (resultado["Termino"], resultado["Traduccion"])
                        if clave not in vistos:
                            vistos.add(clave)
                            resultados.append(resultado)
        return resultados