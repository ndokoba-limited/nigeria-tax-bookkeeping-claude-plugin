"""Exact money and rate handling for income computation.

Never floats: JSON numbers load as Decimal, amounts, shares and rates become
Fractions, and round_kobo()/naira() round once at the end, halves away from
zero, for display lines only.
"""
import json
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

_SHARE = re.compile(r"(?:[0-9]+/[0-9]+|1)")
_RATE = re.compile(r"([0-9]+)(?:\.([0-9]+))?([⅓½⅔])?%")
_GLYPHS = {"⅓": Fraction(1, 3), "½": Fraction(1, 2), "⅔": Fraction(2, 3)}


class MoneyError(ValueError):
    pass


def load_json(text):
    def bad_constant(token):
        raise MoneyError(f"{token} is not a finite number in {text!r}")

    def no_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise MoneyError(f"duplicate key {key!r} in JSON input")
            out[key] = value
        return out

    return json.loads(text, parse_float=Decimal, parse_constant=bad_constant, object_pairs_hook=no_duplicates)


def load_json_file(path):
    return load_json(Path(path).read_text(encoding="utf-8"))


def amount(value, name):
    if isinstance(value, bool):
        raise MoneyError(f"{name} must be an int or Decimal, got {value!r}")
    if isinstance(value, int):
        out = Fraction(value)
    elif isinstance(value, Decimal):
        if not value.is_finite():
            raise MoneyError(f"{name} must be a finite Decimal, got {value!r}")
        out = Fraction(str(value))
    else:
        raise MoneyError(f"{name} must be an int or Decimal, got {value!r}")
    if out < 0:
        raise MoneyError(f"{name} must not be negative")
    return out


def share(value, name):
    if not isinstance(value, str) or _SHARE.fullmatch(value) is None:
        raise MoneyError(f"{name} must be '1' or digits over digits, got {value!r}")
    if "/" in value:
        top, bottom = value.split("/")
        if int(bottom) == 0:
            raise MoneyError(f"{name} has a zero denominator in {value!r}")
        out = Fraction(int(top), int(bottom))
    else:
        out = Fraction(1)
    if not 0 < out <= 1:
        raise MoneyError(f"{name} must be above 0 and at most 1, got {value!r}")
    return out


def parse_rate(token):
    if not isinstance(token, str):
        raise MoneyError(f"rate must be a string, got {token!r}")
    m = _RATE.fullmatch(token)
    if m is None:
        raise MoneyError(f"bad rate token {token!r}")
    whole, digits, glyph = m.groups()
    value = Fraction(whole)
    if digits:
        value += Fraction(int(digits), 10 ** len(digits))
    if glyph:
        value += _GLYPHS[glyph]
    if value > 100:
        raise MoneyError(f"rate {token!r} is above 100%")
    return value / 100


def rates_from_figure(figure, expected):
    rates = []
    for part in figure.split(";"):
        words = [w for w in part.split() if "%" in w]
        if len(words) > 1:
            raise MoneyError(f"more than one rate in {part!r} of figure {figure!r}")
        for word in words:
            rates.append(parse_rate(word))
    if len(rates) != expected:
        raise MoneyError(f"figure {figure!r} has {len(rates)} rates, expected {expected}")
    return rates


def _to_fraction(x):
    if isinstance(x, bool):
        raise MoneyError(f"{x!r} is not a number")
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, Decimal) and x.is_finite():
        return Fraction(str(x))
    raise MoneyError(f"{x!r} is not a Fraction, int or finite Decimal (no floats or text)")


def round_kobo(x):
    f = _to_fraction(x)
    sign, scaled = (1, f * 100) if f >= 0 else (-1, f * -100)
    whole, rest = divmod(scaled.numerator, scaled.denominator)
    if rest * 2 >= scaled.denominator:
        whole += 1
    return Fraction(sign * whole, 100)


def naira(x):
    f = round_kobo(x)
    kobo = abs(f.numerator) * 100 // f.denominator
    whole, part = divmod(kobo, 100)
    sign = "-" if f < 0 else ""
    return f"{sign}₦{whole:,}.{part:02d}"
