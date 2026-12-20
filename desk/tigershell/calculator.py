"""A bounded arithmetic grammar for the launcher's = prefix."""
from decimal import Decimal, DecimalException, localcontext
from ipaddress import IPv4Network
import re

from .controls import ControlError

# Factors are expressed in bytes, seconds and metres respectively.
_UNITS = {
    "b": ("size", 1), "kb": ("size", 1000), "mb": ("size", 10**6), "gb": ("size", 10**9),
    "tb": ("size", 10**12), "kib": ("size", 1024), "mib": ("size", 1024**2),
    "gib": ("size", 1024**3), "tib": ("size", 1024**4),
    "ms": ("time", Decimal(".001")), "s": ("time", 1), "min": ("time", 60),
    "h": ("time", 3600), "day": ("time", 86400),
    "mm": ("length", Decimal(".001")), "cm": ("length", Decimal(".01")), "m": ("length", 1),
    "km": ("length", 1000), "ft": ("length", Decimal(".3048")), "mi": ("length", Decimal("1609.344")),
}
_TOKEN = re.compile(r"\d+(?:\.\d*)?|\.\d+|[a-zA-Z]+|\S", re.ASCII)


class Sum:
    def __init__(self, text):
        tokens = _TOKEN.findall(text)
        if len(tokens) > 96:
            raise ValueError
        self.tokens = iter(tokens)
        self.word = next(self.tokens, "")

    def take(self):
        previous = self.word
        self.word = next(self.tokens, "")
        return previous

    def factor(self):
        token = self.take()
        if token in ("-", "+"):
            value, unit = self.factor()
            return (-value if token == "-" else value), unit
        unit = ""
        if token == "(":
            result, unit = self.expression()
            if self.take() != ")":
                raise ValueError
        else:
            if not re.fullmatch(r"\d+(?:\.\d*)?|\.\d+", token, re.ASCII):
                raise ValueError
            result = Decimal(token)
        if not unit and self.word.lower() in _UNITS:
            unit = self.take()
            result *= _UNITS[unit.lower()][1]
        return result, unit

    @staticmethod
    def compatible(left, right):
        if left != right and (not left or not right or _UNITS[left.lower()][0] != _UNITS[right.lower()][0]):
            raise ValueError

    def product(self):
        value, unit = self.factor()
        while self.word in ("*", "/"):
            op = self.take()
            term, other = self.factor()
            if op == "*":
                if unit and other:
                    raise ValueError
                unit = unit or other
                value *= term
            else:
                if other:
                    self.compatible(unit, other)
                    unit = ""
                value /= term
        return value, unit

    def expression(self):
        value, unit = self.product()
        while self.word in ("+", "-"):
            op = self.take()
            term, other = self.product()
            self.compatible(unit, other)
            value = value + term if op == "+" else value - term
        return value, unit

    def answer(self):
        value, unit = self.expression()
        if unit and self.word.lower() in ("in", "to"):
            self.take()
            dest = self.take()
            self.compatible(unit, dest)
            unit = dest
        if unit:
            value /= _UNITS[unit.lower()][1]
        if self.word or abs(value.adjusted()) > 100:
            raise ValueError
        return (format(value.normalize(), "f") + " " + unit).strip()


def calculate(text):
    if not isinstance(text, str) or len(text) > 256:
        raise ControlError("Use up to 256 characters.")
    try:
        # Pure address arithmetic. No interface lookup or network access.
        if re.fullmatch(r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}/[0-9]{1,2}", text):
            net = IPv4Network(text, strict=False)
            skip = int(net.prefixlen < 31)
            count = net.num_addresses - 2 * skip
            return (f"{count} address" + ("es" if count != 1 else ""),
                    f"{net[skip]} to {net[-1 - skip]}",
                    [["Mask", str(net.netmask)], ["Broadcast", str(net.broadcast_address)]] if skip
                    else [["Mask", str(net.netmask)]])
        with localcontext() as context:
            context.prec = 28
            return Sum(text).answer(), text, []
    except (KeyError, DecimalException, ValueError):
        raise ControlError("Check the sum or units. Try (3 + 2) * 4 or 2 GiB in MiB.") from None
