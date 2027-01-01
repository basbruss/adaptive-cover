"""Tests for the fixed climate mode positions of awnings (#542)."""

from __future__ import annotations

from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from custom_components.adaptive_cover.calculation import (
    AdaptiveGeneralCover,
    AdaptiveHorizontalCover,
    AdaptiveSlopedCover,
    AdaptiveVerticalCover,
    ClimateCoverState,
    NormalCoverState,
)

COMMON = {
    "sol_azi": 180.0,  # sun straight in front of the window
    "sol_elev": 45.0,
    "sunset_pos": 0,
    "sunset_off": 0,
    "sunrise_off": 0,
    "timezone": "UTC",
    "fov_left": 90,
    "fov_right": 90,
    "win_azi": 180,
    "h_def": 60,
    "max_pos": 100,
    "min_pos": 0,
    "max_pos_bool": False,
    "min_pos_bool": False,
    "blind_spot_left": None,
    "blind_spot_right": None,
    "blind_spot_elevation": None,
    "blind_spot_on": False,
    "min_elevation": None,
    "max_elevation": None,
}


@pytest.fixture(autouse=True)
def _daytime():
    """Avoid HA's astral location and keep the sunset position out of play."""
    with (
        patch("custom_components.adaptive_cover.calculation.SunData"),
        patch.object(
            AdaptiveGeneralCover,
            "sunset_valid",
            new_callable=PropertyMock,
            return_value=False,
        ),
    ):
        yield


def _awning(**kwargs) -> AdaptiveHorizontalCover:
    return AdaptiveHorizontalCover(
        MagicMock(),
        MagicMock(),
        distance=0.5,
        h_win=2.1,
        awn_length=2.1,
        awn_angle=0,
        **{**COMMON, **kwargs},
    )


def _vertical(**kwargs) -> AdaptiveVerticalCover:
    return AdaptiveVerticalCover(
        MagicMock(), MagicMock(), distance=0.5, h_win=2.1, **{**COMMON, **kwargs}
    )


def _sloped(**kwargs) -> AdaptiveSlopedCover:
    return AdaptiveSlopedCover(
        MagicMock(),
        MagicMock(),
        distance=0.5,
        h_win=2.1,
        surface_tilt=45,
        **{**COMMON, **kwargs},
    )


def _climate(*, winter=False, summer=False, transparent=False) -> MagicMock:
    data = MagicMock()
    data.is_presence = True
    data.is_winter = winter
    data.is_summer = summer
    data.transparent_blind = transparent
    data.blind_type = None  # only "cover_tilt" is looked at
    return data


@pytest.mark.parametrize(
    ("build", "winter", "summer"),
    [
        (_awning, 0, 100),  # position is the extension: 100 % = most shade
        (_vertical, 100, 0),  # position is the opening: 100 % = no shade
        (_sloped, 100, 0),
    ],
)
def test_fixed_positions_follow_cover_type(build, winter, summer):
    """Winter lets the sun in and summer keeps it out, for every cover type."""
    cover = build()
    assert cover.valid

    assert ClimateCoverState(cover, _climate(winter=True)).get_state() == winter
    assert ClimateCoverState(cover, _climate(summer=True)).get_state() == summer


def test_awning_position_limits_still_apply():
    """The configured limits cap the fixed awning positions."""
    cover = _awning(min_pos=20, max_pos=80)

    assert ClimateCoverState(cover, _climate(winter=True)).get_state() == 20
    assert ClimateCoverState(cover, _climate(summer=True)).get_state() == 80


def test_awning_transparent_summer_uses_basic_calculation():
    """A transparent awning keeps the calculated extension in summer."""
    cover = _awning()
    basic = NormalCoverState(cover).get_state()
    assert 0 < basic < 100

    state = ClimateCoverState(cover, _climate(summer=True, transparent=True))

    assert state.get_state() == basic
