# ha-epsnet

English · [Česky](README.cs.md)

Home Assistant custom integration for Tecomat Foxtrot / iNELS PLCs, talking to the PLC
directly over EPSNET UDP — no PLCComS gateway needed.

Not affiliated with or endorsed by Teco a.s.; Tecomat, Foxtrot and iNELS are their trademarks.
The EPSNET support here was written for interoperability and is tested on one installation
(an iNELS 2 CU2-01M central unit — first-generation Foxtrot hardware — with the modules listed below,
Home Assistant 2026.2 and later). Other Foxtrot central units are untested.
Reports from other setups are welcome: open the integration, choose **Configure → Download
diagnostics** and attach the file to an issue. Your own variable names are hidden in it unless you
choose otherwise.

Modules the integration doesn't know yet are not created as devices; they are listed in a
**Repairs** notice instead (with their type codes), so you know what is missing.

## Current capabilities

- direct EPSNET UDP transport; PLCComS is not required
- live discovery of the installed CIB modules during setup; the map's variables find their
  module by address (a variable belongs to the module whose input or output it is), so names
  need no particular form
- the published-variable map (the program's `.pub`) read straight from the PLC, or uploaded
- without a map: every input and output of the supported CIB modules, read from the PLC program's
  own I/O configuration
- control without command variables: wall buttons can be pressed from Home Assistant, and relays,
  dimmer outputs and indicator LEDs are controlled through the front buttons of their modules or
  by writing the outputs themselves
- Home Assistant entities for lights, switches, buttons, binary sensors, sensors, numbers, times
  and dates
- the program's other published variables (flags, setpoints, commands) as entities you enable
  when you need them
- grouped/block polling by default, with automatic fallback to one-by-one reads on grouped-read errors
- diagnostic merged-catalog output plus poll timing sensors

## Supported modules

The integration currently knows the data layout of:

- `SA2-04M`
- `SA2-012M`
- `DA2-22M`
- `WSB2-20`
- `WSB2-40`
- `IM2-40B`
- `IM2-140M`
- `C-IT-0200I`
- `C-RC-0011R` (temperature, humidity, external temperature, buttons; laid out from its device
  description, not yet tested on a real installation). The external temperature starts disabled:
  enable it where an external sensor is connected.
- `C-IR-0303M` (3 inputs, 3 analog inputs shown as temperatures, 3 relay outputs; laid out from
  its device description, not yet tested on a real installation)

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
3. **Done.** Home Assistant lists the modules and lets you assign them to rooms.

Home Assistant may also notice a PLC by itself: it then appears under *Discovered* on the
integrations page, and **Add** starts at step 2.

A question is asked only when the PLC cannot answer it:

- **The PLC stores no variable names** (see below): upload the program's `.pub` file, or continue
  without it. Home Assistant then names everything by module type and bus address and controls
  only what the PLC program allows (see "Control without command variables" below) until you add
  the file.
- **Another program is connected to the PLC** (for example the programming tool): close it and
  try again, or upload the `.pub` file instead.
- **The uploaded file matches none of the modules** (none of its variables is an input or an
  output of a module): it is probably from another project. Upload another one, or use it anyway
  when the program really publishes only its internal variables; they become the disabled
  entities described below.

The PLC's modules are always scanned live, so entities are created only for hardware that is
actually there. The variable names are stored in the config entry and are not re-read on their
own, because reading them takes the PLC's management connection. When the PLC gets a new program,
a notice appears under **Settings → Repairs**: until the names are loaded again, lights and sensors
you added are missing, and values or switching can be wrong if the new program placed variables
elsewhere in the PLC's memory. The notice offers to reload the names from the PLC (or to load the
new `.pub` file, when the names came from a file or the PLC stores none), or to keep the current
ones when the new program has exactly the same variables. After a reload it shows how many
variables are new, removed or moved.

The same can be done at any time with **Configure → Reload variable names from the PLC**, or
**Load variable names from a .pub file** when the PLC stores none or an old version (a program
loaded with Mosaic). Either way the entry and its entity IDs stay; a repair notice tells you when
the names actually changed. A file that pairs with none of the PLC's modules is refused as a file
of another project, with two exceptions. A file made of the current one by deleting lines is
always accepted: that is how you keep only the variables you want. And when the names in use
pair with no module either (you chose to use such a file at setup), any other file replaces
them.

### The variable map

