import logging

from project_module_loader import load_project_module

logger = logging.getLogger("sicesp")


GraphRetriever = load_project_module(
    "11_graph_retriever.py"
).GraphRetriever

AyaModelConnector = load_project_module(
    "12_conector_aya_model.py"
).AyaModelConnector


class AyaIntegrator:
    """
    Integra la recuperación de información del grafo con la generación
    de traducciones mediante Aya Expanse.
    """

    DIRECCIONES = {
        "siciliano_a_espanol": ("siciliano", "español"),
        "espanol_a_siciliano": ("español", "siciliano"),
    }

    def __init__(self, retriever=None, modelo=None):
        # Permite inyectar dependencias para facilitar las pruebas.
        self.retriever = retriever or GraphRetriever()
        self.modelo = modelo or AyaModelConnector()

    def recuperar_informacion(self, termino, direccion):
        """
        Recupera del grafo la información asociada al término consultado.
        La dirección determina qué consulta utiliza GraphRetriever.
        """
        if direccion == "buscar_modismo":
            return self.retriever.ejecutar_busqueda(direccion, termino)

        if direccion not in self.DIRECCIONES:
            raise ValueError(f"Dirección de traducción no válida: {direccion}")

        return self.retriever.ejecutar_busqueda(direccion, termino)

    @staticmethod
    def construir_contexto(resultados):
        """Convierte los resultados del recuperador en contexto textual."""

        if not resultados:
            return (
                "No se recuperó información para esta consulta. "
                "No inventes equivalencias ni afirmes que el grafo "
                "proporcionó información."
            )

        entradas = []

        for resultado in resultados:
            termino = resultado.get("Termino", "")
            traduccion = resultado.get("Traduccion", "")
            relacionados = resultado.get("Relacionados") or []

            partes = [
                f"Término: {termino}",
                f"Traducción registrada: {traduccion}",
            ]

            if relacionados:
                partes.append(
                    "Términos relacionados: " + ", ".join(relacionados)
                )

            entradas.append("\n".join(partes))

        return "\n\n".join(entradas)

    def construir_prompt(self, termino, direccion, contexto):
        """Construye las instrucciones que recibirá Aya."""

        if direccion not in self.DIRECCIONES:
            raise ValueError(f"Dirección de traducción no válida: {direccion}")

        idioma_origen, idioma_destino = self.DIRECCIONES[direccion]

        return f"""
Traducí el texto de entrada desde el {idioma_origen} hacia el
{idioma_destino}.

Texto de entrada:
{termino}

Información recuperada del grafo de conocimiento:
{contexto}

""".strip()

    def traducir(self, termino, direccion, resultados=None):
        """
        Ejecuta el flujo de recuperación, construcción del prompt
        y generación de la traducción.
        """
        if not termino or not termino.strip():
            raise ValueError("El texto a traducir no puede estar vacío.")

        if direccion not in self.DIRECCIONES:
            raise ValueError(f"Dirección de traducción no válida: {direccion}")

        if resultados is None:
            resultados = self.recuperar_informacion(termino.strip(), direccion)
        contexto = self.construir_contexto(resultados)
        prompt = self.construir_prompt(termino.strip(), direccion, contexto)

        logger.info("Prompt completo enviado a Aya:\n%s", prompt)
        return self.modelo.generar(prompt)

    def cerrar(self):
        """Cierra la conexión del recuperador, si está disponible."""
        cerrar = getattr(self.retriever, "close", None)
        if callable(cerrar):
            cerrar()
