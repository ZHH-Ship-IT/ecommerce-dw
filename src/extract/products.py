import logging
import random

from .base import AbstractFakerGenerator

logger = logging.getLogger(__name__)

CATEGORY_TREE = {
    "Electronics": {
        "Computers & Laptops": ["Laptops", "Desktops", "Tablets", "Monitors"],
        "Mobile Phones": ["Smartphones", "Accessories", "Tablets"],
        "Audio & Video": ["Headphones", "Speakers", "Cameras"],
    },
    "Clothing & Apparel": {
        "Men": ["Shirts", "Pants", "Jackets", "Shoes"],
        "Women": ["Dresses", "Tops", "Jeans", "Footwear"],
        "Kids": ["T-Shirts", "Shorts", "Sneakers"],
    },
    "Home & Kitchen": {
        "Furniture": ["Sofas", "Desks", "Chairs", "Shelves"],
        "Kitchen Appliances": ["Blenders", "Microwaves", "Coffee Makers", "Toasters"],
        "Decor": ["Lamps", "Rugs", "Curtains", "Wall Art"],
    },
    "Sports & Outdoors": {
        "Fitness": ["Treadmills", "Dumbbells", "Yoga Mats", "Resistance Bands"],
        "Outdoor": ["Tents", "Sleeping Bags", "Coolers", "Hiking Boots"],
        "Team Sports": ["Basketballs", "Soccer Balls", "Baseball Gloves"],
    },
}


class CategoryGenerator(AbstractFakerGenerator):
    """Generates category hierarchy from the hard-coded category tree."""

    def __init__(self, seed: int, batch_size: int = 10000):
        super().__init__(seed=seed, batch_size=batch_size)

    def generate(self) -> list[dict]:
        categories = []
        bk_counter = [0]

        def add_children(parent_name: str, children: dict | list, parent_bk: int | None, level: int):
            if isinstance(children, dict):
                for child_name, grandchildren in children.items():
                    bk_counter[0] += 1
                    categories.append({
                        "category_bk": bk_counter[0],
                        "category_name": child_name,
                        "parent_category_bk": parent_bk,
                        "level": level,
                    })
                    add_children(child_name, grandchildren, bk_counter[0], level + 1)
            elif isinstance(children, list):
                for leaf_name in children:
                    bk_counter[0] += 1
                    categories.append({
                        "category_bk": bk_counter[0],
                        "category_name": leaf_name,
                        "parent_category_bk": parent_bk,
                        "level": level,
                    })

        add_children("ROOT", CATEGORY_TREE, None, 0)
        logger.info("Generated %d categories", len(categories))
        return categories


class SupplierGenerator(AbstractFakerGenerator):
    """Generates supplier/manufacturer records."""

    def __init__(self, num_suppliers: int, seed: int, batch_size: int = 10000):
        super().__init__(seed=seed, batch_size=batch_size)
        self.num_suppliers = num_suppliers

    def generate(self) -> list[dict]:
        suppliers = []
        for i in range(1, self.num_suppliers + 1):
            suppliers.append({
                "supplier_bk": i,
                "supplier_name": self.faker.company(),
                "contact_name": self.faker.name(),
                "contact_email": self.faker.company_email(),
                "contact_phone": self.faker.phone_number(),
                "address_line1": self.faker.street_address(),
                "city": self.faker.city(),
                "state": self.faker.state(),
                "postal_code": self.faker.postcode(),
                "country": "United States",
                "rating": random.randint(1, 5),
                "is_active": True,
            })
        logger.info("Generated %d suppliers", len(suppliers))
        return suppliers


class ProductGenerator(AbstractFakerGenerator):
    """Generates products assigned to leaf categories and suppliers."""

    PRODUCT_NOUNS = [
        "Pro", "Max", "Lite", "Elite", "Plus", "Ultra", "Basic", "Premium",
        "Standard", "Deluxe", "Classic", "Modern", "Compact", "XL",
    ]

    def __init__(self, num_products: int, categories: list[dict],
                 suppliers: list[dict], seed: int, batch_size: int = 10000):
        super().__init__(seed=seed, batch_size=batch_size)
        self.num_products = num_products
        self.leaf_categories = [c for c in categories if c["level"] == 2]
        self.suppliers = suppliers

    def _random_sku(self, category_name: str, idx: int) -> str:
        prefix = "".join(w[0] for w in category_name.split()[:2]).upper()[:3]
        return f"{prefix}-{idx:05d}"

    def generate(self) -> list[dict]:
        if not self.leaf_categories:
            raise ValueError("No leaf categories available — run CategoryGenerator first")
        if not self.suppliers:
            raise ValueError("No suppliers available — run SupplierGenerator first")

        products = []
        for i in range(1, self.num_products + 1):
            cat = random.choice(self.leaf_categories)
            supplier = random.choice(self.suppliers)
            noun = random.choice(self.PRODUCT_NOUNS)
            unit_cost = round(random.lognormvariate(3.2, 0.5), 2)
            margin_mult = random.uniform(1.2, 2.5)
            unit_price = round(unit_cost * margin_mult, 2)

            products.append({
                "product_bk": i,
                "product_name": f"{cat['category_name']} {noun} - {self.faker.color_name()}",
                "description": self.faker.sentence(nb_words=12),
                "sku": self._random_sku(cat["category_name"], i),
                "category_bk": cat["category_bk"],
                "supplier_bk": supplier["supplier_bk"],
                "unit_price": unit_price,
                "unit_cost": unit_cost,
                "weight_kg": round(random.uniform(0.1, 25.0), 3),
                "is_active": random.random() < 0.95,
            })
        logger.info("Generated %d products", len(products))
        return products