The map is the program's `.pub` file: the list of published variables with their names and
addresses in the PLC. It gives entities your own names and is what the integration switches
through (the program's `_ON` / `_OFF` command variables).

**Names go by address.** The PLC program says where each module's inputs and outputs sit in the
PLC's memory, so a map variable lying there is that module's and names that input or output,
whatever it is called. When a module's variables share a prefix (`SW_hall_UP1`, `SW_hall_TERM`…),
the prefix names the module (*SW_hall*) and the rest names the channel (*UP1*). When they share
none, the module keeps its type and bus address as its name (*WSB2-40 1A2B*) and its entities
carry the full variable names. Only if the program's I/O configuration cannot be read does the
integration fall back to grouping the variables by name and pairing the groups with the modules
in order, which needs names in the form FoxTool generates.

**Switching through the program needs command variables.** A PLC program usually assigns its
outputs every cycle, so a value Home Assistant writes into such an output is gone at once; it asks
the program instead. That works when the map has these variables for the output (shown for the
name `Lamp`):

| Variable | Where | What it is |
| --- | --- | --- |
| `state_Lamp` | the output itself (`Y`) | says which module's output this is |
| `Lamp` | program memory (`R`), `BOOL` | the state Home Assistant shows |
| `Lamp_ON`, `Lamp_OFF` | program memory (`R`), `BOOL` | Home Assistant sets one to 1; the program switches the output and clears it |

Programs made in FoxTool publish these for every output. In a program you write yourself you add
them, with the few lines that act on them. The entity is a light when the name contains `light`,
otherwise a switch. For a dimmer output, `Lamp` is a `REAL` with the level in percent, which Home
Assistant writes when you set the brightness. An output without these variables is controlled
itself instead (next paragraph); when the map has none at all, the summary at the end of setup
says so.

**Control without command variables.** Two things the PLC does make this possible, with or
without a map:

- *An input* is read from its module every cycle. A 1 written to it lasts until then, so the
  program sees one short press.
- *An output* keeps a value written into it, unless the program assigns that output itself. Most
  programs assign the outputs they control in every cycle, and the written value is then gone at
  once.

The integration uses them like this:

- **Wall buttons.** Every button of a wall-switch module has a button entity next to its sensor.
  Pressing it in Home Assistant does whatever your program does when someone presses the real
  button. Only a short press can be made, not a long or a double one.
- **Relays.** A relay module has a small front button for each output, and programs made in
  FoxTool flip output *n* on front button *n*. A relay without command variables is therefore a
  switch: Home Assistant reads the output, presses the front button only when the output is not
  in the wanted state, and reads the output back. If the press changed nothing, it writes the
  value into the output itself and reads it back once more.
- **Dimmer outputs.** A dimmer output without command variables is a light. On and off work as
  for a relay (a press of the front button takes the output to 100 % or to 0). A brightness is
  written into the output as a level.
- **Indicator LEDs.** An LED of a wall switch without command variables is a switch that writes
  the output.

When the output is still not as wanted, the PLC program controls it itself: the entity reports
an error and keeps showing the real state. So an LED or a brightness can be set this way only in
a program that leaves that output alone.

An output that has command variables is controlled through them, never in these ways. In a
program you write yourself, one line per output that flips it on its front button is enough.
Measured on a CU2-01M central unit (firmware 7.2): the press with a FoxTool program and with
hand-written ones, on the SA2-012M, SA2-04M/Sn and DA2-22M modules; the written output with
hand-written programs. Where the program leaves the output alone, the value stayed: a relay, an
LED and a dimmer output (levels of 40 % and 70 %). Where the program assigns the output, it did
not stay and the entity said so: an LED and a dimmer output. Another CPU or firmware may behave
differently; please report what you see.

**The program's other variables.** Whatever else the program publishes (flags, modes, setpoints,
commands under names of its own) is offered as an entity that is simply the variable's value. These
entities belong to a device that stands for the PLC itself and is named by its type:

| Variable | Entity |
| --- | --- |
| `BOOL` in the program's memory (`R`) | switch: on writes 1, off writes 0 |
| a number in the program's memory (integer types, `REAL`, `LREAL`) | number: shows the value and sets it |
| `TIME` in the program's memory | two entities: a number (a duration in seconds) and a time (a time of day) |
| `TOD`, `DATE`, `DT` in the program's memory | time, date, date and time: shows the value and sets it |
| `STRING` | sensor: shows the text |
| published for reading only (`PUB_OUT`), or outside the program's memory | binary sensor or sensor |

They are created **disabled**: nothing tells a command from a status flag, and a program can
publish hundreds of variables. Enable the ones you need on the device's page; only then are they
read. This is also how a program without `_ON` / `_OFF` variables is controlled: enable the
variables it takes its commands from. Home Assistant writes the value as it is, and what happens
next is up to the program; a command the program clears itself shows as off again a moment later.
An entity you never enabled goes away when the program stops publishing its variable.

