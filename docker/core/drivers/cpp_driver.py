import os
import subprocess
from .base_driver import BaseDriver

class CppDriver(BaseDriver):
    def compile(self):
        compiler = self.config.get('compiler', 'g++')
        flags = self.config.get('build_flags', '').split()
        
        # 1. Gather Sources
        sources = self.config.get('sources', [])
        # If 'entry_file' is used instead of sources (legacy support), wrap it
        if not sources and 'entry_file' in self.config:
            sources = [self.config['entry_file']]

        full_paths = []
        for src in sources:
            path = os.path.join(self.source_dir, src)
            if not os.path.exists(path):
                return False, f"Missing source file: {src}"
            full_paths.append(path)

        # 2. Define Output
        output_bin = os.path.join(self.source_dir, self.config.get('binary_name', 'app.out'))
        
        # 3. Build Command
        # cmd: g++ -std=c++17 main.cpp utils.cpp -o app.out
        cmd = [compiler] + flags + full_paths + ['-o', output_bin]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                return False, result.stderr
        except Exception as e:
            return False, str(e)
            
        self.binary_path = output_bin
        return True, "Compilation Successful"

    def get_run_command(self):
        return [self.binary_path]
