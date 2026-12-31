# ENTSO-E day-ahead prices for Home Assistant

This community fork of [JaccoR/hass-entso-e](https://github.com/JaccoR/hass-entso-e) fetches electricity prices for a European bidding zone. Use the current and next prices in automations, or plot the price series on a dashboard.

**0.8.0b1 is a validation build.** Test it on a separate Home Assistant instance before changing a working installation. The integration uses the `entsoe` domain and the same configuration entries as the upstream project. Install only one copy at a time.

[Setup and troubleshooting](HELP.md) · [Validation runs](https://github.com/MauriceS67/ha-entso-e/actions) · [Releases](https://github.com/MauriceS67/ha-entso-e/releases)

## What changed

- Each request has a 60-second limit, including up to 10 seconds to connect. A timeout switches to the second endpoint. The coordinator allows 150 seconds in total.
- Request logs omit the query parameters. API access errors stop retries.
- The parser fills the final variable-length A03 price block before calculating hourly averages.
- All nine entities use the sensor domain. Object names and unique IDs remain unchanged.

## Try a validation build

1. Open a successful [validation run](https://github.com/MauriceS67/ha-entso-e/actions/workflows/entsoe-validation.yml). Download the `entsoe-validation` artifact and extract the outer archive.
2. Extract the inner `entsoe.zip` into `/config/custom_components/entsoe/`. Check that `manifest.json` is directly inside that folder.
3. Restart Home Assistant. For a new installation, open **Settings → Devices & services → Add integration** and search for **ENTSO-e Transparency Platform**.
4. Select the bidding zone and price interval. Follow the [verification steps](HELP.md#verify-the-installation).

For HACS, wait for a release with an attached `entsoe.zip`. Add [this fork](https://github.com/MauriceS67/ha-entso-e) as a custom repository of type **Integration**. Check the owner before installing. An upstream update can overwrite this fork.

## What the sensors show

| Sensors | Meaning |
| --- | --- |
| Current and next price | The active interval and the one that follows. At 15-minute resolution the next price is one quarter-hour ahead. |
| Minimum, maximum and average | Prices within the selected calculation window. |
| Percentage of maximum and percentage within range | Two relative measures of the current price. |
| Times of the minimum and maximum | When the lowest and highest prices occur. |

The default price is a market price. Configure supplier charges and VAT separately if you need a retail estimate.

## Validation

Changes go through `validation` and a pull request to `main`. CI runs Python tests, packages the component, checks configuration and starts Home Assistant Core 2026.12.2 in an isolated container. A synthetic Dutch price series exercises setup, cached prices during an outage and entity IDs after reload. The tests use no production configuration or live API key. Live API availability and HACS upgrades require separate verification.

## Credits and license

Based on [JaccoR/hass-entso-e](https://github.com/JaccoR/hass-entso-e) under the [Apache License 2.0](LICENSE). This fork adapts [cedricroijakkers' timeout handling](https://github.com/JaccoR/hass-entso-e/pull/340) and [wujianyu-type's A03 correction and tests](https://github.com/JaccoR/hass-entso-e/pull/345). The sensor domain correction addresses [upstream #318](https://github.com/JaccoR/hass-entso-e/pull/318) while retaining explicit object names.

MauriceS67 maintains the fork-specific documentation, manifest, English UI labels, validation workflow and changes to the API client, coordinator and sensor platform.
