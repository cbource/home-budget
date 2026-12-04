"""Country, currency and tax settings. Pure Python.

One budget per Home Assistant, so the current region is held here. Tax can be a
built-in preset (rules written for that country), flat rates the owner enters,
or off. To add a country, add a preset here and its rules in investments.py.
"""

from __future__ import annotations

from dataclasses import dataclass

# Countries with built-in tax rules: the name and rate of tax on savings interest.
PRESETS = {"IE": {"savings_tax": 0.33, "savings_tax_name": "DIRT"}}
TAX_MODES = ("auto", "flat", "none")
SYMBOLS = {
    "EUR": "€", "GBP": "£", "USD": "$", "CAD": "CA$", "AUD": "A$", "NZD": "NZ$", "JPY": "¥", "CNY": "CN¥",
    "INR": "₹", "BRL": "R$", "ZAR": "R", "CHF": "CHF ", "SEK": "SEK ", "NOK": "NOK ", "DKK": "DKK ", "PLN": "PLN ",
}
NO_DECIMALS = {"CLP", "ISK", "JPY", "KRW", "VND"}


@dataclass(frozen=True)
class Region:
    country: str = ""
    subdivision: str | None = None
    currency: str = "EUR"
    savings_tax_rate: float = 0.0  # flat rates, as fractions
    gains_tax_rate: float = 0.0
    tax_mode: str = "auto"  # preset where one exists, otherwise flat

    @property
    def preset(self) -> str | None:
        return self.country if self.tax_mode == "auto" and self.country in PRESETS else None

    @property
    def savings_tax(self) -> float:
        """Tax taken off savings interest."""
        if self.preset:
            return PRESETS[self.preset]["savings_tax"]
        return 0.0 if self.tax_mode == "none" else self.savings_tax_rate

    @property
    def gains_tax(self) -> float:
        """Flat tax on net investment gains; presets use their own rules instead."""
        return 0.0 if self.preset or self.tax_mode == "none" else self.gains_tax_rate

    def as_dict(self) -> dict:
        return {
            "country": self.country, "subdivision": self.subdivision, "currency": self.currency,
            "preset": self.preset, "savings_tax": self.savings_tax,
            "savings_tax_name": PRESETS[self.preset]["savings_tax_name"] if self.preset else "tax",
            "gains_tax": None if self.preset else self.gains_tax,
        }


current = Region()


def configure(region: Region) -> None:
    global current  # noqa: PLW0603
    current = region


def money(cents: int) -> str:
    code = current.currency
    places = 0 if code in NO_DECIMALS else 2
    sign = "-" if cents < 0 else ""
    return f"{sign}{SYMBOLS.get(code, code + ' ')}{abs(cents) / 100:,.{places}f}"
