"""Only mounted by CI. Exercise the packaged component via HA's config flow."""
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.helpers import entity_registry as er


async def async_setup(hass, config):
    async def verify(event):
        report = []
        try:
            from custom_components.entsoe.api_client import EntsoeClient
            from custom_components.entsoe.const import DOMAIN

            async def document(client, params, start, end):
                assert params["documentType"] == "A44"
                assert params["in_Domain"] == "10YNL----------L"
                first = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
                last = first + timedelta(days=4)
                return f"""<Publication_MarketDocument><TimeSeries><curveType>A03</curveType>
                <Period><timeInterval><start>{first:%Y-%m-%dT%H:%MZ}</start>
                <end>{last:%Y-%m-%dT%H:%MZ}</end></timeInterval><resolution>PT15M</resolution>
                <Point><position>1</position><price.amount>125</price.amount></Point>
                </Period></TimeSeries></Publication_MarketDocument>"""

            entries = hass.config_entries
            registry = er.async_get(hass)
            def check():
                ids = []
                for key in ["current_price", "next_hour_price"]:
                    uid = f"entsoe.NextEnergy_{key}"
                    entity = registry.async_get_entity_id("sensor", DOMAIN, uid)
                    expected = "current" if key == "current_price" else "next_hour"
                    assert entity == f"sensor.nextenergy_{expected}_electricity_market_price", entity
                    state = hass.states.get(entity)
                    assert state and state.state not in ("unknown", "unavailable"), str(state)
                    assert abs(float(state.state) - 0.125) < 1e-6, str(state)
                    assert state.attributes["unit_of_measurement"] == "€/kWh", str(state)
                    ids.append(entity)
                    report.append(f"{entity} = {state.state} €/kWh")
                registered = er.async_entries_for_config_entry(registry, entry.entry_id)
                assert len(registered) == 9, len(registered)
                assert all(item.entity_id.startswith("sensor.") for item in registered)
                report.append("Verified all nine sensor domains")
                return ids

            with patch.object(EntsoeClient, "_base_request", document):
                result = await entries.flow.async_init(DOMAIN, context={"source": "user"}, data={
                    "name": "NextEnergy", "api_key": "ci-placeholder", "area": "NL",
                    "period": "PT60M", "advanced_options": False,
                })
                assert result["type"] == "create_entry", result["type"]
                entry = result["result"]
                assert entry.state.value == "loaded", entry.state
                ids = check()
                coordinator = hass.data[DOMAIN][entry.entry_id]
                async def outage(*args, **kwargs):
                    raise TimeoutError("simulated outage")
                with patch.object(EntsoeClient, "_base_request", outage):
                    now = datetime.now(timezone.utc)
                    assert await coordinator.fetch_prices(now, now + timedelta(days=1)) is coordinator.data
                report.append("Stored prices retained during simulated outage")
                await entries.async_reload(entry.entry_id)
                assert check() == ids
                report.append("Reload retained both entity IDs")
            result_text = "PASS"
        except Exception:
            report.append(traceback.format_exc())
            result_text = "FAIL"
        await hass.async_add_executor_job(Path("/config/result.txt").write_text, "\n".join(report + [result_text]) + "\n")

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, verify)
    return True
