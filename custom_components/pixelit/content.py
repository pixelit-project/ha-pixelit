"""Build display content from user-friendly action fields."""

from __future__ import annotations

from copy import deepcopy

from homeassistant.exceptions import ServiceValidationError


GRADIENT_DIRECTIONS = {
    "left_to_right": "leftToRight",
    "right_to_left": "rightToLeft",
    "top_to_bottom": "topToBottom",
    "bottom_to_top": "bottomToTop",
    "top_left_to_bottom_right": "topLeftToBottomRight",
    "bottom_right_to_top_left": "bottomRightToTopLeft",
    "top_right_to_bottom_left": "topRightToBottomLeft",
    "bottom_left_to_top_right": "bottomLeftToTopRight",
}

MAX_BARS = 32
BAR_COORDINATES = ("x", "y", "x2", "y2")


def color_effect(
    gradient_end: str | None = None,
    gradient_direction: str | None = None,
    gradient_cycle_ms: int | None = None,
    rainbow: bool = False,
) -> dict:
    """Translate action color effects to the shared screen protocol."""
    effect = {}
    if gradient_end is not None:
        effect["gradientEnd"] = gradient_end
    if gradient_direction is not None:
        effect["gradientDirection"] = GRADIENT_DIRECTIONS[gradient_direction]
    if gradient_cycle_ms is not None:
        effect["gradientCycleMs"] = gradient_cycle_ms
    if rainbow:
        effect["rainbow"] = True
    return effect


def build_bar(
    position: dict,
    color: str = "#FFFFFF",
    pixel_colors: list[str | None] | None = None,
    **effect,
) -> dict:
    """Translate an action bar, keeping the effects independent per bar."""
    bar = {"position": dict(position), "hexColor": color, **color_effect(**effect)}
    if pixel_colors:
        bar["pixelColors"] = list(pixel_colors)
    return bar


def build_screen(
    *,
    screen: dict | None = None,
    message: str | None = None,
    clock: bool = False,
    color: str = "#FFFFFF",
    scroll: str = "auto",
    large_font: bool = False,
    center: bool = True,
    icon: int | None = None,
    gradient_end: str | None = None,
    gradient_direction: str | None = None,
    gradient_cycle_ms: int | None = None,
    rainbow: bool = False,
    character_colors: list[str | None] | None = None,
    scroll_delay: int | None = None,
    bars: list[dict] | None = None,
) -> dict:
    """Keep advanced screen payloads compatible without silently merging content."""
    if sum((screen is not None, message is not None, clock)) > 1:
        raise ServiceValidationError(
            "Choose a message, clock or advanced screen content"
        )
    if bars and (screen is not None or clock):
        raise ServiceValidationError("Use bars with a message or icon, or on their own")
    if screen is not None:
        return deepcopy(screen)
    if clock:
        return {"clock": {"show": True, "hexColor": color}}
    content = {"bars": [build_bar(**bar) for bar in bars]} if bars else {}
    if message is not None:
        text = {
            "textString": message,
            "hexColor": color,
            "scrollText": {"auto": "auto", "always": True, "off": False}[scroll],
            "bigFont": bool(large_font),
            "centerText": center,
        }
        if scroll_delay is not None:
            text["scrollTextDelay"] = scroll_delay
        if icon is None:
            text["position"] = {"x": 0, "y": 1}
        text.update(
            color_effect(gradient_end, gradient_direction, gradient_cycle_ms, rainbow)
        )
        if character_colors:
            text["characterColors"] = list(character_colors)
        content["text"] = text
    if content or icon is not None:
        return content
    raise ServiceValidationError(
        "Enter a message, add bars, choose an icon or clock, or provide advanced content"
    )
