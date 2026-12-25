# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What the process has pending changed: a timer armed, cancelled or
fired, or a schedule delivered. Whoever publishes what is pending
(:mod:`home.redis.pending`) waits for it."""

import asyncio


class Changes(object):
    """
    A signal: raised by the process, awaited by one reader. Raising it
    again before it's read changes nothing.

    >>> import asyncio
    >>> changes = Changes()
    >>> async def example():
    ...     changes.changed()
    ...     changes.changed()
    ...     print(await changes.next(1.0))
    ...     print(await changes.next(0.01))
    >>> asyncio.run(example())
    True
    False
    """

    def __init__(self) -> None:
        self._changed = asyncio.Event()

    def changed(self) -> None:
        """What is pending changed."""
        self._changed.set()

    async def next(self, timeout: float) -> bool:
        """
        Wait for the next change, at most timeout seconds; whether there
        was one.

        :param timeout: seconds to wait
        """
        try:
            await asyncio.wait_for(self._changed.wait(), timeout)
        except asyncio.TimeoutError:
            return False
        self._changed.clear()
        return True
