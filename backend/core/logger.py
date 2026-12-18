import logging
import sys


def configure_logger(level: str) -> None:

    logging.basicConfig(

        level=level,

        format=(
            "%(asctime)s "
            "%(levelname)s "
            "%(message)s"
        ),

        handlers=[
            logging.StreamHandler(sys.stdout)
        ],
    )
