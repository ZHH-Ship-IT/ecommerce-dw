import logging
import random
from datetime import datetime, timedelta

from .base import AbstractFakerGenerator

logger = logging.getLogger(__name__)

SEGMENTS = ["retail", "wholesale", "VIP"]
SEGMENT_WEIGHTS = [0.60, 0.30, 0.10]
LOYALTY_TIERS = ["bronze", "silver", "gold", "platinum"]
LOYALTY_WEIGHTS = [0.50, 0.30, 0.15, 0.05]

SCD_TRACKED_COLS = [
    "first_name", "last_name", "email", "phone",
    "address_line1", "city", "state", "postal_code",
    "country", "segment", "loyalty_tier",
]


class CustomerGenerator(AbstractFakerGenerator):
    """Generates customer records. On subsequent runs, ~5% of customers
    may have changed SCD-tracked attributes to exercise Type 2 logic."""

    def __init__(self, num_customers: int, seed: int, date_start: str, date_end: str,
                 batch_size: int = 10000, scd_mutate_pct: float = 0.05):
        super().__init__(seed=seed, batch_size=batch_size)
        self.num_customers = num_customers
        self.date_start = datetime.strptime(date_start, "%Y-%m-%d")
        self.date_end = datetime.strptime(date_end, "%Y-%m-%d")
        self.scd_mutate_pct = scd_mutate_pct
        self._base_customers: list[dict] = []

    def _random_datetime(self) -> datetime:
        span = (self.date_end - self.date_start).days
        return self.date_start + timedelta(
            days=random.randint(0, max(span, 1)),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )

    def _make_customer(self, customer_bk: int) -> dict:
        profile = self.faker.simple_profile()
        return {
            "customer_bk": customer_bk,
            "first_name": profile.get("name", "").split()[0] if profile.get("name") else self.faker.first_name(),
            "last_name": profile.get("name", "").split()[-1] if profile.get("name") else self.faker.last_name(),
            "email": profile.get("mail", self.faker.email()),
            "phone": self.faker.phone_number(),
            "address_line1": self.faker.street_address(),
            "city": profile.get("address", "").split("\n")[0] if profile.get("address") else self.faker.city(),
            "state": self.faker.state(),
            "postal_code": self.faker.postcode(),
            "country": "United States",
            "segment": random.choices(SEGMENTS, weights=SEGMENT_WEIGHTS, k=1)[0],
            "loyalty_tier": random.choices(LOYALTY_TIERS, weights=LOYALTY_WEIGHTS, k=1)[0],
            "created_at": self._random_datetime().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def generate(self) -> list[dict]:
        logger.info("Generating %d base customers", self.num_customers)
        customers = [self._make_customer(i + 1) for i in range(self.num_customers)]

        # Simulate SCD mutations for a small percentage
        mutate_count = max(1, int(self.num_customers * self.scd_mutate_pct))
        mutate_indices = random.sample(range(self.num_customers), mutate_count)
        for idx in mutate_indices:
            customer = customers[idx]
            col = random.choice(SCD_TRACKED_COLS)
            if col == "first_name":
                customer["first_name"] = self.faker.first_name()
            elif col == "last_name":
                customer["last_name"] = self.faker.last_name()
            elif col == "email":
                customer["email"] = self.faker.email()
            elif col == "phone":
                customer["phone"] = self.faker.phone_number()
            elif col == "address_line1":
                customer["address_line1"] = self.faker.street_address()
            elif col == "city":
                customer["city"] = self.faker.city()
            elif col == "state":
                customer["state"] = self.faker.state()
            elif col == "postal_code":
                customer["postal_code"] = self.faker.postcode()
            elif col == "country":
                customer["country"] = "Canada"
            elif col == "segment":
                current = customer["segment"]
                others = [s for s in SEGMENTS if s != current]
                customer["segment"] = random.choice(others)
            elif col == "loyalty_tier":
                customer["loyalty_tier"] = random.choice(LOYALTY_TIERS)

        logger.info("Generated %d customers (%d with SCD mutations)", self.num_customers, mutate_count)
        return customers
