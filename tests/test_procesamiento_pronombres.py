import csv
import tempfile
import unittest
from pathlib import Path

from project_module_loader import load_project_module

MODULO = load_project_module("09_procesamiento_pronombres.py")


class TestProcesamientoPronombres(unittest.TestCase):
    def test_agrega_palabras_faltantes_sin_duplicar_ni_sobrescribir(self):
        columnas = [
            "Palabra",
            "Categoria",
            "Traduccion",
            "Idioma",
            "Conjugaciones",
            "Estado",
        ]
        with tempfile.TemporaryDirectory() as directorio:
            raiz = Path(directorio)
            manual = raiz / "Pronombre_Manual.csv"
            destino = raiz / "Pronombre_Neo4j.csv"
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
                    "Palabra": "mi",
                    "Categoria": "Pronombre",
                    "Traduccion": "me, a mí",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                },
            ]
            existente = [
                {
                    "Palabra": "mi",
                    "Categoria": "Pronombre",
                    "Traduccion": "me",
                    "Idioma": "Español",
                    "Conjugaciones": "",
                    "Estado": "OK",
                }
            ]
            for ruta, contenido in ((manual, filas), (destino, existente)):
                with ruta.open("w", encoding="utf-8", newline="") as archivo:
                    escritor = csv.DictWriter(archivo, fieldnames=columnas)
                    escritor.writeheader()
                    escritor.writerows(contenido)

            self.assertEqual(MODULO.procesar_pronombres(manual, destino), 1)
            self.assertEqual(MODULO.procesar_pronombres(manual, destino), 0)

            with destino.open(encoding="utf-8", newline="") as archivo:
                resultado = list(csv.DictReader(archivo))
            self.assertEqual([fila["Palabra"] for fila in resultado], ["mi", "eu"])
            self.assertEqual(resultado[0]["Traduccion"], "me")


if __name__ == "__main__":
    unittest.main()
