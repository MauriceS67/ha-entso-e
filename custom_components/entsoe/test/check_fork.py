"""Offline checks with a stub for HA's currency constant."""
import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
component = types.ModuleType("custom_components.entsoe")
component.__path__ = [str(Path(__file__).resolve().parents[3] / "custom_components/entsoe")]
sys.modules[component.__name__] = component
sys.modules["homeassistant.const"] = types.SimpleNamespace(CURRENCY_EURO="EUR")
from custom_components.entsoe import api_client as api
from test_price_period import TestPricePeriod


class Network(unittest.IsolatedAsyncioTestCase):
    async def request(self, *events):
        self.urls = []
        queue = iter(events)
        def get(url, **kwargs):
            self.urls.append(url)
            event = next(queue)
            if isinstance(event, BaseException):
                raise event
            result = MagicMock()
            result.__aenter__.return_value.status = 200
            result.__aenter__.return_value.text = AsyncMock(return_value=event)
            return result
        with patch.object(api.aiohttp, "ClientSession") as session, patch.object(api.asyncio, "sleep", new_callable=AsyncMock):
            session.return_value.__aenter__.return_value.get = MagicMock(side_effect=get)
            now = datetime.now()
            return await api.EntsoeClient("fake-secret")._base_request({}, now, now)

    async def test_timeout(self):
        self.assertEqual(await self.request(TimeoutError(), "OK"), "OK")
        self.assertEqual(self.urls, api.API_URLS)
        self.assertEqual((api.API_TIMEOUT_TOTAL, api.API_TOTAL_BUDGET), (60, 150))

    async def test_retry(self):
        with self.assertLogs(api._LOGGER, "DEBUG") as logs:
            self.assertEqual(await self.request(api.ClientError("fake-secret"), "OK"), "OK")
        self.assertNotIn("fake-secret", str(logs.output))
        self.assertEqual(self.urls, [api.API_URLS[0]] * 2)

    async def test_denied(self):
        with self.assertRaises(api.EntsoeAuthError):
            await self.request(api.aiohttp.ClientResponseError(None, (), status=401))
        self.assertEqual(len(self.urls), 1)

    async def test_both_down(self):
        with self.assertRaises(api.EntsoeException):
            await self.request(TimeoutError(), TimeoutError())
        self.assertEqual(len(self.urls), 2)

if __name__ == "__main__":
    unittest.main()
