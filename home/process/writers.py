# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The protocol gateways and their writers, which send the commands'
messages onto the buses."""

import asyncio
import logging
from typing import Any, List


class Writers(object):
    """
    The protocol gateways added. Sending gives the messages to each
    gateway's writer, cancelled after its ``WRITER_TIMEOUT`` seconds: a slow
    or failing gateway is logged, and doesn't stop the others.

    >>> import asyncio
    >>> class Bus:
    ...     WRITER_TIMEOUT = 1.0
    ...     async def writer(self, msgs, performer):
    ...         print("{} sends {}".format(performer.name, msgs))
    >>> class Stuck:
    ...     WRITER_TIMEOUT = 0.01
    ...     async def writer(self, msgs, performer):
    ...         await asyncio.sleep(10)
    >>> class LightCommands:  # a performer
    ...     name = "light commands"
    >>> writers = Writers()
    >>> writers.add(Stuck())
    >>> writers.add(Bus())
    >>> asyncio.run(writers.send(["on"], LightCommands()))  # Stuck is logged
    light commands sends ['on']
    """

    def __init__(self) -> None:
        self._protocols: List[Any] = []
        self._logger = logging.getLogger(__name__)

    def add(self, protocol: Any) -> None:
        """
        Add a protocol gateway.

        :param protocol: a protocol gateway with a ``writer`` coroutine
            that sends messages onto the bus, and a ``WRITER_TIMEOUT`` in
            seconds after which a ``writer`` call is cancelled
        """
        self._protocols.append(protocol)

    @property
    def protocols(self) -> List[Any]:
        """The protocol gateways added, in order."""
        return list(self._protocols)

    async def send(self, msgs: List[Any], performer: Any) -> None:
        """
        Give the messages of performer's commands to every gateway's
        writer.

        :param msgs: the protocol messages
        :param performer: the performer whose commands made them
        """
        for protocol in self._protocols:
            try:
                await asyncio.wait_for(
                    protocol.writer(msgs, performer),
                    timeout=protocol.WRITER_TIMEOUT,
                )
            except Exception as e:
                self._logger.error(
                    "Writer failed for performer %s: %s",
                    performer.name,
                    _reason(e, protocol.WRITER_TIMEOUT),
                )

    async def disconnect(self) -> None:
        """
        Disconnect every gateway.

        >>> import asyncio
        >>> class Bus:
        ...     async def disconnect(self):
        ...         print("disconnected")
        >>> writers = Writers()
        >>> writers.add(Bus())
        >>> asyncio.run(writers.disconnect())
        disconnected
        """
        for protocol in self._protocols:
            await protocol.disconnect()


def _reason(error: Exception, timeout: float) -> str:
    """
    What made a writer fail, said in words: its exception's type and
    text, or, for a writer cancelled at its timeout, how long it had.

    >>> import asyncio
    >>> _reason(asyncio.TimeoutError(), 15.0)
    'no answer within 15.0 s, the writer was cancelled'
    >>> _reason(ConnectionResetError("reset by peer"), 15.0)
    'ConnectionResetError: reset by peer'
    >>> _reason(KeyError("address"), 15.0)
    "KeyError: 'address'"
    """
    if isinstance(error, asyncio.TimeoutError):
        return "no answer within {} s, the writer was cancelled".format(
            timeout
        )
    return "{}: {}".format(type(error).__name__, error)
