import sys
from pathlib import Path
import time
from datetime import datetime
from typing import Optional, Any, List
import random

sys.path.append(str(Path(__file__).parent.parent.parent))
from app.lib.logger import Logger
from app.lib.settings import Settings


settings = Settings()

# must be called only once
logger = Logger()

# create logger for specific category (can be called in constructor of class)
category = 'app/test'
current_logger = logger(category)
logger.create_logger(category=category)


if __name__ == "__main__":
    logger.set_level(Logger.DEBUG)

    try:
        while True:
            command = input("Enter command: ").strip().lower()
            if command == "start":
                current_logger.info('start')
            elif command == "stop":
                current_logger.info('stop')
            elif command == "alive":
                current_logger.info(f"Database is alive: True")
    except KeyboardInterrupt:
        current_logger.info('close')
        current_logger.info("Program terminated")
