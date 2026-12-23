import logging
from logging.handlers import RotatingFileHandler

from utils.helpers import ROOT


def get_logger(level="INFO"):
    logger = logging.getLogger("pysystem")
    logger.setLevel(level)
    logger.propagate = False
    if not logger.handlers:
        folder = ROOT / "logs"
        folder.mkdir(exist_ok=True)
        handler = RotatingFileHandler(
            folder / "pysystem.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    return logger
