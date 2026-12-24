<div align="center">

<img src="docs/logo.png" alt="Personal Health Tracker in Home Assistant" width="420">

# Personal Health Tracker in Home Assistant

[<img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=Judev&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" width="220">](https://buymeacoffee.com/judev)

**The health data your phone already sends to Home Assistant, on one card.**<br>
Apple Health and Health Connect, one card per person, laid out your way.

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-custom%20integration-41BDF5?logo=homeassistant&logoColor=white)
![Version](https://img.shields.io/badge/version-0.1.1-blue)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

[Features](#features) · [Install](#install) · [Card](#the-card) · [Readings](#readings) · [Troubleshooting](#troubleshooting) · [Notes](#notes) · [Support](#support)

<img src="docs/screenshot.png" alt="Health card with goal rings, heart, breathing, sleep and activity tiles (sample data)" width="860">

<sub>Screenshots use sample data.</sub>

</div>

> [!IMPORTANT]
> **This is not a medical device.** It gives no diagnosis or medical advice. In an emergency, call your local emergency number.

## Features
- **Uses the Home Assistant companion app.** No extra phone app, cloud account or API key.
- **One card per person**, with a visual editor: add, remove, drag to reorder, and restyle.
- **Goal rings** for Move, Exercise and Stand (iPhone; Exercise and Stand need an Apple Watch).
- **Trend lines** for heart rate (24 hours) and sleep duration (7 days), from Home Assistant's recorder.
- **Only live values are shown.** Unavailable and unknown readings are hidden, and so are readings not received for 48 hours.
- **Several phones per person.** For each reading, the first phone in that person's list with a live value is used. Values from different phones are never added together.
- **Guided setup:** consent, choose phones, choose sensors, name the people, check backup encryption.
- **Your dashboards are not changed.** You add the card where you want it.

## Before you start
- Home Assistant with administrator access. Developed and tested on 2026.12.3. HACS is set to require 2026.10.0 or newer; versions other than 2026.12.3 have not been tested.
- The Home Assistant companion app on each phone, connected to your server.
- Android: Health Connect. On Android 13 or older, install the Health Connect app. ([companion app docs](https://companion.home-assistant.io/docs/core/sensors#health-connect-sensors))

## Install

### 1. Add the integration files
**Manual (tested):** choose **Code > Download ZIP** on this page and copy the folder `custom_components/personal_health_tracker` into `/config/custom_components/`.

**Marketplace, Home Assistant 2026.11 or newer (not yet tested with this repository):** go to **Settings > Marketplace**, select **Add from link**, enter `https://github.com/judevincy/personal-health-tracker` and select **Add**. Open the repository and select **Install**. Adding a link needs a connected GitHub account, and the Marketplace asks for it the first time.

**HACS, Home Assistant 2026.10 (not tested):** open the HACS **⋮** menu, choose **Custom repositories**, add the same link with type **Integration**, then download it.

Restart Home Assistant.

### 2. Turn on health sensors on each phone
**iPhone**
1. In the companion app, go to **Settings > Companion app > Sensors > Apple Health Sensors**.
2. Turn on the sensors you want, then allow access on the Apple Health screen.

**Android**
1. In the companion app, go to **Settings > Companion app > Manage sensors**.
2. Turn on the Health Connect sensors you want and allow the permissions it asks for.

Switch sensors on **in the phone app**. If you switch one on only in Home Assistant and the phone reports it as off, Home Assistant switches it off again.

### 3. Add the integration
Go to **Settings > Devices & services > Add integration** and search for **Personal Health Tracker**.

| Step | What you do |
|---|---|
| Medical notice | Accept it |
| Consent | Record who agrees to show the health data |
| Devices | Tick the phones to track |
| Sensors found | Check what each phone offers |
| Choose sensors | Everything, by group, or one by one |
| People | Name each person and pick their phones. Add as many people as you need. Each name must be different |
| Options | Choose whether to create copy sensors (off by default) |
| Backups | Confirm your backups are encrypted |

To change people, phones or sensors later, use the integration's menu > **Reconfigure**.

### 4. Add the card
Edit a dashboard, choose **Add card**, and pick **Personal Health**. If it is not listed, refresh the page.

## The card
The editor lets you pick the person, set or hide the title, and decide what is shown.

- **Automatic** (default): everything with a live value.
- **Customise what is shown:** add goal rings, whole sections or single readings, drag them into order, or remove them.
- **Style:** look, size, columns, accent colour, section icons and trend lines.

Each card keeps its own layout, so you can have a sleep-only card on one dashboard and everything on another. Tap a tile to open that sensor's history.

<div align="center">
<img src="docs/editor.png" alt="Card editor with drag handles and style options (sample data)" width="860">
</div>

### YAML
Everything in the editor can also be written as YAML:

```yaml
type: custom:personal-health-card
person: Alex          # the name you typed during setup
title: Morning check  # optional
header: true          # false hides the title and update time
look: soft            # soft, outline, plain, bold
size: normal          # compact, normal, large
columns: auto         # auto, 1, 2, 3, 4
accent: "#8e44ad"     # leave out to use theme colours
icons: true           # false hides section icons
trends: true          # false hides trend lines
show:                 # your own layout, in this order
  - rings             # all goal rings, or ring:active_energy
  - heart_rate        # one reading (card keys are listed below)
  - group:sleep       # a whole section
```

Without `show`, you can use `hide: [height]` to leave readings out.

## Readings
A tick means the integration recognises that sensor on that platform. A reading appears only if your phone actually has data for it.

<details>
<summary><b>All readings and their card keys</b></summary>

**Heart**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Heart rate | ✓ | ✓ | `heart_rate` |
| Resting heart rate | ✓ | ✓ | `resting_heart_rate` |
| Walking heart rate average | ✓ |  | `walking_heart_rate_average` |
| Heart rate variability | ✓ | ✓ | `heart_rate_variability` |
| Blood pressure, systolic | ✓ | ✓ | `blood_pressure_systolic` |
| Blood pressure, diastolic | ✓ | ✓ | `blood_pressure_diastolic` |

**Breathing**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Blood oxygen | ✓ | ✓ | `blood_oxygen` |
| Respiratory rate | ✓ | ✓ | `respiratory_rate` |

**Sleep**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Sleep duration | ✓ | ✓ | `sleep_duration` |
| Deep sleep | ✓ | ✓ | `sleep_deep` |
| REM sleep | ✓ | ✓ | `sleep_rem` |
| Awake during sleep | ✓ | ✓ | `sleep_awake` |
| Core sleep | ✓ |  | `sleep_core` |
| Light sleep |  | ✓ | `sleep_light` |
| Time in bed | ✓ |  | `sleep_in_bed` |
| Sleep start |  | ✓ | `sleep_start` |
| Sleep end |  | ✓ | `sleep_end` |
| Awake in bed |  | ✓ | `sleep_awake_in_bed` |
| Out of bed |  | ✓ | `sleep_out_of_bed` |
| Unspecified sleep |  | ✓ | `sleep_unspecified` |
| Unknown sleep stage |  | ✓ | `sleep_unknown` |

**Activity**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Steps | ✓ | ✓ | `steps` |
| Distance | ✓ | ✓ | `distance` |
| Floors climbed | ✓ | ✓ | `floors` |
| Elevation gained |  | ✓ | `elevation_gained` |
| Active energy | ✓ | ✓ | `active_energy` |
| Resting energy | ✓ |  | `resting_energy` |
| Basal metabolic rate |  | ✓ | `basal_metabolic_rate` |
| Total energy |  | ✓ | `total_energy` |
| Exercise time | ✓ |  | `exercise_time` |
| Stand hours | ✓ |  | `stand_hours` |
| Move goal | ✓ |  | `move_goal` |
| Exercise goal | ✓ |  | `exercise_goal` |
| Stand goal | ✓ |  | `stand_goal` |
| VO2 max | ✓ | ✓ | `vo2_max` |

**Body**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Weight | ✓ | ✓ | `weight` |
| Height | ✓ | ✓ | `height` |
| Body fat | ✓ | ✓ | `body_fat` |
| Lean body mass | ✓ | ✓ | `lean_body_mass` |
| Bone mass |  | ✓ | `bone_mass` |
| Body water mass |  | ✓ | `body_water_mass` |

**Vitals**

| Reading | iPhone | Android | Card key |
|---|:---:|:---:|---|
| Body temperature | ✓ | ✓ | `body_temperature` |
| Basal body temperature | ✓ | ✓ | `basal_body_temperature` |
| Blood glucose | ✓ | ✓ | `blood_glucose` |
| Water | ✓ | ✓ | `water` |

</details>

## What gets created
For each person:

| Entity | What it tells you |
|---|---|
| Health summary | How many readings are live, and which original sensor each comes from |
| Fresh data | On while there is at least one live reading |
| Last data received | When the newest reading arrived |
| Refresh now | Re-reads what Home Assistant already has. It does not ask the phone to send |

If a person has no live readings, Home Assistant also raises a warning under **Settings > Repairs**.

## How fresh is the data?
The phone decides when to send, so this is not a live heart monitor. The card updates when Home Assistant receives new values.

- **iPhone:** on location changes, periodically while the app is in use, on pull-to-refresh, when Apple Health records new data, and in the background at a rate iOS decides.
- **Android:** every 15 minutes by default. You can change this in the app.

Details: [companion app sensor docs](https://companion.home-assistant.io/docs/core/sensors).

## Troubleshooting
| Problem | Check |
|---|---|
| Card says no live health data | The sensors are on in the phone app, access is allowed, and data arrived in the last 48 hours |
| A reading is missing | Its sensor in Home Assistant is on and has a value, not `unknown` or `unavailable` |
| A sensor switches itself off again | Turn it on in the phone app (step 2) |
| Personal Health is not in **Add card** | Restart Home Assistant, then refresh the page |
| Card looks old after an update | Restart Home Assistant, then refresh the page |

## Privacy
- The integration and card make no requests to outside services. The data is what the companion app has already sent to your server.
- Anyone who can open a dashboard with the card can see the values.
- Health sensors are recorded in your Home Assistant history and included in backups, so turn on backup encryption.
- The diagnostics download lists which readings are live, not their values.

## Removing
Delete the cards, delete the integration under **Settings > Devices & services**, remove `/config/custom_components/personal_health_tracker` (or remove it in the Marketplace or HACS), then restart. The phone sensors stay as they are.

## Notes
- **Status: early version (0.1.1).** Seen working with real data from an iPhone paired with an Apple Watch and from Android phones. Not every reading or phone model has been tried.
- The card editor has been tested in a desktop test browser with sample data.
- Not built yet: alerts and notifications, history import, long-term statistics of its own, phone widgets.
- Updating from 0.1.0: restart, then refresh the page. No setup changes are needed.
- Tests: `checks/` covers the selection and discovery logic (`python3 -m pytest`). `checks_ha/` runs setup, changes and removal inside a test Home Assistant (`pip install -r requirements_test.txt`, then `python3 -m pytest checks_ha`).

## Support
This project is free. If it is useful to you, you can [buy me a coffee](https://buymeacoffee.com/judev).
