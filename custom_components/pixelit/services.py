"""Register targeted PixelIt actions once during integration setup."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import service

from .const import DOMAIN
from .content import BAR_COORDINATES, GRADIENT_DIRECTIONS, MAX_BARS
from .screens import duration_seconds
from .transitions import TRANSITION_OPTIONS, TRANSITIONS


def seconds(value, *, allow_zero=False):
    """Adapt playback validation to HA action schema errors."""
    try:
        return duration_seconds(value, allow_zero=allow_zero)
    except ServiceValidationError as err:
        raise vol.Invalid(str(err)) from err


def loop_count(value):
    """Keep loop counts within the firmware's signed 32-bit integer range."""
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise vol.Invalid("Loop limit must be an integer from 0 to 2147483647")
    return value


def gradient_cycle_ms(value):
    """Accept whole milliseconds from YAML and the numeric selector."""
    if type(value) not in (int, float) or not 250 <= value <= 60000 or value % 1:
        raise vol.Invalid("Gradient cycle must be an integer from 250 to 60000 ms")
    return int(value)


def scroll_delay_ms(value):
    """Accept whole milliseconds from YAML and the numeric selector."""
    if type(value) not in (int, float) or not 10 <= value <= 10000 or value % 1:
        raise vol.Invalid("Scroll delay must be an integer from 10 to 10000 ms")
    return int(value)


def bar_coordinate(value):
    """Use the firmware's signed 16-bit coordinate range."""
    if type(value) is not int or not -32768 <= value <= 32767:
        raise vol.Invalid("Bar coordinates must be signed 16-bit integers")
    return value


NAME = vol.All(cv.string, vol.Length(min=1, max=64))
ICON_FIELDS = {
    vol.Optional("icon"): vol.All(int, vol.Range(min=1, max=2**31 - 1)),
    vol.Optional("icon_rubberbanding", default=False): bool,
    vol.Optional("icon_limit_loops", default=0): loop_count,
    vol.Optional("icon_animation_delay", default=100): vol.All(
        int, vol.Range(min=10, max=60000)
    ),
}
TRANSITION_FIELDS = {
    vol.Optional("transition"): vol.In((*TRANSITION_OPTIONS, *TRANSITIONS)),
    vol.Optional("transition_bitmap"): vol.All(int, vol.Range(min=1, max=2**31 - 1)),
}
HEX_COLOR = vol.All(str, vol.Match(r"^#[0-9A-Fa-f]{6}$"))
COLOR_EFFECT_FIELDS = {
    vol.Optional("gradient_end"): HEX_COLOR,
    vol.Optional("gradient_direction"): vol.In(GRADIENT_DIRECTIONS),
    vol.Optional("gradient_cycle_ms"): gradient_cycle_ms,
    vol.Optional("rainbow"): cv.boolean,
}
COLOR_OVERRIDES = vol.All(list, vol.Length(max=64), [vol.Any(None, HEX_COLOR)])
TEXT_FIELDS = {
    vol.Optional("color", default="#FFFFFF"): HEX_COLOR,
    **COLOR_EFFECT_FIELDS,
    vol.Optional("character_colors"): COLOR_OVERRIDES,
    vol.Optional("scroll", default="auto"): vol.In(["auto", "always", "off"]),
    vol.Optional("scroll_delay"): scroll_delay_ms,
    vol.Optional("large_font", default=False): cv.boolean,
    vol.Optional("center", default=True): cv.boolean,
}
BARS = vol.All(
    list,
    vol.Length(min=1, max=MAX_BARS),
    [
        {
            vol.Required("position"): {
                vol.Required(key): bar_coordinate for key in BAR_COORDINATES
            },
            vol.Optional("color"): HEX_COLOR,
            **COLOR_EFFECT_FIELDS,
            vol.Optional("pixel_colors"): COLOR_OVERRIDES,
        }
    ],
)
CONTENT_FIELDS = {
    **TRANSITION_FIELDS,
    **ICON_FIELDS,
    **TEXT_FIELDS,
    vol.Optional("bars"): BARS,
    vol.Exclusive("message", "content"): vol.All(cv.string, vol.Length(min=1, max=255)),
    vol.Exclusive("screen", "content"): dict,
    vol.Optional("clock", default=False): cv.boolean,
}
MESSAGE_FIELDS = {
    **TRANSITION_FIELDS,
    **ICON_FIELDS,
    **TEXT_FIELDS,
    vol.Optional("bars"): BARS,
    vol.Required("message"): vol.All(cv.string, vol.Length(min=1, max=255)),
    vol.Optional("protection_duration", default=0): lambda value: seconds(
        value, allow_zero=True
    ),
}
ACTION_SCHEMAS = {
    "show_message": MESSAGE_FIELDS,
    "set_screen": {
        **CONTENT_FIELDS,
        vol.Required("name"): NAME,
        vol.Optional("duration"): seconds,
        vol.Optional("show"): vol.Any(bool, [dict]),
    },
    "show_screen": {vol.Required("name"): NAME},
    "set_playlist": {
        vol.Required("screens"): vol.All(list, vol.Length(max=100), [NAME])
    },
    "stop_playlist": {},
    "show_alert": {
        **CONTENT_FIELDS,
        vol.Optional("duration", default=10): seconds,
    },
}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Use HA's permission-aware entity/device/area target resolution."""
    for name, schema in ACTION_SCHEMAS.items():
        service.async_register_platform_entity_service(
            hass,
            DOMAIN,
            name,
            entity_domain="light",
            schema=schema,
            func=f"async_{name}",
        )
