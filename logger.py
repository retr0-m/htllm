"""Shared logger used by every module in the package."""

import logging
import os

LOG_FILE = os.path.join(os.path.dirname(__file__), "htllm.log")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


def get_logger(name):
    return logging.getLogger(name)