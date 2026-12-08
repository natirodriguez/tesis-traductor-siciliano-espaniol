import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

_PROJECT_ROOT = Path(__file__).resolve().parent


def load_project_module(filename: str) -> ModuleType:
    path = (_PROJECT_ROOT / filename).resolve()
    module_name = f"_project_{path.stem}"
    if module_name in sys.modules:
        return sys.modules[module_name]

    spec = spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar el módulo desde {path}")

    module = module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module
