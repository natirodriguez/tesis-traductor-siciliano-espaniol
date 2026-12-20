from recategorizador_base import RecategorizadorBase


class RecategorizadorSustantivo(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Sustantivo"

    def detectar_categoria(self, fila):
        return self.detectar_categoria_generica(fila)


if __name__ == "__main__":
    RecategorizadorSustantivo().procesar()