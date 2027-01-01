# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from abc import abstractmethod
from typing import Any, ClassVar, Optional, Tuple, Iterable, Callable

import home


def get_event_value(obj):
    return obj.value


def lookup(
    event: type, events: Iterable[Tuple[type, home.event.Event]]
) -> Optional[Any]:
    for klass, obj in events:
        if klass == event:
            return klass
    return None


def lookup_value(
    event: type,
    events: Iterable[Tuple[type, home.event.Event]],
    fun: Callable = None,
) -> Optional[Any]:
    if not fun:
        fun = get_event_value
    for klass, obj in events:
        if klass == event:
            if obj:
                return fun(obj)
    return None


class IsOn:

    VALUE: ClassVar[str] = "On"

    @property
    def is_on(self) -> bool:
        return True


class IsOff:

    VALUE: ClassVar[str] = "Off"

    @property
    def is_on(self) -> bool:
        return False


class IsAlarmed:

    VALUE: ClassVar[str] = "Alarmed"

    @property
    def is_alarmed(self) -> bool:
        return True

    @abstractmethod
    def toggle(self) -> None: ...


class IsNotAlarmed:
    @property
    def is_alarmed(self) -> bool:
        return False


class IsShowing:

    VALUE: ClassVar[str] = "Show"

    @property
    def is_showing(self) -> bool:
        return True


class IsNotShowing:
    @property
    def is_showing(self) -> bool:
        return False


class IsOpened:
    @property
    def is_opened(self) -> bool:
        return True


class IsClosed:
    @property
    def is_opened(self) -> bool:
        return False


class IsTriggered:

    VALUE: ClassVar[str] = "Triggered"

    @property
    def is_triggered(self) -> bool:
        return True


class IsNotTriggered:
    @property
    def is_triggered(self) -> bool:
        return False


class IsKeeping:

    VALUE: ClassVar[str] = "Keeping"

    @property
    def is_keeping(self) -> bool:
        return True


class IsNotKeeping:
    @property
    def is_keeping(self) -> bool:
        return False


class IsDetachable:

    VALUE: ClassVar[str] = "Detachable"

    @property
    def is_detachable(self) -> bool:
        return True


class IsNotDetachable:
    @property
    def is_detachable(self) -> bool:
        return False


class IsCircadianRhythm:

    VALUE: ClassVar[str] = "Circadian Rhythm"

    @property
    def is_circadian_rhythm(self) -> bool:
        return True


class IsNotCircadianRhythm:
    @property
    def is_circadian_rhythm(self) -> bool:
        return False


class IsLuxBalancing:

    VALUE: ClassVar[str] = "Lux Balancing"

    @property
    def is_lux_balancing(self) -> bool:
        return True


class IsNotLuxBalancing:
    @property
    def is_lux_balancing(self) -> bool:
        return False


class IsFading:
    @property
    def is_fading(self) -> bool:
        return True


class IsNotFading:
    @property
    def is_fading(self) -> bool:
        return False


