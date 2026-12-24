"""Build text for phone home-screen widgets from the person's summary sensors.

The package cannot create widgets; the HA phone app does. This produces what to paste.
Android 'Template' widget accepts Jinja. iPhone widgets take a list of sensors instead.
"""
from __future__ import annotations

from typing import Sequence


def android_template(entity_ids: Sequence[str], labels: Sequence[str]) -> str:
    lines = []
    for eid, label in zip(entity_ids, labels):
        lines.append(
            f"{{% if states('{eid}') not in ['unavailable','unknown'] %}}"
            f"{label}: {{{{ states('{eid}') }}}} {{{{ state_attr('{eid}','unit_of_measurement') or '' }}}}"
            f"{{% endif %}}"
        )
    return "\n".join(lines)


def ios_sensor_list(entity_ids: Sequence[str]) -> list[str]:
    """iOS Sensors widget takes 3 to 20 sensors; pad nothing, report the count problem."""
    if not 3 <= len(entity_ids) <= 20:
        raise ValueError("The iPhone Sensors widget needs between 3 and 20 sensors.")
    return list(entity_ids)
