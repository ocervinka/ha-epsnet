"""A synthetic PLC: a variable map and a module scan (no program layout)."""

from __future__ import annotations

from custom_components.epsnet.models import (
    RuntimeCibGroup,
    RuntimeDiscoveredDevice,
    RuntimeInventory,
)
from custom_components.epsnet.runtime_registry import lookup_runtime_model_info

EXACT_MODEL_FIXTURE = """
INPUT_stairs_inputs_panel_PIR_stairs_01fl X B 5 .0 BOOL PUB_INOUT
INPUT_stairs_inputs_panel_PIR_stairs_02fl X B 5 .1 BOOL PUB_INOUT
INPUT_stairs_inputs_panel_door_front X B 5 .2 BOOL PUB_INOUT
INPUT_stairs_inputs_panel_window_back X B 5 .3 BOOL PUB_INOUT
SW_room_b_panel_button_scene_a X B 41 .0 BOOL PUB_INOUT
SW_room_b_panel_button_scene_b X B 41 .1 BOOL PUB_INOUT
SW_room_b_panel_button_scene_c X B 41 .2 BOOL PUB_INOUT
SW_room_b_panel_button_scene_d X B 41 .3 BOOL PUB_INOUT
state_SW_room_b_panel_led_scene_a Y B 10 .0 BOOL PUB_OUT
SW_room_b_panel_led_scene_a_ON R B 19836 .0 BOOL PUB_INOUT
SW_room_b_panel_led_scene_a_OFF R B 19836 .1 BOOL PUB_INOUT
SW_room_b_panel_led_scene_a_TRIG R B 19836 .2 BOOL PUB_INOUT
SW_room_b_panel_led_scene_a R B 19846 .0 BOOL PUB_INOUT
state_SW_room_b_panel_led_scene_b Y B 10 .1 BOOL PUB_OUT
SW_room_b_panel_led_scene_b_ON R B 19864 .0 BOOL PUB_INOUT
SW_room_b_panel_led_scene_b_OFF R B 19864 .1 BOOL PUB_INOUT
SW_room_b_panel_led_scene_b_TRIG R B 19864 .2 BOOL PUB_INOUT
SW_room_b_panel_led_scene_b R B 19874 .0 BOOL PUB_INOUT
state_SW_room_b_panel_led_scene_c Y B 10 .2 BOOL PUB_OUT
SW_room_b_panel_led_scene_c_ON R B 19892 .0 BOOL PUB_INOUT
SW_room_b_panel_led_scene_c_OFF R B 19892 .1 BOOL PUB_INOUT
SW_room_b_panel_led_scene_c_TRIG R B 19892 .2 BOOL PUB_INOUT
SW_room_b_panel_led_scene_c R B 19902 .0 BOOL PUB_INOUT
state_SW_room_b_panel_led_scene_d Y B 10 .3 BOOL PUB_OUT
SW_room_b_panel_led_scene_d_ON R B 19920 .0 BOOL PUB_INOUT
SW_room_b_panel_led_scene_d_OFF R B 19920 .1 BOOL PUB_INOUT
SW_room_b_panel_led_scene_d_TRIG R B 19920 .2 BOOL PUB_INOUT
SW_room_b_panel_led_scene_d R B 19930 .0 BOOL PUB_INOUT
SW_room_b_panel_room_temp X F 71 REAL PUB_INOUT
DIMMER_living_area_dimmer_button_cove X B 62 .0 BOOL PUB_INOUT
DIMMER_living_area_dimmer_button_table X B 62 .1 BOOL PUB_INOUT
state_DIMMER_living_area_dimmer_cove_light Y F 14 REAL PUB_OUT
DIMMER_living_area_dimmer_cove_light_ON R B 20570 .1 BOOL PUB_INOUT
DIMMER_living_area_dimmer_cove_light_OFF R B 20570 .2 BOOL PUB_INOUT
DIMMER_living_area_dimmer_cove_light R F 20609 REAL PUB_INOUT
state_DIMMER_living_area_dimmer_table_light Y F 18 REAL PUB_OUT
DIMMER_living_area_dimmer_table_light_ON R B 20574 .1 BOOL PUB_INOUT
DIMMER_living_area_dimmer_table_light_OFF R B 20574 .2 BOOL PUB_INOUT
DIMMER_living_area_dimmer_table_light R F 20613 REAL PUB_INOUT
OUTPUT_main_board_relay_panel_button_1 X B 80 .0 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_button_2 X B 80 .1 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_button_3 X B 80 .2 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_button_4 X B 80 .3 BOOL PUB_INOUT
state_OUTPUT_main_board_relay_panel_light_balcony Y B 28 .0 BOOL PUB_OUT
OUTPUT_main_board_relay_panel_light_balcony_ON R B 30000 .0 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_light_balcony_OFF R B 30000 .1 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_light_balcony_TRIG R B 30000 .2 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_light_balcony R B 30010 .0 BOOL PUB_INOUT
state_OUTPUT_main_board_relay_panel_fan_bathroom Y B 28 .1 BOOL PUB_OUT
OUTPUT_main_board_relay_panel_fan_bathroom_ON R B 30028 .0 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_fan_bathroom_OFF R B 30028 .1 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_fan_bathroom_TRIG R B 30028 .2 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_fan_bathroom R B 30038 .0 BOOL PUB_INOUT
state_OUTPUT_main_board_relay_panel_pump_garden Y B 28 .2 BOOL PUB_OUT
OUTPUT_main_board_relay_panel_pump_garden_ON R B 30056 .0 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_pump_garden_OFF R B 30056 .1 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_pump_garden_TRIG R B 30056 .2 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_pump_garden R B 30066 .0 BOOL PUB_INOUT
state_OUTPUT_main_board_relay_panel_RE4_NC Y B 28 .3 BOOL PUB_OUT
OUTPUT_main_board_relay_panel_RE4_NC_ON R B 30084 .0 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_RE4_NC_OFF R B 30084 .1 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_RE4_NC_TRIG R B 30084 .2 BOOL PUB_INOUT
OUTPUT_main_board_relay_panel_RE4_NC R B 30094 .0 BOOL PUB_INOUT
"""


