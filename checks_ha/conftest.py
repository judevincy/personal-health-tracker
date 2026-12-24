"""Tests that run the integration inside a test Home Assistant."""
import habluetooth.util

# The test plugin patches this name; newer habluetooth releases no longer define it.
if not hasattr(habluetooth.util, "recover_adapter"):
    habluetooth.util.recover_adapter = None

pytest_plugins = "pytest_homeassistant_custom_component"
