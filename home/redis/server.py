# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The Redis server the nodes share, and how to reach it: its address and its
password (homino#211). Every Redis client of a node is made here, so none
can forget the password.

The password never shows: not in :func:`repr`, not in :func:`str`, so a
log line or a traceback that prints a server can't leak it.

>>> server = Server("172.31.10.219", 6379, "s3cret")
>>> str(server)
'172.31.10.219:6379'
>>> "s3cret" in repr(server)
False
"""

import dataclasses
from typing import Optional

import redis
import redis.asyncio as aioredis


@dataclasses.dataclass(frozen=True)
class Server(object):
    """Where Redis is, and the password it asks for ("" when it asks for
    none)."""

    host: str
    port: int
    password: str = dataclasses.field(repr=False)

    def __str__(self) -> str:
        return "{}:{}".format(self.host, self.port)

    def _password(self) -> Optional[str]:
        """
        What the clients send: nothing when there's no password.

        >>> Server("localhost", 6379, "")._password() is None
        True
        >>> Server("localhost", 6379, "s3cret")._password()
        's3cret'
        """
        return self.password or None

    def client(self) -> aioredis.Redis:
        """
        An asyncio client, answering strings. It connects at its first
        command.

        >>> client = Server("localhost", 6379, "s3cret").client()
        >>> kwargs = client.connection_pool.connection_kwargs
        >>> kwargs["host"], kwargs["port"], kwargs["password"]
        ('localhost', 6379, 's3cret')
        >>> kwargs["decode_responses"]
        True
        """
        return aioredis.Redis(
            host=self.host,
            port=self.port,
            password=self._password(),
            decode_responses=True,
        )

    def client_of_many(self, connections: int) -> aioredis.Redis:
        """
        An asyncio client, answering strings, that may open up to
        connections connections at once.

        >>> client = Server("localhost", 6379, "").client_of_many(200)
        >>> client.connection_pool.max_connections
        200
        >>> client.connection_pool.connection_kwargs["password"] is None
        True
        """
        return aioredis.Redis(
            host=self.host,
            port=self.port,
            password=self._password(),
            decode_responses=True,
            max_connections=connections,
        )

    def bytes_client(self) -> aioredis.Redis:
        """
        An asyncio client answering bytes, for libraries that decode what
        they read themselves (e.g. aiohttp-session's storage).

        >>> client = Server("localhost", 6379, "s3cret").bytes_client()
        >>> kwargs = client.connection_pool.connection_kwargs
        >>> kwargs["password"], kwargs.get("decode_responses", False)
        ('s3cret', False)
        """
        return aioredis.Redis(
            host=self.host, port=self.port, password=self._password()
        )

    def blocking_client(self, timeout: float) -> redis.Redis:
        """
        A blocking client, answering strings, that gives up after timeout
        seconds, for a command line tool.

        >>> client = Server("localhost", 6379, "s3cret").blocking_client(3.0)
        >>> kwargs = client.connection_pool.connection_kwargs
        >>> kwargs["password"], kwargs["socket_timeout"]
        ('s3cret', 3.0)
        """
        return redis.Redis(
            host=self.host,
            port=self.port,
            password=self._password(),
            decode_responses=True,
            socket_connect_timeout=timeout,
            socket_timeout=timeout,
        )


def of(options) -> Server:
    """
    The server the command line options name.

    >>> from home.options import parser
    >>> (options, _) = parser().parse_args(["--redis-host", "redis"])
    >>> of(options)
    Server(host='redis', port=6379)

    The password comes from the ``REDIS_PASSWORD`` environment variable,
    unless ``--redis-password`` gives it:

    >>> import os
    >>> os.environ["REDIS_PASSWORD"] = "s3cret"
    >>> (options, _) = parser().parse_args([])
    >>> of(options).password
    's3cret'
    >>> del os.environ["REDIS_PASSWORD"]
    """
    return Server(
        options.redis_host, int(options.redis_port), options.redis_password
    )
