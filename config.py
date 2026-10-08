import os

NEO4J_URI = os.environ["NEO4J_URI"]
NEO4J_USER = os.environ["NEO4J_USER"]
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]

LLAMA_CLI_PATH = "llama-cli"

AYA_MODEL_PATH = r"dataset\aya-expanse-8b-Q4_K_M.gguf"
AYA_TEMPERATURE = 0.2
AYA_MAX_TOKENS = 250