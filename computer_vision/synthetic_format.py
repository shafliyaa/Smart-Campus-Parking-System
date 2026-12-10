
import re


def validate_synthetic_format(text):
    """
    Validate fabricated SCPS demonstration text.
    This is not a real vehicle registration validator.
    """

    if not isinstance(text, str):
        return False

    pattern = r"^DEMO[A-Z0-9]{1,8}$"

    return bool(
        re.fullmatch(pattern, text.strip().upper())
    )
