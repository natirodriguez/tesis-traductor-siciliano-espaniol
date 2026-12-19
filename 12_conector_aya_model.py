import logging
import os
import re
import subprocess
import tempfile
import time

import config

logger = logging.getLogger("sicesp")


class AyaModelConnector:
    """
    Conector para Aya Expanse 8B ejecutado localmente mediante llama.cpp.
    """

    def __init__(self):
        self.model_path = config.AYA_MODEL_PATH
        self.temperature = config.AYA_TEMPERATURE
        self.max_tokens = config.AYA_MAX_TOKENS
        self.llama_cli = config.LLAMA_CLI_PATH

    def cargar_modelo(self):
        """Muestra el modelo configurado; llama.cpp lo carga al generar."""
        print(f"--- Modelo configurado: {self.model_path} ---")
        logger.info(
            "Modelo configurado; llama-cli lo carga al generar: %s",
            self.model_path,
        )

    def generar(self, prompt: str) -> str:
        """
        Genera una respuesta utilizando Aya Expanse mediante llama.cpp.
        """

        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as archivo:
            ruta_salida = archivo.name

        try:
            comando = [
                self.llama_cli,
                "-m", self.model_path,
                "-p", prompt,
                "-n", str(self.max_tokens),
                "--temp", str(self.temperature),
                "-ngl", "0",
                "-st",
                "--output", ruta_salida,
            ]

            logger.info("Iniciando llama-cli con el modelo %s.", self.model_path)
            inicio = time.perf_counter()
            try:
                resultado = subprocess.run(
                    comando,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace"
                )
            except OSError:
                logger.exception("No se pudo iniciar llama-cli.")
                raise

            duracion = time.perf_counter() - inicio
            logger.info("llama-cli finalizó en %.3f segundos.", duracion)
            logger.info("llama-cli stdout crudo:\n%s", resultado.stdout or "(vacío)")
            logger.info("llama-cli stderr crudo:\n%s", resultado.stderr or "(vacío)")

            rendimiento = re.search(
                r"Prompt:\s*([\d.]+)\s*t/s\s*\|\s*Generation:\s*([\d.]+)\s*t/s",
                resultado.stdout,
                re.IGNORECASE,
            )
            if rendimiento:
                logger.info(
                    "Rendimiento llama-cli: prompt=%s t/s, generación=%s t/s.",
                    rendimiento.group(1),
                    rendimiento.group(2),
                )

            if resultado.returncode != 0:
                logger.error(
                    "llama-cli terminó con código %s.", resultado.returncode
                )
                raise RuntimeError(
                    f"Error al ejecutar llama.cpp:\n{resultado.stderr}"
                )

            with open(ruta_salida, encoding="utf-8", errors="replace") as archivo:
                salida_modelo = archivo.read()
            logger.info("llama-cli salida de generación:\n%s", salida_modelo)

            _, separador, respuesta = salida_modelo.partition("\nAssistant:\n")
            if not separador:
                raise RuntimeError(
                    "No se pudo extraer la respuesta generada por llama.cpp."
                )

            return respuesta.strip()
        finally:
            os.remove(ruta_salida)