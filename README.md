# ha-epsnet

English · [Česky](README.cs.md)

Home Assistant custom integration for Tecomat Foxtrot / iNELS PLCs, talking to the PLC
directly over EPSNET UDP — no PLCComS gateway needed.

Not affiliated with or endorsed by Teco a.s.; Tecomat, Foxtrot and iNELS are their trademarks.
The EPSNET support here was written for interoperability. It runs on two installations with
first-generation Foxtrot central units (Home Assistant 2026.2 and later); what was tried where is
listed under [Supported modules and central units](#supported-modules-and-central-units).
Reports from other setups are welcome: open the integration, choose **Configure → Download
diagnostics** and attach the file to an issue. Your own variable names are hidden in it unless you
choose otherwise.

Modules the integration doesn't know yet are not created as devices; they are listed in a
**Repairs** notice instead (with their type codes), so you know what is missing.

## Current capabilities

- direct EPSNET UDP transport; PLCComS is not required
- live discovery of the installed CIB modules during setup, and every channel (an input or an
  output) of the supported modules read from the PLC program's own I/O configuration
- one **config file** per PLC (YAML) that says how the PLC is shown in Home Assistant: names, what
  each channel is, how each output is controlled, which variables get entities. You edit
  it and apply it; nothing changes before that
- the published-variable map (the program's `.pub`) read straight from the PLC, or uploaded: it
  gives the program's names and the command variables the outputs are switched through
- control without command variables: relays, dimmer outputs and indicator LEDs by writing the
  output or through the front button of the module; wall buttons can be pressed from Home
  Assistant
- single, double and long presses of wall buttons as events for automations
- Home Assistant entities for lights, switches, buttons, events, binary sensors, sensors, numbers,
  selects, times and dates
- the program's other published variables (flags, setpoints, commands) as entities you enable
  when you need them, shaped by rules (unit, scale, range, texts for values)
- names and enabled states changed in Home Assistant are written back into the config file
- grouped/block polling by default, with automatic fallback to one-by-one reads on grouped-read errors
- a diagnostics download plus poll timing sensors

## Supported modules and central units

|  | Central unit | Tried |
| --- | --- | --- |
| ![CU2-01M](docs/modules/cu2-01m.svg) | iNELS 2 CU2-01M (firmware 7.2) | yes, the installation the integration is developed on |
| ![Foxtrot](docs/modules/foxtrot-cp.svg) | Foxtrot CP-1049 | yes, a second installation |
|  | Other first-generation Foxtrot units | not tried; expected to work |
|  | Foxtrot 2 (CP-20xx) | not tried |

|  | Module | Tried | Notes |
| --- | --- | --- | --- |
| ![SA2-04M](docs/modules/sa2-04m.svg) | `SA2-04M` | yes | |
| ![SA2-012M](docs/modules/sa2-012m.svg) | `SA2-012M` | yes | |
| ![DA2-22M](docs/modules/da2-22m.svg) | `DA2-22M` | yes | |
| ![WSB2-20](docs/modules/wsb2-20.svg) | `WSB2-20` | yes | |
| ![WSB2-40](docs/modules/wsb2-40.svg) | `WSB2-40` | yes | |
| ![IM2-40B](docs/modules/im2-40b.svg) | `IM2-40B` | yes | |
| ![IM2-140M](docs/modules/im2-140m.svg) | `IM2-140M` | yes | |
| ![C-IT-0200I](docs/modules/c-it-0200i.svg) | `C-IT-0200I` | yes | |
| ![C-RC-0011R](docs/modules/c-rc-0011r.svg) | `C-RC-0011R` | yes: temperature, humidity, buttons | Button 1 to Button 5 are the buttons under the display, from the left. The external temperature (not tried) starts disabled. |
| ![C-IR-0303M](docs/modules/c-ir-0303m.svg) | `C-IR-0303M` | its entities appear; values not checked | 3 inputs, 3 analog inputs shown as temperatures, 3 relay outputs, laid out from its device description |

## Installation

### Marketplace (Home Assistant 2026.11 and later)

1. **Settings → Marketplace → Add from link**, enter `ocervinka/ha-epsnet` and select **Add**.
2. Install **Teco Foxtrot / iNELS 2 (EPSNET)**.
3. Restart Home Assistant.

### HACS (Home Assistant before 2026.11)

1. Add `https://github.com/ocervinka/ha-epsnet` as a custom repository in HACS with category
   **Integration**.
2. Install **Teco Foxtrot / iNELS 2 (EPSNET)** from HACS.
3. Restart Home Assistant.

### Manual

Copy `custom_components/epsnet` into your Home Assistant config directory under
`custom_components/epsnet`, then restart Home Assistant.

## Configuration

**Settings → Devices & services → Add integration**, then search for *Teco*, *Foxtrot*, *iNELS*
or *EPSNET*.

1. **Pick the PLC.** The integration searches your network and lists the PLCs that answer, with
   their type. Select yours and choose **Connect**. If none answers (the search only reaches PLCs
   on the same network as Home Assistant), enter the PLC's address instead; the two UDP ports are
   under *Advanced* and rarely need changing (PLC port `61682`, local port `61681`).
2. **Wait.** The integration connects, scans the installed modules and reads the variable names
   stored in the PLC. The screen shows the PLC type and the number of modules as soon as they are
   known.
3. **Done.** Home Assistant lists the modules and lets you assign them to rooms. Everything is
   named by module type and channel ("SA2-012M 2B3C Relay 1"). To use the names of your
   PLC program instead, choose **Configure → Name modules and channels** afterwards.

Home Assistant may also notice a PLC by itself: it then appears under *Discovered* on the
integrations page, and **Add** starts at step 2.

A question is asked only when the PLC cannot answer it:

- **The PLC stores no variable names** (see "The variable map" below): upload the program's
  `.pub` file, or continue without it. Without the names every channel still gets its
  entity; outputs are then written directly, and the program's other variables are not known.
- **Another program is connected to the PLC** (for example the programming tool): close it and
  try again, or upload the `.pub` file instead.
- **The uploaded file matches none of the modules** (none of its variables is a channel of a
  module): it is probably from another project. Upload another one, or use it anyway
  when the program really publishes only its internal variables; they become the disabled
  entities described below.

The PLC's modules are always scanned live. The variable names are stored in the config entry and
are not re-read on their own, because reading them takes the PLC's management connection. When
the PLC gets a new program, a notice appears under **Settings → Repairs**, because the new
program may have placed variables elsewhere in the PLC's memory. Until you answer it, the
entities that Home Assistant switches or sets through these variables are unavailable (lights
and sockets with command variables, numbers, selects and other variables that can be set), so
nothing is written to a wrong place; values shown can still be wrong. Ignoring the notice hides
it and leaves those entities unavailable. The notice offers to reload the names from the PLC
(or to load the new `.pub` file, when the names came from a file or the PLC stores none), or to
keep the current ones when the new program has exactly the same variables. Before the reloaded
names are used, it shows what they change (entities added, removed, replaced) and waits for
your confirmation.

**Configure** on the integration offers:

- *Apply the config file* (next section);
- *Name modules and channels* (see "Names" below);
- *Reload variable names from the PLC*, or *Load variable names from a .pub file* when the PLC
  stores none or an old version (a program loaded with Mosaic). A file that pairs with none of
  the PLC's modules is refused as a file of another project, with two exceptions: a file made of
  the current one by deleting lines is always accepted, and when the names in use pair with no
  module either, any other file replaces them;
- *Update speed*: the pause between full reads of all values (default 500 ms) and the fast lane
  below, shown with this installation's measured read times;
- *Download diagnostics*.

*Reconfigure* changes the address and ports.

## The config file

At the first start the integration writes one file per PLC into Home Assistant's config folder:
`epsnet/<name of the PLC>.yaml` (Configure shows the exact path). It lists every module the PLC
program uses, every channel of it (each input and output), and the program's variables. It is
yours to edit: on a page in Home Assistant, which has fields for names and the most common
settings and an editor for the file's whole text (see "The editor"), or with any other editor
(the *File editor* or *Studio Code Server* add-on, or over Samba or SSH).

**A changed file does nothing until you apply it.** **Configure → Apply the config file** reads
the file and checks it as a whole:

- A file with errors changes nothing. The errors are listed with their line numbers.
- A file that reads well is compared with what runs now. You see how many entities are added,
  changed, removed and replaced by one of another kind, and how many are enabled and disabled.
  Only after you confirm does anything change.
- An entity the file no longer provides is removed. A channel that becomes another kind
  of entity (a relay from switch to light) is a new entity: its area, labels, icon and hidden
  state are carried over, its history starts again.

```yaml
version: 3
settings:
  text_encoding: auto

modules:
  - id: sa2-012m-1            # used in entity identities: do not change it
    type: SA2-012M
    cib_address: 2B3C         # the module's address on the bus
    name: Garage relays       # the device's name in Home Assistant
    var_prefix: GARAGE        # what the names of its variables start with (information)
    channels:
      re1:
        name: Garage light
        var: state_GARAGE_light   # the variable at this output (information)
        ha_type: light
        control: commands
        commands:
          on: GARAGE_light_ON
          off: GARAGE_light_OFF
      re2:
        name: Pump
        enabled: false
      sw1:
        name: Front button 1
  - id: wsb2-40-1
    type: WSB2-40
    cib_address: 1A2B
    name: Hall switch
    channels:
      up1:
        name: Button 1 up
        events:
          single: scan
          long: scan
      temperature:
        name: Temperature

variables:
  find_commands:
    strip:
      - state_
    patterns:
      - on: '{name}_ON'
        off: '{name}_OFF'
        toggle: '{name}_TRIG'
        level: '{name}'
  custom: []
  rules:
    - match: '*light*'
      ha_type: light
    - match: 'RoomTemp_*'
      device_class: temperature
      scale: 0.1
  # Rewritten by the integration (`name:` and `enabled:` are yours):
  io:
    - var: state_GARAGE_light
      address: Y 1.0
      type: BOOL
      access: read_only
      channel: sa2-012m-1/re1
  linked:
    - var: GARAGE_light_ON
      address: R 100.0
      type: BOOL
      channel: sa2-012m-1/re1
      linked_by: pattern
    - var: GARAGE_light_OFF
      address: R 100.1
      type: BOOL
      channel: sa2-012m-1/re1
      linked_by: pattern
  other:
    - var: PartyMode
      address: R 300.2
      type: BOOL
      name: Party mode
      enabled: true
```

### Modules and channels

A module is found on the PLC by its type and `cib_address`. Its `id` (type and a counter) is part
of the identity of its entities, so a module that is replaced by another of the same type keeps
its entities: applying the file offers the new address. A module the PLC gets later is added to
the file by the next apply, and a Repairs notice tells you about it. To have no entities of a
module, give it `channels: {}`; a module deleted from the file is added again. `var_prefix` is
what the names of the module's variables start with in the PLC program; the integration writes
it, and it changes nothing by itself.

A channel is one input or output of a module. Each has a key given by the module type: `re1`
(relay), `sw1` (front button of a
relay or dimmer module), `in1` (input), `out1` (dimmer output), `up1` / `down1` and `green1` /
`red1` (buttons and LEDs of a wall switch), `ai1` (analog input), `temperature`, `humidity` and
so on. A channel deleted from the file has no entity.

A new module is written with every channel its type has, also a part the PLC program
does not use now (a wall switch's thermometer switched off in the project, for example). Such a
line gives no entity and waits: when the program starts using the part, its entity appears with
the name the line has. The editor shows these lines greyed.

| Key | Meaning |
| --- | --- |
| `name` | the entity's name. Home Assistant shows the module's name in front of it |
| `var` | the variable the PLC program has at this channel; written by the integration, changes nothing by itself |
| `enabled` | `false`: the entity is disabled; `true`: enabled. Without the key the module type decides (status flags and a room controller's external temperature start disabled) |
| `ha_type` | the type of entity in Home Assistant, where there is a choice: a relay is a `switch` or a `light`. Without the key the rules decide (below), else it is a switch |
| `device_class` | Home Assistant's device class of the entity. An input: any class of a binary sensor (`motion`, `door`, `window`, `opening`, `smoke`, `moisture`…), or `button` for a push button. A relay that is a switch: `outlet` (a socket). Without the key the rules decide, else an input is a plain on/off sensor |
| `inverted` | `true` for an input that is on when its contact is open |
| `control` | how an output is switched, see "Controlling outputs" |
| `commands` | the command variables of an output: `on`, `off`, `toggle`, `level` |
| `events` | which presses of a button fire an event, see "Button presses" |

### Names

Only `name:` is shown in Home Assistant. At the first start every module and channel gets a
generic name in Home Assistant's language at that moment: "SA2-012M 2B3C", "Relay 1", "Button 1
up". Names change only when you change them:

- in the file (and apply it);
- in Home Assistant's dialog of the entity or the device (see "The file follows Home Assistant");
- with **Configure → Name modules and channels**, for all modules or for one:
  - *by their variables*: each channel gets the name of its variable in the PLC
    program (`var:`), a module what the names of its variables start with (`var_prefix:`). A
    channel drops what its module is called, because Home Assistant shows the module's
    name before it: `GARAGE_light` of the module `GARAGE` is `light`. Those without a variable
    keep theirs;
  - *by model and channel*: the generic names again.

  Both show a "before → after" list and say how many of the replaced names you had typed.

A new name does not change the entity ID (`light.sa2_012m_2b3c_relay_1`): Home Assistant makes it
once, when the entity first appears. The apply step and the naming actions have a tick box *Also
rename the entity IDs of the entities whose names changed*. Automations and dashboards that use
the old IDs must then be changed by hand.

### The file follows Home Assistant

For names and for `enabled` the last change wins, wherever you made it:

- An entity you enable or disable in Home Assistant gets `enabled: true` or `enabled: false` in
  the file, at once.
- A name you type in the entity's dialog is written to its `name:`. It becomes the integration's
  own name for the entity, so the dialog's name field is empty again and shows the name as the
  default. The same holds for a module's name typed in the device's dialog.
- What you changed while the integration was not running is written at its next start.
- Other edits waiting in the file stay as they are, comments too, and stay unapplied.
- While the file cannot be read (a half-finished edit), the change waits and is written once the
  file reads again.

The entity ID, area, labels, icon and what you set for display stay in Home Assistant only. So
does everything set on the entity that writes a press of a button and on a button's events
entity: they have no keys of their own in the file.

### The editor

The sidebar has an **EPSNET** page for administrators. It has four tabs. **Overview**
shows the PLC, its type and whether it is connected, where its variable names come from, how many
modules and entities it has, where the config file is and what it holds. **Variables** lists the
variables of the file to look things up in: search by name or address, filter by the list a
variable is in and by its register, and see the module it belongs to and its value. A click on a
variable shows the rest: what it is linked as, the entity it has in Home Assistant with its type,
device class, unit and what else the rules set for it, and the rules that match it. From there
you get to its channel in the module and to its entity. Nothing is changed there.
**Modules** lists the modules of the file. For
each channel you can change its name, what it is shown as and whether its entity is
enabled; the arrow at the end of the row opens the rest: `inverted`, a button's press events,
how an output is switched and its command variables. Each row also shows its variable in the
PLC program and its value now; clicking the value opens the entity. **File** is the file's whole
text to edit, with its lines numbered: rules, the variable lists and everything else the other
tabs have no fields for.

**Save** shows what will change, as **Apply the config file** does, and after you confirm writes
the changes into the file and applies it. From **Modules** only the changed keys are written:
your comments and the rest of the file stay as they are. From **File** the text is written as
you typed it.

- Changes you made in the file by hand and did not apply yet are applied along. The page says so
  before you save.
- A text with errors is not saved: the errors are listed with their lines, and a click on one
  goes to its line.
- A file that already has errors (changed elsewhere) is shown as text only, with its errors,
  until it is corrected and saved.
- Changes on **Modules** and in the text are saved separately: while one of them has unsaved
  changes, the other cannot be edited.

### Controlling outputs

A PLC program usually assigns its outputs in every cycle, so a value written into such an output
is gone at once. `control:` says how Home Assistant switches an output:

| `control:` | What Home Assistant does |
| --- | --- |
| `commands` | sets the output's command variables and lets the program switch it. Written by the integration when it finds the variables (below) |
| `direct` | writes the value into the output and reads it back. This is what an output without the key gets |
| `front_button` | relay and dimmer modules: presses the module's front button of that output (only when the output is not as wanted), then reads the output; if nothing changed, writes the value as with `direct` |
| `never` | nothing: the entity only shows the output |

With `direct` and `front_button`, an output that is still not as wanted is controlled by the
program itself: the entity reports an error and keeps showing the real state.

**Command variables** are found by name when the variable names are loaded. For an output whose
variable is `state_Lamp` (the prefixes under `strip` are left out, giving `Lamp`), the patterns
of the file look for:

| Variable | What it does |
| --- | --- |
| `Lamp_ON`, `Lamp_OFF` | Home Assistant sets one to 1; the program switches the output and clears it |
| `Lamp_TRIG` | flips the output; set only when the output is not as wanted |
| `Lamp` (a number, dimmer outputs only) | the level in percent |

An output gets `control: commands` when the program has `_ON` and `_OFF`, or `_TRIG`, or the
level. Programs made in FoxTool publish these for every output. With other names in your program,
change the patterns under `variables: find_commands:` and load the names again, or write the variables
under the output's `commands:` yourself; what you wrote by hand is never replaced.

**Wall buttons.** Every button of a wall switch has, next to its sensor, a button entity ("Button
1 up press"). Pressing it in Home Assistant writes a short press into the input, and your program
does what it does on the real button. The room controller C-RC-0011R has none: what a written press does there depends on the program.

Measured on a CU2-01M central unit (firmware 7.2), on the SA2-012M, SA2-04M and DA2-22M modules:
a written output stays where the program leaves the output alone (a relay, an LED, a dimmer
level) and does not stay where the program assigns it; the front button works with a FoxTool
program and with hand-written ones that flip the output on it. Another CPU or firmware may behave
differently; please report what you see.

### Button presses

A button is a binary sensor that is on while it is held. With `events:` it also gets an event
entity ("Button 1 up presses") that automations can trigger on:

```yaml
      up1:
        name: Button 1 up
        events:
          single: scan
          long: scan
          double: {counter: HALL_up1_double_count}
```

- `scan`: the integration watches the input on the fast lane. A single press fires when the
  button is released, a long press after 0.8 s of holding (then no single press). A press shorter
  than the fast lane's interval can be missed.
- `{counter: NAME}`: the PLC program counts the presses in a variable, and the event fires each
  time the number changes. Nothing is missed, and what counts as a double press is the
  program's decision. A double press can only be had this way.

An input with `device_class: button` can have events too. Motion sensors and contacts need none: their
binary sensors already trigger automations.

### Variables

The program's variables are in four lists under `variables:`. The integration writes three of
them anew whenever the names are loaded; only `name:` and `enabled:` in them are yours and are
kept:

- `io`: variables that are a channel of a module (`channel:` says which); they have no
  entity of their own;
- `linked`: variables a channel uses besides its own: an output's command variables and
  the counter of a button's presses (`channel:` says which, `linked_by:` whether a pattern found
  it or it was set by hand); no entity of their own;
- `other`: all the others. Each is offered as an entity that is **disabled** until you enable it,
  because nothing tells a command from a status flag and a program can publish hundreds. Disabled
  entities are not read from the PLC. One you never enabled goes away when the program stops
  publishing its variable.

`custom` is for variables you describe yourself (`var`, `address` such as `R 2040` or `Y 0.3`,
`type`); the integration never rewrites it.

| Variable | Entity |
| --- | --- |
| `BOOL` in the program's memory (`R`) | switch: on writes 1, off writes 0 |
| a number in the program's memory | number; a select when a rule gives it `choices` |
| `TIME` | number (a duration in seconds); a time of day with the rule `ha_type: time` |
| `TOD`, `DATE`, `DT` | time, date, date and time |
| `STRING` | sensor: shows the text |
| published for reading only (`PUB_OUT`), or outside the program's memory | binary sensor or sensor |

These entities belong to a device that stands for the PLC itself, unless a rule gives them
another one.

**Rules** set properties for all variables whose names match. `match` is the whole name, in any
case, with `*` for any run of characters. Every property is taken from the last rule that sets
it.

| Property | Meaning |
| --- | --- |
| `ha_type` | the type of entity in Home Assistant: `light` / `switch` for the relay with this variable, `time` / `number` for a `TIME` (a time of day, or a duration in seconds) |
| `device_class` | Home Assistant's device class, where the entity has it: `temperature`, `humidity`, `power`, `energy`… for a number, `motion`, `opening`, `moisture`… for an on/off value, `outlet` for a switch, `button` for an input that is a push button |
| `access: read_only` | the entity only shows the value |
| `unit` | the unit shown |
| `scale` | the value in the PLC times this is the value shown (`0.1` for tenths of a degree) |
| `precision` | decimal places, 0 to 6 |
| `min`, `max` | the range that can be set |
| `choices` | texts for whole-number values: `0: "Off"`, `1: "Auto"` |
| `no_value` | values that mean "no value", such as `-40` with no sensor connected |
| `device` | the name of a device of your own for these entities |
| `fast` | `true`: read on the fast lane once the entity is enabled |
| `text_encoding` | the code page of a text, when it is not the one of `settings` |
| `end_of_day` | `true`: 23:59:59 is written to the PLC as 24:00:00 |

`ha_type` and `device_class` take Home Assistant's own words, so its documentation lists what
they can be: the device classes of a [binary sensor](https://www.home-assistant.io/integrations/binary_sensor/#device-class),
a [sensor](https://www.home-assistant.io/integrations/sensor/#device-class) and a
[switch](https://www.home-assistant.io/integrations/switch/#device-class). A rule acts where it
fits and does nothing elsewhere: `device_class: moisture` makes a number a moisture in percent
and an on/off value a wet/dry sensor, and leaves a relay alone. A channel's own key
comes before a rule. A number with `temperature`, `humidity`, `moisture`, `battery`,
`illuminance` or `carbon_dioxide` gets that class's usual unit (°C, %, lx, ppm) when no rule
gives a `unit`; other classes need one. A sensor of `energy`, `water` or `gas` is kept as a
total, which is what the energy dashboard takes.

A new file starts with rules that make a relay a light when its variable contains `light`,
`lamp`, `svetl` or `světl`, an input a motion sensor with `pir`, `motion` or `pohyb`, and a
contact with `magnet`. Change or delete them as you like.

A time of day of 24:00:00 in the PLC is shown as 23:59:59. A date and time is the PLC's local
time and is taken as a time of Home Assistant's time zone. Texts are read as UTF-8 when they are
valid UTF-8, otherwise in the Central European code page (Windows-1250); `text_encoding` in
`settings` sets one code page for all. A `STRING` longer than 239 characters gets no entity.

### The variable map

The map is the program's `.pub` file: the list of published variables with their names and
addresses in the PLC. From it come the three variable lists, the `var` of each channel
(the variable lying at its address, whatever it is called), the `var_prefix` of each module and
the command variables. It never changes a `name:`.

- **FoxTool** stores the `.pub` in the PLC when it loads the program, so setup finds it there.
- **Mosaic** writes it to the project folder on your PC, and only with *Project manager → Sw →
  Export files → Assembler (.pub)* enabled. Upload that file when setup asks for it.

If two map variables point at the same input or output bit, the log warns at startup and the
diagnostics list them: it is usually an export mistake (e.g. a 12-relay module's relays 9–12
given the byte of relays 1–4). Export the `.pub` again or fix it, then load it again.

When the PLC gets a new program, the integration notices (the program checksum changes), waits
until the programming tool is done, and reads the I/O configuration again; if it changed, the
integration reloads. Meanwhile the entities of the modules are unavailable.

Discovery and the map fetch use a temporary UDP port, so FoxTool, Mosaic and the Firmware Updater
can connect to the PLC while Home Assistant is running (the PLC's single management session is
taken only during the few minutes of a map fetch).

### Updating from 0.7

With the config file an entity is identified by its module and its channel, no longer by
a variable's name. At the first start of 0.8 the entities of the modules are therefore created
again, **with new entity IDs and without their history**, and the old ones are removed.
Automations, dashboards and scripts that use them must be pointed at the new entities. The
entities of the program's other variables keep their IDs and history.

### Updating from 0.8

The config file is now `version: 3`. A file written by 0.8 (`version: 1`) is updated by itself
when the integration starts. Only the renamed words change; comments and edits not applied yet
stay, and no entity is added, removed or renamed:

| Version 1 | Version 3 |
| --- | --- |
| `own`, `inputs_outputs`, `attached`, `free` | `custom`, `io`, `linked`, `other` |
| `attach` | `find_commands` |
| `used_by`, `by` of a variable | `channel`, `linked_by` |
| `program_name` of a module | `var_prefix` |
| `program_name` of a channel | `var` |
| `access: never_write` in a rule | `access: read_only` |
| `as: switch`, `as: light` | `ha_type: switch`, `ha_type: light` |
| `as: duration`, `as: time_of_day` | `ha_type: number`, `ha_type: time` |
| `as: contact` | `device_class: opening` |
| `as:` with any other word (`motion`, `door`, `outlet`, `button`…) | `device_class:` with the same word |

A rule's `device_class` now acts on the program's variables too, not only on a module's inputs:
a rule that made inputs `motion` or `moisture` by a pattern gives that class to a matching
variable as well. The counter a button's press event uses moves from `other` to `linked`. Version 0.8 cannot read
a version 3 file: going back to it needs a Home Assistant backup from before the update.

## Languages

The setup screens, options, repair notices and diagnostic sensor names are translated into
**English**, **Czech** and **Slovak**; Home Assistant picks the language from your user profile.
The generic names of modules and channels ("Relay 1", "Relé 1") are written into the
config file once, in the language Home Assistant has at the first start; the naming action *by
model and channel* writes them again in the current language.

Translations live in `custom_components/epsnet/translations/`; `strings.json` is the English
source and a test checks every translation has the same keys and placeholders. To add a
language, copy `en.json` to `<language code>.json` and translate the values.

## Diagnostics and performance

**Configure → Download diagnostics** gives you a link to the diagnostics file (Home Assistant's
own ⋮ → *Download diagnostics* returns the same file). It holds the discovered modules and their
type codes, unsupported modules, the raw discovery reads, the config that is applied (and whether
the file on disk differs from it or has errors), the full stored variable map (one line per
variable, as in the `.pub`), the program checksum the PLC reports, the I/O configuration read
from the program (with the raw bytes) and, with a map, a check of every map variable against it
plus the input/output bits that more than one map variable points at. *Hide variable names* is
ticked by default, so the file can be posted publicly: your own words in the variable names
become placeholders (`w1`, `w2`…), consistently, so the structure stays readable, and the names
shown in Home Assistant are numbered ("name 1"). Untick it to keep the real names; the choice is
remembered. The catalog part (without the raw reads, names not hidden) is also written at
startup to `epsnet/<entry_id>_merged_catalog.yaml` in the Home Assistant config directory.

The integration also exposes diagnostic timing sensors for:

- average read duration
- minimum read duration
- maximum read duration
- average cycle duration
- minimum cycle duration
- maximum cycle duration
- average / minimum / maximum block read duration, and the number of read blocks

The averages are exponential moving averages across polls. The minimum and maximum values cover the
raw samples seen since the previous metric publish window. These timing metrics publish on the first
successful poll and then no more than about every five seconds.

Grouped/block polling is the default production read path.

## Current behavior and limitations

- The direct EPSNET backend is reverse-engineered and intentionally focused on the request/response
  patterns needed by the current entity set.
- CIB modules only; modules on a CPU's internal bus are not covered.
- If the I/O configuration in the PLC program cannot be read, the modules are not known: no
  config file is written and only the program's variables get entities.
- Without a variable map the outputs are written directly, which works only where the PLC
  program leaves the output alone (see "Controlling outputs").
- Texts (`STRING`) are shown, not set. Structured variables get no entities.
- Combined entities (a thermostat from a setpoint, a temperature and a mode; a blind from two
  relays) are not there yet.

## Testing

The suite is layered so most of the surface is covered without any PLC, and each
tier has a clear job:

1. **Pure unit** — `.pub` parsing, the config file (reader, writer, entities from it), protocol
   codec (frame build/parse/split, the `6c 23` size-header parse), map
   serialization/CRC, migration, and timing-metric math. No I/O.
2. **Client integration** — the real `EpsnetUdpClient` against an in-process
   **fake UDP server** (`tests/test_epsnet_udp.py`): command/response framing,
   sequencing, grouped polling + one-by-one fallback, and the batched on-PLC
   fetch. Real localhost sockets.
3. **In-process Home Assistant** — `tests/test_integration.py` via
   [`pytest-homeassistant-custom-component`](https://github.com/MatthewFlamm/pytest-homeassistant-custom-component):
   the real config flow → entry → entities → coordinator → services run inside a
   real `HomeAssistant`, with the client patched to a small synthetic dataset (no
   PLC, no sockets). This is the HA-idiomatic integration test.

All three run in CI (`.github/workflows/tests.yml`), next to Home Assistant's
`hassfest` manifest check and the HACS validation (`.github/workflows/validate.yml`).

Run them:

```bash
# needs Python 3.13 (Home Assistant 2026.x) and the dev dependency:
pip install pytest-homeassistant-custom-component==0.13.316
pytest -q
```

> **Full-stack / real-PLC testing** (a Docker Home Assistant pointed at a recorded
> and replayed PLC, or a real one) is done separately: it needs a real PLC endpoint
> and captured traffic, neither of which belongs in this repository.

## Safety

- Treat live PLCs and Home Assistant instances as production unless you know otherwise.
- Do not commit private PLC exports, credentials, site-specific addresses, or captured traffic with
  sensitive data.
- Keep reverse-engineering material, private PLC exports, credentials, and captured traffic with
  sensitive data out of this repository.

## Fast lane for binary inputs (buttons, PIRs)

A full poll reads every state in grouped spans (≈0.6 s for ~250 states on a CU2-01M over
Wi-Fi/LAN), so with the default 500 ms scan interval each input is sampled only every ~1.1 s
and a wall-button press shorter than that can be missed entirely. The fast lane (**Configure →
Update speed → Read buttons and motion sensors every**) polls just the `binary_sensor` inputs on
their own interval. New installations start with 100 ms; ones set up before 0.6 keep their setting
(off unless you turned it on), and 0 turns it off. The transport lock is held per span, so fast reads and writes
interleave with the full cycle instead of queueing behind it; once the fast lane runs, the
full cycle stops re-reading those inputs (shorter cycle, and a fresh fast value is never
overwritten by an older full-cycle one). Cost: ~10 small UDP exchanges per second.

## See also

Not on Home Assistant, or want arbitrary PLC variables on MQTT for older devices which do not
support MQTT? [plccoms-mqtt-bridge](https://github.com/ocervinka/plccoms-mqtt-bridge) bridges
Teco's PLCComS to an MQTT broker (openHAB, Node-RED, Home Assistant MQTT).

## License

[MIT](LICENSE)
