import csv
import unicodedata

from recategorizador_base import RecategorizadorBase


class ProcesadorPronombres(RecategorizadorBase):
    CATEGORIA_ENTRADA = "Pronombre"

    def __init__(self, archivo_entrada=None, carpeta_salida=None):
        self.pronombres_de_proverbios = set()
        super().__init__(archivo_entrada, carpeta_salida)

    @staticmethod
    def normalizar_forma(texto):
        forma = unicodedata.normalize("NFD", (texto or "").casefold())
        return "".join(
            caracter
            for caracter in forma
            if unicodedata.category(caracter) != "Mn"
        )

    def leer_entrada(self):
        campos, filas = super().leer_entrada()
        with (self.archivo_entrada.parent / "Pronombre_Manual.csv").open(
            encoding="utf-8-sig",
            newline="",
        ) as archivo:
            lector = csv.DictReader(archivo)
            if not lector.fieldnames:
                raise ValueError("Pronombre_Manual.csv no tiene encabezados.")

            faltantes = {"Palabra", "Categoria"} - set(lector.fieldnames)
            if faltantes:
                raise ValueError(
                    "Faltan columnas en Pronombre_Manual.csv: "
                    f"{', '.join(sorted(faltantes))}"
                )
            if set(lector.fieldnames) != set(campos):
                raise ValueError(
                    "Los encabezados de Pronombre_Manual.csv no coinciden "
                    "con los del archivo de entrada."
                )

            pronombres = [
                dict(fila)
                for fila in lector
                if (fila.get("Categoria") or "").strip() == "Pronombre"
                and (fila.get("Palabra") or "").strip()
            ]

        self.pronombres_manuales = {
            (
                self.normalizar_forma(fila.get("Palabra")),
                self.normalizar_forma(fila.get("Traduccion")),
            )
            for fila in pronombres
        }
        filas.extend(pronombres)
        return campos, filas

    def detectar_categoria(self, fila):
        clave = (
            self.normalizar_forma(fila.get("Palabra")),
            self.normalizar_forma(fila.get("Traduccion")),
        )
        if clave in self.pronombres_manuales:
            return "Pronombre"
        return self.detectar_categoria_generica(fila)


if __name__ == "__main__":
    ProcesadorPronombres().procesar()
