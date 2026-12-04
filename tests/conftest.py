"""Most calculation tests are written against one concrete calendar and tax preset (Ireland, euro)."""

import region
import pytest

BASE = region.Region(country="IE", currency="EUR")
region.configure(BASE)


@pytest.fixture(autouse=True)
def base_region():
    region.configure(BASE)
    yield
    region.configure(BASE)
