# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    import home

from home.scheduler.delivery import Action, Delivery, When
from home.scheduler.trigger.state.entering import Trigger as Parent


class Trigger(Parent):
    """
    Delivers ``and notify new events`` to ``to performers`` when the
    appliance of the performers it is scheduled for enters the state
    ``when appliance state became``. Those performers' own appliance gets
    nothing: it is only watched. Here a scene switches a light on, whether
    its button or the web UI triggered it.

    Example::

        kind: schedule
        name: "watch tv switches the lamp on"
        type: state.entering.to
        for performers: ["watch tv button"]
        when appliance state became: "Triggered"
        and notify new events:
          - !home.appliance.light.event.forced.Event.On
        to performers: "lamp commands"

    >>> import home
    >>> untriggered = home.appliance.sensor.scene.state.untriggered.State()
    >>> triggered = home.appliance.sensor.scene.state.triggered.State()
    >>> lamp_on = Trigger("lamp on", [home.appliance.light.event.forced.Event.On],
    ...                   "Triggered", ["lamp commands"])
    >>> lamp_on.is_triggered(untriggered, triggered)
    True
    >>> lamp_on.recipients("watch tv button")
    ['lamp commands']
    >>> [(d.when.name, d.state, d.to) for d in lamp_on.deliveries()]
    [('ANOTHER_ENTERING', 'Triggered', ['lamp commands'])]
    """

    def __init__(
        self,
        name: str,
        events: List[home.Event],
        state: str,
        to_performers: List[home.Performer],
    ):
        """
        :param name: human-readable trigger name used in log messages
        :param events: events to deliver to to_performers
        :param state: the :py:attr:`State.VALUE` the watched appliance
            enters
        :param to_performers: the performers the events go to
        """
        super(Trigger, self).__init__(name, events, state)
        self._to_performers = to_performers

    def recipients(self, performer: home.Performer) -> List[home.Performer]:
        """
        Its ``to performers``, whichever performer's appliance changed.

        >>> Trigger("t", [], "Triggered", ["lamp commands"]).recipients("button")
        ['lamp commands']

        :param performer: a performer it is scheduled for
        """
        return list(self._to_performers)

    def deliveries(self) -> List[Delivery]:
        """
        Its events, to its ``to performers``, when the watched appliance
        enters its state.

        >>> Trigger("t", [], "Triggered", ["lamp"]).deliveries()[0].when.value
        'when the appliance it watches enters the state'
        """
        return [
            Delivery(
                tuple(self._events),
                When.ANOTHER_ENTERING,
                Action.NOTIFY,
                state=self._state,
                to=self._to_performers,
            )
        ]

    def __str__(self):
        s = ", to performers: %s" % [
            getattr(p, "name", p) for p in self._to_performers
        ]
        return super(Trigger, self).__str__() + s
