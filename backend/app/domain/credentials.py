import re


EMAIL_PATTERN = re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9]+(?:[.-][a-z0-9]+)*\.[a-z0-9]+")


def normalize_email(value: object) -> str:
    if isinstance(value, str):
        email = value.strip().lower()
        if len(email) <= 254 and EMAIL_PATTERN.fullmatch(email):
            return email
    raise ValueError("Вкажіть коректну адресу електронної пошти.")


def validate_new_password(value: object) -> str:
    if isinstance(value, str) and 12 <= len(value) <= 256 and value.strip():
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            pass
        else:
            return value
    raise ValueError("Пароль має містити 12–256 символів і принаймні один непробільний символ.")
