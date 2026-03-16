from .cpp_driver import CppDriver
from .python_driver import PythonDriver

# Map yaml keys to Classes
# Note: C and C++ share the same driver logic usually
DRIVER_MAP = {
    'c': CppDriver,   
    'cpp': CppDriver,
    'python': PythonDriver
}

def get_driver(language, config, source_dir):
    driver_class = DRIVER_MAP.get(language)
    if not driver_class:
        raise ValueError(f"Unsupported language: {language}")
    return driver_class(config, source_dir)
