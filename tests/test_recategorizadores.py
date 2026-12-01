import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_recategorizador(nombre_archivo, nombre_clase):
    ruta = ROOT / nombre_archivo
    especificacion = importlib.util.spec_from_file_location(
        nombre_clase,
        ruta,
    )
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return getattr(modulo, nombre_clase)()


class TestRecategorizadores(unittest.TestCase):
    def setUp(self):
        self.recategorizadores = {
            "Articulo": load_recategorizador(
                "03_recategorizar_articulo.py",
                "RecategorizadorArticulo",
            ),
            "Adverbio": load_recategorizador(
                "04_recategorizar_adverbio.py",
                "RecategorizadorAdverbio",
            ),
            "Adjetivo": load_recategorizador(
                "05_recategorizar_adjetivo.py",
                "RecategorizadorAdjetivo",
            ),
            "Sustantivo": load_recategorizador(
                "06_recategorizar_sustantivo.py",
                "RecategorizadorSustantivo",
            ),
            "Verbo": load_recategorizador(
                "07_recategorizar_verbo.py",
                "RecategorizadorVerbo",
            ),
        }

    def test_all_recategorizadores_detect_articles_and_verbs(self):
        for recategorizador in self.recategorizadores.values():
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {"Traduccion": "la", "Conjugaciones": ""}
                ),
                "Articulo",
            )
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {"Traduccion": "participio", "Conjugaciones": ""}
                ),
                "Verbo",
            )

    def test_adjective_recategorizador_detects_clear_nouns(self):
        recategorizador = self.recategorizadores["Adjetivo"]
        for palabra in ("acitizza", "aggittivu", "prunomi", "grecu anticu"):
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {"Palabra": palabra, "Traduccion": "descripción"}
                ),
                "Sustantivo",
            )

    def test_adjective_recategorizador_preserves_mixed_language_word(self):
        recategorizador = self.recategorizadores["Adjetivo"]
        self.assertEqual(
            recategorizador._detectar_categoria(
                {"Palabra": "grecu", "Traduccion": "griego / idioma griego"}
            ),
            "Adjetivo",
        )

    def test_adjective_recategorizador_handles_adverbial_definitions(self):
        recategorizador = self.recategorizadores["Adjetivo"]
        examples = (
            ("alleggiu", "lentamente, despacio"),
            ("a la mbersa", "en el sentido inverso"),
            ("a la purcigna", "como los puercos"),
            ("abbanticu", "desde mucho tiempo"),
            ("cutulinu", "escondido en silencio / silenciosamente"),
            ("veru", "verdadero / realmente"),
        )
        for palabra, traduccion in examples:
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {"Palabra": palabra, "Traduccion": traduccion}
                ),
                "Adverbio",
            )

    def test_adjective_recategorizador_detects_article_and_pronoun(self):
        recategorizador = self.recategorizadores["Adjetivo"]
        self.assertEqual(
            recategorizador._detectar_categoria({"Traduccion": "la"}),
            "Articulo",
        )
        self.assertEqual(
            recategorizador._detectar_categoria({"Traduccion": "vosotros, vosotras"}),
            "Pronombre",
        )

    def test_noun_recategorizador_keeps_noun_false_positive_as_noun(self):
        recategorizador = self.recategorizadores["Sustantivo"]
        self.assertEqual(
            recategorizador._detectar_categoria(
                {"Traduccion": "líder de la pandilla"}
            ),
            "Sustantivo",
        )
        self.assertEqual(
            recategorizador._detectar_categoria(
                {"Traduccion": "holgazán, gandul, haragán"}
            ),
            "Adjetivo",
        )

    def test_verb_recategorizador_preserves_conjugated_forms(self):
        recategorizador = self.recategorizadores["Verbo"]
        rows = (
            ("abbruscari", "quemar superficialmente"),
            ("accutturari", "cuocere lentamente"),
            ("affrivari", "bramare ardentemente"),
            ("bruscari", "quemar superficialmente"),
            ("curniari", "diffamarsi vicendevolmente"),
            ("cutuliari", "muovere continuamente"),
            ("miscitari", "cercare diligentemente"),
            ("ntinguliari", "mangiar poco e svogliatamente"),
            ("papuliari", "avvampare; mangiare avidamente"),
            ("viscugghiari", "cercare minutamente"),
        )
        for palabra, traduccion in rows:
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {
                        "Palabra": palabra,
                        "Traduccion": traduccion,
                        "Conjugaciones": "forma1, forma2",
                    }
                ),
                "Verbo",
            )

    def test_verb_recategorizador_moves_confirmed_entries_without_forms(self):
        recategorizador = self.recategorizadores["Verbo"]
        expected = (
            ("azzariatu", "que se volvió duro como el acero", "Adjetivo"),
            ("cucìvuli", "que se coce fácilmente", "Adjetivo"),
            ("invinteru", "mentiroso", "Adjetivo"),
            (
                "mugnulusu",
                "dicho del niño que no quiere dejar a su madre",
                "Adjetivo",
            ),
            ("mi", "me / me, a mí / me", "Pronombre"),
            ("mora", "que muera", "Verbo"),
            ("abacu", "tranquilidad", "Sustantivo"),
        )
        for palabra, traduccion, categoria in expected:
            self.assertEqual(
                recategorizador._detectar_categoria(
                    {
                        "Palabra": palabra,
                        "Traduccion": traduccion,
                        "Conjugaciones": "",
                    }
                ),
                categoria,
            )

    def test_verb_recategorizador_classifies_unconjugated_entries(self):
        recategorizador = self.recategorizadores["Verbo"]
        expected = (
            ("abbaffàrisi", "accovacciarsi, acquattarsi", "Verbo"),
            ("cantu", "canto (yo)", "Verbo"),
            ("bìssinu", "specie di fungo grosso / spigolare", "Verbo"),
            (
                "Avventu",
                "Adviento (en el año litúrgico cristiano)",
                "Sustantivo",
            ),
            ("accordu", "acuerdo", "Sustantivo"),
            ("abbía", "lugar de pastoreo / gaviota, gavia", "Sustantivo"),
            ("arrisbigghiata", "despertar", "Sustantivo"),
            ("abbàttitu", "latido (del corazón)", "Sustantivo"),
            (
                "cacanaca",
                "una persona que no sirve para nada, un inútil",
                "Sustantivo",
            ),
            ("annettaci", "vaciador de fosa séptica", "Sustantivo"),
            ("amanti", "amante / amantes", "Sustantivo"),
            (
                "fari mursia",
                "stoviglie, l'insieme dei vasi di cucina",
                "Sustantivo",
            ),
            ("attorna", "otra vez", "Adverbio"),
            ("accufuluni", "(en) cuclillas", "Adverbio"),
            ("abbagnatu", "mojado, húmedo", "Adjetivo"),
            ("abbagnu", "caldo", "Adjetivo"),
            ("el", "el", "Articulo"),
            ("se", "se", "Pronombre"),
        )
        for palabra, traduccion, categoria in expected:
            with self.subTest(palabra=palabra):
                self.assertEqual(
                    recategorizador._detectar_categoria(
                        {
                            "Palabra": palabra,
                            "Traduccion": traduccion,
                            "Conjugaciones": "",
                        }
                    ),
                    categoria,
                )

    def test_conjugation_labels_require_exact_form_count(self):
        especificacion = importlib.util.spec_from_file_location(
            "conjugaciones",
            ROOT / "conjugaciones.py",
        )
        modulo = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(modulo)
        formas = ",".join(f"forma{i}" for i in range(12))
        etiquetada = modulo.etiquetar_celda(formas)
        self.assertEqual(len(etiquetada.split(";")), 12)
        with self.assertRaises(ValueError):
            modulo.etiquetar_celda("forma1, forma2")


if __name__ == "__main__":
    unittest.main()
