import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from project_module_loader import load_project_module

MODULO = load_project_module("09_procesamiento_pronombres.py")


class TestProcesamientoPronombres(unittest.TestCase):
    def test_agrega_pronombres_de_proverbios_y_no_duplica_en_reintento(self):
        columnas = [
            "Palabra",
            "Categoria",
            "Traduccion",
            "Idioma",
            "Conjugaciones",
            "Estado",
        ]
        filas = [
            {
                "Palabra": "eu",
                "Categoria": "Pronombre",
                "Traduccion": "yo",
                "Idioma": "Español",
                "Conjugaciones": "",
                "Estado": "OK",
            },
            {
                "Palabra": "la",
                "Categoria": "Pronombre",
                "Traduccion": "la",
                "Idioma": "Español",
                "Conjugaciones": "",
                "Estado": "OK",
            },
            {
                "Palabra": "rapidu",
                "Categoria": "Pronombre",
                "Traduccion": "rápidamente",
                "Idioma": "Español",
                "Conjugaciones": "",
                "Estado": "OK",
            },
            {
                "Palabra": "casa",
                "Categoria": "Pronombre",
                "Traduccion": "casa",
                "Idioma": "Español",
                "Conjugaciones": "",
                "Estado": "OK",
            },
        ]

        with tempfile.TemporaryDirectory() as directorio:
            raiz = Path(directorio)
            entrada = raiz / "Pronombre_Neo4j.csv"
            salida = raiz / "salida"
            with entrada.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=columnas)
                escritor.writeheader()
                escritor.writerows(filas)

            pronombres_manuales = [
                {
                    "Palabra": "la",
                    "Categoria": "Pronombre",
                    "Traduccion": "la, a ella",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                },
                {
                    "Palabra": "cú",
                    "Categoria": "Pronombre",
                    "Traduccion": "quién",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                },
                {
                    "Palabra": "nuddu",
                    "Categoria": "Pronombre",
                    "Traduccion": "nadie",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                },
                {
                    "Palabra": "tutti",
                    "Categoria": "Pronombre",
                    "Traduccion": "todos",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                },
            ]
            with (raiz / "Pronombre_Manual.csv").open(
                "w",
                encoding="utf-8",
                newline="",
            ) as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=columnas)
                escritor.writeheader()
                escritor.writerows(pronombres_manuales)

            with (raiz / "Proverbios_manual.csv").open(
                "w",
                encoding="utf-8",
                newline="",
            ) as archivo:
                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=["Palabra", "Traduccion", "Idioma"],
                )
                escritor.writeheader()
                escritor.writerow(
                    {
                        "Palabra": "la pigghia, a cù nun havi nuddu",
                        "Traduccion": "La toma quien no tiene a nadie",
                        "Idioma": "Siciliano",
                    }
                )

            procesador = MODULO.ProcesadorPronombres(entrada, salida)
            resumen = io.StringIO()
            with redirect_stdout(resumen):
                procesador.procesar()
            self.assertIn("Entradas recategorizadas: 3", resumen.getvalue())

            with redirect_stdout(io.StringIO()):
                procesador.procesar()

            destino_pronombres = salida / "Pronombre_Neo4j.csv"
            with destino_pronombres.open(
                encoding="utf-8",
                newline="",
            ) as archivo:
                pronombres = list(csv.DictReader(archivo))
            self.assertEqual(
                [fila["Palabra"] for fila in pronombres],
                ["eu", "la", "cú", "nuddu"],
            )

            destino_articulos = salida / "Articulo_Neo4j.csv"
            with destino_articulos.open(
                encoding="utf-8",
                newline="",
            ) as archivo:
                articulos = list(csv.DictReader(archivo))
            self.assertEqual([fila["Palabra"] for fila in articulos], ["la"])

            destino_sustantivos = salida / "Sustantivo_Neo4j.csv"
            with destino_sustantivos.open(
                encoding="utf-8",
                newline="",
            ) as archivo:
                sustantivos = list(csv.DictReader(archivo))
            self.assertEqual([fila["Palabra"] for fila in sustantivos], ["casa"])


if __name__ == "__main__":
    unittest.main()