**A `TIME` variable has two entities**, because nothing in the PLC tells whether it is a duration
(a run-on time) or a time of day (a schedule): `NAME (duration)` and `NAME (time of day)`. Enable
the one that fits. The time of day is not available while the variable holds 24 hours or more.
A date and time is the PLC's local time and is taken as a time of Home Assistant's time zone.
Texts are read in the Central European code page (Windows-1250); a `STRING` longer than 239
characters gets no entity.

Without a map, setup can still continue: the integration reads the I/O configuration compiled into
the PLC program (which module sits where in the PLC's memory) and creates an entity for every input
and output of the supported CIB modules — buttons, inputs, temperatures, relays, LEDs and
dimmer outputs. They are named by module type and bus address (e.g. *WSB2-40 1A2B Temperature*).
What Home Assistant can control without the program's command variables depends on the program
(see "Control without command variables" above). Adding the `.pub` later keeps those entities
(same entity IDs, history and automations), gives them the names from your program and adds the
lights and switches the program has command variables for. An output that gets them is the
exception: its own switch or light is replaced by a sensor beside the new light or switch, so
automations that used the old one need the new entity. Modules on a CPU's internal bus (not
CIB) are not covered.

With a map, the channels none of its entities shows (e.g. tamper contacts, status flags, the
relay modules' local switches, the physical output states) are added as well. On a module the
map names they start disabled — enable the ones you want; on a module known only by its type and
bus address they start enabled. A channel the map has a variable for carries that variable's
name. Disabled entities are not read from the PLC. When a re-imported map starts showing such a
channel, or the program stops placing it, its extra entity is removed.

If two map variables point at the same input or output bit, the log warns at startup and the
diagnostics list them: it is usually an export mistake (e.g. a 12-relay module's relays 9–12 given
the byte of relays 1–4), and the entity of one shows the other channel. Export the `.pub` again
or fix it, then re-import it.

When the PLC gets a new program, the integration notices (the program checksum changes), waits
until the programming tool is done, and reads the I/O configuration again; if it changed, the
integration reloads. Meanwhile the entities placed from the program are unavailable.

- **FoxTool** stores the `.pub` in the PLC when it loads the program, so setup finds it there.
- **Mosaic** writes it to the project folder on your PC, and only with *Project manager → Sw →
  Export files → Assembler (.pub)* enabled. Upload that file when setup asks for it.

Discovery and the map fetch use a temporary UDP port, so FoxTool, Mosaic and the Firmware Updater
can connect to the PLC while Home Assistant is running (the PLC's single management session is taken only
during the few minutes of a map fetch).

**Configure** on the integration later offers *Reload variable names from the PLC*, *Load
variable names from a .pub file*, *Update speed* (the pause between full reads of all values,
default 500 ms, and the fast lane below, shown with this installation's measured read times) and
*Download diagnostics*. *Reconfigure* changes the address and ports.

## Languages

The setup screens, options, repair notices and diagnostic sensor names are translated into
**English**, **Czech** and **Slovak**; Home Assistant picks the language from your user profile. Entity names
for lights, switches and inputs come from the variable names in your PLC program, so they appear
exactly as you named them there.

Translations live in `custom_components/epsnet/translations/`; `strings.json` is the English
source and a test checks every translation has the same keys and placeholders. To add a
language, copy `en.json` to `<language code>.json` and translate the values.

## Diagnostics and performance

**Configure → Download diagnostics** gives you a link to the diagnostics file (Home Assistant's
own ⋮ → *Download diagnostics* returns the same file). It holds the merged catalog: discovered
modules and their type codes, how they matched the published variables, unsupported modules, the
raw discovery reads, the full stored variable map (one line per variable, as in the `.pub`), the
program checksum the PLC reports, the I/O configuration read from the program (with the raw bytes)
and, with a map, a check of every map variable against it plus the input/output bits that more
than one map variable points at. *Hide variable names* is ticked by default, so the file can be
posted publicly: your own words in the names become placeholders (`w1`, `w2`…), consistently, so
the structure stays readable. Untick it to keep the real names; the choice is remembered. The same
catalog (without the raw reads, names not hidden) is also written at startup to
`epsnet/<entry_id>_merged_catalog.yaml` in the Home Assistant config directory.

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
- Without a variable map: CIB modules only, names by module type and bus address, and control
  only as far as the PLC program allows (see above).
- Time, date, text and structured variables of the program get no entities.
- Advanced room-controller features such as richer HVAC/setpoint behavior are still out of scope for the
  current public release.

## Testing

The suite is layered so most of the surface is covered without any PLC, and each
tier has a clear job:

1. **Pure unit** — `.pub` parsing, catalog building / device matching, protocol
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
