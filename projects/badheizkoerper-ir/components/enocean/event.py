import esphome.codegen as cg
from esphome.components import event
import esphome.config_validation as cv

from . import ENOCEAN_DEVICE_SCHEMA, EnOceanListener, enocean_ns, register_enocean_device

DEPENDENCIES = ["enocean"]

EnOceanRockerEvent = enocean_ns.class_(
    "EnOceanRockerEvent", event.Event, cg.Component, EnOceanListener
)

# Muss zu PRESS_EVENTS in enocean_event.cpp passen
EVENT_TYPES = ["press_a0", "press_a1", "press_b0", "press_b1", "release"]

CONFIG_SCHEMA = (
    event.event_schema(EnOceanRockerEvent, device_class="button")
    .extend(ENOCEAN_DEVICE_SCHEMA)
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await event.new_event(config, event_types=EVENT_TYPES)
    await cg.register_component(var, config)
    await register_enocean_device(var, config)
