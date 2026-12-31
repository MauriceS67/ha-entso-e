# Setup and troubleshooting

## Connect a bidding zone

Request API access through the [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/). Enter the key in the Home Assistant integration form. Keep it out of YAML examples, issue descriptions and screenshots.

Choose a name, bidding zone and interval. For the Netherlands, use **NL**. A 60-minute interval averages available quarter-hour prices. Use 15 minutes when the source provides quarter-hour prices and your automations need the finer interval.

## Verify the installation

Open **Developer tools → States**. For an entry named `NextEnergy`, check both `sensor.nextenergy_current_electricity_market_price` and `sensor.nextenergy_next_hour_electricity_market_price`. Existing installations may use customized IDs. Compare values for the same time zone, interval and unit. A market price of €125/MWh equals €0.125/kWh before charges.

Confirm the next interval after a price boundary. Reload the entry and check that dashboards still reference the same sensors.

## Price adjustments

Use **Advanced options** to select a unit, currency, VAT rate and price modifier. For example, to add a fixed €0.02/kWh before VAT with the scale set to kWh, use this template.

```jinja
{{ current_price + 0.02 }}
```

The integration applies the VAT setting after rendering the template. Enter `0.21` for 21% VAT. Apply VAT only once. The currency label alone does not convert an exchange rate.

## Calculation windows

- **Rotation** uses the current calendar day.
- **Sliding** starts at the active interval and includes available future intervals.
- **Publish** uses the available publication window. The selection depends on how many price points have arrived.

## Charts

Install [ApexCharts Card](https://github.com/RomRider/apexcharts-card) and replace the example entity with your average price sensor. The `prices` attribute contains timestamped prices.

```yaml
type: custom:apexcharts-card
graph_span: 24h
span:
  start: day
header:
  show: true
  title: Today's electricity prices (€/kWh)
series:
  - entity: sensor.nextenergy_average_electricity_price
    type: column
    float_precision: 3
    data_generator: |
      return (entity.attributes.prices || []).map(
        point => [new Date(point.time).getTime(), Number(point.price)]
      );
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Access denied | Verify API access and the configured key. Authentication failures stop retries. |
| Both price sensors unavailable | Check connectivity from the HA host and inspect the integration logs. The first request can take up to 150 seconds across both endpoints. |
| A temporary outage leaves prices visible | The coordinator can reuse in-memory data while future prices remain. Check the timestamps before scheduling a load. |
| Tomorrow's series is empty | Confirm that the bidding zone has published prices for tomorrow. |
| An update restores upstream behavior | Check the repository owner in HACS and the installed manifest version. |

## Upgrades and rollback

Back up the configuration and the entire previous component directory. Record the current entity IDs and HACS source. Stop automatic updates from the old source before switching. Replace the component directory as a unit and restart Core. Keep the existing configuration entry. To roll back, restore the previous directory and source, restart Core and compare the IDs and prices again.
