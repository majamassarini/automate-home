# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import doctest
import importlib
import pkgutil
import home
import home.configuration
import home.configuration.build
import home.configuration.wiring
import home.scheduler.delivery
import home.appliance.contract
import home.appliance.contract_changes
import home.configuration.lock
import home.configuration.writer
import home.cli.choices
import home.cli.create
import home.cli.explain
import home.cli.roles
import home.cli.landing
import home.cli.messages
import home.cli.prompt
import home.configuration.dumper
import home.configuration.published
import home.configuration.references
import home.cli.contract
import home.cli
import home.cli.describe
import home.cli.describe.appliance
import home.cli.describe.automate_home
import home.cli.describe.common
import home.cli.describe.resources
import home.cli.get
import home.cli.live
import home.builder.values
import home.builder.listener.brain
import home.builder.listener.resources
import home.builder.my_home
import home.redis.gateway
import home.redis.gateway.client.appliance
import home.redis.gateway.client.storage
import home.redis.history
import home.redis.memory
import home.redis.pending
import home.record
import home.pending
import home.process
import home.process.changes
import home.process.deliveries
import home.process.protocol
import home.process.recorder
import home.process.scheduler
import home.process.state
import home.process.steps
import home.process.web_ui
import home.process.writers
import home.tests.test_process_by_role
import home.redis.records
import home.redis.server
import home.cli.diff
import home.cli.kinds
import home.cli.output
import home.cli.target
import home.cli.flow
import home.explain.appliance
import home.explain.catalogue
import home.explain.schedules
import home.explain.contracts
import home.explain.events
import home.explain.flow
import home.cli.built
import home.cli.events
import home.cli.graph
import home.cli.checks
import home.cli.validate
import home.cli.duplication
import home.cli.lint


