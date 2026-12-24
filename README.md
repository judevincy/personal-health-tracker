<p align="center"><img src="docs/logo.png" alt="Personal Health Tracker in Home Assistant" width="480"></p>

# Personal Health Tracker in Home Assistant

Shows the health data your phones already send to Home Assistant (Apple Health on iPhone, Health Connect on Android). It adds no new phone-to-HA data path.

**Not a medical device.** No diagnosis or advice. Alerts are reminders only.

## Status: first version, not yet run in a live Home Assistant
Offline tests cover sensor discovery, per-person selection, 48-hour freshness, unit conversion, widget text and alert rules. The install flow, sensors and card are written but untested inside Home Assistant.

## How it decides what to show
- Sensors are found by registry unique id (`health_<name>` iPhone, `health_connect_<name>` Android), not entity id.
- Only sensors with a **live value** appear. Unavailable or unknown are hidden. Data older than **48 hours** is ignored as stale.
- Per metric, the first phone in the person's order with fresh data wins. Values are never added across phones.

## Install
1. HACS > Custom repositories > add this repo (Integration), install, restart.
2. Before setup, on each phone open the HA app and allow all health access (iPhone: finish the Health Access sheet; Done stays grey until a data range is chosen. Android: allow Health Connect).
3. Settings > Devices & services > Add integration. Steps: medical notice, consent, choose which devices to track (nothing is touched on the others), sensor discovery for those devices (offers to switch on disabled sensors), people and their phones (add as many as needed), history, backup-encryption check.
4. Dashboard card: `type: custom:personal-health-card` with `person: <name>`.

## Phone widgets
This package cannot create widgets; the HA phone app does. `widgets.py` builds the Android Template text and checks the iPhone Sensors widget limit (3 to 20 sensors).

## Not done yet
Alert wiring into notifications, a widget-builder screen, history import, long-term statistics.
