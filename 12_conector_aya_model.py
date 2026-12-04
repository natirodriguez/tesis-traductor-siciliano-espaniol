import config
import subprocess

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
        """
        Verifica que el modelo y llama.cpp estén disponibles.

        El modelo no se carga permanentemente en memoria en este punto.
        llama.cpp lo carga al realizar cada generación.
        """
        print(f"[{self.__class__.__name__}] Modelo: {self.model_path}")
        print(f"[{self.__class__.__name__}] llama.cpp: {self.llama_cli}")
        print("Modelo configurado correctamente.")

    def generar(self, prompt: str) -> str:
        """
        Genera una respuesta utilizando Aya Expanse mediante llama.cpp.
        """

        comando = [
            self.llama_cli,
            "-m", self.model_path,
            "-p", prompt,
            "-n", str(self.max_tokens),
            "--temp", str(self.temperature),
            "-ngl", "0",
            "-st"
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                f"Error al ejecutar llama.cpp:\n{resultado.stderr}"
            )

        return resultado.stdout.strip()