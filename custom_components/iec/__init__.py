"""The IEC integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .config_flow import entry_title, remembers_user_id
from .const import CONF_USER_ID, DOMAIN
from .coordinator import IecApiCoordinator
from .services import async_setup_services

type IecConfigEntry = ConfigEntry[IecApiCoordinator]

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the IEC integration."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: IecConfigEntry) -> bool:
    """Set up IEC from a config entry."""
    if not remembers_user_id(entry) and CONF_USER_ID in entry.data:
        # The user chose (in the options) not to keep the ID number: drop it,
        # and from the title too if the title shows it
        old_title = entry_title(entry.data)
        data = {k: v for k, v in entry.data.items() if k != CONF_USER_ID}
        hass.config_entries.async_update_entry(
            entry,
            data=data,
            title=entry_title(data) if entry.title == old_title else entry.title,
        )

    iec_coordinator = IecApiCoordinator(hass, entry)

    # The entry is also updated on every token refresh: reload only when the
    # options change
    options_at_setup = dict(entry.options)

    async def _async_entry_updated(hass: HomeAssistant, entry: IecConfigEntry) -> None:
        if dict(entry.options) != options_at_setup:
            await hass.config_entries.async_reload(entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(_async_entry_updated))
    entry.runtime_data = iec_coordinator

    # Set up the platforms before any data is available; they add their entities
    # once the first refresh succeeds. The first refresh runs in the background so
    # slow IEC API responses don't delay Home Assistant startup.
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(
        hass,
        iec_coordinator.async_initial_refresh(),
        name="iec_initial_refresh",
    )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: IecConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator = entry.runtime_data
        if coordinator:
            await coordinator.async_unload()
        entry.runtime_data = None  # type: ignore[assignment]

    return unload_ok
