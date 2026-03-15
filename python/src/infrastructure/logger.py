from datetime import datetime
from pathlib import Path
from src.application.interfaces import LoggerService

class FileLoggerService(LoggerService):
    def __init__(self, log_dir: Path):
        self.log_dir = log_dir
        self.log_dir.mkdir(exist_ok=True)

    def log(self, operation: str, content: str):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{operation}.txt"
        log_path = self.log_dir / filename
        
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            print(f"Error saving log: {e}")
