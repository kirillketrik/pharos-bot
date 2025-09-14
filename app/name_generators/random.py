import random
import string

from app.interfaces import NameGenerator


class RandomNameGenerator(NameGenerator):
    def __init__(self, length: int = 8, prefix: str = "", suffix: str = "", chars: str = None):
        self.length = length
        self.prefix = prefix
        self.suffix = suffix
        self.chars = chars or (string.ascii_lowercase + string.digits)

    def get_name(self) -> str:
        name_body = ''.join(random.choices(self.chars, k=self.length))
        return f"{self.prefix}{name_body}{self.suffix}"
