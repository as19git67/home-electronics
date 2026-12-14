"""EnOcean-Empfang über ein TCM 310 (ESP3-Protokoll, 57600 Baud).

Unterstützt Wippschalter F6-02-xx und Fenstergriffe F6-10-00 (RPS),
Fensterkontakte D5-00-01 (1BS) und Temperaturfühler A5-02-01..0B (4BS).
Geräte werden über ihre Sender-ID unter binary_sensor, event, sensor bzw.
text_sensor angelegt.
"""

import esphome.codegen as cg
from esphome.components import uart
import esphome.config_validation as cv
from esphome.const import CONF_ID

CODEOWNERS = []
DEPENDENCIES = ["uart"]
MULTI_CONF = False

CONF_ENOCEAN_ID = "enocean_id"
CONF_SENDER_ID = "sender_id"

enocean_ns = cg.esphome_ns.namespace("enocean")
EnOceanComponent = enocean_ns.class_("EnOceanComponent", cg.Component, uart.UARTDevice)
EnOceanListener = enocean_ns.class_("EnOceanListener")


def sender_id(value):
    """Sender-ID als Zahl (0x0581A3F2) oder Text wie "05:81:A3:F2" / "0581A3F2"."""
    if isinstance(value, str):
        text = value.replace(":", "").replace("-", "").replace(" ", "")
        if text.lower().startswith("0x"):
            text = text[2:]
        if len(text) != 8:
            raise cv.Invalid("Sender-ID muss 4 Byte (8 Hex-Ziffern) lang sein")
        try:
            value = int(text, 16)
        except ValueError as err:
            raise cv.Invalid(f"Sender-ID ist keine Hex-Zahl: {value}") from err
    return cv.hex_uint32_t(value)


CONFIG_SCHEMA = (
    cv.Schema({cv.GenerateID(): cv.declare_id(EnOceanComponent)})
    .extend(cv.COMPONENT_SCHEMA)
    .extend(uart.UART_DEVICE_SCHEMA)
)

FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "enocean", baud_rate=57600, require_tx=True, require_rx=True
)

ENOCEAN_DEVICE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ENOCEAN_ID): cv.use_id(EnOceanComponent),
        cv.Required(CONF_SENDER_ID): sender_id,
    }
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)


async def register_enocean_device(var, config):
    hub = await cg.get_variable(config[CONF_ENOCEAN_ID])
    cg.add(var.set_sender_id(config[CONF_SENDER_ID]))
    cg.add(hub.register_listener(var))
