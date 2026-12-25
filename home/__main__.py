#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import logging
import asyncio
import logging.config
import sys
from pathlib import Path

import requests.exceptions

import home
import home.redis.configuration
import home.redis.history
import home.redis.pending
import home.redis.records
import redis.asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler

sys.path.append("..")

if __name__ == "__main__":
    options, _ = home.options.parser().parse_args()
    if options.configuration_file:
        options = home.configs.parse(vars(options), options.configuration_file)

    knx_logging_level = "INFO"
    if options.knx_usbhid or options.knxnet_ip:
        if options.knx_usbhid:
            knx_logging_level = options.knx_usbhid_logging_level
        else:
            knx_logging_level = options.knxnet_ip_logging_level
    configuration = home.logger.default_logging_configuration(
        options.logging_dir,
        logging_level=options.logging_level,
        knx_logging_level=knx_logging_level,
        lifx_logging_level=options.lifx_logging_level,
        sonos_logging_level=options.sonos_logging_level,
        somfy_sdn_logging_level=options.somfy_sdn_logging_level,
        home_assistant_logging_level=options.home_assistant_logging_level,
    )
    logging.config.dictConfig(configuration)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    if options.knx_usbhid or options.knxnet_ip:
        import knx_plugin
    if options.lifx:
        import lifx_plugin
    if options.sonos:
        import soco_plugin
    if options.somfy_sdn:
        import somfy_sdn_plugin
    if options.home_assistant:
        import home_assistant_plugin

    my_home = home.builder.my_home.Yaml(options.project_dir)
    redis_gateway = home.redis.Gateway(
        options.redis_host,
        options.redis_port,
        home.redis.gateway.serialization.Encoder,
        home.redis.gateway.serialization.Decoder().run,
        my_home.appliances,
        my_home.performers,
        home.redis.gateway.client.storage.Connection,
        home.redis.gateway.client.pubsub.Connection,
        options.my_node_name,
        options.other_nodes_names,
    )
    # what this node loaded, for homectl status and diff; keep the task
    publishing = home.redis.configuration.start_publishing(
        loop,
        options.redis_host,
        int(options.redis_port),
        my_home.configuration,
        Path(options.project_dir),
        options.my_node_name,
    )
    # what the brain delivers, and why: for the web UI (homino#201)
    records_kept = home.redis.records.Records(
        redis.asyncio.Redis(
            host=options.redis_host,
            port=int(options.redis_port),
            decode_responses=True,
        ),
        float(options.records_days) * 86400,
    )
    # the appliances' history, kept as long as the records (homino#202)
    history = home.redis.history.History(
        redis.asyncio.Redis(
            host=options.redis_host,
            port=int(options.redis_port),
            decode_responses=True,
        ),
        [
            home.redis.gateway.client.appliance.key_of(appliance.name)
            for collection in my_home.appliances.values()
            for appliance in collection
        ],
        float(options.records_days) * 86400,
        3600.0,
    )
    keeping_history = loop.create_task(history.run(), name="history")
    process = home.Process(my_home, redis_gateway, records_kept)
    if options.knx_usbhid or options.knxnet_ip:
        if options.knx_usbhid:
            gateway = knx_plugin.gateway.usbhid.Gateway(
                knx_plugin.client.usbhid.Client,
                options.knx_usbhid_daemon_host,
                int(options.knx_usbhid_daemon_port),
            )
        else:
            gateway = knx_plugin.gateway.knxnet_ip.Gateway(
                knx_plugin.client.knxnet_ip.Client,
                options.knxnet_ip_server_host,
                int(options.knxnet_ip_server_port),
                options.knxnet_ip_client_host,
                int(options.knxnet_ip_client_port),
                options.knxnet_ip_nat_client_host,
                int(options.knxnet_ip_nat_client_port),
            )
        gateway.associate_commands(
            my_home.commands_by(knx_plugin.Description.PROTOCOL)
        )
        gateway.associate_triggers(
            my_home.triggers_by(knx_plugin.Description.PROTOCOL)
        )
        process.add(gateway)
    if options.lifx:
        gateway = lifx_plugin.Gateway(lifx_plugin.Client)
        gateway.associate_commands(
            my_home.commands_by(lifx_plugin.Description.PROTOCOL)
        )
        gateway.associate_triggers(
            my_home.triggers_by(lifx_plugin.Description.PROTOCOL)
        )
        process.add(gateway)
    if options.sonos:
        gateway = soco_plugin.Gateway()
        try:
            loop.run_until_complete(
                gateway.associate_commands(
                    my_home.commands_by(soco_plugin.Description.PROTOCOL)
                )
            )
        except requests.exceptions.ConnectTimeout as e:
            logging.getLogger(__name__).error(e)
        loop.run_until_complete(
            gateway.associate_triggers(
                my_home.triggers_by(soco_plugin.Description.PROTOCOL)
            )
        )
        process.add(gateway)
    if options.somfy_sdn:
        gateway = somfy_sdn_plugin.Gateway(options.somfy_sdn_device)
        loop.run_until_complete(
            gateway.associate_commands(
                my_home.commands_by(somfy_sdn_plugin.Description.PROTOCOL)
            )
        )
        loop.run_until_complete(
            gateway.associate_triggers(
                my_home.triggers_by(somfy_sdn_plugin.Description.PROTOCOL)
            )
        )
        process.add(gateway)
    if options.home_assistant:
        gateway = home_assistant_plugin.Gateway(
            options.home_assistant_token,
            options.home_assistant_host,
            options.home_assistant_port,
        )
        gateway.associate_commands(
            my_home.commands_by(home_assistant_plugin.Description.PROTOCOL)
        )
        gateway.associate_triggers(
            my_home.triggers_by(home_assistant_plugin.Description.PROTOCOL)
        )
        process.add(gateway)

    scheduler = AsyncIOScheduler()
    my_home.schedule(scheduler, process.schedule)
    # what this node has pending, for the web UI (homino#203)
    pending = home.redis.pending.Publisher(
        redis.asyncio.Redis(
            host=options.redis_host,
            port=int(options.redis_port),
            decode_responses=True,
        ),
        options.my_node_name,
        scheduler,
        process.deliveries,
        process.changes,
        home.redis.pending.Horizon(24.0, 24, 600.0),
    )
    publishing_pending = loop.create_task(pending.run(), name="pending")
    process.run(scheduler)
