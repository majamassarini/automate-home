# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home import event
from home.scheduler.trigger.crawler.osmer_fvg.will_rain.on import (
    Trigger as Parent,
)


class Trigger(Parent):
    """
    Every day at 14:00, reads the weather forecast of `OSMER FVG
    <https://www.meteo.fvg.it>`_ at ``url`` for ``zone`` (from 1, the whole
    region, to 14) and, when the probability of rain is no more than
    ``probability`` per cent, delivers ``notify more events``, then
    ``rain.forecast.Event.Off``. A sprinkler can skip a day that rain will
    water anyway.

    Example::

        kind: schedule
        name: "rain not expected"
        type: crawler.osmer_fvg.will_rain.off
        for performers: ["sprinkler commands"]
        notify more events: []
        url: "https://dev.meteo.fvg.it/xml/previsioni/"
        zone: 7
        probability: 60
    """

    EVENT = event.rain.forecast.Event.Off

    def is_triggered(self):
        """
        >>> import home
        >>> import unittest.mock
        >>> from xml.etree import ElementTree
        >>> crawler = home.scheduler.trigger.crawler.osmer_fvg.will_rain.off.Trigger("forecast",
        ...                                                            [],
        ...                                                            "https://dev.meteo.fvg.it/xml/previsioni/")
        >>> xml = crawler.unescape(crawler.EXAMPLE)
        >>> crawler.open = lambda url: ElementTree.fromstring(xml)
        >>> crawler.is_triggered()
        True
        """
        return not super(Trigger, self).is_triggered()
