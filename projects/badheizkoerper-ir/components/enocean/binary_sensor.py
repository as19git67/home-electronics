import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.const import CONF_TYPE

from . import ENOCEAN_DEVICE_SCHEMA, EnOceanListener, enocean_ns, register_enocean_device

DEPENDENCIES = ["enocean"]

CONF_BUTTON = "button"

EnOceanBinarySensor = enocean_ns.class_(
    "EnOceanBinarySensor", binary_sensor.BinarySensor, cg.Component, EnOceanListener
)
BinarySensorType = enocean_ns.enum("BinarySensorType")
TYPES = {
    "contact": BinarySensorType.TYPE_CONTACT,
    "rocker": BinarySensorType.TYPE_ROCKER,
    "window_handle": BinarySensorType.TYPE_WINDOW_HANDLE,
}
# Tastennummern nach EEP F6-02-01 (A1 = "AI", B1 = "BI")
BUTTONS = {"A1": 0, "A0": 1, "B1": 2, "B0": 3}


def _validate(config):
    if config[CONF_TYPE] == "rocker" and CONF_BUTTON not in config:
        raise cv.Invalid("type: rocker braucht button: A0, A1, B0 oder B1")
    if config[CONF_TYPE] != "rocker" and CONF_BUTTON in config:
        raise cv.Invalid("button gibt es nur bei type: rocker")
    return config


CONFIG_SCHEMA = cv.All(
    binary_sensor.binary_sensor_schema(EnOceanBinarySensor)
    .extend(ENOCEAN_DEVICE_SCHEMA)
    .extend(
        {
            cv.Required(CONF_TYPE): cv.enum(TYPES, lower=True),
            cv.Optional(CONF_BUTTON): cv.enum(BUTTONS, upper=True),
        }
    )
    .extend(cv.COMPONENT_SCHEMA),
    _validate,
)


async def to_code(config):
    var = await binary_sensor.new_binary_sensor(config)
    await cg.register_component(var, config)
    cg.add(var.set_type(config[CONF_TYPE]))
    if CONF_BUTTON in config:
        cg.add(var.set_button(config[CONF_BUTTON]))
    await register_enocean_device(var, config)
