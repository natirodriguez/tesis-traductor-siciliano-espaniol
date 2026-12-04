import csv
import importlib.util
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "encontrar_variantes",
    ROOT / "10_encontrar_variantes.py",
)
MODULO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULO)



@pytest.fixture
def detector(tmp_path):
    """Prepara un detector con archivos CSV temporales."""
    instancia = MODULO.DetectorVariantesLinguisticas()

    instancia.carpeta = tmp_path
    instancia.salida = tmp_path / "variantes_linguisticas.csv"

    return instancia


def crear_csv(carpeta, nombre, filas):
    """Crea un CSV de prueba con las columnas necesarias."""
    ruta = carpeta / nombre

    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=["Palabra", "Categoria", "Traduccion"],
        )

        escritor.writeheader()
        escritor.writerows(filas)

    return ruta


def test_normalizar_texto(detector):
    assert detector.normalizar("  LIBERTINO   ") == "libertino"
    assert detector.normalizar("  Casa   Grande ") == "casa grande"


def test_agrupar_palabras_con_misma_traduccion(detector):
    crear_csv(detector.carpeta, "adjetivos.csv", [
        {
            "Palabra": "libbirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
    ])

    grupos = detector.leer_grupos()

    assert len(grupos) == 1

    grupo = next(iter(grupos.values()))

    assert grupo["palabras"] == ["libbirtinu", "libirtinu"]


def test_primera_palabra_es_la_principal(detector):
    grupos = {
        ("adjetivo", "libertino"): {
            "categoria": "Adjetivo",
            "palabras": ["libbirtinu", "libirtinu", "libirtinu2"],
            "encontradas": set(),
        }
    }

    resultados = detector.crear_resultados(grupos)

    assert resultados == [
        {
            "Palabra_principal": "libbirtinu",
            "Variantes": "libirtinu",
            "Categoria": "Adjetivo",
        },
        {
            "Palabra_principal": "libbirtinu",
            "Variantes": "libirtinu2",
            "Categoria": "Adjetivo",
        },
    ]


def test_no_repite_palabras_iguales(detector):
    crear_csv(detector.carpeta, "adjetivos.csv", [
        {
            "Palabra": "libbirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "LIBBIRTINU",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
    ])

    grupos = detector.leer_grupos()
    grupo = next(iter(grupos.values()))

    assert grupo["palabras"] == ["libbirtinu", "libirtinu"]


def test_no_agrupa_categorias_diferentes(detector):
    crear_csv(detector.carpeta, "entradas.csv", [
        {
            "Palabra": "parola1",
            "Categoria": "Sustantivo",
            "Traduccion": "palabra",
        },
        {
            "Palabra": "parola2",
            "Categoria": "Adjetivo",
            "Traduccion": "palabra",
        },
    ])

    grupos = detector.leer_grupos()

    assert len(grupos) == 2


def test_ignora_filas_incompletas(detector):
    crear_csv(detector.carpeta, "entradas.csv", [
        {
            "Palabra": "libbirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu",
            "Categoria": "",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu2",
            "Categoria": "Adjetivo",
            "Traduccion": "",
        },
    ])

    grupos = detector.leer_grupos()

    assert len(grupos) == 1

    grupo = next(iter(grupos.values()))

    assert grupo["palabras"] == ["libbirtinu"]


def test_no_incluye_grupos_con_una_sola_palabra(detector):
    grupos = {
        ("adjetivo", "limpio"): {
            "categoria": "Adjetivo",
            "palabras": ["linnu"],
            "encontradas": set(),
        }
    }

    resultados = detector.crear_resultados(grupos)

    assert resultados == []


def test_ejecutar_guarda_resultados_en_csv(detector):
    crear_csv(detector.carpeta, "adjetivos.csv", [
        {
            "Palabra": "libbirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
    ])

    detector.ejecutar()
    with detector.salida.open(
        encoding="utf-8-sig",
        newline="",
    ) as archivo:
        lector = csv.DictReader(archivo)
        filas = list(lector)

    assert lector.fieldnames == [
        "Palabra_principal",
        "Variantes",
        "Categoria",
    ]

    assert filas[0]["Palabra_principal"] == "libbirtinu"
    assert filas[0]["Variantes"] == "libirtinu"
    assert filas[0]["Categoria"] == "Adjetivo"


def test_ejecutar_genera_archivo_completo(detector):
    crear_csv(detector.carpeta, "adjetivos.csv", [
        {
            "Palabra": "libbirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "libirtinu",
            "Categoria": "Adjetivo",
            "Traduccion": "libertino",
        },
        {
            "Palabra": "linnu",
            "Categoria": "Adjetivo",
            "Traduccion": "limpio",
        },
        {
            "Palabra": "lintu",
            "Categoria": "Adjetivo",
            "Traduccion": "limpio",
        },
    ])

    detector.ejecutar()

    assert detector.salida.exists()

    with detector.salida.open(
        encoding="utf-8-sig",
        newline="",
    ) as archivo:
        filas = list(csv.DictReader(archivo))

    assert len(filas) == 2
    assert filas[0]["Palabra_principal"] == "libbirtinu"
    assert filas[0]["Variantes"] == "libirtinu"
    assert filas[1]["Palabra_principal"] == "linnu"
    assert filas[1]["Variantes"] == "lintu"
