# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Publishing the configuration a node loaded
(:class:`home.configuration.published.Published`) in Redis: the JSON
under ``config:<node>``, and its revision on the channel of the same name,
for whoever wants to know it changed.
"""

import asyncio
import datetime
import functools
import logging
from pathlib import Path
from typing import Any, Callable

import redis.asyncio as aioredis

from home.configuration.configuration import Configuration
from home.configuration.published import Published


async def publish(client: Any, published: Published) -> None:
    """
    Write the configuration under its key and announce its revision.

    :param client: a Redis client (``redis.asyncio.Redis``)
    """
    await client.set(published.key, published.to_json())
    await client.publish(published.key, published.revision)


async def publish_at_startup(
    host: str, port: int, published: Callable[[], Published]
) -> bool:
    """
    Publish the configuration a node just loaded, on its own connection.

    The record is made in a worker thread: exploring the contracts of the
    appliance types takes seconds, and the node doesn't wait for it, so
    run this as a task. Redis not answering is logged and doesn't stop
    the node: it runs its configuration either way.

    :param published: makes the record to publish
    :return: whether it was published
    """
    logger = logging.getLogger(__name__)
    record = await asyncio.to_thread(published)
    client = aioredis.Redis(host=host, port=port, decode_responses=True)
    try:
        await publish(client, record)
    except (aioredis.RedisError, OSError) as error:
        logger.error(
            "could not publish the configuration of {} (revision {}) in"
            " Redis at {}:{}: {}".format(
                record.node, record.revision[:12], host, port, error
            )
        )
        return False
    finally:
        await client.aclose()
    logger.info(
        "published the configuration of {} under {}, revision {}".format(
            record.node, record.key, record.revision[:12]
        )
    )
    return True


def start_publishing(
    loop: asyncio.AbstractEventLoop,
    host: str,
    port: int,
    configuration: Configuration,
    root: Path,
    node: str,
) -> "asyncio.Task[bool]":
    """
    Start publishing, as a task of the node's loop, the configuration it
    loaded now: the node goes on starting meanwhile. Keep the task.

    :param configuration: what the node loaded
    :param root: the directory it loaded it from
    :param node: the node's name (``my_node_name``)
    """
    return loop.create_task(
        publish_at_startup(
            host,
            port,
            functools.partial(
                Published.of,
                configuration,
                root,
                node,
                datetime.datetime.now(datetime.timezone.utc),
            ),
        ),
        name="publish configuration",
    )
