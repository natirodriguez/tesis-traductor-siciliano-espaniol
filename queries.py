QUERIES = {
    # Búsqueda exacta en Siciliano -> Español (Exact Match)
    "siciliano_a_espanol": """
        MATCH (p:Palabra)
        WHERE toLower(p.Palabra) = toLower($termino)
        OPTIONAL MATCH (p)-[r:RELACIONADO_CON]-(relacionado)
        RETURN p.Palabra AS Termino, p.Traduccion AS Traduccion, collect(relacionado.Palabra) AS Relacionados
    """,
    
    # Búsqueda ampliada en Español -> Siciliano (Contains)
    "espanol_a_siciliano": """
        MATCH (p:Palabra)
        WHERE toLower(p.Traduccion) CONTAINS toLower($termino)
        RETURN p.Palabra AS Termino, p.Traduccion AS Traduccion
                ORDER BY CASE
                                         WHEN toLower(p.Traduccion) = toLower($termino)
                                             OR toLower(p.Traduccion) STARTS WITH toLower($termino) + ' '
                                             OR toLower(p.Traduccion) STARTS WITH toLower($termino) + '('
                                         THEN 0 ELSE 1 END,
                                 size(p.Traduccion)
    """,

    # Búsqueda de Modismos / Expresiones basadas en la estructura real del grafo (Relaciones)
    "buscar_modismo": """
        MATCH (n:Palabra)
        WHERE toLower(n.Palabra) CONTAINS toLower($termino)
           OR toLower(n.Traduccion) CONTAINS toLower($termino)
           OR toLower(coalesce(n.Conjugaciones, '')) CONTAINS toLower($termino)
        OPTIONAL MATCH (n)-[:RELACIONADO_CON]-(m:Palabra)
        RETURN n.Palabra AS Termino, n.Traduccion AS Traduccion,
               collect(DISTINCT m.Palabra) AS Relacionados,
               CASE
                   WHEN toLower(n.Palabra) CONTAINS toLower($termino)
                       THEN 'Palabra'
                   WHEN toLower(n.Traduccion) CONTAINS toLower($termino)
                       THEN 'Traduccion'
                   ELSE 'Conjugaciones'
               END AS CampoCoincidencia,
               'CONTAINS' AS MetodoCoincidencia,
               $termino AS TextoCoincidente
    """,

    "buscar_modismo_por_tokens": """
        MATCH (n:Palabra)
        WHERE toLower(n.Palabra) = toLower($termino)
           OR (size($termino) >= 3
               AND any(forma IN split(toLower(coalesce(n.Conjugaciones, '')), ';')
                       WHERE trim(last(split(forma, ':'))) = toLower($termino)))
        RETURN n.Palabra AS Termino, n.Traduccion AS Traduccion,
               [] AS Relacionados,
               CASE
                   WHEN toLower(n.Palabra) = toLower($termino)
                       THEN 'Palabra'
                   ELSE 'Conjugaciones'
               END AS CampoCoincidencia,
               'EXACTO' AS MetodoCoincidencia,
               $termino AS TextoCoincidente
    """
}