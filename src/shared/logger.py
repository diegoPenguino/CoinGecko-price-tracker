import logging
from logging.config import dictConfig

from src.config import settings


def configure_logging() -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
                }
            },
            "handlers": {
                "default": {
                    "class": "logging.StreamHandler",
                    "level": settings.log_level,
                    "formatter": "standard",
                }
            },
            "root": {"handlers": ["default"], "level": settings.log_level},
        }
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
