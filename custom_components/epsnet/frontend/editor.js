// The editor page: the modules of a PLC's config file with their inputs and
// outputs. What is changed here is written into the file and applied, after
// the same confirmation as Configure -> Apply the config file shows.
//
// Plain web components and Home Assistant's theme variables: no build step,
// nothing loaded from elsewhere.

const TEXTS = {
  en: {
    search: "Search by name, type or address",
    nothingFound: "Nothing matches.",
    moduleName: "Module name",
    notInProgram: "not in the PLC program",
    notPlaced: "not used by the PLC program",
    mType: "Type",
    mCib: "Address on the CIB bus",
    mPosition: "Position in the PLC",
    mId: "ID in the config file",
    mProgram: "Name in the PLC program",
    colWhat: "Input / output",
    dirInput: "input",
    dirOutput: "output",
    colName: "Name",
    colAs: "Shown as",
    colValue: "Value",
    colEnabled: "Enabled",
    as_switch: "Switch",
    as_light: "Light",
    as_button: "Button",
    as_motion: "Motion",
    as_door: "Door",
    as_window: "Window",
    as_contact: "Contact",
    as_outlet: "Socket",
    as_garage_door: "Garage door",
    as_occupancy: "Occupancy",
    as_smoke: "Smoke",
    as_moisture: "Moisture",
    as_plain: "On/off sensor",
    more: "More settings",
    inverted: "Inverted: on when the contact is open",
    events: "Press events for automations",
    event_single: "Single press",
    event_double: "Double press",
    event_long: "Long press",
    eventOff: "Off",
    eventScan: "Watched by Home Assistant",
    eventCounter: "Counted by the PLC program",
    counterVariable: "variable with the count",
    scanNote: "Watched by Home Assistant: a press shorter than the fast read interval can be missed.",
    control: "How Home Assistant switches it",
    control_auto: "Automatic: through command variables when there are any, otherwise written directly",
    control_commands: "Through command variables",
    control_direct: "Written directly into the output",
    control_front_button: "By pressing its front button on the module",
    control_never: "Never: the entity only shows the state",
    commands: "Command variables",
    command_on: "On",
    command_off: "Off",
    command_toggle: "Toggle",
    command_level: "Level (%)",
    variable: "variable name",
    save: "Save",
    applyFile: "Apply the file",
    discard: "Discard",
    unapplied:
      "The file has changes made outside this page that are not applied yet. Saving applies them too.",
    fileErrors:
      "The config file has errors. Correct it and load it again; until then nothing can be changed here.",
    line: "line {n}",
    reload: "Load again",
    noFile:
      "This PLC has no config file yet: the layout of its program could not be read.",
    notLoaded: "This PLC is not loaded in Home Assistant.",
    noEntries: "No PLC is set up.",
    dialogTitle: "Save and apply",
    dialogIntro: "The changes are written into the config file and applied:",
    planAdded: "entities added: {n}",
    planChanged: "entities changed: {n} (of them with another name: {r})",
    planRemoved: "entities removed: {n}",
    planReplaced: "entities replaced by one of another kind: {n} (their history starts again)",
    planEnabled: "entities enabled: {n}",
    planDisabled: "entities disabled: {n}",
    planNewModules: "modules of the PLC added to the file: {n}",
    planReplacedModules: "replaced modules that take their new address: {list}",
    planFileOnly: "No entity changes; only the file is updated.",
    renameIds: "Also rename the entity IDs of the entities whose names changed",
    renameIdsNote:
      "Automations and dashboards that use the old entity IDs must then be changed by hand.",
    cancel: "Cancel",
    apply: "Apply",
    applying: "Applying…",
    close: "Close",
    applied: "Saved and applied.",
    nothingToChange: "Nothing to change.",
    fileChanged:
      "The config file changed in the meantime and was loaded again. Check your changes and save again.",
    cannotSave: "This cannot be saved",
    emptyName: "{what}: the name cannot be empty",
    emptyCounter: "{what}: {event} is counted by the PLC program, but no variable is picked",
    showEntity: "Show the entity",
    back: "Back to the modules",
    menu: "Menu",
    overview: "Overview",
    tabModules: "Modules",
    tabVariables: "Variables",
    ovType: "Type",
    ovNames: "Variable names",
    ovNames_plc: "from the .pub file stored in the PLC",
    ovNames_file: "from an uploaded .pub file",
    ovNames_none: "none: no .pub file is loaded",
    ovSpeed: "Update speed",
    ovSpeedValue: "pause between full reads {n} ms",
    ovSpeedFast: "buttons and motion sensors every {m} ms",
    ovUnsupported: "Modules not supported yet",
    ovUnsupportedValue: "{n} (type codes {codes})",
    ovVariablesCount:
      "{n}: on inputs and outputs {io}, command variables {cmd}, other {free}, added by hand {own}",
    vSearch: "Search by name or address",
    vAll: "All",
    vList_inputs_outputs: "On inputs and outputs",
    vList_attached: "Command variables",
    vList_free: "Other",
    vList_own: "Added by hand",
    vReg_X: "X inputs",
    vReg_Y: "Y outputs",
    vReg_R: "R memory",
    vReg_S: "S system",
    colVar: "Variable",
    colAddress: "Address",
    colType: "Type",
    colUsedBy: "Belongs to",
    vAccess_read_only: "read only",
    vAccess_write_only: "write only",
    vByHand: "attached by hand",
    vShown: "Showing {n} of {m}. Narrow it with the search or a filter.",
    ovPlc: "PLC",
    ovConnected: "connected",
    ovNotConnected: "not connected",
    ovModules: "Modules",
    ovModulesAbsent: "{n}, of them not in the PLC program: {m}",
    ovEntities: "Entities",
    ovEntitiesCount: "{n} enabled, {m} disabled",
    ovFile: "Config file",
    ovFileApplied: "What the file says is applied.",
    ovFileUnapplied: "The file has changes that are not applied yet.",
    ovRules: "Rules",
    ovVariables: "Variables",
    ovFileOnly:
      "Rules and variables are changed in the file only, with any editor. Apply the file afterwards.",
    ovMore: "More under Configure",
    ovMoreText:
      "Naming modules, inputs and outputs by the PLC program, loading variable names, the update speed and the diagnostics download are under Configure on the page of the integration.",
    ovOpen: "Open the integration",
  },
  cs: {
    search: "Hledat podle názvu, typu nebo adresy",
    nothingFound: "Nic neodpovídá.",
    moduleName: "Název modulu",
    notInProgram: "není v programu PLC",
    notPlaced: "program PLC ho nepoužívá",
    mType: "Typ",
    mCib: "Adresa na sběrnici CIB",
    mPosition: "Pozice v PLC",
    mId: "ID v konfiguračním souboru",
    mProgram: "Název v programu PLC",
    colWhat: "Vstup / výstup",
    dirInput: "vstup",
    dirOutput: "výstup",
    colName: "Název",
    colAs: "Zobrazit jako",
    colValue: "Hodnota",
    colEnabled: "Povoleno",
    as_switch: "Spínač",
    as_light: "Světlo",
    as_button: "Tlačítko",
    as_motion: "Pohyb",
    as_door: "Dveře",
    as_window: "Okno",
    as_contact: "Kontakt",
    as_outlet: "Zásuvka",
    as_garage_door: "Garážová vrata",
    as_occupancy: "Přítomnost",
    as_smoke: "Kouř",
    as_moisture: "Vlhkost",
    as_plain: "Binární senzor",
    more: "Další nastavení",
    inverted: "Invertovat: sepnuto při rozpojeném kontaktu",
    events: "Události stisků pro automatizace",
    event_single: "Krátký stisk",
    event_double: "Dvojitý stisk",
    event_long: "Dlouhý stisk",
    eventOff: "Vypnuto",
    eventScan: "Sleduje Home Assistant",
    eventCounter: "Počítá program PLC",
    counterVariable: "proměnná s počtem",
    scanNote: "Sleduje Home Assistant: stisk kratší než interval rychlého čtení může uniknout.",
    control: "Jak ho Home Assistant ovládá",
    control_auto: "Automaticky: povelovými proměnnými, pokud nějaké má, jinak přímým zápisem",
    control_commands: "Povelovými proměnnými",
    control_direct: "Přímým zápisem do výstupu",
    control_front_button: "Stiskem jeho tlačítka na modulu",
    control_never: "Nikdy: entita stav jen zobrazuje",
    commands: "Povelové proměnné",
    command_on: "Zapnout",
    command_off: "Vypnout",
    command_toggle: "Přepnout",
    command_level: "Úroveň (%)",
    variable: "název proměnné",
    save: "Uložit",
    applyFile: "Použít soubor",
    discard: "Zahodit",
    unapplied:
      "Soubor obsahuje změny provedené mimo tuto stránku, které ještě nejsou použité. Uložením se použijí také.",
    fileErrors:
      "Konfigurační soubor obsahuje chyby. Opravte ho a načtěte znovu; do té doby tu nejde nic měnit.",
    line: "řádek {n}",
    reload: "Načíst znovu",
    noFile:
      "Toto PLC zatím nemá konfigurační soubor: nepodařilo se přečíst rozložení jeho programu.",
    notLoaded: "Toto PLC není v Home Assistantu načtené.",
    noEntries: "Není nastavené žádné PLC.",
    dialogTitle: "Uložit a použít",
    dialogIntro: "Změny se zapíšou do konfiguračního souboru a použijí:",
    planAdded: "přibude entit: {n}",
    planChanged: "změní se entit: {n} (z toho s jiným názvem: {r})",
    planRemoved: "odebere se entit: {n}",
    planReplaced: "nahradí se entitou jiného typu: {n} (jejich historie začne znovu)",
    planEnabled: "povolí se entit: {n}",
    planDisabled: "zakáže se entit: {n}",
    planNewModules: "moduly z PLC doplněné do souboru: {n}",
    planReplacedModules: "vyměněné moduly, které dostanou novou adresu: {list}",
    planFileOnly: "Žádná entita se nezmění; upraví se jen soubor.",
    renameIds: "Přejmenovat také ID entit, kterým se změnil název",
    renameIdsNote:
      "Automatizace a dashboardy, které používají stará ID entit, pak musíte upravit ručně.",
    cancel: "Zrušit",
    apply: "Použít",
    applying: "Používá se…",
    close: "Zavřít",
    applied: "Uloženo a použito.",
    nothingToChange: "Není co měnit.",
    fileChanged:
      "Konfigurační soubor se mezitím změnil a načetl se znovu. Zkontrolujte své změny a uložte je znovu.",
    cannotSave: "Tohle nejde uložit",
    emptyName: "{what}: jméno nesmí být prázdné",
    emptyCounter: "{what}: {event} počítá program PLC, ale není vybraná proměnná",
    showEntity: "Zobrazit entitu",
    back: "Zpět na moduly",
    menu: "Nabídka",
    overview: "Přehled",
    tabModules: "Moduly",
    tabVariables: "Proměnné",
    ovType: "Typ",
    ovNames: "Názvy proměnných",
    ovNames_plc: "ze souboru .pub uloženého v PLC",
    ovNames_file: "z nahraného souboru .pub",
    ovNames_none: "žádné: soubor .pub není načtený",
    ovSpeed: "Rychlost aktualizace",
    ovSpeedValue: "pauza po přečtení všech hodnot {n} ms",
    ovSpeedFast: "tlačítka a pohybová čidla každých {m} ms",
    ovUnsupported: "Zatím nepodporované moduly",
    ovUnsupportedValue: "{n} (kódy typů {codes})",
    ovVariablesCount:
      "{n}: na vstupech a výstupech {io}, povelových {cmd}, ostatních {free}, přidaných ručně {own}",
    vSearch: "Hledat podle názvu nebo adresy",
    vAll: "Vše",
    vList_inputs_outputs: "Na vstupech a výstupech",
    vList_attached: "Povelové",
    vList_free: "Ostatní",
    vList_own: "Přidané ručně",
    vReg_X: "X vstupy",
    vReg_Y: "Y výstupy",
    vReg_R: "R paměť",
    vReg_S: "S systém",
    colVar: "Proměnná",
    colAddress: "Adresa",
    colType: "Typ",
    colUsedBy: "Patří k",
    vAccess_read_only: "jen ke čtení",
    vAccess_write_only: "jen k zápisu",
    vByHand: "připojeno ručně",
    vShown: "Zobrazeno {n} z {m}. Zužte výběr hledáním nebo filtrem.",
    ovPlc: "PLC",
    ovConnected: "připojeno",
    ovNotConnected: "nepřipojeno",
    ovModules: "Moduly",
    ovModulesAbsent: "{n}, z toho nejsou v programu PLC: {m}",
    ovEntities: "Entity",
    ovEntitiesCount: "povolených {n}, zakázaných {m}",
    ovFile: "Konfigurační soubor",
    ovFileApplied: "To, co je v souboru, je použité.",
    ovFileUnapplied: "V souboru jsou změny, které ještě nejsou použité.",
    ovRules: "Pravidla",
    ovVariables: "Proměnné",
    ovFileOnly:
      "Pravidla a proměnné se mění jen v souboru, libovolným editorem. Soubor pak použijte.",
    ovMore: "Další možnosti v nabídce Nastavit",
    ovMoreText:
      "Pojmenování modulů, vstupů a výstupů podle programu PLC, načtení názvů proměnných, rychlost aktualizace a stažení diagnostiky najdete v nabídce Nastavit na stránce integrace.",
    ovOpen: "Otevřít integraci",
  },
  sk: {
    search: "Hľadať podľa názvu, typu alebo adresy",
    nothingFound: "Nič nezodpovedá.",
    moduleName: "Názov modulu",
    notInProgram: "nie je v programe PLC",
    notPlaced: "program PLC ho nepoužíva",
    mType: "Typ",
    mCib: "Adresa na zbernici CIB",
    mPosition: "Pozícia v PLC",
    mId: "ID v konfiguračnom súbore",
    mProgram: "Názov v programe PLC",
    colWhat: "Vstup / výstup",
    dirInput: "vstup",
    dirOutput: "výstup",
    colName: "Názov",
    colAs: "Zobraziť ako",
    colValue: "Hodnota",
    colEnabled: "Povolené",
    as_switch: "Spínač",
    as_light: "Svetlo",
    as_button: "Tlačidlo",
    as_motion: "Pohyb",
    as_door: "Dvere",
    as_window: "Okno",
    as_contact: "Kontakt",
    as_outlet: "Zásuvka",
    as_garage_door: "Garážová brána",
    as_occupancy: "Prítomnosť",
    as_smoke: "Dym",
    as_moisture: "Vlhkosť",
    as_plain: "Binárny senzor",
    more: "Ďalšie nastavenia",
    inverted: "Invertovať: zopnuté pri rozpojenom kontakte",
    events: "Udalosti stlačení pre automatizácie",
    event_single: "Krátke stlačenie",
    event_double: "Dvojité stlačenie",
    event_long: "Dlhé stlačenie",
    eventOff: "Vypnuté",
    eventScan: "Sleduje Home Assistant",
    eventCounter: "Počíta program PLC",
    counterVariable: "premenná s počtom",
    scanNote: "Sleduje Home Assistant: stlačenie kratšie než interval rýchleho čítania môže uniknúť.",
    control: "Ako ho Home Assistant ovláda",
    control_auto: "Automaticky: povelovými premennými, ak nejaké má, inak priamym zápisom",
    control_commands: "Povelovými premennými",
    control_direct: "Priamym zápisom do výstupu",
    control_front_button: "Stlačením jeho tlačidla na module",
    control_never: "Nikdy: entita stav len zobrazuje",
    commands: "Povelové premenné",
    command_on: "Zapnúť",
    command_off: "Vypnúť",
    command_toggle: "Prepnúť",
    command_level: "Úroveň (%)",
    variable: "názov premennej",
    save: "Uložiť",
    applyFile: "Použiť súbor",
    discard: "Zahodiť",
    unapplied:
      "Súbor obsahuje zmeny vykonané mimo tejto stránky, ktoré ešte nie sú použité. Uložením sa použijú tiež.",
    fileErrors:
      "Konfiguračný súbor obsahuje chyby. Opravte ho a načítajte znova; dovtedy sa tu nedá nič meniť.",
    line: "riadok {n}",
    reload: "Načítať znova",
    noFile:
      "Toto PLC zatiaľ nemá konfiguračný súbor: nepodarilo sa prečítať rozloženie jeho programu.",
    notLoaded: "Toto PLC nie je v Home Assistante načítané.",
    noEntries: "Nie je nastavené žiadne PLC.",
    dialogTitle: "Uložiť a použiť",
    dialogIntro: "Zmeny sa zapíšu do konfiguračného súboru a použijú:",
    planAdded: "pribudne entít: {n}",
    planChanged: "zmení sa entít: {n} (z toho s iným názvom: {r})",
    planRemoved: "odoberie sa entít: {n}",
    planReplaced: "nahradí sa entitou iného typu: {n} (ich história začne znovu)",
    planEnabled: "povolí sa entít: {n}",
    planDisabled: "zakáže sa entít: {n}",
    planNewModules: "moduly z PLC doplnené do súboru: {n}",
    planReplacedModules: "vymenené moduly, ktoré dostanú novú adresu: {list}",
    planFileOnly: "Žiadna entita sa nezmení; upraví sa len súbor.",
    renameIds: "Premenovať aj ID entít, ktorým sa zmenil názov",
    renameIdsNote:
      "Automatizácie a dashboardy, ktoré používajú staré ID entít, potom musíte upraviť ručne.",
    cancel: "Zrušiť",
    apply: "Použiť",
    applying: "Používa sa…",
    close: "Zavrieť",
    applied: "Uložené a použité.",
    nothingToChange: "Nie je čo meniť.",
    fileChanged:
      "Konfiguračný súbor sa medzitým zmenil a načítal sa znova. Skontrolujte svoje zmeny a uložte ich znova.",
    cannotSave: "Toto sa nedá uložiť",
    emptyName: "{what}: meno nesmie byť prázdne",
    emptyCounter: "{what}: {event} počíta program PLC, ale nie je vybraná premenná",
    showEntity: "Zobraziť entitu",
    back: "Späť na moduly",
    menu: "Ponuka",
    overview: "Prehľad",
    tabModules: "Moduly",
    tabVariables: "Premenné",
    ovType: "Typ",
    ovNames: "Názvy premenných",
    ovNames_plc: "zo súboru .pub uloženého v PLC",
    ovNames_file: "z nahraného súboru .pub",
    ovNames_none: "žiadne: súbor .pub nie je načítaný",
    ovSpeed: "Rýchlosť aktualizácie",
    ovSpeedValue: "pauza po prečítaní všetkých hodnôt {n} ms",
    ovSpeedFast: "tlačidlá a pohybové snímače každých {m} ms",
    ovUnsupported: "Zatiaľ nepodporované moduly",
    ovUnsupportedValue: "{n} (kódy typov {codes})",
    ovVariablesCount:
      "{n}: na vstupoch a výstupoch {io}, povelových {cmd}, ostatných {free}, pridaných ručne {own}",
    vSearch: "Hľadať podľa názvu alebo adresy",
    vAll: "Všetko",
    vList_inputs_outputs: "Na vstupoch a výstupoch",
    vList_attached: "Povelové",
    vList_free: "Ostatné",
    vList_own: "Pridané ručne",
    vReg_X: "X vstupy",
    vReg_Y: "Y výstupy",
    vReg_R: "R pamäť",
    vReg_S: "S systém",
    colVar: "Premenná",
    colAddress: "Adresa",
    colType: "Typ",
    colUsedBy: "Patrí k",
    vAccess_read_only: "len na čítanie",
    vAccess_write_only: "len na zápis",
    vByHand: "pripojené ručne",
    vShown: "Zobrazených {n} z {m}. Zúžte výber hľadaním alebo filtrom.",
    ovPlc: "PLC",
    ovConnected: "pripojené",
    ovNotConnected: "nepripojené",
    ovModules: "Moduly",
    ovModulesAbsent: "{n}, z toho nie sú v programe PLC: {m}",
    ovEntities: "Entity",
    ovEntitiesCount: "povolených {n}, zakázaných {m}",
    ovFile: "Konfiguračný súbor",
    ovFileApplied: "To, čo je v súbore, je použité.",
    ovFileUnapplied: "V súbore sú zmeny, ktoré ešte nie sú použité.",
    ovRules: "Pravidlá",
    ovVariables: "Premenné",
    ovFileOnly:
      "Pravidlá a premenné sa menia len v súbore, ľubovoľným editorom. Súbor potom použite.",
    ovMore: "Ďalšie možnosti v ponuke Konfigurovať",
    ovMoreText:
      "Pomenovanie modulov, vstupov a výstupov podľa programu PLC, načítanie názvov premenných, rýchlosť aktualizácie a stiahnutie diagnostiky nájdete v ponuke Konfigurovať na stránke integrácie.",
    ovOpen: "Otvoriť integráciu",
  },
};

