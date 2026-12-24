<p align="center"><img src="docs/logo.png" alt="Personal Health Tracker in Home Assistant" width="480"></p>

# Personal Health Tracker in Home Assistant

Shows the health data your phones already send to Home Assistant (Apple Health on iPhone, Health Connect on Android). It adds no new phone-to-HA data path.

**Not a medical device.** No diagnosis or advice. Alerts are reminders only.

## Status: early version (0.1.0)
Installed and running on Home Assistant 2026.12: setup flow, per-person Health summary and the card. Seen with real data from an iPhone (with Apple Watch) and an Android phone. Not every metric or phone model has been tried. Logic tests are in `checks/`.

## What you get
- One device per person with **Health summary** (the live metrics and which original sensor each comes from), **Fresh data**, **Last data received** and **Refresh now**.
- A dashboard card: grouped tiles, sleep shown in hours and minutes, goal rings (Move, Exercise, Stand, when the phone sends both value and goal), trend lines for heart rate (24 h) and sleep (7 days), tap a tile for history, time of last update, and gentle animations (off if your system asks for reduced motion).
- Nothing is preset: you choose the people, phones and sensors during setup. Your dashboards are not touched.
- Optional copy sensor per metric (off by default; the original sensors are used).

## How it decides what to show
- Sensors are found by registry unique id (`health_<name>` iPhone, `health_connect_<name>` Android), not entity id.
- Only sensors with a **live value** appear. Unavailable or unknown are hidden. Data older than **48 hours** is ignored as stale.
- Per metric, the first phone in the person's order with fresh data wins. Values are never added across phones.

## Install
1. HACS > Custom repositories > add this repo (type: Integration), download, restart.
2. On each phone, open the Home Assistant app, turn on the health sensors and allow access (iPhone: finish the Health Access sheet; Done stays grey until a data range is chosen. Android: allow Health Connect).
3. Settings > Devices & services > Add integration. Steps: medical notice, consent, choose devices, discovery (can switch on disabled sensors), choose sensors (all, by group, or one by one), people and their phones, history, backup-encryption check.
4. Add a card to any dashboard: **Add card > Personal Health**.

The card editor lets you pick the person, set or hide the title, and choose what is shown:

- **Automatic** (default): everything with a live value.
- **Customise what is shown:** add goal rings, whole sections or single items, drag them into order (or use the arrows), or remove them. Put the same card on as many dashboards as you like, each with its own layout.

The same in YAML:

```yaml
type: custom:personal-health-card
person: Alex          # the name you typed during setup
title: Morning check  # optional
header: true          # optional: false hides the title and update time
look: soft            # optional: soft, outline, plain, bold
size: normal          # optional: compact, normal, large
columns: auto         # optional: auto, 1, 2, 3, 4
accent: "#8e44ad"     # optional: without it, theme colours are used
icons: true           # optional: false hides section icons
trends: true          # optional: false hides trend lines
show:                 # optional: your own layout, in this order
  - ring:active_energy
  - heart_rate
  - group:sleep
  - steps
```

Without `show`, you can still use `hide: [height]` to leave items out.

To change people, phones or sensors later: the integration's menu > **Reconfigure**.

## How fresh is the data?
The phone app decides when to send. iPhone: in the background when iOS allows, on location changes and when the app is opened. Android: every 15 minutes by default (adjustable in the app). The card updates by itself; it is not a live heart monitor.

## Troubleshooting
- **Card says no data:** check the phone's health permissions, and that the sensor was updated within 48 hours.
- **Card looks old after an update:** restart Home Assistant and reload the page.

## Phone widgets
This integration cannot create phone widgets; the Home Assistant phone app does.

## Not done yet
Alerts and notifications, a widget builder screen, history import, long-term statistics, screenshots.
