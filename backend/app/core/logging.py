"""Process logging.

Log events and status codes. Do not log environment values, request headers,
or anything that could later carry an API key.
"""

import logging


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
