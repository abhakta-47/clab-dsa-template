import os
import sys
import subprocess
from .base_driver import BaseDriver

class PythonDriver(BaseDriver):
    def compile(self):
        # Python is interpreted, but we check syntax specifically
        entry = self.config.get('entry_file', 'main.py')
        entry_path = os.path.join(self.source_dir, entry)
        
        if not os.path.exists(entry_path):
            return False, f"Missing entry file: {entry}"

        # Fast fail on syntax errors using py_compile
        cmd = [sys.executable, '-m', 'py_compile', entry_path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            return False, f"Syntax Error:\n{result.stderr}"

        self.binary_path = entry_path
        return True, "Syntax Check Passed"

    def get_run_command(self):
        interpreter = self.config.get('interpreter', 'python3')
        return [interpreter, self.binary_path]
