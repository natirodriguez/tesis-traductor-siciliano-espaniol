import pandas as pd
import csv
from pathlib import Path

ETIQUETAS = [
    "1s", "2s", "3s", "1p", "2p", "3p",  # Presente
    "1s_pass", "2s_pass", "3s_pass", "1p_pass", "2p_pass", "3p_pass" # Pretérito
]


def etiquetar_celda(celda, numero_fila=None):
    if pd.isna(celda) or not str(celda).strip():
        return ""

    formas = [forma.strip().replace('"', "") for forma in str(celda).split(",")]
    if len(formas) != len(ETIQUETAS):
        contexto = f" en la fila {numero_fila}" if numero_fila else ""
        raise ValueError(
            f"Se esperaban {len(ETIQUETAS)} formas verbales{contexto}, "
            f"pero se encontraron {len(formas)}: {celda}"
        )

    return ";".join(
        f"{etiqueta}:{forma}" for etiqueta, forma in zip(ETIQUETAS, formas)
    )


def etiquetar_conjugaciones(ruta_input, ruta_output):
    df = pd.read_csv(ruta_input, encoding="utf-8-sig")
    
    total_antes = len(df)
    df = df[
        df["Conjugaciones"].notna()
        & df["Conjugaciones"].astype(str).str.strip().ne("")
    ]
    total_despues = len(df)
    
    print(f"🧹 Limpieza: Eliminadas {total_antes - total_despues} entradas sin conjugación.")

    df["Conjugaciones"] = [
        etiquetar_celda(celda, indice + 2)
        for indice, celda in df["Conjugaciones"].items()
    ]
    ruta_output = Path(ruta_output)
    ruta_output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        ruta_output,
        index=False,
        encoding="utf-8-sig",
        quoting=csv.QUOTE_MINIMAL,
    )
    print(f"✅ Archivo etiquetado listo: {ruta_output}")

if __name__ == "__main__":
    carpeta_salida = Path(__file__).resolve().parent / "corpus_csv_depurado"
    etiquetar_conjugaciones(
        carpeta_salida / "Verbo_Neo4j.csv",
        carpeta_salida / "Verbo_Conjugado_Neo4j.csv",
    )