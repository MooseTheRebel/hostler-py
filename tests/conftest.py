import os

import hostler
import pytest


@pytest.fixture
def require_backend():
    def check(name):
        if hostler.Available(name):
            return
        required = [
            b.strip() for b in os.environ.get("HOSTLER_REQUIRE_BACKEND", "").split(",")
        ]
        if name in required:
            pytest.fail(f"backend {name} required but not available")
        pytest.skip(f"backend {name} not available")

    return check
