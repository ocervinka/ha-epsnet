
from ..models import MathFormula, ModuleChannel, ModuleItem, RuntimeModelInfo, value_item

MODEL_INFO = RuntimeModelInfo(
    unit_code=0x0D31,
    manufacturer="Teco",
    model="C-RC-0011R",
    type_key="generic_room_controller",
    subsystem="room_controls",
    description="Wall room controller: temperature, humidity, external temperature, buttons",
    # Inputs: buttons, then (if enabled in the program) the internal thermometer with
    # humidity and the external thermometer; internal display data follows.
    inputs=(
        # The buttons byte holds the number of the button held, counted from the
        # left (1 to 5) in its lowest three bits; bit 4 is set while one is held.
        # Tried on a real controller: each of the five buttons pressed in turn.
        ModuleItem(
            tuple(
                ModuleChannel(key=f"button_{i}", label=f"Button {i}", role="button", code=i)
                for i in range(1, 6)
            ),
            byte_value=True,
        ),
        value_item("temperature", "Temperature", "temperature", MathFormula.DIV_10, optional=True),
        value_item("humidity", "Humidity", "humidity", optional=True, byte_value=True),
        # starts disabled: most controllers have no external sensor connected
        value_item(
            "external_temperature", "External temperature", "temperature", MathFormula.DIV_10,
            optional=True, enabled_by_default=False,
        ),
    ),
    # outputs are the display contents the program writes: not described
    extra_items_ignored=True,
    # what a written button value does depends on the PLC program: no press entity
    buttons_pressable=False,
)
