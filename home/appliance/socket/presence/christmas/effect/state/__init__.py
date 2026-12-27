# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home import event
from home.appliance.socket.presence.christmas.effect.event import effect
from home.appliance.socket.presence.christmas.state import State as Parent

FESTIVE_EFFECTS = (
    (event.holiday.season.Event.Christmas, effect.christmas.Event),
    (event.holiday.season.Event.NewYear, effect.new_year.Event),
    (event.holiday.season.Event.Epiphany, effect.epiphany.Event),
)


class State(Parent):
    """
    A Christmas socket state that also keeps the weather and the names of
    the effects its lights play.

    The effect is chosen from the events the state holds: the festive day's
    first (holiday.season Christmas, NewYear, Epiphany), then rain, then fog,
    otherwise the clear days effect.

    The weather and the effects' names have no callable: their types are in
    DEFAULTS, so every state keeps them, and they never change the state. A
    callable would also make the contract explore every weather for every
    holiday, for no transition.

    >>> import home
    >>> state = home.appliance.socket.presence.christmas.effect.state.on.State()
    >>> state = state.next(home.event.rain.Event.Gentle)
    >>> state = state.next(home.event.fog.Event.On)
    >>> state.compute(), state.effect
    ('On', 'rain')
    >>> state = state.next(home.event.holiday.season.Event.Christmas)
    >>> state.compute(), state.effect
    ('On', 'christmas')
    """

    DEFAULTS = list(Parent.DEFAULTS) + [
        event.rain.Event.No,
        event.fog.Event.Off,
        effect.clear.Event("clear"),
        effect.fog.Event("fog"),
        effect.rain.Event("rain"),
        effect.christmas.Event("christmas"),
        effect.new_year.Event("new year"),
        effect.epiphany.Event("epiphany"),
    ]

    @property
    def EFFECT_EVENT(self):
        """
        The event holding the name of the effect to play now.

        >>> import home
        >>> state = home.appliance.socket.presence.christmas.effect.state.off.State()
        >>> state.EFFECT_EVENT.__name__, state.EFFECT_EVENT.__module__.split(".")[-1]
        ('Event', 'clear')
        >>> state = state.next(home.event.fog.Event.On)
        >>> state.EFFECT_EVENT.__module__.split(".")[-1]
        'fog'
        >>> state = state.next(home.event.rain.Event.Mist)
        >>> state.EFFECT_EVENT.__module__.split(".")[-1]
        'rain'
        >>> state = state.next(home.event.holiday.season.Event.Epiphany)
        >>> state.EFFECT_EVENT.__module__.split(".")[-1]
        'epiphany'
        """
        for festive, festive_effect in FESTIVE_EFFECTS:
            if festive in self:
                return festive_effect
        if event.rain.Event.No not in self:
            return effect.rain.Event
        if event.fog.Event.On in self:
            return effect.fog.Event
        return effect.clear.Event


from home.appliance.socket.presence.christmas.effect.state import on
from home.appliance.socket.presence.christmas.effect.state import off
from home.appliance.socket.presence.christmas.effect.state import forced
