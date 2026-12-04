import csv
from collections import defaultdict
from pathlib import Path


class DetectorVariantesLinguisticas:
    COLUMNAS_ENTRADA = {"Palabra", "Categoria", "Traduccion"}
    COLUMNAS_SALIDA = ["Palabra_principal", "Variantes", "Categoria"]

    def __init__(self):
        raiz = Path(__file__).resolve().parent
        self.carpeta = raiz / "corpus_csv_depurado"
        self.salida = self.carpeta / "variantes_linguisticas.csv"

    @staticmethod
    def normalizar(texto):
        return " ".join((texto or "").split()).casefold()

    def leer_grupos(self):
        grupos = {}

        archivos = sorted(
            archivo for archivo in self.carpeta.glob("*.csv")
            if archivo != self.salida
        )

        for archivo in archivos:
            with archivo.open(encoding="utf-8-sig", newline="") as f:
                lector = csv.DictReader(f)

                if not lector.fieldnames or not self.COLUMNAS_ENTRADA.issubset(lector.fieldnames):
                    print(f"Se omite {archivo.name}: faltan columnas requeridas.")
                    continue

                for fila in lector:
                    palabra = (fila.get("Palabra") or "").strip()
                    categoria = (fila.get("Categoria") or "").strip()
                    traduccion = (fila.get("Traduccion") or "").strip()

                    if not palabra or not categoria or not traduccion:
                        continue

                    clave = (
                        self.normalizar(categoria),
                        self.normalizar(traduccion),
                    )

                    if clave not in grupos:
                        grupos[clave] = {
                            "categoria": categoria,
                            "palabras": [],
                            "encontradas": set(),
                        }

                    grupo = grupos[clave]
                    normalizada = self.normalizar(palabra)

                    if normalizada not in grupo["encontradas"]:
                        grupo["palabras"].append(palabra)
                        grupo["encontradas"].add(normalizada)

        return grupos

    def crear_resultados(self, grupos):
        resultados = []

        for grupo in grupos.values():
            palabras = grupo["palabras"]

            if len(palabras) < 2:
                continue

            palabra_principal = palabras[0]

            for variante in palabras[1:]:
                resultados.append({
                    "Palabra_principal": palabra_principal,
                    "Variantes": variante,
                    "Categoria": grupo["categoria"],
                })

        return resultados

    def ejecutar(self):
        grupos = self.leer_grupos()
        resultados = self.crear_resultados(grupos)

        with self.salida.open("w", encoding="utf-8-sig", newline="") as f:
          escritor = csv.DictWriter(
            f,
            fieldnames=self.COLUMNAS_SALIDA,
          )
          escritor.writeheader()
          escritor.writerows(resultados)

        print(f"Grupos de variantes encontrados: {len(resultados)}")
        print(f"Archivo generado: {self.salida}")


if __name__ == "__main__":
    DetectorVariantesLinguisticas().ejecutar()