def load_tests(loader, tests, ignore):
    tests.addTests(doctest.DocTestSuite(home.configuration))
    tests.addTests(doctest.DocTestSuite(home.configuration.resource))
    tests.addTests(doctest.DocTestSuite(home.configuration.configuration))
    tests.addTests(doctest.DocTestSuite(home.configuration.loader))
    tests.addTests(doctest.DocTestSuite(home.configuration.wiring))
    tests.addTests(doctest.DocTestSuite(home.scheduler.delivery))
    tests.addTests(
        doctest.DocTestSuite(
            home.configuration.build, optionflags=doctest.ELLIPSIS
        )
    )
    tests.addTests(doctest.DocTestSuite(home.configs))
    tests.addTests(doctest.DocTestSuite(home.options))

    tests.addTests(doctest.DocTestSuite(home.appliance.socket.energy_guard))
    tests.addTests(doctest.DocTestSuite(home.appliance.socket.presence))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.socket.presence.christmas)
    )
    # the Christmas socket whose lights play an effect, and its events
    for module in (
        home.appliance.socket.presence.christmas.effect,
        home.appliance.socket.presence.christmas.effect.state,
        home.appliance.socket.presence.christmas.effect.event.effect.clear,
        home.appliance.socket.presence.christmas.effect.event.effect.fog,
        home.appliance.socket.presence.christmas.effect.event.effect.rain,
        home.appliance.socket.presence.christmas.effect.event.effect.christmas,
        home.appliance.socket.presence.christmas.effect.event.effect.new_year,
        home.appliance.socket.presence.christmas.effect.event.effect.epiphany,
        home.event.fog,
        home.event.holiday.season,
        home.redis.gateway.serialization.effect.clear,
        home.redis.gateway.serialization.effect.fog,
        home.redis.gateway.serialization.effect.rain,
        home.redis.gateway.serialization.effect.christmas,
        home.redis.gateway.serialization.effect.new_year,
        home.redis.gateway.serialization.effect.epiphany,
        home.appliance.socket.presence.christmas.state,
    ):
        tests.addTests(doctest.DocTestSuite(module))
    tests.addTests(doctest.DocTestSuite(home.appliance.light))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.event.brightness))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.event.saturation))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.event.temperature)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.event.circadian_rhythm.hue)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.light.event.circadian_rhythm.brightness
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.light.event.circadian_rhythm.saturation
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.light.event.circadian_rhythm.temperature
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.light.event.lux_balancing.brightness
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.light.event.show.starting_brightness
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.event.show.ending_brightness)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.light.presence))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.presence.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.zone))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.zone.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.zone.hue))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.zone.hue.state))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.event.alarm.brightness)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.light.event.alarm.hue))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.event.alarm.saturation)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.indoor.dimmerable)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.light.indoor.dimmerable.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.light.indoor.hue))
    tests.addTests(doctest.DocTestSuite(home.appliance.light.indoor.hue.state))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.curtain.indoor.blackout)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.curtain.indoor.blackout.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.curtain.outdoor))
    tests.addTests(doctest.DocTestSuite(home.appliance.curtain.outdoor.state))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.curtain.outdoor.bedroom)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.curtain.outdoor.bedroom.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sound.player))
    tests.addTests(doctest.DocTestSuite(home.appliance.sound.player.state))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sound.player.event.volume_scale)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.sound.player.event.fade_in.volume_scale
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.sound.player.event.fade_out.volume_scale
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sound.player.event.greeting)
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sound.player.state.greeting.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.attribute.mixin))
    tests.addTests(doctest.DocTestSuite(home.appliance.contract))
    tests.addTests(doctest.DocTestSuite(home.appliance.contract_changes))
    tests.addTests(doctest.DocTestSuite(home.configuration.lock))
    tests.addTests(doctest.DocTestSuite(home.configuration.writer))
    tests.addTests(doctest.DocTestSuite(home.cli.landing))
    tests.addTests(doctest.DocTestSuite(home.cli.create))
    tests.addTests(doctest.DocTestSuite(home.cli.explain))
    tests.addTests(doctest.DocTestSuite(home.cli.roles))
    tests.addTests(doctest.DocTestSuite(home.cli.messages))
    tests.addTests(doctest.DocTestSuite(home.cli.prompt))
    tests.addTests(doctest.DocTestSuite(home.cli.choices))
    tests.addTests(doctest.DocTestSuite(home.configuration.dumper))
    tests.addTests(doctest.DocTestSuite(home.configuration.published))
    tests.addTests(doctest.DocTestSuite(home.configuration.references))
    tests.addTests(doctest.DocTestSuite(home.cli.contract))
    tests.addTests(doctest.DocTestSuite(home.cli))
    tests.addTests(doctest.DocTestSuite(home.cli.describe))
    tests.addTests(doctest.DocTestSuite(home.cli.describe.appliance))
    tests.addTests(doctest.DocTestSuite(home.cli.describe.automate_home))
    tests.addTests(doctest.DocTestSuite(home.cli.describe.common))
    tests.addTests(doctest.DocTestSuite(home.cli.describe.resources))
    tests.addTests(doctest.DocTestSuite(home.cli.get))
    tests.addTests(doctest.DocTestSuite(home.cli.live))
    tests.addTests(doctest.DocTestSuite(home.builder.values))
    tests.addTests(doctest.DocTestSuite(home.builder.listener.brain))
    tests.addTests(doctest.DocTestSuite(home.builder.listener.resources))
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.my_home, optionflags=doctest.ELLIPSIS
        )
    )
    tests.addTests(doctest.DocTestSuite(home.redis.gateway))
    tests.addTests(doctest.DocTestSuite(home.redis.gateway.client.appliance))
    tests.addTests(doctest.DocTestSuite(home.redis.gateway.client.storage))
    tests.addTests(doctest.DocTestSuite(home.redis.history))
    tests.addTests(doctest.DocTestSuite(home.redis.memory))
    tests.addTests(doctest.DocTestSuite(home.redis.pending))
    tests.addTests(doctest.DocTestSuite(home.record))
    tests.addTests(doctest.DocTestSuite(home.pending))
    tests.addTests(doctest.DocTestSuite(home.process))
    tests.addTests(doctest.DocTestSuite(home.process.changes))
    tests.addTests(doctest.DocTestSuite(home.process.deliveries))
    tests.addTests(doctest.DocTestSuite(home.process.protocol))
    tests.addTests(doctest.DocTestSuite(home.process.recorder))
    tests.addTests(doctest.DocTestSuite(home.process.scheduler))
    tests.addTests(doctest.DocTestSuite(home.process.state))
    tests.addTests(doctest.DocTestSuite(home.process.web_ui))
    tests.addTests(doctest.DocTestSuite(home.process.steps))
    tests.addTests(doctest.DocTestSuite(home.tests.test_process_by_role))
    tests.addTests(doctest.DocTestSuite(home.process.writers))
    tests.addTests(doctest.DocTestSuite(home.redis.records))
    tests.addTests(doctest.DocTestSuite(home.redis.server))
    tests.addTests(doctest.DocTestSuite(home.cli.diff))
    tests.addTests(doctest.DocTestSuite(home.cli.kinds))
    tests.addTests(doctest.DocTestSuite(home.cli.output))
    tests.addTests(doctest.DocTestSuite(home.cli.target))
    tests.addTests(doctest.DocTestSuite(home.cli.flow))
    tests.addTests(doctest.DocTestSuite(home.explain.appliance))
    tests.addTests(doctest.DocTestSuite(home.explain.catalogue))
    tests.addTests(doctest.DocTestSuite(home.explain.schedules))
    tests.addTests(doctest.DocTestSuite(home.explain.contracts))
    tests.addTests(doctest.DocTestSuite(home.explain.events))
    tests.addTests(doctest.DocTestSuite(home.explain.flow))
    tests.addTests(doctest.DocTestSuite(home.cli.built))
    tests.addTests(doctest.DocTestSuite(home.cli.events))
    tests.addTests(doctest.DocTestSuite(home.cli.graph))
    tests.addTests(doctest.DocTestSuite(home.cli.checks))
    for check in pkgutil.iter_modules(home.cli.checks.__path__):
        module = importlib.import_module("home.cli.checks." + check.name)
        tests.addTests(doctest.DocTestSuite(module))
    tests.addTests(doctest.DocTestSuite(home.cli.validate))
    tests.addTests(doctest.DocTestSuite(home.cli.lint))
    for detector in pkgutil.iter_modules(home.cli.duplication.__path__):
        module = importlib.import_module(
            "home.cli.duplication." + detector.name
        )
        tests.addTests(doctest.DocTestSuite(module))
    tests.addTests(doctest.DocTestSuite(home.appliance.thermostat.presence))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.thermostat.presence.event.setpoint)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.appliance.thermostat.presence.event.keep.setpoint
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.appliance.thermostat.presence.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.alarm))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.alarm.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.anemometer))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sensor.anemometer.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.crepuscular))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sensor.crepuscular.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.luxmeter))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.luxmeter.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.motion))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.motion.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.powermeter))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sensor.powermeter.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.rainmeter))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.rainmeter.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.scene))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.scene.state))
    tests.addTests(doctest.DocTestSuite(home.appliance.sensor.thermometer))
    tests.addTests(
        doctest.DocTestSuite(home.appliance.sensor.thermometer.state)
    )
    tests.addTests(doctest.DocTestSuite(home.appliance.sprinkler))
    tests.addTests(doctest.DocTestSuite(home.appliance.sprinkler.state))
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.circadian_rhythm)
    )
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.sun.sunhit))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.sun.sunleft))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.sun.sunset))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.sun.sunrise))
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.sun.twilight.civil.sunrise)
    )
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.sun.twilight.civil.sunset)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.scheduler.trigger.sun.twilight.astronomical.sunrise
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.scheduler.trigger.sun.twilight.astronomical.sunset
        )
    )
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.state))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.state.delay))
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.state.entering.to)
    )
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.state.entering.delay)
    )
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol.delay))
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.protocol.delay.own_events)
    )
    tests.addTests(
        doctest.DocTestSuite(home.scheduler.trigger.protocol.delay.cancellable)
    )
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol.enum))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol.mean))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol.multi))
    tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.protocol.timer))
    # tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.crawler.osmer_fvg))
    # tests.addTests(
    #     doctest.DocTestSuite(home.scheduler.trigger.crawler.osmer_fvg.will_rain.on)
    # )
    # tests.addTests(
    #     doctest.DocTestSuite(home.scheduler.trigger.crawler.osmer_fvg.will_rain.off)
    # )

    tests.addTests(doctest.DocTestSuite(home.builder.scheduler.trigger.cron))
    tests.addTests(doctest.DocTestSuite(home.builder.scheduler.trigger.date))
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.circadian_rhythm)
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.circadian_rhythm)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.scheduler.trigger.state.entering.delay
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.state.entering.to)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.scheduler.trigger.state.entering.delay.duration
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.scheduler.trigger.state.exiting.delay
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.protocol.delay)
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.scheduler.trigger.protocol.delay.own_events
        )
    )
    tests.addTests(
        doctest.DocTestSuite(
            home.builder.scheduler.trigger.protocol.delay.cancellable
        )
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.protocol.enum)
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.protocol.multi)
    )
    tests.addTests(
        doctest.DocTestSuite(home.builder.scheduler.trigger.sun.sunhit)
    )
    # tests.addTests(
    #     doctest.DocTestSuite(
    #         home.builder.scheduler.trigger.crawler.osmer_fvg.will_rain.off
    #     )
    # )

    # tests.addTests(doctest.DocTestSuite(home.redis.gateway.client.pubsub))

    # tests.addTests(doctest.DocTestSuite(home.scheduler.trigger.date.resettable))

    return tests
