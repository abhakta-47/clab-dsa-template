from abc import ABC, abstractmethod

class BaseDriver(ABC):
    def __init__(self, config, source_dir):
        """
        :param config: The language-specific section from lab_config.yaml
        :param source_dir: Path to the student's code
        """
        self.config = config
        self.source_dir = source_dir
        self.binary_path = None

    @abstractmethod
    def compile(self):
        """
        Compiles the code.
        Returns: (success: bool, message: str)
        """
        pass

    @abstractmethod
    def get_run_command(self):
        """
        Returns the command list to execute the code.
        Example: ['./app.out'] or ['python3', 'main.py']
        """
        pass
