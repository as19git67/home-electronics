import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from . import ENOCEAN_DEVICE_SCHEMA, EnOceanListener, enocean_ns, register_enocean_device

DEPENDENCIES = ["enocean"]

# Fenstergriff F6-10-00: Text "offen", "gekippt" oder "geschlossen"
EnOceanWindowHandleSensor = enocean_ns.class_(
    "EnOceanWindowHandleSensor", text_sensor.TextSensor, cg.Component, EnOceanListener
)

CONFIG_SCHEMA = (
    text_sensor.text_sensor_schema(EnOceanWindowHandleSensor, icon="mdi:window-closed-variant")
    .extend(ENOCEAN_DEVICE_SCHEMA)
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await text_sensor.new_text_sensor(config)
    await cg.register_component(var, config)
    await register_enocean_device(var, config)
