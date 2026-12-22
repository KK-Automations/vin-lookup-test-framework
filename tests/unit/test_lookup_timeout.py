import time

import allure

from app.services.lookup import LookupService
from tests.conftest import FakeProvider

pytestmark = [
    allure.epic("Honest VIN"),
    allure.feature("Lookup service"),
    allure.severity(allure.severity_level.CRITICAL),
]

VIN = "1HGCM82633A004352"


class HangingProvider(FakeProvider):
    name = "hanging"
    display_name = "Hanging provider"
    timeout_s = 0.2

    def fetch(self, vin: str) -> dict:
        time.sleep(2.0)
        return super().fetch(vin)


class TestProviderTimeout:
    def test_hung_provider_does_not_hold_the_lookup(self, settings):
        service = LookupService(settings, providers=[HangingProvider(settings)])
        service.grace_s = 0.1

        started = time.monotonic()
        result = service.lookup(VIN)
        elapsed = time.monotonic() - started

        assert elapsed < 1.0
        assert result.provider_results[0].ok is False

    def test_timeout_error_says_what_happened(self, settings):
        service = LookupService(settings, providers=[HangingProvider(settings)])
        service.grace_s = 0.1

        result = service.lookup(VIN)

        assert "timed out" in result.provider_results[0].error

    def test_fast_provider_still_counts_when_another_hangs(self, settings):
        service = LookupService(
            settings, providers=[HangingProvider(settings), FakeProvider(settings)]
        )
        service.grace_s = 0.1

        result = service.lookup(VIN)
        by_name = {r.provider: r for r in result.provider_results}

        assert by_name["fake"].ok is True
        assert by_name["hanging"].ok is False
        assert result.consensus.fields["make"].value == "Honda"
