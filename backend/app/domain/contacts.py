import re


def compact_phone(value: str) -> str:
    return re.sub(r"[\s().-]", "", value)


def normalize_phone(value: object) -> str:
    if isinstance(value, str) and len(value) <= 40:
        compact = compact_phone(value)
        if re.fullmatch(r"\+?[0-9]{5,18}", compact):
            return compact
    raise ValueError("Вкажіть телефон із 5–18 цифр, з міжнародним префіксом або без нього.")
