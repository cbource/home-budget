"""Country, currency and tax settings. Pure Python.

One budget per Home Assistant, so the current region is held here. Detailed
tax rules exist for Ireland only; elsewhere the owner may enter flat rates.
"""

from __future__ import annotations

from dataclasses import dataclass

IE_DIRT = 0.33
SYMBOLS = {
    "EUR": "€", "GBP": "£", "USD": "$", "CAD": "CA$", "AUD": "A$", "NZD": "NZ$", "JPY": "¥", "CNY": "CN¥",
    "INR": "₹", "BRL": "R$", "ZAR": "R", "CHF": "CHF ", "SEK": "SEK ", "NOK": "NOK ", "DKK": "DKK ", "PLN": "PLN ",
}
NO_DECIMALS = {"CLP", "ISK", "JPY", "KRW", "VND"}


@dataclass(frozen=True)
class Region:
    country: str = "IE"
    subdivision: str | None = None
    currency: str = "EUR"
    savings_tax_rate: float = 0.0  # outside Ireland, a fraction
    gains_tax_rate: float = 0.0

    @property
    def irish(self) -> bool:
        return self.country == "IE"

    @property
    def savings_tax(self) -> float:
        """Tax taken off savings interest."""
        return IE_DIRT if self.irish else self.savings_tax_rate

    def as_dict(self) -> dict:
        return {
            "country": self.country, "subdivision": self.subdivision, "currency": self.currency,
            "irish": self.irish, "savings_tax": self.savings_tax,
            "savings_tax_name": "DIRT" if self.irish else "tax",
            "gains_tax": None if self.irish else self.gains_tax_rate,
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
