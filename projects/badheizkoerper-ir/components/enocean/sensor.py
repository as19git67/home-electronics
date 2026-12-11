import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    DEVICE_CLASS_TEMPERATURE,
    STATE_CLASS_MEASUREMENT,
    UNIT_CELSIUS,
)

from . import ENOCEAN_DEVICE_SCHEMA, EnOceanListener, enocean_ns, register_enocean_device

DEPENDENCIES = ["enocean"]

CONF_EEP = "eep"

EnOceanTemperatureSensor = enocean_ns.class_(
    "EnOceanTemperatureSensor", sensor.Sensor, cg.Component, EnOceanListener
)


def temperature_eep(value):
    """EEP A5-02-01 bis A5-02-0B (40 K Messbereich, 8 Bit), z. B. "A5-02-05"."""
    text = cv.string_strict(value).upper().replace("-", "").replace(":", "")
    if len(text) != 6 or not text.startswith("A502"):
        raise cv.Invalid("eep muss A5-02-01 bis A5-02-0B sein, z. B. A5-02-05")
    try:
        eep_type = int(text[4:], 16)
    except ValueError as err:
        raise cv.Invalid(f"eep ungültig: {value}") from err
    if not 0x01 <= eep_type <= 0x0B:
        raise cv.Invalid("eep muss A5-02-01 bis A5-02-0B sein, z. B. A5-02-05")
    return eep_type


CONFIG_SCHEMA = (
    sensor.sensor_schema(
        EnOceanTemperatureSensor,
        unit_of_measurement=UNIT_CELSIUS,
        accuracy_decimals=1,
        device_class=DEVICE_CLASS_TEMPERATURE,
        state_class=STATE_CLASS_MEASUREMENT,
    )
    .extend(ENOCEAN_DEVICE_SCHEMA)
    .extend({cv.Optional(CONF_EEP, default="A5-02-05"): temperature_eep})
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    cg.add(var.set_eep_type(config[CONF_EEP]))
    await register_enocean_device(var, config)
