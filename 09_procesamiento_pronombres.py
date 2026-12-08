
import csv
from pathlib import Path

def procesar_pronombres(ruta_manual=None, ruta_destino=None):
    raiz = Path(__file__).resolve().parent

    ruta_manual = Path(ruta_manual) if ruta_manual else (
        raiz / "corpus_csv" / "Pronombre_Manual.csv"
    )
    ruta_destino = Path(ruta_destino) if ruta_destino else (
        raiz / "corpus_csv_depurado" / "Pronombre_Neo4j.csv"
    )

    with ruta_manual.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        columnas = lector.fieldnames
        filas_manuales = list(lector)

    if not columnas:
        raise ValueError("El CSV manual no tiene encabezados.")

    existentes = set()

    if ruta_destino.exists():
        with ruta_destino.open(encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            existentes = {
                fila["Palabra"].strip().casefold()
                for fila in lector
            }

    nuevas = []
    procesadas = set()

    for fila in filas_manuales:
        palabra = fila["Palabra"].strip()
        clave = palabra.casefold()

        if fila["Categoria"].strip() != "Pronombre":
            raise ValueError(
                f"La palabra {palabra} no pertenece a la categoría Pronombre."
            )

        if clave not in existentes and clave not in procesadas:
            nuevas.append(fila)
            procesadas.add(clave)

    if nuevas:
        ruta_destino.parent.mkdir(parents=True, exist_ok=True)

        escribir_encabezado = not ruta_destino.exists()

        with ruta_destino.open(
            "a",
            encoding="utf-8",
            newline=""
        ) as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=columnas
            )

            if escribir_encabezado:
                escritor.writeheader()

            escritor.writerows(nuevas)

    print(f"Pronombres manuales: {len(filas_manuales)}")
    print(f"Pronombres agregados: {len(nuevas)}")
    print(f"Archivo actualizado: {ruta_destino}")

    return len(nuevas)


if __name__ == "__main__":
    procesar_pronombres()
