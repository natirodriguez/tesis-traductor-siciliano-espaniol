import logging
import re
from datetime import date
from pathlib import Path

from project_module_loader import load_project_module

logger = logging.getLogger("sicesp")
LOG_DIR = Path(__file__).resolve().parent / "logs"
MAX_HALLAZGOS_CONSOLA = 8
TOKENS_CONTROL_RE = re.compile(r"<\|[^|<>]+\|>|</s>", re.IGNORECASE)


def configurar_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ruta_log = (LOG_DIR / f"{date.today().isoformat()}.log").resolve()
    logger.setLevel(logging.INFO)
    logger.propagate = False

    for handler in list(logger.handlers):
        if not isinstance(handler, logging.FileHandler):
            continue
        if handler.get_name() != "sicesp-diario":
            continue
        if Path(handler.baseFilename).resolve() == ruta_log:
            return logger
        logger.removeHandler(handler)
        handler.close()

    handler = logging.FileHandler(ruta_log, encoding="utf-8")
    handler.set_name("sicesp-diario")
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)
    logger.info("Log diario: %s", ruta_log)
    return logger


def limpiar_respuesta(respuesta):
    return TOKENS_CONTROL_RE.sub("", respuesta).strip()


AyaIntegrator = load_project_module(
    "13_aya_integrador.py"
).AyaIntegrator


