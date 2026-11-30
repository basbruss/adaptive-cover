"""Fetch sun data."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
from astral import Observer
from astral import sun as astral_sun
from homeassistant.core import HomeAssistant
from homeassistant.helpers.sun import get_astral_observer


class SunData:
    """Access local sun data."""

    def __init__(self, timezone: str, hass: HomeAssistant) -> None:
        """Initialise observer and timezone from HA config."""
        self.hass = hass
        self.observer = get_astral_observer(self.hass)
        # Sunrise/sunset were historically computed at sea level (astral's
        # Location default); keep that to avoid shifting the times.
        self._horizon_observer = Observer(
            self.observer.latitude, self.observer.longitude
        )
        self.timezone = timezone

    @property
    def times(self) -> pd.DatetimeIndex:
        """Define 5-minute time interval for today."""
        start_date = date.today()
        return pd.date_range(
            start=start_date,
            end=start_date + timedelta(days=1),
            freq="5min",
            tz=self.timezone,
            name="time",
        )

    @property
    def solar_azimuth(self) -> list[float]:
        """Return solar azimuth for each 5-minute slot today."""
        # OPTIM: list comprehension — eliminates manual index for-loop
        # astral expects UTC datetimes (the old Location API converted for us)
        return [
            astral_sun.azimuth(self.observer, t) for t in self.times.tz_convert("UTC")
        ]

    @property
    def solar_elevation(self) -> list[float]:
        """Return solar elevation for each 5-minute slot today."""
        # OPTIM: list comprehension — eliminates manual index for-loop
        return [
            astral_sun.elevation(self.observer, t) for t in self.times.tz_convert("UTC")
        ]

    def sunset(self) -> datetime:
        """Return today's sunset time (UTC)."""
        return astral_sun.sunset(self._horizon_observer, date.today())

    def sunrise(self) -> datetime:
        """Return today's sunrise time (UTC)."""
        return astral_sun.sunrise(self._horizon_observer, date.today())