const EVENTS = ["single", "double", "long"];
// the order of a module's rows: what is switched and named most comes first
const ROLE_ORDER = ["relay", "dimmer", "input", "button", "led", "temperature", "analog_temperature", "humidity", "local_switch"];
const roleRank = (role) => {
  const rank = ROLE_ORDER.indexOf(role);
  return rank < 0 ? ROLE_ORDER.length : rank;
};
const ICONS = {
  menu: "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",
  back: "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z",
  down: "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
};
// what was changed and not saved yet, by PLC: it outlives a visit to another page
const DRAFTS = new Map();

const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]
  );
const icon = (name) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
// a name from the PLC program, in the one look such names have; it may break after "_"
const plcName = (name) => `<code class="plc">${esc(name).replace(/_/g, "_<wbr>")}</code>`;
const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
const editKey = (module, key, field) => JSON.stringify([module, key ?? null, field]);

const STYLE = `
:host {
  display: flex; flex-direction: column; height: 100vh; overflow: hidden;
  background: var(--primary-background-color); color: var(--primary-text-color);
  font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, Roboto, sans-serif));
  font-size: 14px; -webkit-font-smoothing: antialiased;
}
* { box-sizing: border-box; }
svg { width: 24px; height: 24px; fill: currentColor; display: block; }
button, input, select { font: inherit; color: inherit; }
header {
  display: flex; align-items: center; gap: 8px; flex: none;
  height: var(--header-height, 56px); padding: 0 12px;
  background: var(--app-header-background-color, var(--primary-color));
  color: var(--app-header-text-color, #fff);
  border-bottom: 1px solid var(--app-header-border-bottom, transparent);
}
header h1 { font-size: 20px; font-weight: 400; margin: 0 4px; white-space: nowrap; }
header .file {
  flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 12px; opacity: .75;
}
header select {
  background: transparent; border: 1px solid currentColor; border-radius: 6px; padding: 4px 6px;
  max-width: 40vw;
}
header select option { color: var(--primary-text-color); background: var(--card-background-color); }
.icon-button {
  width: 40px; height: 40px; flex: none; display: grid; place-items: center;
  border: 0; border-radius: 50%; background: transparent; cursor: pointer; color: inherit;
}
.icon-button:hover { background: rgba(127,127,127,.18); }
.button {
  border: 0; border-radius: 18px; padding: 8px 16px; cursor: pointer; white-space: nowrap;
  background: transparent; font-weight: 500;
}
.button:hover:not(:disabled) { background: rgba(127,127,127,.18); }
.button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
.button.primary:hover:not(:disabled) { filter: brightness(1.1); background: var(--primary-color); }
header .button.primary { box-shadow: 0 0 0 1px var(--app-header-background-color, transparent), 0 0 0 2px currentColor; }
header .button.primary:disabled { box-shadow: none; }
.button:disabled { opacity: .45; cursor: default; }
main { flex: 1; min-height: 0; display: flex; }
.banner {
  flex: none; padding: 10px 16px; display: flex; gap: 12px; align-items: flex-start;
  border-bottom: 1px solid var(--divider-color);
  background: color-mix(in srgb, var(--warning-color, #ffa600) 16%, var(--card-background-color));
}
.banner.error { background: color-mix(in srgb, var(--error-color, #db4437) 14%, var(--card-background-color)); }
.banner .text { flex: 1; }
.banner ul { margin: 6px 0 0; padding-left: 20px; font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 13px; }
.message { margin: 48px auto; padding: 0 24px; max-width: 520px; text-align: center; color: var(--secondary-text-color); font-size: 16px; }
nav {
  width: 320px; flex: none; display: flex; flex-direction: column;
  border-right: 1px solid var(--divider-color); background: var(--card-background-color);
}
nav .search { padding: 12px; border-bottom: 1px solid var(--divider-color); }
.field {
  width: 100%; padding: 8px 10px; border-radius: 6px; outline: none;
  border: 1px solid var(--divider-color); background: var(--primary-background-color);
}
.field:hover { border-color: var(--secondary-text-color); }
.field:focus { border-color: var(--primary-color); box-shadow: 0 0 0 1px var(--primary-color); }
.field.invalid { border-color: var(--error-color, #db4437); }
select.field { padding-right: 4px; }
nav ul { list-style: none; margin: 0; padding: 4px 0; overflow-y: auto; flex: 1; }
nav li {
  padding: 9px 16px; cursor: pointer; display: grid; grid-template-columns: 1fr auto; gap: 2px 8px;
  border-left: 3px solid transparent;
}
nav li:hover { background: rgba(127,127,127,.1); }
nav li.selected { border-left-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
nav li .name { font-size: 15px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
nav li .sub { grid-column: 1; color: var(--secondary-text-color); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
nav li.absent .name { color: var(--secondary-text-color); }
.badge {
  grid-row: 1 / span 2; grid-column: 2; align-self: center; min-width: 22px; height: 22px; padding: 0 7px;
  border-radius: 11px; background: var(--primary-color); color: var(--text-primary-color, #fff);
  font-size: 12px; font-weight: 500; display: grid; place-items: center;
}
.tabs {
  flex: none; display: flex; padding: 0 8px; background: var(--card-background-color); overflow-x: auto;
  border-bottom: 1px solid var(--divider-color);
}
.tabs button {
  border: 0; background: transparent; cursor: pointer; padding: 13px 18px 11px; font-weight: 500;
  color: var(--secondary-text-color); border-bottom: 2px solid transparent; white-space: nowrap;
}
.card.vars { max-width: 1100px; }
.vars .tools { padding: 12px 16px; display: grid; gap: 10px; border-bottom: 1px solid var(--divider-color); }
.vars .tools .field { max-width: 420px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.pick {
  border: 1px solid var(--divider-color); border-radius: 16px; background: transparent; cursor: pointer;
  padding: 5px 12px; white-space: nowrap;
}
.pick span { color: var(--secondary-text-color); margin-left: 4px; font-size: 12px; }
.pick:hover { border-color: var(--secondary-text-color); }
.pick.on { border-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 16%, transparent); }
.vgrid { display: grid; grid-template-columns: minmax(180px, 2fr) 110px 110px minmax(140px, 1.4fr) minmax(70px, 110px); gap: 0 12px; align-items: center; }
.vrow { padding: 7px 16px; border-top: 1px solid var(--divider-color); }
.columns + .vrows > .vrow:first-child { border-top: 0; }
.vrow .sub { color: var(--secondary-text-color); font-size: 12px; }
.vowner { min-width: 0; display: grid; }
.vaddr { font-variant-numeric: tabular-nums; white-space: nowrap; }
.link { border: 0; background: transparent; padding: 0; cursor: pointer; text-align: left; color: var(--primary-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.link:hover { text-decoration: underline; }
.vrows .empty { padding: 16px; color: var(--secondary-text-color); }
:host([narrow]) .vgrid.vrow { grid-template-columns: 1fr auto; gap: 2px 12px; grid-template-areas: "name value" "addr type" "owner owner"; }
:host([narrow]) .vrow .vname { grid-area: name; }
:host([narrow]) .vrow .state { grid-area: value; }
:host([narrow]) .vrow .vaddr { grid-area: addr; color: var(--secondary-text-color); font-size: 12px; }
:host([narrow]) .vrow .vtype { grid-area: type; color: var(--secondary-text-color); font-size: 12px; text-align: right; }
:host([narrow]) .vrow .vowner { grid-area: owner; }
.tabs button:hover { color: var(--primary-text-color); }
.tabs button.on { color: var(--primary-color); border-bottom-color: var(--primary-color); }
.card.overview { padding: 16px; max-width: 760px; line-height: 1.5; }
.card.overview h2 { margin: 0 0 8px; font-size: 18px; font-weight: 400; }
.card.overview p { margin: 0 0 10px; }
.card.overview p:last-child { margin-bottom: 0; }
.card.overview dl:last-child { margin-bottom: 0; }
.card.overview code { font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 13px; overflow-wrap: anywhere; }
.card.overview dl { display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; margin: 0 0 10px; }
.card.overview dt { color: var(--secondary-text-color); }
.card.overview dd { margin: 0; }
.card.overview .note { color: var(--secondary-text-color); font-size: 13px; }
.card.overview .ok { color: var(--success-color, #43a047); }
.card.overview .bad { color: var(--error-color, #db4437); }
nav .empty { padding: 16px; color: var(--secondary-text-color); }
section { flex: 1; min-width: 0; overflow-y: auto; padding: 16px 16px 48px; }
.card {
  background: var(--card-background-color); max-width: 1100px; margin: 0 auto 16px;
  border-radius: var(--ha-card-border-radius, 12px);
  border: 1px solid var(--ha-card-border-color, var(--divider-color));
}
.head { padding: 16px; display: grid; gap: 8px; }
.head label { font-size: 12px; color: var(--secondary-text-color); }
.head .field { font-size: 18px; max-width: 520px; }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 4px 16px; margin: 4px 0 0; font-size: 13px; }
.facts dt { color: var(--secondary-text-color); }
.facts dd { margin: 0; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; gap: 6px 8px; color: var(--secondary-text-color); font-size: 13px; }
.chip { padding: 2px 9px; border-radius: 10px; background: var(--secondary-background-color); white-space: nowrap; }
.chip.warn { background: color-mix(in srgb, var(--warning-color, #ffa600) 28%, transparent); color: var(--primary-text-color); }
/* a name from the PLC program looks the same wherever it stands */
code.plc, .details input[list] { font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 12px; }
code.plc {
  padding: 1px 5px; border-radius: 4px; color: var(--primary-text-color);
  background: color-mix(in srgb, var(--primary-color) 14%, transparent);
  overflow-wrap: anywhere; -webkit-box-decoration-break: clone; box-decoration-break: clone;
}
.grid { display: grid; grid-template-columns: minmax(200px, 1.2fr) minmax(170px, 1.3fr) 140px minmax(70px, 100px) 60px 40px; gap: 0 12px; align-items: center; }
.columns { padding: 8px 16px; font-size: 12px; color: var(--secondary-text-color); border-bottom: 1px solid var(--divider-color); }
.columns span:nth-child(5) { text-align: center; }
.row { padding: 8px 16px 8px 13px; border-left: 3px solid transparent; border-top: 1px solid var(--divider-color); }
.columns + .row { border-top: 0; }
.row.changed { border-left-color: var(--primary-color); }
.row.absent > * { opacity: .5; }
.row.absent:focus-within > * { opacity: 1; }
.what { min-width: 0; }
.what .key { color: var(--secondary-text-color); margin-left: 4px; font-size: 12px; }
.what .label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.what .sub { color: var(--secondary-text-color); font-size: 12px; overflow-wrap: anywhere; line-height: 1.5; margin-top: 2px; }
.state {
  border: 0; background: transparent; padding: 4px 0; text-align: left; cursor: pointer; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--primary-text-color);
}
.state:hover { color: var(--primary-color); text-decoration: underline; }
.state.on { color: var(--state-active-color, var(--primary-color)); font-weight: 500; }
.switch { justify-self: center; position: relative; width: 36px; height: 20px; }
.switch input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; z-index: 1; }
.switch i { position: absolute; inset: 3px 0; border-radius: 7px; background: var(--switch-unchecked-track-color, #9e9e9e); opacity: .5; transition: background .15s; }
.switch b { position: absolute; top: 0; left: 0; width: 20px; height: 20px; border-radius: 50%; background: var(--switch-unchecked-button-color, #fafafa); box-shadow: 0 1px 3px rgba(0,0,0,.4); transition: transform .15s, background .15s; }
.switch input:checked ~ i { background: var(--switch-checked-track-color, var(--primary-color)); }
.switch input:checked ~ b { transform: translateX(16px); background: var(--switch-checked-button-color, var(--primary-color)); }
.switch input:focus-visible ~ b { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.more svg { transition: transform .15s; }
.more[aria-expanded="true"] svg { transform: rotate(180deg); }
.details {
  padding: 4px 16px 16px 16px; display: grid; gap: 14px;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  background: color-mix(in srgb, var(--secondary-background-color) 55%, transparent);
  border-left: 3px solid transparent;
}
[hidden] { display: none !important; }
.details.changed { border-left-color: var(--primary-color); }
.details h3 { margin: 12px 0 6px; font-size: 12px; font-weight: 500; color: var(--secondary-text-color); text-transform: none; }
.details .pair { display: grid; grid-template-columns: 110px 1fr; gap: 6px 8px; align-items: center; margin-bottom: 6px; }
.details .triple { display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 6px 8px; align-items: center; margin-bottom: 6px; }
.details .triple select + span { display: none; }
.details .triple input { grid-column: 2; }
.details .note { color: var(--secondary-text-color); font-size: 12px; margin-top: 4px; }
.check { display: flex; gap: 8px; align-items: center; cursor: pointer; margin-top: 12px; }
.check input { width: 18px; height: 18px; accent-color: var(--primary-color); margin: 0; flex: none; }
dialog {
  border: 0; border-radius: var(--ha-dialog-border-radius, 16px); padding: 0; width: min(520px, calc(100vw - 32px));
  background: var(--card-background-color); color: var(--primary-text-color);
  box-shadow: 0 10px 40px rgba(0,0,0,.4);
}
dialog::backdrop { background: rgba(0,0,0,.45); }
dialog h2 { margin: 0; padding: 20px 24px 8px; font-size: 20px; font-weight: 400; }
dialog .body { padding: 4px 24px 8px; line-height: 1.5; max-height: 60vh; overflow-y: auto; }
dialog ul { margin: 8px 0; padding-left: 20px; }
dialog .problems { font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 13px; }
dialog .note { color: var(--secondary-text-color); font-size: 12px; margin: 2px 0 0 26px; }
dialog .actions { display: flex; justify-content: flex-end; gap: 8px; padding: 12px 16px 16px; }
:host([narrow]) nav { width: 100%; border-right: 0; }
:host([narrow]) main.module nav, :host([narrow]) main.list section { display: none; }
:host([narrow]) header .file { display: none; }
:host([narrow]) nav li.selected { border-left-color: transparent; background: none; }
:host([narrow]) header h1 { flex: 1; }
:host([narrow]) section { padding: 8px 8px 48px; }
:host([narrow]) .columns { display: none; }
:host([narrow]) .grid.row {
  grid-template-columns: 1fr 60px 40px; gap: 8px 12px;
  grid-template-areas: "what enabled more" "name name name" "as state state";
}
:host([narrow]) .row .what { grid-area: what; }
:host([narrow]) .row .name { grid-area: name; }
:host([narrow]) .row .as { grid-area: as; }
:host([narrow]) .row .state { grid-area: state; }
:host([narrow]) .row .switch { grid-area: enabled; }
:host([narrow]) .row .more { grid-area: more; }
`;

class EpsnetEditorPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._entries = null;
    this._entryId = null;
    this._data = null;
    this._edits = new Map();
    this._selected = null;
    this._open = new Set();
    this._filter = "";
    this._view = "list";
    this._tab = "overview";
    this._varFilter = { words: "", list: "", register: "" };
    this._busy = false;
    this._loadError = null;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._renderShell();
      this._loadEntries();
    } else {
      this._updateStates();
    }
  }

  set narrow(value) {
    this._narrow = Boolean(value);
    this.toggleAttribute("narrow", this._narrow);
    if (this._hass) this._renderHeader();
  }

  set panel(_value) {}
  set route(_value) {}

  // -- texts ---------------------------------------------------------------

  _t(key, values = {}) {
    const language = (this._hass?.language || "en").split("-")[0];
    let text = (TEXTS[language] || TEXTS.en)[key] ?? TEXTS.en[key] ?? key;
    for (const [name, value] of Object.entries(values)) text = text.replace(`{${name}}`, value);
    return text;
  }

  // -- data ----------------------------------------------------------------

  async _loadEntries() {
    try {
      this._entries = await this._hass.callWS({ type: "epsnet/editor/entries" });
    } catch (err) {
      this._entries = [];
      this._loadError = err.message || String(err);
    }
    const loaded = this._entries.filter((entry) => entry.loaded);
    this._entryId = (loaded[0] || this._entries[0])?.entry_id ?? null;
    this._renderHeader();
    if (this._entryId) await this._load();
    else this._renderBody();
  }

  async _load() {
    this._loadError = null;
    try {
      this._data = await this._hass.callWS({
        type: "epsnet/editor/load",
        entry_id: this._entryId,
        language: this._hass.language,
      });
    } catch (err) {
      this._data = null;
      this._loadError = err.code === "not_loaded" ? this._t("notLoaded") : err.message || String(err);
    }
    this._edits = DRAFTS.get(this._entryId) || new Map();
    DRAFTS.set(this._entryId, this._edits);
    // an edit that is what the file says by now is none
    for (const key of [...this._edits.keys()]) {
      const [module, channel, field] = JSON.parse(key);
      const original = this._original(module, channel, field);
      if (original === undefined || same(original, this._edits.get(key))) this._edits.delete(key);
    }
    const modules = this._data?.modules || [];
    if (!modules.some((module) => module.id === this._selected)) {
      this._selected = modules[0]?.id ?? null;
    }
    this._renderHeader();
    this._renderBody();
  }

  _module(id) {
    return this._data?.modules?.find((module) => module.id === id);
  }

  _channel(moduleId, key) {
    return this._module(moduleId)?.channels.find((channel) => channel.key === key);
  }

  _original(moduleId, key, field) {
    const target = key === null ? this._module(moduleId) : this._channel(moduleId, key);
    if (!target || !(field in target)) return undefined;
    return target[field];
  }

  _current(moduleId, key, field) {
    const edit = editKey(moduleId, key, field);
    return this._edits.has(edit) ? this._edits.get(edit) : this._original(moduleId, key, field);
  }

  _set(moduleId, key, field, value) {
    const edit = editKey(moduleId, key, field);
    if (same(value, this._original(moduleId, key, field))) this._edits.delete(edit);
    else this._edits.set(edit, value);
    this._markChanges();
  }

  _editList() {
    return [...this._edits.entries()].map(([edit, value]) => {
      const [module, key, field] = JSON.parse(edit);
      return { module, key, field, value };
    });
  }

  _editCount(moduleId, key) {
    let count = 0;
    for (const edit of this._edits.keys()) {
      const [module, channel] = JSON.parse(edit);
      if (module === moduleId && (key === undefined || channel === key)) count += 1;
    }
    return count;
  }

  // what an input or output is shown as when its own `as:` says nothing
  _impliedAs(channel) {
    return channel.as_default ?? (channel.role === "relay" ? "switch" : "plain");
  }

  _shownAs(moduleId, channel) {
    return this._current(moduleId, channel.key, "as") ?? this._impliedAs(channel);
  }

  _isButton(moduleId, channel) {
    return (
      channel.role === "button" ||
      (channel.role === "input" && this._current(moduleId, channel.key, "as") === "button")
    );
  }

  // -- rendering -----------------------------------------------------------

  _renderShell() {
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>
      <header></header><div class="banners"></div><div class="tabs" hidden></div><main class="list"></main>
      <datalist id="bits"></datalist><datalist id="numbers"></datalist><dialog></dialog>`;
    const root = this.shadowRoot;
    root.querySelector("header").addEventListener("click", (event) => this._headerClick(event));
    root.querySelector("header").addEventListener("change", (event) => {
      if (event.target.matches("select.plc")) {
        this._entryId = event.target.value;
        this._selected = null;
        this._load();
      }
    });
    root.querySelector(".banners").addEventListener("click", (event) => {
      if (event.target.closest("[data-action=reload]")) this._load();
    });
    root.querySelector(".tabs").addEventListener("click", (event) => {
      const tab = event.target.closest("[data-tab]")?.dataset.tab;
      if (!tab || tab === this._tab) return;
      this._tab = tab;
      this._view = "list";
      this._renderHeader();
      this._renderBody();
    });
    const main = root.querySelector("main");
    main.addEventListener("input", (event) => this._onInput(event));
    main.addEventListener("change", (event) => this._onChange(event));
    main.addEventListener("click", (event) => this._onClick(event));
    this._renderHeader();
  }

  _renderHeader() {
    const header = this.shadowRoot.querySelector("header");
    if (!header) return;
    const inModule = this._narrow && this._tab === "modules" && this._view === "module";
    const entries = this._entries || [];
    const count = this._edits.size;
    const canEdit = Boolean(this._data?.modules);
    const label = count
      ? `${this._t("save")} (${count})`
      : this._data?.unapplied && canEdit
        ? this._t("applyFile")
        : this._t("save");
    header.innerHTML = `
      ${
        inModule
          ? `<button class="icon-button" data-action="back" title="${esc(this._t("back"))}">${icon("back")}</button>`
          : this._narrow
            ? `<button class="icon-button" data-action="menu" title="${esc(this._t("menu"))}">${icon("menu")}</button>`
            : ""
      }
      <h1>EPSNET</h1>
      ${
        entries.length > 1
          ? `<select class="plc">${entries
              .map(
                (entry) =>
                  `<option value="${esc(entry.entry_id)}" ${entry.entry_id === this._entryId ? "selected" : ""}>${esc(entry.title)}</option>`
              )
              .join("")}</select>`
          : ""
      }
      <span class="file" title="${esc(this._data?.file || "")}">${esc(this._data?.file || "")}</span>
      <button class="button" data-action="discard" ${count && !this._busy ? "" : "disabled"}>${esc(this._t("discard"))}</button>
      <button class="button primary" data-action="save" ${
        canEdit && !this._busy && (count || this._data?.unapplied) ? "" : "disabled"
      }>${esc(label)}</button>`;
    this._renderTabs();
  }

  // the tabs: the overview, and the modules; out of the way inside a module on a narrow screen
  _renderTabs() {
    const tabs = this.shadowRoot.querySelector(".tabs");
    if (!tabs) return;
    const modules = this._data?.problems ? null : this._data?.modules;
    const inModule = this._narrow && this._tab === "modules" && this._view === "module";
    tabs.hidden = !modules || Boolean(this._loadError) || inModule;
    if (tabs.hidden) return;
    tabs.innerHTML = [
      ["overview", this._t("overview")],
      ["modules", `${this._t("tabModules")} (${modules.length})`],
      ["variables", `${this._t("tabVariables")} (${this._data.variables.length})`],
    ]
      .map(
        ([tab, label]) =>
          `<button data-tab="${tab}" class="${tab === this._tab ? "on" : ""}" role="tab" aria-selected="${
            tab === this._tab
          }">${esc(label)}</button>`
      )
      .join("");
  }

  _renderBody() {
    const root = this.shadowRoot;
    const banners = root.querySelector(".banners");
    const main = root.querySelector("main");
    const data = this._data;
    banners.innerHTML = "";
    if (!this._entries?.length || this._loadError || !data || !data.file) {
      const text = this._loadError || (!this._entries?.length ? this._t("noEntries") : this._t("noFile"));
      main.innerHTML = `<div class="message">${esc(text)}</div>`;
      return;
    }
    if (data.problems) {
      banners.innerHTML = `<div class="banner error"><div class="text">${esc(this._t("fileErrors"))}
        <ul>${data.problems
          .slice(0, 12)
          .map((problem) => `<li>${esc(this._t("line", { n: problem.line }))}: ${esc(problem.message)}</li>`)
          .join("")}${data.problems.length > 12 ? `<li>… (+${data.problems.length - 12})</li>` : ""}</ul></div>
        <button class="button" data-action="reload">${esc(this._t("reload"))}</button></div>`;
      main.innerHTML = "";
      return;
    }
    if (data.unapplied) {
      banners.innerHTML = `<div class="banner"><div class="text">${esc(this._t("unapplied"))}</div></div>`;
    }
    root.querySelector("#bits").innerHTML = data.bits.map((name) => `<option value="${esc(name)}">`).join("");
    root.querySelector("#numbers").innerHTML = data.numbers
      .map((name) => `<option value="${esc(name)}">`)
      .join("");
    if (this._tab === "overview") {
      main.className = "overview";
      main.innerHTML = `<section>${this._overviewHtml()}</section>`;
      return;
    }
    if (this._tab === "variables") {
      main.className = "variables";
      main.innerHTML = `<section>${this._variablesHtml()}</section>`;
      this._renderVariables();
      return;
    }
    main.className = this._view;
    main.innerHTML = `<nav>
        <div class="search"><input class="field" type="search" data-role="search"
          placeholder="${esc(this._t("search"))}" value="${esc(this._filter)}"></div>
        <ul></ul>
      </nav><section></section>`;
    this._renderList();
    this._renderModule();
  }

  _matches(module) {
    const words = this._filter.trim().toLowerCase();
    if (!words) return true;
    const texts = [module.name, module.type, module.cib_address, module.id, module.program_name];
    for (const channel of module.channels) texts.push(channel.name, channel.program_name);
    return texts.some((text) => text && text.toLowerCase().includes(words));
  }

  _renderList() {
    const list = this.shadowRoot.querySelector("nav ul");
    if (!list) return;
    const modules = this._data.modules.filter((module) => this._matches(module));
    list.innerHTML = modules.length
      ? modules
          .map((module) => {
            const name = this._current(module.id, null, "name");
            const count = this._editCount(module.id);
            const where = module.cib_address || module.position || "";
            return `<li data-module="${esc(module.id)}" class="${module.id === this._selected ? "selected" : ""} ${
              module.in_program ? "" : "absent"
            }">
              <span class="name">${esc(name)}</span>
              <span class="sub">${esc(module.type)}${where ? " · " + esc(where) : ""}${
                module.in_program ? "" : " · " + esc(this._t("notInProgram"))
              }</span>
              ${count ? `<span class="badge">${count}</span>` : ""}
            </li>`;
          })
          .join("")
      : `<div class="empty">${esc(this._t("nothingFound"))}</div>`;
  }

  _renderModule() {
    const section = this.shadowRoot.querySelector("section");
    if (!section || this._tab !== "modules") return;
    const module = this._module(this._selected);
    if (!module) {
      section.innerHTML = "";
      return;
    }
    const fact = (label, value, fromProgram = false) =>
      `<dt>${esc(this._t(label))}</dt><dd>${
        fromProgram ? plcName(value) : esc(value)
      }</dd>`;
    const facts = [fact("mType", module.type)];
    if (module.cib_address) facts.push(fact("mCib", module.cib_address));
    if (module.position) facts.push(fact("mPosition", module.position));
    facts.push(fact("mId", module.id));
    if (module.program_name) facts.push(fact("mProgram", module.program_name, true));
    const warn = module.in_program ? "" : `<div class="meta"><span class="chip warn">${esc(this._t("notInProgram"))}</span></div>`;
    section.innerHTML = `
      <div class="card head">
        <label for="module-name">${esc(this._t("moduleName"))}</label>
        <input id="module-name" class="field" data-field="name" data-module-name
          value="${esc(this._current(module.id, null, "name"))}">
        <dl class="facts">${facts.join("")}</dl>${warn}
      </div>
      <div class="card rows">
        <div class="grid columns">
          <span>${esc(this._t("colWhat"))}</span><span>${esc(this._t("colName"))}</span>
          <span>${esc(this._t("colAs"))}</span><span>${esc(this._t("colValue"))}</span>
          <span>${esc(this._t("colEnabled"))}</span><span></span>
        </div>
        ${[...module.channels]
          .sort((a, b) => roleRank(a.role) - roleRank(b.role))
          .map((channel) => this._rowHtml(module, channel))
          .join("")}
      </div>`;
    section.scrollTop = 0;
    this._markChanges();
    this._updateStates();
  }

  _overviewHtml() {
    const data = this._data;
    const plc = data.plc || {};
    const entities = data.entities || {};
    const absent = data.modules.filter((module) => !module.in_program).length;
    const address = plc.host ? `${plc.host}${plc.port ? ":" + plc.port : ""}` : "";
    const line = (label, value) => `<dt>${esc(label)}</dt><dd>${value}</dd>`;
    const count = (list) => data.variables.filter((variable) => variable.list === list).length;
    return `
      <div class="card overview">
        <h2>${esc(plc.title || "EPSNET")}</h2>
        <dl>
          ${line(
            this._t("ovPlc"),
            `${address ? `<code>${esc(address)}</code> · ` : ""}<span class="${plc.connected ? "ok" : "bad"}">${esc(
              this._t(plc.connected ? "ovConnected" : "ovNotConnected")
            )}</span>`
          )}
          ${plc.type ? line(this._t("ovType"), esc(plc.type)) : ""}
          ${line(this._t("ovNames"), esc(this._t("ovNames_" + (plc.names || "none"))))}
          ${line(
            this._t("ovSpeed"),
            esc(
              this._t("ovSpeedValue", { n: plc.scan_interval ?? "?" }) +
                (plc.fast_scan_interval ? ", " + this._t("ovSpeedFast", { m: plc.fast_scan_interval }) : "")
            )
          )}
          ${line(
            this._t("ovModules"),
            esc(absent ? this._t("ovModulesAbsent", { n: data.modules.length, m: absent }) : data.modules.length)
          )}
          ${
            plc.unsupported
              ? line(
                  this._t("ovUnsupported"),
                  esc(this._t("ovUnsupportedValue", { n: plc.unsupported, codes: plc.unsupported_codes }))
                )
              : ""
          }
          ${line(
            this._t("ovEntities"),
            esc(this._t("ovEntitiesCount", { n: entities.enabled ?? 0, m: entities.disabled ?? 0 }))
          )}
        </dl>
      </div>
      <div class="card overview">
        <h2>${esc(this._t("ovFile"))}</h2>
        <p><code>${esc(data.file)}</code></p>
        <p>${esc(this._t(data.unapplied ? "ovFileUnapplied" : "ovFileApplied"))}</p>
        <dl>
          ${line(this._t("ovRules"), esc(data.rules ?? 0))}
          ${line(
            this._t("ovVariables"),
            esc(
              this._t("ovVariablesCount", {
                n: data.variables.length,
                io: count("inputs_outputs"),
                cmd: count("attached"),
                free: count("free"),
                own: count("own"),
              })
            )
          )}
        </dl>
        <p class="note">${esc(this._t("ovFileOnly"))}</p>
      </div>
      <div class="card overview">
        <h2>${esc(this._t("ovMore"))}</h2>
        <p>${esc(this._t("ovMoreText"))}</p>
        <p><button class="button primary" data-action="integration">${esc(this._t("ovOpen"))}</button></p>
      </div>`;
  }

  // -- the variables: a list to look things up in, nothing is changed here --

  _variablesHtml() {
    const variables = this._data.variables;
    const filter = this._varFilter;
    const chips = (kind, values, label) =>
      `<div class="chips">${[""]
        .concat(values)
        .map((value) => {
          const n = value ? variables.filter((variable) => variable[kind] === value).length : variables.length;
          if (value && !n) return "";
          return `<button class="pick ${filter[kind] === value ? "on" : ""}" data-pick="${kind}" data-value="${value}">${esc(
            value ? label(value) : this._t("vAll")
          )} <span>${n}</span></button>`;
        })
        .join("")}</div>`;
    const registers = ["X", "Y", "R", "S"].filter((register) =>
      variables.some((variable) => variable.register === register)
    );
    return `<div class="card vars">
        <div class="tools">
          <input class="field" type="search" data-role="var-search" placeholder="${esc(this._t("vSearch"))}"
            value="${esc(filter.words)}">
          ${chips("list", ["inputs_outputs", "attached", "free", "own"], (value) => this._t("vList_" + value))}
          ${chips("register", registers, (value) => this._t("vReg_" + value))}
        </div>
        <div class="vgrid columns">
          <span>${esc(this._t("colVar"))}</span><span>${esc(this._t("colAddress"))}</span>
          <span>${esc(this._t("colType"))}</span><span>${esc(this._t("colUsedBy"))}</span>
          <span>${esc(this._t("colValue"))}</span>
        </div>
        <div class="vrows"></div>
      </div>`;
  }

  _renderVariables() {
    const holder = this.shadowRoot.querySelector(".vrows");
    if (!holder) return;
    const { words, list, register } = this._varFilter;
    const wanted = words.trim().toLowerCase();
    const found = this._data.variables.filter(
      (variable) =>
        (!list || variable.list === list) &&
        (!register || variable.register === register) &&
        (!wanted ||
          variable.name.toLowerCase().includes(wanted) ||
          variable.address.toLowerCase().replace(" ", "").includes(wanted.replace(" ", "")))
    );
    const most = 300;
    holder.innerHTML = found.length
      ? found
          .slice(0, most)
          .map((variable) => {
            let owner = "";
            if (variable.used_by) {
              const [moduleId, key] = variable.used_by.split("/");
              const module = this._module(moduleId);
              const channel = module?.channels.find((item) => item.key === key);
              owner = `<button class="link" data-goto="${esc(moduleId)}">${esc(module?.name ?? moduleId)}</button>
                <span class="sub">${esc(channel?.label ?? key)}${
                  variable.by === "hand" ? " · " + esc(this._t("vByHand")) : ""
                }</span>`;
            }
            const access =
              variable.access === "read_write" ? "" : ` <span class="sub">${esc(this._t("vAccess_" + variable.access))}</span>`;
            return `<div class="vgrid vrow">
              <div class="vname">${plcName(variable.name)}</div>
              <div class="vaddr">${esc(variable.address)}</div>
              <div class="vtype">${esc(variable.type)}${access}</div>
              <div class="vowner">${owner}</div>
              ${
                variable.entity_id
                  ? `<button class="state" data-entity="${esc(variable.entity_id)}" title="${esc(this._t("showEntity"))}"></button>`
                  : "<span></span>"
              }
            </div>`;
          })
          .join("") +
        (found.length > most
          ? `<div class="empty">${esc(this._t("vShown", { n: most, m: found.length }))}</div>`
          : "")
      : `<div class="empty">${esc(this._t("nothingFound"))}</div>`;
    this._updateStates();
  }

  _hasDetails(channel) {
    return "inverted" in channel || "events" in channel || "control" in channel;
  }

  _rowHtml(module, channel) {
    const id = module.id;
    const key = channel.key;
    const sub = [];
    if (channel.program_name) sub.push(plcName(channel.program_name));
    if (!channel.placed) sub.push(esc(this._t("notPlaced")));
    let as = "<span></span>";
    if (channel.as_choices) {
      const options = [...channel.as_choices];
      if (channel.role === "input" && !channel.as_default) options.unshift("plain");
      const shown = this._shownAs(id, channel);
      as = `<select class="field as" data-field="as" aria-label="${esc(this._t("colAs"))}">${options
        .map(
          (option) =>
            `<option value="${option}" ${option === shown ? "selected" : ""}>${esc(this._t("as_" + option))}</option>`
        )
        .join("")}</select>`;
    }
    const enabled = this._current(id, key, "enabled") ?? channel.enabled_default;
    const open = this._open.has(`${id}|${key}`);
    return `<div class="grid row ${channel.placed ? "" : "absent"}" data-key="${esc(key)}">
        <div class="what"><div class="label">${esc(channel.label)} <span class="key">${esc(this._t("control" in channel ? "dirOutput" : "dirInput"))} · ${esc(key)}</span></div>
          <div class="sub" title="${esc(channel.program_name || "")}">${sub.join(" · ")}</div></div>
        <input class="field name" data-field="name" aria-label="${esc(this._t("colName"))}"
          value="${esc(this._current(id, key, "name"))}">
        ${as}
        ${
          channel.entity_id
            ? `<button class="state" data-entity="${esc(channel.entity_id)}" title="${esc(this._t("showEntity"))}"></button>`
            : "<span></span>"
        }
        <label class="switch" title="${esc(this._t("colEnabled"))}"><input type="checkbox" data-field="enabled"
          aria-label="${esc(this._t("colEnabled"))}" ${enabled ? "checked" : ""}><i></i><b></b></label>
        ${
          this._hasDetails(channel)
            ? `<button class="icon-button more" data-action="more" aria-expanded="${open}" title="${esc(this._t("more"))}">${icon("down")}</button>`
            : "<span></span>"
        }
      </div>
      ${this._hasDetails(channel) ? `<div class="details" data-details="${esc(key)}" ${open ? "" : "hidden"}>${open ? this._detailsHtml(module, channel) : ""}</div>` : ""}`;
  }

  _detailsHtml(module, channel) {
    const id = module.id;
    const key = channel.key;
    const parts = [];
    if ("inverted" in channel) {
      parts.push(`<div><label class="check"><input type="checkbox" data-field="inverted" ${
        this._current(id, key, "inverted") ? "checked" : ""
      }><span>${esc(this._t("inverted"))}</span></label></div>`);
    }
    if ("events" in channel && this._isButton(id, channel)) {
      const events = this._current(id, key, "events") || {};
      const lines = EVENTS.map((event) => {
        const how = events[event];
        const mode = !how ? "" : how === "scan" ? "scan" : "counter";
        const options = [["", "eventOff"]];
        if (event !== "double") options.push(["scan", "eventScan"]);
        options.push(["counter", "eventCounter"]);
        return `<div class="triple"><span>${esc(this._t("event_" + event))}</span>
          <select class="field" data-event="${event}">${options
            .map(([value, text]) => `<option value="${value}" ${value === mode ? "selected" : ""}>${esc(this._t(text))}</option>`)
            .join("")}</select>
          ${
            mode === "counter"
              ? `<input class="field" list="numbers" data-counter="${event}" placeholder="${esc(this._t("counterVariable"))}" value="${esc(how.counter || "")}">`
              : "<span></span>"
          }</div>`;
      });
      const scanned = Object.values(events).includes("scan");
      parts.push(`<div><h3>${esc(this._t("events"))}</h3>${lines.join("")}${
        scanned ? `<div class="note">${esc(this._t("scanNote"))}</div>` : ""
      }</div>`);
    }
    if ("control" in channel) {
      const control = this._current(id, key, "control") || "";
      const commands = this._current(id, key, "commands") || {};
      parts.push(`<div><h3>${esc(this._t("control"))}</h3>
        <select class="field" data-field="control">
          <option value="">${esc(this._t("control_auto"))}</option>
          ${channel.control_choices
            .map((choice) => `<option value="${choice}" ${choice === control ? "selected" : ""}>${esc(this._t("control_" + choice))}</option>`)
            .join("")}
        </select></div>
        <div><h3>${esc(this._t("commands"))}</h3>
        ${channel.command_roles
          .map(
            (role) => `<div class="pair"><span>${esc(this._t("command_" + role))}</span>
              <input class="field" list="${role === "level" ? "numbers" : "bits"}" data-command="${role}"
                placeholder="${esc(this._t("variable"))}" value="${esc(commands[role] || "")}"></div>`
          )
          .join("")}</div>`);
    }
    return parts.join("");
  }

  _refreshDetails(module, channel) {
    const details = this.shadowRoot.querySelector(`[data-details="${CSS.escape(channel.key)}"]`);
    if (!details) return;
    const open = this._open.has(`${module.id}|${channel.key}`);
    details.hidden = !open;
    details.innerHTML = open ? this._detailsHtml(module, channel) : "";
  }

  // what is changed: the Save button, the list's counters, the rows' marks
  _markChanges() {
    this._renderHeader();
    this._renderList();
    const section = this.shadowRoot.querySelector("section");
    if (!section || !this._selected) return;
    for (const row of section.querySelectorAll(".row")) {
      const changed = this._editCount(this._selected, row.dataset.key) > 0;
      row.classList.toggle("changed", changed);
      section.querySelector(`[data-details="${CSS.escape(row.dataset.key)}"]`)?.classList.toggle("changed", changed);
    }
  }

  _updateStates() {
    const hass = this._hass;
    for (const cell of this.shadowRoot.querySelectorAll(".state[data-entity]")) {
      const state = hass.states[cell.dataset.entity];
      let text = "–";
      if (state) {
        text = hass.formatEntityState
          ? hass.formatEntityState(state)
          : `${state.state} ${state.attributes.unit_of_measurement || ""}`.trim();
      }
      if (cell.textContent !== text) cell.textContent = text;
      cell.classList.toggle("on", state?.state === "on");
    }
  }

  // -- what the user does --------------------------------------------------

  _rowOf(target) {
    const holder = target.closest("[data-key], [data-details]");
    if (!holder) return null;
    const key = holder.dataset.key ?? holder.dataset.details;
    const module = this._module(this._selected);
    const channel = module && this._channel(module.id, key);
    return channel ? { module, channel } : null;
  }

  _onInput(event) {
    const target = event.target;
    if (target.dataset.role === "search") {
      this._filter = target.value;
      this._renderList();
      return;
    }
    if (target.dataset.role === "var-search") {
      this._varFilter.words = target.value;
      this._renderVariables();
      return;
    }
    if (target.dataset.field !== "name") return;
    const value = target.value.trim();
    target.classList.toggle("invalid", !value);
    if (!value) return;
    if (target.hasAttribute("data-module-name")) this._set(this._selected, null, "name", value);
    else {
      const row = this._rowOf(target);
      if (row) this._set(row.module.id, row.channel.key, "name", value);
    }
  }

  _onChange(event) {
    const target = event.target;
    if (target.dataset.field === "name") {
      // a name left empty goes back to what it was
      if (!target.value.trim()) {
        const row = target.hasAttribute("data-module-name") ? null : this._rowOf(target);
        target.value = this._current(this._selected, row ? row.channel.key : null, "name");
        target.classList.remove("invalid");
      }
      return;
    }
    const row = this._rowOf(target);
    if (!row) return;
    const { module, channel } = row;
    const id = module.id;
    const key = channel.key;
    if (target.dataset.field === "enabled") {
      const original = this._original(id, key, "enabled");
      const value = target.checked;
      this._set(id, key, "enabled", original === null && value === channel.enabled_default ? null : value);
    } else if (target.dataset.field === "as") {
      const value = target.value;
      this._set(id, key, "as", value === this._impliedAs(channel) ? null : value);
      if (!this._isButton(id, channel) && "events" in channel) this._set(id, key, "events", {});
      this._refreshDetails(module, channel);
    } else if (target.dataset.field === "inverted") {
      this._set(id, key, "inverted", target.checked);
    } else if (target.dataset.field === "control") {
      this._set(id, key, "control", target.value || null);
    } else if (target.dataset.command) {
      const commands = { ...(this._current(id, key, "commands") || {}) };
      const value = target.value.trim();
      if (value) commands[target.dataset.command] = value;
      else delete commands[target.dataset.command];
      const ordered = {};
      for (const role of channel.command_roles) if (commands[role]) ordered[role] = commands[role];
      this._set(id, key, "commands", ordered);
    } else if (target.dataset.event || target.dataset.counter) {
      const details = target.closest("[data-details]");
      const events = {};
      for (const event_ of EVENTS) {
        const mode = details.querySelector(`[data-event="${event_}"]`)?.value;
        if (mode === "scan") events[event_] = "scan";
        else if (mode === "counter") {
          events[event_] = { counter: details.querySelector(`[data-counter="${event_}"]`)?.value.trim() || "" };
        }
      }
      // a counter without its variable yet is kept on the page, and refused at saving
      this._set(id, key, "events", events);
      if (target.dataset.event) this._refreshDetails(module, channel);
    }
  }

  _onClick(event) {
    if (event.target.closest("[data-action=integration]")) {
      history.pushState(null, "", "/config/integrations/integration/epsnet");
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      return;
    }
    const pick = event.target.closest("[data-pick]");
    if (pick) {
      this._varFilter[pick.dataset.pick] = pick.dataset.value;
      for (const other of this.shadowRoot.querySelectorAll(`[data-pick=${pick.dataset.pick}]`)) {
        other.classList.toggle("on", other === pick);
      }
      this._renderVariables();
      return;
    }
    const goto = event.target.closest("[data-goto]");
    if (goto && this._module(goto.dataset.goto)) {
      this._tab = "modules";
      this._selected = goto.dataset.goto;
      this._view = "module";
      this._renderHeader();
      this._renderBody();
      return;
    }
    const item = event.target.closest("nav li[data-module]");
    if (item) {
      this._selected = item.dataset.module;
      this._view = "module";
      this.shadowRoot.querySelector("main").className = this._view;
      this._renderHeader();
      this._renderList();
      this._renderModule();
      return;
    }
    const state = event.target.closest(".state[data-entity]");
    if (state) {
      this.dispatchEvent(
        new CustomEvent("hass-more-info", {
          detail: { entityId: state.dataset.entity },
          bubbles: true,
          composed: true,
        })
      );
      return;
    }
    const more = event.target.closest("[data-action=more]");
    if (more) {
      const row = this._rowOf(more);
      const name = `${row.module.id}|${row.channel.key}`;
      if (this._open.has(name)) this._open.delete(name);
      else this._open.add(name);
      more.setAttribute("aria-expanded", this._open.has(name));
      this._refreshDetails(row.module, row.channel);
    }
  }

  _headerClick(event) {
    const action = event.target.closest("[data-action]")?.dataset.action;
    if (action === "menu") {
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    } else if (action === "back") {
      this._view = "list";
      this.shadowRoot.querySelector("main").className = this._view;
      this._renderHeader();
    } else if (action === "discard") {
      this._edits.clear();
      this._renderHeader();
      this._renderBody();
    } else if (action === "save") {
      this._save();
    }
  }

  _toast(message) {
    this.dispatchEvent(
      new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true })
    );
  }

  _dialog(title, body, actions) {
    const dialog = this.shadowRoot.querySelector("dialog");
    dialog.innerHTML = `<h2>${esc(title)}</h2><div class="body">${body}</div>
      <div class="actions">${actions
        .map(
          (action, index) =>
            `<button class="button ${action.primary ? "primary" : ""}" data-index="${index}">${esc(action.text)}</button>`
        )
        .join("")}</div>`;
    dialog.onclick = (event) => {
      const index = event.target.closest("[data-index]")?.dataset.index;
      if (index !== undefined) actions[Number(index)].run(dialog);
    };
    dialog.oncancel = (event) => {
      if (this._busy) event.preventDefault();
    };
    if (!dialog.open) dialog.showModal();
    return dialog;
  }

  _showProblems(problems) {
    const lines = problems
      .map(
        (problem) =>
          `<li>${problem.line ? esc(this._t("line", { n: problem.line })) + ": " : ""}${esc(problem.message)}</li>`
      )
      .join("");
    this._dialog(this._t("cannotSave"), `<ul class="problems">${lines}</ul>`, [
      { text: this._t("close"), primary: true, run: (dialog) => dialog.close() },
    ]);
  }

  async _failed(err) {
    this.shadowRoot.querySelector("dialog").close();
    if (err.code === "file_changed") {
      await this._load();
      this._toast(this._t("fileChanged"));
    } else {
      this._toast(err.message || String(err));
    }
  }

  // what the page can tell is wrong without asking: said in the user's language
  _ownProblems() {
    const problems = [];
    for (const { module, key, field, value } of this._editList()) {
      const of = this._module(module);
      const channel = key === null ? null : this._channel(module, key);
      const what = channel ? `${of?.name || module} / ${channel.label}` : of?.name || module;
      if (field === "name" && !String(value ?? "").trim()) {
        problems.push({ line: 0, message: this._t("emptyName", { what }) });
      } else if (field === "events") {
        for (const [event, how] of Object.entries(value || {})) {
          if (how && how !== "scan" && !how.counter) {
            problems.push({
              line: 0,
              message: this._t("emptyCounter", { what, event: this._t("event_" + event) }),
            });
          }
        }
      }
    }
    return problems;
  }

  async _save() {
    const own = this._ownProblems();
    if (own.length) {
      this._showProblems(own);
      return;
    }
    const request = { entry_id: this._entryId, version: this._data.version, edits: this._editList() };
    this._busy = true;
    this._renderHeader();
    let result;
    try {
      result = await this._hass.callWS({ type: "epsnet/editor/plan", ...request });
    } catch (err) {
      this._busy = false;
      await this._failed(err);
      this._renderHeader();
      return;
    }
    this._busy = false;
    this._renderHeader();
    if (result.problems) {
      this._showProblems(result.problems);
      return;
    }
    const plan = result.plan;
    if (!plan) {
      // what is edited is what is applied already
      this._edits.clear();
      await this._load();
      this._toast(this._t("nothingToChange"));
      return;
    }
    const lines = [];
    if (plan.added) lines.push(this._t("planAdded", { n: plan.added }));
    if (plan.changed) lines.push(this._t("planChanged", { n: plan.changed, r: plan.renamed }));
    if (plan.removed) lines.push(this._t("planRemoved", { n: plan.removed }));
    if (plan.replaced) lines.push(this._t("planReplaced", { n: plan.replaced }));
    if (plan.enabled) lines.push(this._t("planEnabled", { n: plan.enabled }));
    if (plan.disabled) lines.push(this._t("planDisabled", { n: plan.disabled }));
    if (plan.new_modules) lines.push(this._t("planNewModules", { n: plan.new_modules }));
    if (plan.replaced_modules.length) {
      lines.push(
        this._t("planReplacedModules", {
          list: plan.replaced_modules.map(([module, old, now]) => `${module} (${old} → ${now})`).join(", "),
        })
      );
    }
    const body = lines.length
      ? `<div>${esc(this._t("dialogIntro"))}</div><ul>${lines.map((line) => `<li>${esc(line)}</li>`).join("")}</ul>`
      : `<div>${esc(this._t("planFileOnly"))}</div>`;
    const rename = plan.renamed
      ? `<label class="check"><input type="checkbox" data-rename><span>${esc(this._t("renameIds"))}</span></label>
         <div class="note">${esc(this._t("renameIdsNote"))}</div>`
      : "";
    this._dialog(this._t("dialogTitle"), body + rename, [
      { text: this._t("cancel"), run: (dialog) => dialog.close() },
      { text: this._t("apply"), primary: true, run: (dialog) => this._apply(dialog, request) },
    ]);
  }

  async _apply(dialog, request) {
    if (this._busy) return;
    this._busy = true;
    const rename = Boolean(dialog.querySelector("[data-rename]")?.checked);
    for (const button of dialog.querySelectorAll("button")) button.disabled = true;
    dialog.querySelector(".button.primary").textContent = this._t("applying");
    this._renderHeader();
    try {
      const result = await this._hass.callWS({
        type: "epsnet/editor/save",
        ...request,
        rename_entity_ids: rename,
      });
      this._busy = false;
      if (result.problems) {
        this._showProblems(result.problems);
        this._renderHeader();
        return;
      }
      dialog.close();
      this._edits.clear();
      await this._load();
      this._toast(this._t("applied"));
    } catch (err) {
      this._busy = false;
      await this._failed(err);
      this._renderHeader();
    }
  }
}

if (!customElements.get("epsnet-editor-panel")) {
  customElements.define("epsnet-editor-panel", EpsnetEditorPanel);
}