def _make_runtime_inventory(type_codes: list[int]) -> RuntimeInventory:
    devices = tuple(
        RuntimeDiscoveredDevice(
            key=f"runtime_{index}",
            group_token=0x40015382,
            group_label="CIB I/O BUS",
            group_marker=0x0D,
            group_kind=0x0004,
            runtime_index=index,
            slot_index=index,
            child_token=0x40017000 + (index * 0x66),
            runtime_type_code=type_code,
            model_info=lookup_runtime_model_info(type_code),
        )
        for index, type_code in enumerate(type_codes)
    )
    slot_map = tuple(range(len(devices))) + (0x7F,) * (32 - len(devices))
    return RuntimeInventory(
        controller_identity="CP201MK B2.77.2",
        root_identity="100 CP201MK V7.2",
        root_tokens=(0x400F0000, 0x400100BA, 0x4001093C),
        group_table_token=0x4001093C,
        cpu_off_in=0x1D00,
        cpu_off_out=0x3D00,
        groups=(
            RuntimeCibGroup(
                token=0x40015382,
                meta=0x049E,
                label="CIB I/O BUS",
                marker=0x0D,
                kind=0x0004,
                header_hex=f"000011{len(devices):02x}00000000",
                slot_map=slot_map,
                devices=devices,
                off_in=0x1D11, # X = 0x1D11 - 0x1D00 = 17
                off_out=0x3EF4, # Y = 0x3EF4 - 0x3D00 = 500
                in_len=10,
                out_len=2,
            ),
        ),
        devices=devices,
    )



EXACT_RUNTIME_INVENTORY = _make_runtime_inventory([0x0C4E, 0x0C36, 0x0C1D, 0x0C32])
