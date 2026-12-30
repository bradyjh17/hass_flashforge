"""DataUpdateCoordinator for flashforge integration."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from ffpp.Printer import ConnectionStatus, Printer
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    HOLD_LAST_VALUES,
    MAX_FAILED_UPDATES,
    RETRY_INTERVAL,
    STATUS_PAUSED,
    STATUS_PRINTING,
    UPDATE_TIMEOUT,
)
from .estimator import PrintTimeEstimator
from .layers import LayerFilter

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

# Files can't be added while printing, so the file list isn't read then.
PRINTING_STATUSES = (STATUS_PRINTING, STATUS_PAUSED)


def scan_interval(config_entry: ConfigEntry) -> timedelta:
    """Return the polling interval set in the options."""
    seconds = config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    return timedelta(seconds=seconds)


def _to_int(value: str | None) -> int | None:
    """Convert a number from the printer, ffpp returns the layers as text."""
    return int(value) if value else None


def error_message(err: Exception) -> str:
    """Return a readable message, timeouts often don't have any text."""
    return str(err) or "No answer from the printer"


class FlashForgeDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching FlashForgeprinter data."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, printer: Printer, config_entry: ConfigEntry
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DEFAULT_NAME}-{config_entry.entry_id}",
            update_interval=scan_interval(config_entry),
            update_method=self.async_update_data,
        )
        self.config_entry = config_entry
        self.printer = printer
        self._printer_offline = False
        self.data = {
            "status": None,
        }
        self.failedupdates = 0
        self._last_success: float | None = None
        self._layer_filter = LayerFilter()
        self._files: list[str] = []
        self.estimator = PrintTimeEstimator()
        self.job_remaining: int | None = None
        self.job_end: datetime | None = None

    async def async_update_data(self) -> dict[str, list[str] | str | None]:
        """Update data via API."""
        try:
            async with asyncio.timeout(UPDATE_TIMEOUT):
                # The printer firmware stops accepting connections after too
                # many connections and requests, so everything is read in one
                # connection. It's closed afterwards, the printer accepts only
                # one connection and FlashPrint must be able to connect.
                await self.printer.update(disconnect=False)
                if self.printer.machine_status not in PRINTING_STATUSES:
                    files = await self.printer.network.sendGetFileNames(
                        disconnect=False
                    )
                    self._files = [f.removeprefix("/data/") for f in files or []]
                await self.printer.network.disconnect()
        except (TimeoutError, ConnectionError) as err:
            self.failedupdates += 1
            if not self._can_hold_last_values():
                # Don't leave the sensors unavailable for a whole long interval
                # after one missed answer.
                retry = self._last_success is not None and self.failedupdates == 1
                raise UpdateFailed(
                    error_message(err), retry_after=RETRY_INTERVAL if retry else None
                ) from err
            # Ride out a short glitch: keep the last values until the next
            # update instead of asking again right away.
            _LOGGER.debug("Update failed, keep values: %s", error_message(err))
            return self.data

        self.failedupdates = 0
        self._last_success = self.hass.loop.time()
        self._update_job_estimate()
        self._layer_filter.update(
            status=self.printer.machine_status,
            layer=_to_int(self.printer.print_layer),
            total=_to_int(self.printer.job_layers),
        )

        return {"status": self.printer.machine_status, "files": self._files}

    def _can_hold_last_values(self) -> bool:
        """Return if the last values are recent enough to show a bit longer."""
        return (
            self._last_success is not None
            and self.failedupdates < MAX_FAILED_UPDATES
            and self.hass.loop.time() - self._last_success < HOLD_LAST_VALUES
        )

    @property
    def print_layer(self) -> int | None:
        """Current layer, without the printer's short jumps."""
        return self._layer_filter.value

    def _update_job_estimate(self) -> None:
        self.estimator.update(
            status=self.printer.machine_status,
            progress=self.printer.print_percent,
            now=time.monotonic(),
        )
        remaining = self.estimator.remaining
        _LOGGER.debug(
            "Job estimate: status=%r progress=%r remaining=%r",
            self.printer.machine_status,
            self.printer.print_percent,
            remaining,
        )
        if remaining is None:
            self.job_remaining = None
            self.job_end = None
            return
        self.job_remaining = round(remaining / 60)
        end = dt_util.utcnow() + timedelta(seconds=remaining)
        self.job_end = end.replace(second=0, microsecond=0)

    async def async_config_entry_first_refresh(self) -> None:
        """Connect to printer and update with machine info."""
        self.printer.connected = ConnectionStatus.DISCONNECTED
        await self.printer.connect()

        return await super().async_config_entry_first_refresh()

    @property
    def device_info(self) -> DeviceInfo:
        """Device info."""
        unique_id = self.config_entry.unique_id or ""
        model = self.printer.machine_type
        name = self.printer.machine_name or self.config_entry.title
        firmware = self.printer.firmware
        sn = self.printer.serial
        mac = self.printer.mac_address

        return DeviceInfo(
            identifiers={(DOMAIN, unique_id)},
            manufacturer="FlashForge",
            model=model,
            name=name,
            sw_version=firmware,
            serial_number=sn,
            hw_version=mac,
        )
