from django.utils.formats import number_format


def trimmed_float(value, digits=3):
    """Round to at most ``digits`` decimals and drop trailing zeros, in the active locale's format.

    2.7 -> "2.7" (floatformat(-3) would give "2.700"), 300.0 -> "300".
    """
    text = "%.*f" % (max(digits, 0), value or 0)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return number_format(text)