class InterfazConsola:
    """
    Interfaz de consola para consultar el traductor siciliano-español.

    Reconoce consultas habituales, por ejemplo:
    - ¿Qué significa beddu?
    - ¿Cómo se dice casa en siciliano?
    - ¿Cómo se dice beddu en español?
    - Traducí casa al siciliano.
    """

    PATRONES = [
        (
            re.compile(
                r"^(?:que significa|que quiere decir|que quiere decir la expresion)"
                r"\s+(?P<termino>.+?)\??$",
                re.IGNORECASE,
            ),
            "siciliano_a_espanol",
        ),
        (
            re.compile(
                r"^(?:como se dice|como se traduce)\s+(?P<termino>.+?)"
                r"\s+en siciliano\??$",
                re.IGNORECASE,
            ),
            "espanol_a_siciliano",
        ),
        (
            re.compile(
                r"^(?:como se dice|como se traduce)\s+(?P<termino>.+?)"
                r"\s+en espanol\??$",
                re.IGNORECASE,
            ),
            "siciliano_a_espanol",
        ),
        (
            re.compile(
                r"^(?:traduce|traduci|traducir)\s+(?P<termino>.+?)"
                r"\s+(?:al|a) siciliano\??$",
                re.IGNORECASE,
            ),
            "espanol_a_siciliano",
        ),
        (
            re.compile(
                r"^(?:traduce|traduci|traducir)\s+(?P<termino>.+?)"
                r"\s+(?:al|a) espanol\??$",
                re.IGNORECASE,
            ),
            "siciliano_a_espanol",
        ),
    ]

    def __init__(self, integrador=None):
        self.integrador = integrador or AyaIntegrator()

    @staticmethod
    def normalizar_consulta(consulta):
        """Quita signos externos y normaliza espacios, sin alterar el término."""
        consulta = consulta.strip()
        consulta = re.sub(r"^[¿¡\s]+", "", consulta)
        consulta = re.sub(r"[?¡!.\s]+$", "", consulta)
        return re.sub(r"\s+", " ", consulta)

    @classmethod
    def interpretar_consulta(cls, consulta):
        """
        Devuelve (término, dirección) si reconoce la pregunta.
        Si no reconoce la estructura, devuelve (None, None).
        """
        consulta = cls.normalizar_consulta(consulta)

        for patron, direccion in cls.PATRONES:
            coincidencia = patron.match(consulta)
            if coincidencia:
                termino = coincidencia.group("termino").strip(" \t¿?¡!.,")
                if termino:
                    return termino, direccion

        return None, None

    @staticmethod
    def _es_consulta_modismo(termino, direccion):
        return (
            direccion == "siciliano_a_espanol"
            and len(re.findall(r"\w+", termino)) > 1
        )

    def _registrar_traza_modismo(self, termino, resultados):
        retriever = self.integrador.retriever
        normalizar = retriever.normalizar_termino
        frase_normalizada = normalizar(termino)
        tokens_entrada = set(re.findall(r"\w+", frase_normalizada))
        candidatos = retriever._candidatos_tokens_modismo(termino)
        detalles = []

        for resultado in resultados:
            logger.info(
                "Hallazgo recuperado: término=%r; traducción=%r; relacionados=%r",
                resultado.get("Termino", ""),
                resultado.get("Traduccion", ""),
                resultado.get("Relacionados") or [],
            )
            coincidencias = resultado.get("Coincidencias") or []
            if not coincidencias and resultado.get("TextoCoincidente"):
                coincidencias = [{
                    "token_entrada": resultado["TextoCoincidente"],
                    "texto_buscado": resultado["TextoCoincidente"],
                    "campo": resultado.get("CampoCoincidencia", ""),
                    "metodo": resultado.get("MetodoCoincidencia", ""),
                }]
            detalles.extend((resultado, detalle) for detalle in coincidencias)

        tokens_coincididos = set()
        frase_completa_coincidio = False
        for resultado, detalle in detalles:
            token = detalle.get("token_entrada", "")
            forma_buscada = detalle.get("texto_buscado", "")
            campo = detalle.get("campo", "")
            metodo = detalle.get("metodo", "")
            if (
                metodo.upper() == "CONTAINS"
                and forma_buscada
                and normalizar(forma_buscada) == frase_normalizada
            ):
                frase_completa_coincidio = True
                logger.info(
                    "Coincidencia de frase: texto=%r; campo=%s; tipo=%s; "
                    "término=%r; traducción=%r",
                    forma_buscada,
                    campo,
                    metodo,
                    resultado.get("Termino", ""),
                    resultado.get("Traduccion", ""),
                )
                continue

            token_normalizado = normalizar(token)
            if token_normalizado in tokens_entrada:
                tokens_coincididos.add(token_normalizado)

        for candidato in candidatos:
            token_normalizado = candidato["forma_normalizada"]
            forma_buscada = candidato["texto_buscado"]
            coincidencias = [
                (resultado, detalle)
                for resultado, detalle in detalles
                if normalizar(detalle.get("token_entrada", ""))
                == token_normalizado
                and normalizar(detalle.get("texto_buscado", ""))
                == normalizar(forma_buscada)
            ]
            desdoblamiento = candidato["desdoblamiento_clitico"] or "ninguno"
            if coincidencias:
                for resultado, detalle in coincidencias:
                    logger.info(
                        "Token: original=%r; normalizado=%r; "
                        "desdoblamiento_clítico=%r; forma_buscada=%r; "
                        "campo=%s; tipo_coincidencia=%s; término=%r; "
                        "traducción=%r",
                        candidato["token_original"],
                        token_normalizado,
                        desdoblamiento,
                        forma_buscada,
                        detalle.get("campo", ""),
                        detalle.get("metodo", ""),
                        resultado.get("Termino", ""),
                        resultado.get("Traduccion", ""),
                    )
            else:
                logger.info(
                    "Token: original=%r; normalizado=%r; "
                    "desdoblamiento_clítico=%r; forma_buscada=%r; "
                    "campo=ninguno; tipo_coincidencia=sin coincidencia",
                    candidato["token_original"],
                    token_normalizado,
                    desdoblamiento,
                    forma_buscada,
                )

        for token in re.findall(r"\w+(?:['’`]\w+)?", termino):
            forma_normalizada = normalizar(token)
            if len(forma_normalizada) >= 2:
                continue
            logger.info(
                "Token omitido: original=%r; normalizado=%r; "
                "desdoblamiento_clítico=ninguno; motivo=demasiado corto",
                token,
                forma_normalizada,
            )

        if frase_completa_coincidio:
            return []
        return sorted(
            token
            for token in tokens_entrada - tokens_coincididos
            if len(token) >= 2
        )

    @staticmethod
    def _mostrar_resumen_recuperacion(resultados, tokens_sin_coincidencia=None):
        if resultados:
            print(f"Recuperación: {len(resultados)} hallazgo(s)")
            for resultado in resultados[:MAX_HALLAZGOS_CONSOLA]:
                termino = resultado.get("Termino", "")
                traduccion = resultado.get("Traduccion") or "sin traducción"
                print(f"  {termino}: {traduccion}")
            restantes = len(resultados) - MAX_HALLAZGOS_CONSOLA
            if restantes > 0:
                print(f"  ... y {restantes} más (detalle en el .log)")
        else:
            print("Recuperación: sin hallazgos")

        if tokens_sin_coincidencia is not None:
            tokens = ", ".join(tokens_sin_coincidencia) or "ninguno"
            print(f"Tokens sin coincidencia: {tokens}")
        print()

    def procesar_consulta(self, consulta):
        configurar_logging()
        termino, direccion = self.interpretar_consulta(consulta)

        if not termino:
            logger.warning("No se pudo detectar consulta/dirección: %r", consulta)
            print(
                "\nNo pude identificar qué querés traducir o en qué dirección.\n"
                "Podés escribir, por ejemplo:\n"
                "  ¿Qué significa beddu?\n"
                "  ¿Cómo se dice casa en siciliano?\n"
                "  ¿Cómo se dice beddu en español?\n"
            )
            return

        idioma_origen, idioma_destino = self.integrador.DIRECCIONES[direccion]
        es_modismo = self._es_consulta_modismo(termino, direccion)
        tipo_recuperacion = "buscar_modismo" if es_modismo else direccion
        estrategia = (
            "CONTAINS de frase; respaldo por tokens exactos, conjugaciones "
            "y desdoblamiento de clíticos"
            if es_modismo
            else (
                "coincidencia exacta de término"
                if direccion == "siciliano_a_espanol"
                else "CONTAINS de traducción"
            )
        )
        logger.info(
            "Nueva corrida: consulta=%r; dirección=%s -> %s; "
            "dirección_detectada=%s; estrategia=%s",
            termino,
            idioma_origen,
            idioma_destino,
            direccion,
            estrategia,
        )

        print(f"\nConsulta: {termino}")
        print(f"Dirección: {idioma_origen} -> {idioma_destino}")

        try:
            resultados = self.integrador.recuperar_informacion(
                termino, tipo_recuperacion
            )
            logger.info(
                "Recuperación completada: estrategia=%s; hallazgos=%d",
                estrategia,
                len(resultados),
            )
            tokens_sin_coincidencia = None
            if es_modismo:
                tokens_sin_coincidencia = self._registrar_traza_modismo(
                    termino, resultados
                )
            else:
                for resultado in resultados:
                    logger.info(
                        "Hallazgo recuperado: término=%r; traducción=%r; "
                        "campo=%r; tipo_coincidencia=%r",
                        resultado.get("Termino", ""),
                        resultado.get("Traduccion", ""),
                        resultado.get("CampoCoincidencia", ""),
                        resultado.get("MetodoCoincidencia", ""),
                    )
            self._mostrar_resumen_recuperacion(
                resultados,
                tokens_sin_coincidencia if es_modismo else None,
            )

            respuesta = self.integrador.traducir(
                termino, direccion, resultados=resultados
            )
            if isinstance(respuesta, str):
                respuesta = limpiar_respuesta(respuesta)
            logger.info("Respuesta limpia: %r", respuesta)
            print(f"Respuesta: {respuesta}\n")
        except Exception:
            logger.exception("No se pudo procesar la consulta %r.", termino)
            print("No se pudo procesar la consulta; revisá el archivo .log.\n")

    def ejecutar(self):
        print("""============================================================
    TRADUCTOR SICILIANO - ESPAÑOL
============================================================
Escribí una consulta en lenguaje natural.
    Ejemplos:
    ¿Qué significa beddu?
    ¿Cómo se dice casa en siciliano?
    ¿Cómo se dice beddu en español?

    Escribí 'ayuda' para ver los ejemplos o 'salir' para terminar.""")
        try:
            while True:
                consulta = input("\nConsulta> ").strip()

                if not consulta:
                    continue

                comando = consulta.casefold()

                if comando in {"salir", "exit", "quit"}:
                    print("\nCerrando el traductor.")
                    break

                if comando in {"ayuda", "help"}:
                    print(
                        "\nEjemplos de consultas:\n"
                        "  ¿Qué significa beddu?\n"
                        "  ¿Qué quiere decir Cu vigghia, la pigghia?\n"
                        "  ¿Cómo se dice casa en siciliano?\n"
                        "  ¿Cómo se dice beddu en español?\n"
                        "  Traducí casa al siciliano.\n"
                    )
                    continue

                self.procesar_consulta(consulta)

        except (KeyboardInterrupt, EOFError):
            print("\n\nCerrando el traductor.")

        finally:
            self.integrador.cerrar()


def main():
    configurar_logging()
    logger.info("Inicio de la aplicación.")
    interfaz = InterfazConsola()
    interfaz.integrador.modelo.cargar_modelo()
    interfaz.ejecutar()

if __name__ == "__main__":
    main()
