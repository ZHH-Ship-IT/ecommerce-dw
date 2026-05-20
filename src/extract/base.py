import logging
from typing import Any

from faker import Faker

logger = logging.getLogger(__name__)


class AbstractFakerGenerator:
    """Base class for all Faker-based data generators."""

    def __init__(self, seed: int, locale: str = "en_US", batch_size: int = 10000):
        self.faker = Faker(locale)
        Faker.seed(seed)
        self.batch_size = batch_size
        logger.debug("%s initialized with seed=%s", self.__class__.__name__, seed)

    def generate(self) -> list[dict[str, Any]]:
        raise NotImplementedError
