import pytest
from core.timing import provider_seconds

def test_provider_seconds_conversion():
    # 1500 milliseconds should be 1.5 seconds
    assert provider_seconds(1500) == 1.5
