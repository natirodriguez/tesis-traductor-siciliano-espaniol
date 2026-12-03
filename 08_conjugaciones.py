
import pandas as pd
from pathlib import Path

ETIQUETAS = [
    "1s", "2s", "3s", "1p", "2p", "3p",
    "1s_pass", "2s_pass", "3s_pass",
    "1p_pass", "2p_pass", "3p_pass"
]

def etiquetar_conjugaciones(celda, fila):
    formas = [forma.strip().replace('"', "") for forma in str(celda).split(",")]

    if len(formas) != len(ETIQUETAS):
        raise ValueError(
            f"Fila {fila}: se esperaban 12 conjugaciones y se encontraron {len(formas)}."
        )

    return ";".join(
        f"{etiqueta}:{forma}"
        for etiqueta, forma in zip(ETIQUETAS, formas)
    )


def procesar_conjugaciones():
    carpeta = Path(__file__).resolve().parent / "corpus_csv_depurado"

    entrada = carpeta / "Verbo_Neo4j.csv"
    salida = carpeta / "Verbo_Conjugado_Neo4j.csv"

    df = pd.read_csv(entrada, encoding="utf-8-sig")

    df = df[
        df["Conjugaciones"].notna()
        & df["Conjugaciones"].astype(str).str.strip().ne("")
    ].copy()

    df["Conjugaciones"] = [
        etiquetar_conjugaciones(celda, indice + 2)
        for indice, celda in df["Conjugaciones"].items()
    ]

    df.to_csv(salida, index=False, encoding="utf-8-sig")

    print(f"Verbos procesados: {len(df)}")
    print(f"Archivo generado: {salida}")


if __name__ == "__main__":
    procesar_conjugaciones()