class Brightness:
    @property
    def brightness(self) -> int:
        return lookup_value(self.BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]

    @brightness.setter
    def brightness(self, value: int):
        event = lookup(self.BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Hue:
    @property
    def hue(self) -> int:
        return lookup_value(self.HUE_EVENT, self._events.items())  # type: ignore[attr-defined]

    @hue.setter
    def hue(self, value: int):
        event = lookup(self.HUE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Saturation:
    @property
    def saturation(self) -> int:
        return lookup_value(self.SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]

    @saturation.setter
    def saturation(self, value: int):
        event = lookup(self.SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Temperature:
    @property
    def temperature(self) -> float:
        return lookup_value(self.TEMPERATURE_EVENT, self._events.items())  # type: ignore[attr-defined]

    @temperature.setter
    def temperature(self, value: float):
        event = lookup(self.TEMPERATURE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Cycles:
    @property
    def cycles(self) -> int:
        return lookup_value(self.CYCLES_EVENT, self._events.items())  # type: ignore[attr-defined]

    @cycles.setter
    def cycles(self, value: int):
        event = lookup(self.CYCLES_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Period:
    @property
    def period(self) -> int:
        return lookup_value(self.PERIOD_EVENT, self._events.items())  # type: ignore[attr-defined]

    @period.setter
    def period(self, value: int):
        event = lookup(self.PERIOD_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class StartingBrightness:
    @property
    def starting_brightness(self) -> int:
        return lookup_value(self.STARTING_BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]

    @starting_brightness.setter
    def starting_brightness(self, value: int):
        event = lookup(self.STARTING_BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class StartingHue:
    @property
    def starting_hue(self) -> int:
        return lookup_value(self.STARTING_HUE_EVENT, self._events.items())  # type: ignore[attr-defined]

    @starting_hue.setter
    def starting_hue(self, value: int):
        event = lookup(self.STARTING_HUE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class StartingSaturation:
    @property
    def starting_saturation(self) -> int:
        return lookup_value(self.STARTING_SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]

    @starting_saturation.setter
    def starting_saturation(self, value: int):
        event = lookup(self.STARTING_SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class EndingBrightness:
    @property
    def ending_brightness(self) -> int:
        return lookup_value(self.ENDING_BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]

    @ending_brightness.setter
    def ending_brightness(self, value: int):
        event = lookup(self.ENDING_BRIGHTNESS_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class EndingHue:
    @property
    def ending_hue(self) -> int:
        return lookup_value(self.ENDING_HUE_EVENT, self._events.items())  # type: ignore[attr-defined]

    @ending_hue.setter
    def ending_hue(self, value: int):
        event = lookup(self.ENDING_HUE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class EndingSaturation:
    @property
    def ending_saturation(self) -> int:
        return lookup_value(self.ENDING_SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]

    @ending_saturation.setter
    def ending_saturation(self, value: int):
        event = lookup(self.ENDING_SATURATION_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Waveform:
    @property
    def waveform(self) -> str:
        return lookup_value(self.WAVEFORM_EVENT, self._events.items(), lambda obj: obj)  # type: ignore[attr-defined]


class Volume:
    @property
    def volume(self) -> int:
        return lookup_value(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]

    @volume.setter
    def volume(self, value: int):
        event = lookup(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class ScaledVolume:
    """
    The volume played is a percentage (VOLUME_SCALE_EVENT) of the stored
    volume (VOLUME_EVENT), so the volume can be faded without losing the
    stored value: setting the scale back to 100 restores it.

    The setter receives the volume reported by the device. A report equal to
    the played volume is the echo of our own command and changes nothing,
    otherwise rounding would drift the stored volume (10 * 75% = 8 played,
    8 / 75% = 11 stored). A different report is a user's change: the stored
    volume is rescaled so that the played volume matches it.

    >>> import home
    >>> event = home.appliance.sound.player.event
    >>> State = home.appliance.sound.player.state.off.State
    >>> state = State()
    >>> for e in State.DEFAULTS:
    ...     state = state.next(e)
    >>> state = state.next(event.forced.Event.On)
    >>> state.compute()
    'Sleepy Forced On'
    >>> state.volume
    10
    >>> state = state.next(event.volume_scale.Event(75))
    >>> state.volume
    8
    >>> state.volume = 8
    >>> state.volume
    8
    >>> state = state.next(event.volume_scale.Event(100))
    >>> state.volume
    10
    >>> state = state.next(event.volume_scale.Event(50))
    >>> state.volume = 6
    >>> state.volume
    6
    >>> state = state.next(event.volume_scale.Event(100))
    >>> state.volume
    12
    """

    @property
    def volume(self) -> int:
        volume = lookup_value(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        scale = lookup_value(self.VOLUME_SCALE_EVENT, self._events.items())  # type: ignore[attr-defined]
        if scale is None:
            return volume
        return round(volume * scale / 100)

    @volume.setter
    def volume(self, value: int):
        if value == self.volume:
            return
        scale = lookup_value(self.VOLUME_SCALE_EVENT, self._events.items())  # type: ignore[attr-defined]
        if scale:
            value = min(100, round(value * 100 / scale))
        event = lookup(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class InterpolatedVolume:
    """
    The volume played moves from a starting volume (STARTING_VOLUME_EVENT) to
    the stored volume (VOLUME_EVENT) as a percentage (VOLUME_SCALE_EVENT)
    goes from 0 to 100, so a state can ramp between two volumes the user
    already set without values of its own.

    The setter receives the volume reported by the device. A report equal to
    the played volume is the echo of our own command and changes nothing. A
    different report is a user's change: it becomes the stored volume and
    the ramp ends (the percentage goes to 100), so the next step doesn't
    undo it.

    >>> import home
    >>> event = home.appliance.sound.player.event
    >>> State = home.appliance.sound.player.state.greeting.State
    >>> state = State([event.fade_in.volume.Event(15), event.volume.Event(35)])
    >>> state = state.next(event.fade_in.volume_scale.Event(0))
    >>> state.volume
    15
    >>> state = state.next(event.fade_in.volume_scale.Event(50))
    >>> state.volume
    25
    >>> state = state.next(event.fade_in.volume_scale.Event(100))
    >>> state.volume
    35
    >>> state = state.next(event.fade_in.volume_scale.Event(50))
    >>> state.volume = 25
    >>> state.volume
    25
    >>> state.volume = 20
    >>> state.volume
    20
    >>> state = state.next(event.fade_in.volume_scale.Event(50))
    >>> state.volume
    18
    """

    @property
    def volume(self) -> int:
        start = lookup_value(self.STARTING_VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        end = lookup_value(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        scale = lookup_value(self.VOLUME_SCALE_EVENT, self._events.items())  # type: ignore[attr-defined]
        if start is None or scale is None:
            return end
        return round(start + (end - start) * scale / 100)

    @volume.setter
    def volume(self, value: int):
        if value == self.volume:
            return
        volume = lookup(self.VOLUME_EVENT, self._events.items())  # type: ignore[attr-defined]
        scale = lookup(self.VOLUME_SCALE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(volume(value))  # type: ignore[attr-defined]
        self.update_by(scale(100))  # type: ignore[attr-defined]


class Setpoint:
    @property
    def setpoint(self) -> float:
        return lookup_value(self.SETPOINT_EVENT, self._events.items())  # type: ignore[attr-defined]

    @setpoint.setter
    def setpoint(self, value: float):
        event = lookup(self.SETPOINT_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Playlist:
    @property
    def playlist(self) -> str:
        return lookup_value(self.PLAYLIST_EVENT, self._events.items())  # type: ignore[attr-defined]

    @playlist.setter
    def playlist(self, value: str):
        event = lookup(self.PLAYLIST_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Shuffle:
    """
    Whether the current state plays its playlist in random order, read
    from the state's SHUFFLE_EVENT: a sound player can shuffle in one state
    and play in order in another.

    >>> import home
    >>> player = home.appliance.sound.player
    >>> state = player.state.off.State()
    >>> for default in state.DEFAULTS:
    ...     state = state.next(default)
    >>> state = state.next(player.event.forced.Event.On)
    >>> state.VALUE, state.shuffle
    ('Sleepy Forced On', False)
    >>> state = state.next(player.event.forced.Event.CircadianRhythm)
    >>> state.VALUE, state.shuffle
    ('Forced Circadian Rhythm', True)
    >>> state.shuffle = False
    >>> state.shuffle
    False
    """

    @property
    def shuffle(self) -> bool:
        return lookup_value(self.SHUFFLE_EVENT, self._events.items()) == "On"  # type: ignore[attr-defined]

    @shuffle.setter
    def shuffle(self, value: bool):
        event = lookup(self.SHUFFLE_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event.On if value else event.Off)  # type: ignore[attr-defined]


class Repeat:
    """
    What is played again once the playlist ends: "Off", "All" (the whole
    playlist) or "One" (the same track), read from REPEAT_EVENT.

    >>> import home
    >>> player = home.appliance.sound.player
    >>> state = player.state.off.State()
    >>> for default in state.DEFAULTS:
    ...     state = state.next(default)
    >>> state.repeat
    'All'
    >>> state.repeat = "One"
    >>> state.repeat
    'One'
    """

    @property
    def repeat(self) -> str:
        return lookup_value(self.REPEAT_EVENT, self._events.items())  # type: ignore[attr-defined]

    @repeat.setter
    def repeat(self, value: str):
        event = lookup(self.REPEAT_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Effect:
    """
    The name of the effect the device plays, read from the state's
    EFFECT_EVENT.

    >>> import home
    >>> christmas = home.appliance.socket.presence.christmas.effect
    >>> state = christmas.state.on.State()
    >>> for default in state.DEFAULTS:
    ...     state = state.next(default)
    >>> state.effect
    'clear'
    >>> state.effect = "Twinkle"
    >>> state.effect
    'Twinkle'
    """

    @property
    def effect(self) -> str:
        return lookup_value(self.EFFECT_EVENT, self._events.items())  # type: ignore[attr-defined]

    @effect.setter
    def effect(self, value: str):
        event = lookup(self.EFFECT_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Duration:
    @property
    def duration(self) -> int:
        return lookup_value(self.DURATION_EVENT, self._events.items())  # type: ignore[attr-defined]

    @duration.setter
    def duration(self, value: int):
        event = lookup(self.DURATION_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class Position:
    @property
    def position(self) -> int:
        return lookup_value(self.POSITION_EVENT, self._events.items())  # type: ignore[attr-defined]

    @position.setter
    def position(self, value: int):
        event = lookup(self.POSITION_EVENT, self._events.items())  # type: ignore[attr-defined]
        self.update_by(event(value))  # type: ignore[attr-defined]


class IsStopped:

    VALUE: ClassVar[str] = "Stopped"

    @property
    def is_stopped(self) -> bool:
        return True


class IsNotStopped:
    @property
    def is_stopped(self) -> bool:
        return False
