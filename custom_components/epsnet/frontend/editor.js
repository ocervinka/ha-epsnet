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
    mVarPrefix: "Variable prefix",
    colWhat: "Channel",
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
    as_outlet: "Socket",
    as_garage_door: "Garage door",
    as_occupancy: "Occupancy",
    as_smoke: "Smoke",
    as_moisture: "Moisture",
    as_battery: "Battery",
    as_battery_charging: "Charging",
    as_carbon_monoxide: "Carbon monoxide",
    as_cold: "Cold",
    as_connectivity: "Connectivity",
    as_gas: "Gas",
    as_heat: "Heat",
    as_lock: "Lock",
    as_moving: "Moving",
    as_opening: "Opening",
    as_plug: "Plug",
    as_power: "Power",
    as_presence: "Presence",
    as_problem: "Problem",
    as_running: "Running",
    as_safety: "Safety",
    as_sound: "Sound",
    as_tamper: "Tamper",
    as_update: "Update",
    as_vibration: "Vibration",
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
    variable: "variable",
    save: "Save",
    applyFile: "Apply the file",
    discard: "Discard",
    unapplied:
      "The file has changes made outside this page that are not applied yet. Saving applies them too.",
    tabFile: "File",
    fileHint:
      "The whole config file as text. Save checks it, shows what will change and applies it.",
    fileLocked:
      "The Modules tab has unsaved changes ({n}). Save or discard them first; until then the text cannot be edited.",
    textUnsaved:
      "The File tab has unsaved text. Save or discard it first; until then nothing can be changed here.",
    textProblems: "This text cannot be saved. Click a line to go to it.",
    caret: "Line {l}, column {c}",
    savedOnly: "Saved. Nothing changes in Home Assistant.",
    fileChangedText:
      "The config file changed in the meantime. Your text is kept: Save writes it over those changes, Discard shows the file as it is now.",
    fileErrors:
      "The config file has errors, so the other tabs cannot be shown. Correct them in the text below and save.",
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
    enlarge: "Show the picture larger",
    picSmall: "Show the picture small",
    picHint: "Click or tap a terminal, LED or button to go to its row.",
    picOn: "on now",
    picDisabled: "entity disabled",
    picUnavailable: "unavailable",
    back: "Back to the modules",
    menu: "Menu",
    overview: "Overview",
    tabModules: "Modules",
    tabVariables: "Variables",
    ovType: "Type",
    ovNames: "Variable names",
    ovNames_plc: ".pub file in the PLC",
    ovNames_file: "uploaded .pub file",
    ovNames_none: "none (no .pub file)",
    ovConnection: "Connection",
    ovPause: "Pause between full reads",
    ovPauseValue: "{n} ms",
    ovFast: "Buttons and motion sensors",
    ovFastValue: "every {m} ms",
    ovAbsent: "Not in the PLC program",
    ovCodes: "Their type codes",
    ovEnabled: "Entities enabled",
    ovDisabled: "Entities disabled",
    ovUnsupported: "Modules not supported yet",
    vSearch: "Search by name or address",
    vAll: "All",
    vList_io: "Channels",
    vList_linked: "Linked",
    vList_other: "Other",
    vList_custom: "Custom",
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
    vByHand: "linked by hand",
    vShown: "Showing {n} of {m}. Narrow it with the search or a filter.",
    vCustomTag: "custom",
    vDetails: "Show the details of the variable",
    dList: "Category",
    vListWhat_io: "Channel of a module",
    vListWhat_linked: "Linked to a channel",
    vListWhat_other: "Not used by any module",
    vListWhat_custom: "Described by hand",
    vAs_command: "Command: {what}",
    vAs_event: "Press counter: {what}",
    vByPattern: "found by a pattern",
    dHa: "Home Assistant entity",
    dEntityType: "Entity type",
    dClass: "Device class",
    dUnit: "Unit",
    dScale: "Scale",
    dPrecision: "Decimal places",
    dMin: "Minimum",
    dMax: "Maximum",
    dChoices: "Choices",
    dNoValue: "Means no value",
    dDevice: "Device",
    dFast: "Fast reading",
    dEncoding: "Text encoding",
    dEndOfDay: "End of day as 24:00",
    dPlcVar: "PLC variable",
    dModule: "Module",
    dChannel: "Channel",
    vShowModule: "Show the module",
    dEntity: "Entity ID",
    dName: "Name",
    dEnabled: "Enabled",
    dYes: "yes",
    dNo: "no",
    backToVariable: "Back to the variable",
    vNoEntity: "No entity",
    dRules: "Rules that match it",
    vRulesNone: "No rule matches this variable.",
    vRulesLater: "Where two rules set the same thing, the later one counts.",
    vShowInModule: "Show in the module",
    ovPlc: "PLC",
    ovConnected: "connected",
    ovNotConnected: "not connected",
    ovModules: "Modules",
    ovFile: "Config file",
    ovFileApplied: "What the file says is applied.",
    ovFileUnapplied: "The file has changes that are not applied yet.",
    ovRules: "Rules",
    ovVariables: "Variables",
    ovFileOnly:
      "Rules and variables are changed in the file only, with any editor. Apply the file afterwards.",
    ovMore: "More under Configure",
    ovMoreText:
      "Naming modules and channels by their variables, loading variable names, the update speed and the diagnostics download are under Configure on the page of the integration.",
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
    mVarPrefix: "Předpona proměnných",
    colWhat: "Kanál",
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
    as_outlet: "Zásuvka",
    as_garage_door: "Garážová vrata",
    as_occupancy: "Obsazenost",
    as_smoke: "Kouř",
    as_moisture: "Vlhkost",
    as_battery: "Baterie",
    as_battery_charging: "Nabíjení",
    as_carbon_monoxide: "Oxid uhelnatý",
    as_cold: "Chlad",
    as_connectivity: "Připojení",
    as_gas: "Plyn",
    as_heat: "Teplo",
    as_lock: "Zámek",
    as_moving: "V pohybu",
    as_opening: "Otevření",
    as_plug: "Zástrčka",
    as_power: "Napájení",
    as_presence: "Přítomnost",
    as_problem: "Problém",
    as_running: "V chodu",
    as_safety: "Bezpečnost",
    as_sound: "Zvuk",
    as_tamper: "Sabotáž",
    as_update: "Aktualizace",
    as_vibration: "Vibrace",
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
    variable: "proměnná",
    save: "Uložit",
    applyFile: "Použít soubor",
    discard: "Zahodit",
    unapplied:
      "Soubor obsahuje změny provedené mimo tuto stránku, které ještě nejsou použité. Uložením se použijí také.",
    tabFile: "Soubor",
    fileHint:
      "Celý konfigurační soubor jako text. Uložení ho zkontroluje, ukáže, co se změní, a použije ho.",
    fileLocked:
      "Na záložce Moduly máte neuložené změny ({n}). Nejdřív je uložte nebo zahoďte; do té doby text nejde upravovat.",
    textUnsaved:
      "Na záložce Soubor je neuložený text. Nejdřív ho uložte nebo zahoďte; do té doby tu nejde nic měnit.",
    textProblems:
      "Tento text nejde uložit. Kliknutím na řádek se na něj dostanete.",
    caret: "Řádek {l}, sloupec {c}",
    savedOnly: "Uloženo. V Home Assistantu se nic nemění.",
    fileChangedText:
      "Konfigurační soubor se mezitím změnil. Váš text zůstal: Uložit jím ty změny přepíše, Zahodit ukáže soubor, jak vypadá teď.",
    fileErrors:
      "Konfigurační soubor obsahuje chyby, proto se ostatní záložky nezobrazují. Opravte je v textu níže a uložte.",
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
    enlarge: "Zvětšit obrázek",
    picSmall: "Zmenšit obrázek",
    picHint: "Klepnutím na svorku, kontrolku nebo tlačítko přejdete na příslušný řádek.",
    picOn: "právě zapnuto",
    picDisabled: "entita je zakázaná",
    picUnavailable: "nedostupné",
    back: "Zpět na moduly",
    menu: "Nabídka",
    overview: "Přehled",
    tabModules: "Moduly",
    tabVariables: "Proměnné",
    ovType: "Typ",
    ovNames: "Názvy proměnných",
    ovNames_plc: "soubor .pub v PLC",
    ovNames_file: "nahraný soubor .pub",
    ovNames_none: "žádné (chybí soubor .pub)",
    ovConnection: "Spojení",
    ovPause: "Pauza po čtení všech hodnot",
    ovPauseValue: "{n} ms",
    ovFast: "Tlačítka a pohybová čidla",
    ovFastValue: "každých {m} ms",
    ovAbsent: "Nejsou v programu PLC",
    ovCodes: "Jejich kódy typů",
    ovEnabled: "Povolené entity",
    ovDisabled: "Zakázané entity",
    ovUnsupported: "Zatím nepodporované moduly",
    vSearch: "Hledat podle názvu nebo adresy",
    vAll: "Vše",
    vList_io: "Kanály",
    vList_linked: "Navázané",
    vList_other: "Ostatní",
    vList_custom: "Vlastní",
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
    vByHand: "navázáno ručně",
    vShown: "Zobrazeno {n} z {m}. Zužte výběr hledáním nebo filtrem.",
    vCustomTag: "vlastní",
    vDetails: "Zobrazit podrobnosti proměnné",
    dList: "Kategorie",
    vListWhat_io: "Kanál modulu",
    vListWhat_linked: "Navázaná na kanál",
    vListWhat_other: "Žádný modul ji nepoužívá",
    vListWhat_custom: "Popsaná ručně",
    vAs_command: "Povel: {what}",
    vAs_event: "Počítadlo stisků: {what}",
    vByPattern: "nalezeno podle vzoru",
    dHa: "Entita Home Assistantu",
    dEntityType: "Typ entity",
    dClass: "Třída zařízení",
    dUnit: "Jednotka",
    dScale: "Měřítko",
    dPrecision: "Desetinná místa",
    dMin: "Minimum",
    dMax: "Maximum",
    dChoices: "Volby",
    dNoValue: "Znamená „bez hodnoty“",
    dDevice: "Zařízení",
    dFast: "Rychlé čtení",
    dEncoding: "Kódování textu",
    dEndOfDay: "Konec dne jako 24:00",
    dPlcVar: "Proměnná PLC",
    dModule: "Modul",
    dChannel: "Kanál",
    vShowModule: "Zobrazit modul",
    dEntity: "ID entity",
    dName: "Název",
    dEnabled: "Povolená",
    dYes: "ano",
    dNo: "ne",
    backToVariable: "Zpět na proměnnou",
    vNoEntity: "Nemá entitu",
    dRules: "Pravidla, která pro ni platí",
    vRulesNone: "Žádné pravidlo pro ni neplatí.",
    vRulesLater: "Když dvě pravidla nastavují totéž, platí to pozdější.",
    vShowInModule: "Zobrazit v modulu",
    ovPlc: "PLC",
    ovConnected: "připojeno",
    ovNotConnected: "nepřipojeno",
    ovModules: "Moduly",
    ovFile: "Konfigurační soubor",
    ovFileApplied: "To, co je v souboru, je použité.",
    ovFileUnapplied: "V souboru jsou změny, které ještě nejsou použité.",
    ovRules: "Pravidla",
    ovVariables: "Proměnné",
    ovFileOnly:
      "Pravidla a proměnné se mění jen v souboru, libovolným editorem. Soubor pak použijte.",
    ovMore: "Další možnosti v nabídce Nastavit",
    ovMoreText:
      "Pojmenování modulů a kanálů podle jejich proměnných, načtení názvů proměnných, rychlost aktualizace a stažení diagnostiky najdete v nabídce Nastavit na stránce integrace.",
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
    mVarPrefix: "Predpona premenných",
    colWhat: "Kanál",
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
    as_outlet: "Zásuvka",
    as_garage_door: "Garážová brána",
    as_occupancy: "Obsadenosť",
    as_smoke: "Dym",
    as_moisture: "Vlhkosť",
    as_battery: "Batéria",
    as_battery_charging: "Nabíjanie",
    as_carbon_monoxide: "Oxid uhoľnatý",
    as_cold: "Chlad",
    as_connectivity: "Pripojenie",
    as_gas: "Plyn",
    as_heat: "Teplo",
    as_lock: "Zámok",
    as_moving: "V pohybe",
    as_opening: "Otvorenie",
    as_plug: "Zástrčka",
    as_power: "Napájanie",
    as_presence: "Prítomnosť",
    as_problem: "Problém",
    as_running: "V chode",
    as_safety: "Bezpečnosť",
    as_sound: "Zvuk",
    as_tamper: "Sabotáž",
    as_update: "Aktualizácia",
    as_vibration: "Vibrácie",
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
    variable: "premenná",
    save: "Uložiť",
    applyFile: "Použiť súbor",
    discard: "Zahodiť",
    unapplied:
      "Súbor obsahuje zmeny vykonané mimo tejto stránky, ktoré ešte nie sú použité. Uložením sa použijú tiež.",
    tabFile: "Súbor",
    fileHint:
      "Celý konfiguračný súbor ako text. Uloženie ho skontroluje, ukáže, čo sa zmení, a použije ho.",
    fileLocked:
      "Na záložke Moduly máte neuložené zmeny ({n}). Najprv ich uložte alebo zahoďte; dovtedy sa text nedá upravovať.",
    textUnsaved:
      "Na záložke Súbor je neuložený text. Najprv ho uložte alebo zahoďte; dovtedy sa tu nedá nič meniť.",
    textProblems:
      "Tento text sa nedá uložiť. Kliknutím na riadok sa naň dostanete.",
    caret: "Riadok {l}, stĺpec {c}",
    savedOnly: "Uložené. V Home Assistante sa nič nemení.",
    fileChangedText:
      "Konfiguračný súbor sa medzitým zmenil. Váš text zostal: Uložiť ním tie zmeny prepíše, Zahodiť ukáže súbor, ako vyzerá teraz.",
    fileErrors:
      "Konfiguračný súbor obsahuje chyby, preto sa ostatné záložky nezobrazujú. Opravte ich v texte nižšie a uložte.",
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
    enlarge: "Zväčšiť obrázok",
    picSmall: "Zmenšiť obrázok",
    picHint: "Ťuknutím na svorku, kontrolku alebo tlačidlo prejdete na príslušný riadok.",
    picOn: "práve zapnuté",
    picDisabled: "entita je zakázaná",
    picUnavailable: "nedostupné",
    back: "Späť na moduly",
    menu: "Ponuka",
    overview: "Prehľad",
    tabModules: "Moduly",
    tabVariables: "Premenné",
    ovType: "Typ",
    ovNames: "Názvy premenných",
    ovNames_plc: "súbor .pub v PLC",
    ovNames_file: "nahraný súbor .pub",
    ovNames_none: "žiadne (chýba súbor .pub)",
    ovConnection: "Spojenie",
    ovPause: "Pauza po čítaní všetkých hodnôt",
    ovPauseValue: "{n} ms",
    ovFast: "Tlačidlá a pohybové snímače",
    ovFastValue: "každých {m} ms",
    ovAbsent: "Nie sú v programe PLC",
    ovCodes: "Ich kódy typov",
    ovEnabled: "Povolené entity",
    ovDisabled: "Zakázané entity",
    ovUnsupported: "Zatiaľ nepodporované moduly",
    vSearch: "Hľadať podľa názvu alebo adresy",
    vAll: "Všetko",
    vList_io: "Kanály",
    vList_linked: "Naviazané",
    vList_other: "Ostatné",
    vList_custom: "Vlastné",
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
    vByHand: "naviazané ručne",
    vShown: "Zobrazených {n} z {m}. Zúžte výber hľadaním alebo filtrom.",
    vCustomTag: "vlastná",
    vDetails: "Zobraziť podrobnosti premennej",
    dList: "Kategória",
    vListWhat_io: "Kanál modulu",
    vListWhat_linked: "Naviazaná na kanál",
    vListWhat_other: "Žiadny modul ju nepoužíva",
    vListWhat_custom: "Popísaná ručne",
    vAs_command: "Povel: {what}",
    vAs_event: "Počítadlo stlačení: {what}",
    vByPattern: "nájdené podľa vzoru",
    dHa: "Entita Home Assistanta",
    dEntityType: "Typ entity",
    dClass: "Trieda zariadenia",
    dUnit: "Jednotka",
    dScale: "Mierka",
    dPrecision: "Desatinné miesta",
    dMin: "Minimum",
    dMax: "Maximum",
    dChoices: "Voľby",
    dNoValue: "Znamená „bez hodnoty“",
    dDevice: "Zariadenie",
    dFast: "Rýchle čítanie",
    dEncoding: "Kódovanie textu",
    dEndOfDay: "Koniec dňa ako 24:00",
    dPlcVar: "Premenná PLC",
    dModule: "Modul",
    dChannel: "Kanál",
    vShowModule: "Zobraziť modul",
    dEntity: "ID entity",
    dName: "Názov",
    dEnabled: "Povolená",
    dYes: "áno",
    dNo: "nie",
    backToVariable: "Späť na premennú",
    vNoEntity: "Nemá entitu",
    dRules: "Pravidlá, ktoré pre ňu platia",
    vRulesNone: "Žiadne pravidlo pre ňu neplatí.",
    vRulesLater: "Keď dve pravidlá nastavujú to isté, platí to neskoršie.",
    vShowInModule: "Zobraziť v module",
    ovPlc: "PLC",
    ovConnected: "pripojené",
    ovNotConnected: "nepripojené",
    ovModules: "Moduly",
    ovFile: "Konfiguračný súbor",
    ovFileApplied: "To, čo je v súbore, je použité.",
    ovFileUnapplied: "V súbore sú zmeny, ktoré ešte nie sú použité.",
    ovRules: "Pravidlá",
    ovVariables: "Premenné",
    ovFileOnly:
      "Pravidlá a premenné sa menia len v súbore, ľubovoľným editorom. Súbor potom použite.",
    ovMore: "Ďalšie možnosti v ponuke Konfigurovať",
    ovMoreText:
      "Pomenovanie modulov a kanálov podľa ich premenných, načítanie názvov premenných, rýchlosť aktualizácie a stiahnutie diagnostiky nájdete v ponuke Konfigurovať na stránke integrácie.",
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
  close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
};
const SVG_NS = "http://www.w3.org/2000/svg";
// whether the large picture is shown, as the user left it
const DOCK_KEY = "epsnet-editor-picture";
// from this width of the page on, the large picture stands beside the rows, not above them:
// there it is shown unless the user made it small
const DOCK_BESIDE = 760;
// how far from a part of the picture a click still means it, in the picture's units
const PART_REACH = 2.5;
// what was changed and not saved yet, by PLC: it outlives a visit to another page
const DRAFTS = new Map();
// the file's text as typed on the File tab and not saved yet, by PLC
const TEXT_DRAFTS = new Map();

const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]
  );
const icon = (name) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
// Front views of the module types, drawn for this page: [width, shapes] on a canvas 80 high.
// A shape with data-on shows that input or output of the module; data-for names others it
// belongs to (a terminal several share); class="body" is the outline, for those with no part.
const PICTURES = {
  "CU2-01M": [90, '<rect x="3" y="4" width="84" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.96667" y="22.5" text-anchor="start" transform="rotate(-90 7.96667 22.5)">+27V</text><circle cx="11.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="12.3" y="22.5" text-anchor="start" transform="rotate(-90 12.3 22.5)">GND</text><circle cx="15.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="16.6333" y="22.5" text-anchor="start" transform="rotate(-90 16.6333 22.5)">GND</text><circle cx="20.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="25.3" y="22.5" text-anchor="start" transform="rotate(-90 25.3 22.5)">BUS1+</text><circle cx="28.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="29.6333" y="22.5" text-anchor="start" transform="rotate(-90 29.6333 22.5)">BUS1-</text><circle cx="33.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="37.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="38.3" y="22.5" text-anchor="start" transform="rotate(-90 38.3 22.5)">BUS2+</text><circle cx="41.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="42.6333" y="22.5" text-anchor="start" transform="rotate(-90 42.6333 22.5)">BUS2-</text><rect x="46" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="48.9667" y="22.5" text-anchor="start" transform="rotate(-90 48.9667 22.5)">TLC2+</text><circle cx="52.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="53.3" y="22.5" text-anchor="start" transform="rotate(-90 53.3 22.5)">TLC2-</text><circle cx="56.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="57.6333" y="22.5" text-anchor="start" transform="rotate(-90 57.6333 22.5)">GND</text><circle cx="61.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="65.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="69.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="70.6333" y="22.5" text-anchor="start" transform="rotate(-90 70.6333 22.5)">GND</text><circle cx="74.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="74.9667" y="22.5" text-anchor="start" transform="rotate(-90 74.9667 22.5)">RxD</text><circle cx="78.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="79.3" y="22.5" text-anchor="start" transform="rotate(-90 79.3 22.5)">TxD</text><circle cx="82.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="83.6333" y="22.5" text-anchor="start" transform="rotate(-90 83.6333 22.5)">RTS</text><rect x="5" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="11.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="15.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="20.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="28.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="33.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="37.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="41.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><rect x="46" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="48.9667" y="57.5" text-anchor="end" transform="rotate(-90 48.9667 57.5)">PSM1</text><circle cx="52.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="53.3" y="57.5" text-anchor="end" transform="rotate(-90 53.3 57.5)">PSM2</text><circle cx="56.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="57.6333" y="57.5" text-anchor="end" transform="rotate(-90 57.6333 57.5)">GND</text><circle cx="61.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="61.9667" y="57.5" text-anchor="end" transform="rotate(-90 61.9667 57.5)">IN1</text><circle cx="65.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="66.3" y="57.5" text-anchor="end" transform="rotate(-90 66.3 57.5)">IN2</text><circle cx="69.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="70.6333" y="57.5" text-anchor="end" transform="rotate(-90 70.6333 57.5)">IN3</text><circle cx="74.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="74.9667" y="57.5" text-anchor="end" transform="rotate(-90 74.9667 57.5)">IN4</text><circle cx="78.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="79.3" y="57.5" text-anchor="end" transform="rotate(-90 79.3 57.5)">GND</text><circle cx="82.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="83.6333" y="57.5" text-anchor="end" transform="rotate(-90 83.6333 57.5)">OUT1</text><rect x="3" y="24" width="84" height="32" rx="1.2" fill-opacity="0.1"/><line x1="45" y1="24" x2="45" y2="56" stroke-width="1"/><circle cx="26" cy="29" r="1.5" class="led g" stroke-width="1"/><circle cx="34" cy="29" r="1.5" class="led r" stroke-width="1"/><rect x="9" y="33" width="13" height="11" rx="1"/><rect x="12" y="36" width="7" height="5" rx="0.6" fill-opacity="0.35" stroke="none"/><rect x="25" y="34" width="10" height="14" rx="1" fill-opacity="0.14" stroke="none"/><path d="M28 37.5h4v3.5h-4zM28 41v3.5h4v-3.5" stroke-width="1.1" stroke-linejoin="round"/><circle cx="15.5" cy="50" r="1.5" class="led a" stroke-width="1"/><circle cx="30" cy="52" r="1.8" class="btn" stroke-width="1"/>'],
  "CP-10XX": [90, '<rect x="3" y="4" width="84" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="11.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="15.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="20.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="28.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="33.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="37.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="41.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><rect x="46" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="52.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="56.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="61.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="65.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="69.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="74.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="78.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="82.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><rect x="5" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="11.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="15.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="20.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="28.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="33.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="37.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="41.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><rect x="46" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="52.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="56.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="61.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="65.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="69.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="74.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="78.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="82.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><rect x="3" y="24" width="84" height="32" rx="1.2" fill-opacity="0.1"/><rect x="15" y="34" width="13" height="11" rx="1"/><rect x="18" y="37" width="7" height="5" rx="0.6" fill-opacity="0.35" stroke="none"/><circle cx="37" cy="32" r="1.5" class="led g" stroke-width="1"/><circle cx="37" cy="38" r="1.5" class="led r" stroke-width="1"/><circle cx="37" cy="44" r="1.5" class="led a" stroke-width="1"/><rect x="45" y="30" width="10" height="14" rx="1" fill-opacity="0.14" stroke="none"/><path d="M48 33.5h4v3.5h-4zM48 37v3.5h4v-3.5" stroke-width="1.1" stroke-linejoin="round"/><circle cx="50" cy="50" r="1.8" class="btn" stroke-width="1"/><circle cx="63" cy="30" r="1.1" class="led" stroke-width="1"/><circle cx="63" cy="50" r="1.1" class="led" stroke-width="1"/><circle cx="68" cy="30" r="1.1" class="led" stroke-width="1"/><circle cx="68" cy="50" r="1.1" class="led" stroke-width="1"/><circle cx="73" cy="30" r="1.1" class="led" stroke-width="1"/><circle cx="73" cy="50" r="1.1" class="led" stroke-width="1"/><circle cx="78" cy="30" r="1.1" class="led" stroke-width="1"/><circle cx="78" cy="50" r="1.1" class="led" stroke-width="1"/><circle cx="83" cy="30" r="1.1" class="led" stroke-width="1"/><circle cx="83" cy="50" r="1.1" class="led" stroke-width="1"/>'],
  "SA2-04M": [48, '<rect x="3" y="4" width="42" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.91111" y="22.5" text-anchor="start" transform="rotate(-90 7.91111 22.5)">BUS+</text><circle cx="11.33" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="12.1333" y="22.5" text-anchor="start" transform="rotate(-90 12.1333 22.5)">BUS+</text><circle cx="15.56" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="16.3556" y="22.5" text-anchor="start" transform="rotate(-90 16.3556 22.5)">BUS-</text><circle cx="19.78" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="20.5778" y="22.5" text-anchor="start" transform="rotate(-90 20.5778 22.5)">BUS-</text><circle cx="24.00" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="28.22" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="32.44" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re4"/><text x="33.2444" y="22.5" text-anchor="start" transform="rotate(-90 33.2444 22.5)">45</text><circle cx="36.67" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="37.4667" y="22.5" text-anchor="start" transform="rotate(-90 37.4667 22.5)">46</text><circle cx="40.89" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re4"/><text x="41.6889" y="22.5" text-anchor="start" transform="rotate(-90 41.6889 22.5)">48</text><rect x="5" y="66" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re1"/><text x="7.91111" y="57.5" text-anchor="end" transform="rotate(-90 7.91111 57.5)">15</text><circle cx="11.33" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="12.1333" y="57.5" text-anchor="end" transform="rotate(-90 12.1333 57.5)">16</text><circle cx="15.56" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re1"/><text x="16.3556" y="57.5" text-anchor="end" transform="rotate(-90 16.3556 57.5)">18</text><circle cx="19.78" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re2"/><text x="20.5778" y="57.5" text-anchor="end" transform="rotate(-90 20.5778 57.5)">25</text><circle cx="24.00" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="24.8" y="57.5" text-anchor="end" transform="rotate(-90 24.8 57.5)">26</text><circle cx="28.22" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re2"/><text x="29.0222" y="57.5" text-anchor="end" transform="rotate(-90 29.0222 57.5)">28</text><circle cx="32.44" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re3"/><text x="33.2444" y="57.5" text-anchor="end" transform="rotate(-90 33.2444 57.5)">35</text><circle cx="36.67" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="37.4667" y="57.5" text-anchor="end" transform="rotate(-90 37.4667 57.5)">36</text><circle cx="40.89" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re3"/><text x="41.6889" y="57.5" text-anchor="end" transform="rotate(-90 41.6889 57.5)">38</text><rect x="3" y="24" width="42" height="32" rx="1.2" fill-opacity="0.1"/><circle cx="10" cy="29.5" r="1.5" class="led g" stroke-width="1"/><circle cx="19" cy="29.5" r="1.5" class="led g" stroke-width="1" data-on="re1"/><circle cx="33" cy="29.5" r="2.4" class="btn" stroke-width="1" data-on="sw1"/><circle cx="19" cy="36.5" r="1.5" class="led g" stroke-width="1" data-on="re2"/><circle cx="33" cy="36.5" r="2.4" class="btn" stroke-width="1" data-on="sw2"/><circle cx="19" cy="43.5" r="1.5" class="led g" stroke-width="1" data-on="re3"/><circle cx="33" cy="43.5" r="2.4" class="btn" stroke-width="1" data-on="sw3"/><circle cx="19" cy="50.5" r="1.5" class="led g" stroke-width="1" data-on="re4"/><circle cx="33" cy="50.5" r="2.4" class="btn" stroke-width="1" data-on="sw4"/>'],
  "SA2-012M": [90, '<rect x="3" y="4" width="84" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.96667" y="22.5" text-anchor="start" transform="rotate(-90 7.96667 22.5)">BUS+</text><circle cx="11.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="15.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="16.6333" y="22.5" text-anchor="start" transform="rotate(-90 16.6333 22.5)">BUS-</text><circle cx="20.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="25.3" y="22.5" text-anchor="start" transform="rotate(-90 25.3 22.5)">L</text><circle cx="28.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="29.6333" y="22.5" text-anchor="start" transform="rotate(-90 29.6333 22.5)">L</text><circle cx="33.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="37.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="38.3" y="22.5" text-anchor="start" transform="rotate(-90 38.3 22.5)">N</text><circle cx="41.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="42.6333" y="22.5" text-anchor="start" transform="rotate(-90 42.6333 22.5)">N</text><rect x="46" y="5" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re12"/><text x="48.9667" y="22.5" text-anchor="start" transform="rotate(-90 48.9667 22.5)">128</text><circle cx="52.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="53.3" y="22.5" text-anchor="start" transform="rotate(-90 53.3 22.5)">COM3</text><circle cx="56.83" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re11"/><text x="57.6333" y="22.5" text-anchor="start" transform="rotate(-90 57.6333 22.5)">118</text><circle cx="61.17" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="61.9667" y="22.5" text-anchor="start" transform="rotate(-90 61.9667 22.5)">COM3</text><circle cx="65.50" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re10"/><text x="66.3" y="22.5" text-anchor="start" transform="rotate(-90 66.3 22.5)">108</text><circle cx="69.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="70.6333" y="22.5" text-anchor="start" transform="rotate(-90 70.6333 22.5)">COM3</text><circle cx="74.17" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="re9"/><text x="74.9667" y="22.5" text-anchor="start" transform="rotate(-90 74.9667 22.5)">98</text><circle cx="78.50" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="79.3" y="22.5" text-anchor="start" transform="rotate(-90 79.3 22.5)">COM3</text><circle cx="82.83" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="83.6333" y="22.5" text-anchor="start" transform="rotate(-90 83.6333 22.5)">COM3</text><rect x="5" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="7.96667" y="57.5" text-anchor="end" transform="rotate(-90 7.96667 57.5)">COM1</text><circle cx="11.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="12.3" y="57.5" text-anchor="end" transform="rotate(-90 12.3 57.5)">COM1</text><circle cx="15.83" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re1"/><text x="16.6333" y="57.5" text-anchor="end" transform="rotate(-90 16.6333 57.5)">18</text><circle cx="20.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="20.9667" y="57.5" text-anchor="end" transform="rotate(-90 20.9667 57.5)">COM1</text><circle cx="24.50" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re2"/><text x="25.3" y="57.5" text-anchor="end" transform="rotate(-90 25.3 57.5)">28</text><circle cx="28.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="29.6333" y="57.5" text-anchor="end" transform="rotate(-90 29.6333 57.5)">COM1</text><circle cx="33.17" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re3"/><text x="33.9667" y="57.5" text-anchor="end" transform="rotate(-90 33.9667 57.5)">38</text><circle cx="37.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="38.3" y="57.5" text-anchor="end" transform="rotate(-90 38.3 57.5)">COM1</text><circle cx="41.83" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re4"/><text x="42.6333" y="57.5" text-anchor="end" transform="rotate(-90 42.6333 57.5)">48</text><rect x="46" y="66" width="39" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="48.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="48.9667" y="57.5" text-anchor="end" transform="rotate(-90 48.9667 57.5)">COM2</text><circle cx="52.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="53.3" y="57.5" text-anchor="end" transform="rotate(-90 53.3 57.5)">COM2</text><circle cx="56.83" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re5"/><text x="57.6333" y="57.5" text-anchor="end" transform="rotate(-90 57.6333 57.5)">58</text><circle cx="61.17" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="61.9667" y="57.5" text-anchor="end" transform="rotate(-90 61.9667 57.5)">COM2</text><circle cx="65.50" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re6"/><text x="66.3" y="57.5" text-anchor="end" transform="rotate(-90 66.3 57.5)">68</text><circle cx="69.83" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="70.6333" y="57.5" text-anchor="end" transform="rotate(-90 70.6333 57.5)">COM2</text><circle cx="74.17" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re7"/><text x="74.9667" y="57.5" text-anchor="end" transform="rotate(-90 74.9667 57.5)">78</text><circle cx="78.50" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="79.3" y="57.5" text-anchor="end" transform="rotate(-90 79.3 57.5)">COM2</text><circle cx="82.83" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="re8"/><text x="83.6333" y="57.5" text-anchor="end" transform="rotate(-90 83.6333 57.5)">88</text><rect x="3" y="24" width="84" height="32" rx="1.2" fill-opacity="0.1"/><line x1="45" y1="24" x2="45" y2="56" stroke-width="1"/><circle cx="8" cy="28.5" r="1.5" class="led g" stroke-width="1"/><circle cx="16" cy="28.5" r="1.3" class="led g" stroke-width="1" data-on="re1"/><circle cx="27" cy="29.7" r="2.2" class="btn" stroke-width="1" data-on="sw1"/><circle cx="21.5" cy="32.1" r="1.3" class="led g" stroke-width="1" data-on="re2"/><circle cx="33.5" cy="33.3" r="2.2" class="btn" stroke-width="1" data-on="sw2"/><circle cx="16" cy="35.7" r="1.3" class="led g" stroke-width="1" data-on="re3"/><circle cx="27" cy="36.9" r="2.2" class="btn" stroke-width="1" data-on="sw3"/><circle cx="16" cy="42.9" r="1.3" class="led g" stroke-width="1" data-on="re4"/><circle cx="27" cy="44.1" r="2.2" class="btn" stroke-width="1" data-on="sw4"/><circle cx="21.5" cy="46.5" r="1.3" class="led g" stroke-width="1" data-on="re5"/><circle cx="33.5" cy="47.7" r="2.2" class="btn" stroke-width="1" data-on="sw5"/><circle cx="16" cy="50.1" r="1.3" class="led g" stroke-width="1" data-on="re6"/><circle cx="27" cy="51.3" r="2.2" class="btn" stroke-width="1" data-on="sw6"/><circle cx="58" cy="28.5" r="1.3" class="led g" stroke-width="1" data-on="re7"/><circle cx="69" cy="29.7" r="2.2" class="btn" stroke-width="1" data-on="sw7"/><circle cx="63.5" cy="32.1" r="1.3" class="led g" stroke-width="1" data-on="re8"/><circle cx="75.5" cy="33.3" r="2.2" class="btn" stroke-width="1" data-on="sw8"/><circle cx="58" cy="35.7" r="1.3" class="led g" stroke-width="1" data-on="re9"/><circle cx="69" cy="36.9" r="2.2" class="btn" stroke-width="1" data-on="sw9"/><circle cx="58" cy="42.9" r="1.3" class="led g" stroke-width="1" data-on="re10"/><circle cx="69" cy="44.1" r="2.2" class="btn" stroke-width="1" data-on="sw10"/><circle cx="63.5" cy="46.5" r="1.3" class="led g" stroke-width="1" data-on="re11"/><circle cx="75.5" cy="47.7" r="2.2" class="btn" stroke-width="1" data-on="sw11"/><circle cx="58" cy="50.1" r="1.3" class="led g" stroke-width="1" data-on="re12"/><circle cx="69" cy="51.3" r="2.2" class="btn" stroke-width="1" data-on="sw12"/>'],
  "DA2-22M": [48, '<rect x="3" y="4" width="42" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.91111" y="22.5" text-anchor="start" transform="rotate(-90 7.91111 22.5)">BUS+</text><circle cx="11.33" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="12.1333" y="22.5" text-anchor="start" transform="rotate(-90 12.1333 22.5)">BUS+</text><circle cx="15.56" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="16.3556" y="22.5" text-anchor="start" transform="rotate(-90 16.3556 22.5)">BUS-</text><circle cx="19.78" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="20.5778" y="22.5" text-anchor="start" transform="rotate(-90 20.5778 22.5)">BUS-</text><circle cx="24.00" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="28.22" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="32.44" cy="9.5" r="1.5" class="term" stroke-width="1"/><circle cx="36.67" cy="9.5" r="1.5" class="term" stroke-width="1" data-for="temperature"/><text x="37.4667" y="22.5" text-anchor="start" transform="rotate(-90 37.4667 22.5)">THERM</text><circle cx="40.89" cy="9.5" r="1.5" class="term" stroke-width="1" data-for="temperature"/><text x="41.6889" y="22.5" text-anchor="start" transform="rotate(-90 41.6889 22.5)">THERM</text><rect x="5" y="66" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="11.33" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in1"/><text x="12.1333" y="57.5" text-anchor="end" transform="rotate(-90 12.1333 57.5)">IN1</text><circle cx="15.56" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in2"/><text x="16.3556" y="57.5" text-anchor="end" transform="rotate(-90 16.3556 57.5)">IN2</text><circle cx="19.78" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="24.00" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="out1"/><text x="24.8" y="57.5" text-anchor="end" transform="rotate(-90 24.8 57.5)">OUT1</text><circle cx="28.22" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="out2"/><text x="29.0222" y="57.5" text-anchor="end" transform="rotate(-90 29.0222 57.5)">OUT2</text><circle cx="32.44" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="36.67" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="37.4667" y="57.5" text-anchor="end" transform="rotate(-90 37.4667 57.5)">L</text><circle cx="40.89" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="41.6889" y="57.5" text-anchor="end" transform="rotate(-90 41.6889 57.5)">N</text><rect x="3" y="24" width="42" height="32" rx="1.2" fill-opacity="0.1"/><circle cx="13" cy="29" r="1.5" class="led g" stroke-width="1" data-on="out1"/><circle cx="24" cy="29" r="1.5" class="led g" stroke-width="1"/><circle cx="35" cy="29" r="1.5" class="led g" stroke-width="1" data-on="out2"/><circle cx="13" cy="37" r="2.2" class="btn" stroke-width="1" data-on="sw1"/><circle cx="35" cy="37" r="2.2" class="btn" stroke-width="1" data-on="sw2"/><circle cx="9.5" cy="49" r="2.6" stroke-width="1"/><line x1="8" y1="50.5" x2="11" y2="47.5" stroke-width="1"/><circle cx="17.5" cy="49" r="2.6" stroke-width="1"/><line x1="16" y1="50.5" x2="19" y2="47.5" stroke-width="1"/><circle cx="30.5" cy="49" r="2.6" stroke-width="1"/><line x1="29" y1="50.5" x2="32" y2="47.5" stroke-width="1"/><circle cx="38.5" cy="49" r="2.6" stroke-width="1"/><line x1="37" y1="50.5" x2="40" y2="47.5" stroke-width="1"/>'],
  "IM2-140M": [48, '<rect x="3" y="4" width="42" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.91111" y="22.5" text-anchor="start" transform="rotate(-90 7.91111 22.5)">BUS+</text><circle cx="11.33" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="12.1333" y="22.5" text-anchor="start" transform="rotate(-90 12.1333 22.5)">BUS-</text><circle cx="15.56" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="16.3556" y="22.5" text-anchor="start" transform="rotate(-90 16.3556 22.5)">+12V</text><circle cx="19.78" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="20.5778" y="22.5" text-anchor="start" transform="rotate(-90 20.5778 22.5)">GND</text><circle cx="24.00" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="in14"/><text x="24.8" y="22.5" text-anchor="start" transform="rotate(-90 24.8 22.5)">IN14</text><circle cx="28.22" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="in13"/><text x="29.0222" y="22.5" text-anchor="start" transform="rotate(-90 29.0222 22.5)">IN13</text><circle cx="32.44" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="in12"/><text x="33.2444" y="22.5" text-anchor="start" transform="rotate(-90 33.2444 22.5)">IN12</text><circle cx="36.67" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="in11"/><text x="37.4667" y="22.5" text-anchor="start" transform="rotate(-90 37.4667 22.5)">IN11</text><circle cx="40.89" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="in10"/><text x="41.6889" y="22.5" text-anchor="start" transform="rotate(-90 41.6889 22.5)">IN10</text><rect x="5" y="66" width="38" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.11" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in1"/><text x="7.91111" y="57.5" text-anchor="end" transform="rotate(-90 7.91111 57.5)">IN1</text><circle cx="11.33" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in2"/><text x="12.1333" y="57.5" text-anchor="end" transform="rotate(-90 12.1333 57.5)">IN2</text><circle cx="15.56" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in3"/><text x="16.3556" y="57.5" text-anchor="end" transform="rotate(-90 16.3556 57.5)">IN3</text><circle cx="19.78" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in4"/><text x="20.5778" y="57.5" text-anchor="end" transform="rotate(-90 20.5778 57.5)">IN4</text><circle cx="24.00" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in5"/><text x="24.8" y="57.5" text-anchor="end" transform="rotate(-90 24.8 57.5)">IN5</text><circle cx="28.22" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in6"/><text x="29.0222" y="57.5" text-anchor="end" transform="rotate(-90 29.0222 57.5)">IN6</text><circle cx="32.44" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in7"/><text x="33.2444" y="57.5" text-anchor="end" transform="rotate(-90 33.2444 57.5)">IN7</text><circle cx="36.67" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in8"/><text x="37.4667" y="57.5" text-anchor="end" transform="rotate(-90 37.4667 57.5)">IN8</text><circle cx="40.89" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="in9"/><text x="41.6889" y="57.5" text-anchor="end" transform="rotate(-90 41.6889 57.5)">IN9</text><rect x="3" y="24" width="42" height="32" rx="1.2" fill-opacity="0.1"/><circle cx="11" cy="30" r="1.5" class="led g" stroke-width="1"/><circle cx="18" cy="30" r="1.5" class="led a" stroke-width="1"/>'],
  "IM2-40B": [64, '<rect x="12" y="20" width="40" height="40" rx="7" fill-opacity="0.07" class="body"/><rect x="17" y="21.5" width="30" height="5" rx="1" fill-opacity="0.16"/><circle cx="19.2" cy="24" r="1.3" class="term" stroke-width="1"/><text x="20.1" y="27.5" text-anchor="end" transform="rotate(-90 20.1 27.5)">BUS+</text><circle cx="23.5" cy="24" r="1.3" class="term" stroke-width="1"/><text x="24.4" y="27.5" text-anchor="end" transform="rotate(-90 24.4 27.5)">BUS-</text><circle cx="27.8" cy="24" r="1.3" class="term" stroke-width="1"/><text x="28.7" y="27.5" text-anchor="end" transform="rotate(-90 28.7 27.5)">+12V</text><circle cx="32.1" cy="24" r="1.3" class="term" stroke-width="1"/><text x="33" y="27.5" text-anchor="end" transform="rotate(-90 33 27.5)">GND</text><circle cx="36.4" cy="24" r="1.3" class="term" stroke-width="1"/><text x="37.3" y="27.5" text-anchor="end" transform="rotate(-90 37.3 27.5)">GND</text><circle cx="40.7" cy="24" r="1.3" class="term" stroke-width="1" data-for="temperature"/><text x="41.6" y="27.5" text-anchor="end" transform="rotate(-90 41.6 27.5)">THERM</text><circle cx="45" cy="24" r="1.3" class="term" stroke-width="1" data-for="temperature"/><text x="45.9" y="27.5" text-anchor="end" transform="rotate(-90 45.9 27.5)">THERM</text><line x1="19" y1="57" x2="19" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round"/><text x="19.9" y="55.5" text-anchor="start" transform="rotate(-90 19.9 55.5)">GND</text><line x1="24.2" y1="57" x2="24.2" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round" data-on="in4"/><text x="25.1" y="55.5" text-anchor="start" transform="rotate(-90 25.1 55.5)">IN4</text><line x1="29.4" y1="57" x2="29.4" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round" data-on="in3"/><text x="30.3" y="55.5" text-anchor="start" transform="rotate(-90 30.3 55.5)">IN3</text><line x1="34.6" y1="57" x2="34.6" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round"/><text x="35.5" y="55.5" text-anchor="start" transform="rotate(-90 35.5 55.5)">GND</text><line x1="39.8" y1="57" x2="39.8" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round" data-on="in2"/><text x="40.7" y="55.5" text-anchor="start" transform="rotate(-90 40.7 55.5)">IN2</text><line x1="45" y1="57" x2="45" y2="69" class="wire" stroke-width="1.6" stroke-linecap="round" data-on="in1"/><text x="45.9" y="55.5" text-anchor="start" transform="rotate(-90 45.9 55.5)">IN1</text><circle cx="39" cy="40" r="1.5" class="led g" stroke-width="1"/>'],
  "WSB2-20": [80, '<rect x="4" y="4" width="72" height="72" rx="5" fill-opacity="0.07" class="body"/><rect x="12" y="12" width="56" height="56" rx="2" fill-opacity="0.1"/><rect x="13.5" y="13.5" width="53" height="26" rx="1.5" stroke="none" class="press" data-on="up1"/><rect x="13.5" y="40.5" width="53" height="26" rx="1.5" stroke="none" class="press" data-on="down1"/><line x1="40" y1="36" x2="40" y2="44" stroke-width="2.2" stroke-linecap="round"/><line x1="39.1" y1="36" x2="39.1" y2="44" class="glow g" stroke-width="1.5" stroke-linecap="round" data-on="green1"/><line x1="40.9" y1="36" x2="40.9" y2="44" class="glow r" stroke-width="1.5" stroke-linecap="round" data-on="red1"/>'],
  "WSB2-40": [80, '<rect x="4" y="4" width="72" height="72" rx="5" fill-opacity="0.07" class="body"/><rect x="12" y="12" width="28" height="56" rx="2" fill-opacity="0.1"/><rect x="13.5" y="13.5" width="25" height="26" rx="1.5" stroke="none" class="press" data-on="up1"/><rect x="13.5" y="40.5" width="25" height="26" rx="1.5" stroke="none" class="press" data-on="down1"/><line x1="26" y1="36" x2="26" y2="44" stroke-width="2.2" stroke-linecap="round"/><line x1="25.1" y1="36" x2="25.1" y2="44" class="glow g" stroke-width="1.5" stroke-linecap="round" data-on="green1"/><line x1="26.9" y1="36" x2="26.9" y2="44" class="glow r" stroke-width="1.5" stroke-linecap="round" data-on="red1"/><rect x="40" y="12" width="28" height="56" rx="2" fill-opacity="0.1"/><rect x="41.5" y="13.5" width="25" height="26" rx="1.5" stroke="none" class="press" data-on="up2"/><rect x="41.5" y="40.5" width="25" height="26" rx="1.5" stroke="none" class="press" data-on="down2"/><line x1="54" y1="36" x2="54" y2="44" stroke-width="2.2" stroke-linecap="round"/><line x1="53.1" y1="36" x2="53.1" y2="44" class="glow g" stroke-width="1.5" stroke-linecap="round" data-on="green2"/><line x1="54.9" y1="36" x2="54.9" y2="44" class="glow r" stroke-width="1.5" stroke-linecap="round" data-on="red2"/>'],
  "C-RC-0011R": [94, '<rect x="3" y="1" width="88" height="78" rx="6" fill-opacity="0.07" class="body"/><rect x="20" y="14" width="54" height="50" rx="2" fill-opacity="0.5" data-for="temperature humidity"/><rect x="22.2" y="55" width="6.4" height="5.5" rx="1.2" stroke-width="1" class="btn" data-on="button1"/><rect x="33" y="55" width="6.4" height="5.5" rx="1.2" stroke-width="1" class="btn" data-on="button2"/><rect x="43.8" y="55" width="6.4" height="5.5" rx="1.2" stroke-width="1" class="btn" data-on="button3"/><rect x="54.6" y="55" width="6.4" height="5.5" rx="1.2" stroke-width="1" class="btn" data-on="button4"/><rect x="65.4" y="55" width="6.4" height="5.5" rx="1.2" stroke-width="1" class="btn" data-on="button5"/>'],
  "C-IR-0303M": [34, '<rect x="3" y="4" width="28" height="72" rx="2.5" fill-opacity="0.07" class="body"/><rect x="5" y="5" width="24" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.00" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="7.8" y="22.5" text-anchor="start" transform="rotate(-90 7.8 22.5)">CIB+</text><circle cx="11.00" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="11.8" y="22.5" text-anchor="start" transform="rotate(-90 11.8 22.5)">CIB-</text><circle cx="15.00" cy="9.5" r="1.5" class="term" stroke-width="1"/><text x="15.8" y="22.5" text-anchor="start" transform="rotate(-90 15.8 22.5)">GND</text><circle cx="19.00" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="di1" data-for="click1 press1 tamper1 ai1 ouf1 vld1"/><text x="19.8" y="22.5" text-anchor="start" transform="rotate(-90 19.8 22.5)">DI1</text><circle cx="23.00" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="di2" data-for="click2 press2 tamper2 ai2 ouf2 vld2"/><text x="23.8" y="22.5" text-anchor="start" transform="rotate(-90 23.8 22.5)">DI2</text><circle cx="27.00" cy="9.5" r="1.5" class="term" stroke-width="1" data-on="di3" data-for="click3 press3 tamper3 ai3 ouf3 vld3"/><text x="27.8" y="22.5" text-anchor="start" transform="rotate(-90 27.8 22.5)">DI3</text><rect x="5" y="66" width="24" height="9" rx="1.5" fill-opacity="0.16"/><circle cx="7.00" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="7.8" y="57.5" text-anchor="end" transform="rotate(-90 7.8 57.5)">COM1</text><circle cx="11.00" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="do1"/><text x="11.8" y="57.5" text-anchor="end" transform="rotate(-90 11.8 57.5)">DO1</text><circle cx="15.00" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="do2"/><text x="15.8" y="57.5" text-anchor="end" transform="rotate(-90 15.8 57.5)">DO2</text><circle cx="19.00" cy="70.5" r="1.5" class="term" stroke-width="1"/><circle cx="23.00" cy="70.5" r="1.5" class="term" stroke-width="1" data-on="do3"/><text x="23.8" y="57.5" text-anchor="end" transform="rotate(-90 23.8 57.5)">DO3</text><circle cx="27.00" cy="70.5" r="1.5" class="term" stroke-width="1"/><text x="27.8" y="57.5" text-anchor="end" transform="rotate(-90 27.8 57.5)">COM2</text><rect x="3" y="24" width="28" height="32" rx="1.2" fill-opacity="0.1"/><rect x="7" y="27" width="20" height="5" rx="0.8"/><circle cx="10" cy="36.5" r="1.3" class="led g" stroke-width="1"/><rect x="15" y="34.5" width="9" height="4" rx="2" fill-opacity="0.18" class="btn" data-on="man"/><circle cx="9" cy="43.5" r="1.3" class="led g" stroke-width="1" data-on="do1"/><circle cx="9" cy="50" r="2.1" class="btn" stroke-width="1"/><circle cx="17" cy="43.5" r="1.3" class="led g" stroke-width="1" data-on="do2"/><circle cx="17" cy="50" r="2.1" class="btn" stroke-width="1"/><circle cx="25" cy="43.5" r="1.3" class="led g" stroke-width="1" data-on="do3"/><circle cx="25" cy="50" r="2.1" class="btn" stroke-width="1"/>'],
  "C-IT-0200I": [86, '<rect x="3" y="28" width="11" height="13" rx="2" fill-opacity="0.2"/><rect x="76" y="28" width="7" height="13" rx="2" fill-opacity="0.2"/><rect x="38" y="66" width="13" height="11" rx="2" fill-opacity="0.2"/><rect x="14" y="4" width="62" height="62" rx="6" fill-opacity="0.07" class="body"/><circle cx="22" cy="12" r="2.6" stroke-width="1"/><line x1="20.4" y1="13.6" x2="23.6" y2="10.4" stroke-width="1"/><circle cx="68" cy="12" r="2.6" stroke-width="1"/><line x1="66.4" y1="13.6" x2="69.6" y2="10.4" stroke-width="1"/><circle cx="22" cy="58" r="2.6" stroke-width="1"/><line x1="20.4" y1="59.6" x2="23.6" y2="56.4" stroke-width="1"/><circle cx="68" cy="58" r="2.6" stroke-width="1"/><line x1="66.4" y1="59.6" x2="69.6" y2="56.4" stroke-width="1"/>'],
};
// the picture of a module or central unit type; nothing for a type without one
const picture = (type, moduleId = "", big = false) => {
  const model = String(type || "").toUpperCase().split("/")[0].trim();
  // a central unit names itself: "CP201MK" is a CU2-01M, "CP1004…" to "CP1018…" the Foxtrot basic modules
  const unit = /^CP201/.test(model) ? "CU2-01M" : /^CP10(0\d|1[0-8])/.test(model) ? "CP-10XX" : model;
  const found = PICTURES[unit];
  return found
    ? `<svg class="picture${big ? " big" : ""}" viewBox="0 0 ${found[0]} 80" aria-hidden="true"${
        moduleId ? ` data-live="${esc(moduleId)}"` : ""
      }>${found[1]}</svg>`
    : "";
};
// the inputs and outputs a shape of a picture belongs to: the one it shows first
const partKeys = (shape) =>
  [shape.dataset.on, ...(shape.dataset.for || "").split(" ")].filter(Boolean);
// whether a list of numbers comes before another: by the first number that differs
const firstLess = (a, b) => {
  const at = a.findIndex((value, i) => value !== b[i]);
  return at >= 0 && a[at] < b[at];
};
// a name from the PLC program, in the one look such names have; it may break after "_"
// A rule's words as the file has them.
const yamlWord = (text) => (/^[A-Za-z0-9_][A-Za-z0-9_ .\-/%°]*$/.test(text) ? text : `'${String(text).replace(/'/g, "''")}'`);
const yamlValue = (value) =>
  Array.isArray(value)
    ? `[${value.map(yamlValue).join(", ")}]`
    : value !== null && typeof value === "object"
      ? `{${Object.entries(value)
          .map(([name, item]) => `${name}: ${yamlValue(item)}`)
          .join(", ")}}`
      : typeof value === "string"
        ? yamlWord(value)
        : String(value);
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
/* the file's text: fills the page, its line numbers beside it */
main.file section { display: flex; flex-direction: column; gap: 8px; overflow: hidden; padding: 12px var(--pad); }
.filenote { color: var(--secondary-text-color); font-size: 13px; }
.filenote.locked { color: var(--primary-text-color); padding: 8px 12px; border-radius: 8px; background: color-mix(in srgb, var(--warning-color, #ffa600) 16%, var(--card-background-color)); }
.fileproblems[hidden] { display: none; }
.fileproblems { flex: none; max-height: 30%; overflow-y: auto; padding: 8px 12px; border-radius: 8px; background: color-mix(in srgb, var(--error-color, #db4437) 14%, var(--card-background-color)); }
.fileproblems ul { list-style: none; margin: 6px 0 0; padding: 0; font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 13px; }
.fileproblems button { border: 0; background: transparent; color: inherit; font: inherit; text-align: left; padding: 3px 0; cursor: pointer; }
.fileproblems button b { text-decoration: underline; font-weight: 500; }
.fileeditor { flex: 1; min-height: 0; display: flex; border: 1px solid var(--divider-color); border-radius: 8px; overflow: hidden; background: var(--card-background-color); }
.fileeditor:focus-within { border-color: var(--primary-color); }
.fileeditor .gutter, .fileeditor textarea { margin: 0; padding: 8px; font: 13px/18px var(--ha-font-family-code, ui-monospace, monospace); tab-size: 2; }
.fileeditor .gutter { flex: none; min-width: 3ch; overflow: hidden; text-align: right; user-select: none; color: var(--secondary-text-color); background: var(--secondary-background-color); }
.fileeditor textarea { flex: 1; min-width: 0; border: 0; outline: 0; resize: none; white-space: pre; overflow: auto; color: var(--primary-text-color); background: transparent; }
.fileeditor textarea[readonly] { opacity: .65; }
.fileeditor ha-code-editor { flex: 1; min-width: 0; --code-mirror-height: 100%; }
.filecaret { flex: none; text-align: right; color: var(--secondary-text-color); font-size: 12px; }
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
  padding: 9px 16px 9px 10px; cursor: pointer; display: grid; grid-template-columns: 44px 1fr auto; gap: 2px 10px;
  border-left: 3px solid transparent;
}
nav li:hover { background: rgba(127,127,127,.1); }
nav li.selected { border-left-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
.picture {
  fill: none; stroke: currentColor; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round;
  color: var(--secondary-text-color); display: block; width: auto;
  --on: var(--state-active-color, #ffc107);
}
.picture [fill-opacity] { fill: currentColor; }
.picture text { display: none; fill: currentColor; stroke: none; font: 2.1px var(--ha-font-family-body, sans-serif); }
.picture.big text { display: block; }
.picture .press, .picture .glow { opacity: 0; }
.picture .led.on, .picture .glow.on {
  --lit: #ffb300; opacity: 1; fill: var(--lit); stroke: var(--lit);
  filter: drop-shadow(0 0 1.5px var(--lit)) drop-shadow(0 0 4px var(--lit));
}
.picture .led.on { stroke-width: 2; }
.picture .led.g.on, .picture .glow.g.on { --lit: #2eb82e; }
.picture .led.r.on, .picture .glow.r.on { --lit: #ff3b30; }
.picture .btn { fill: currentColor; fill-opacity: 0.18; }
/* on: the colour the rows write "On" in. The page's own blue is for what is picked */
.picture .btn.on, .picture .term.on { fill: var(--on); fill-opacity: 1; stroke: var(--on); }
.picture .press.on { opacity: 0.5; fill: var(--on); }
.picture .wire.on { stroke: var(--on); stroke-width: 2.4; }
/* what else a part tells: its entity is disabled, the PLC program does not use it, it is unavailable */
.picture .dis:not(.press, .glow) { opacity: .28; }
.picture .unused:not(.press, .glow) { stroke-dasharray: 1.1 1.1; opacity: .5; }
.picture .bad:not(.press, .glow) { stroke: var(--error-color, #db4437); }
/* a wall button's half shows only while pressed: greyed, outlined in dashes, outlined in red */
.picture .press.dis { opacity: .12; fill: currentColor; }
.picture .press.unused { opacity: .45; stroke: currentColor; stroke-width: 1; stroke-dasharray: 1.6 1.6; }
.picture .press.bad { opacity: .75; stroke: var(--error-color, #db4437); stroke-width: 1; }
/* the parts of the input or output that is worked on: framed, so that what they tell stays */
.picture .marks { pointer-events: none; filter: drop-shadow(0 0 1.2px var(--primary-color)); }
.picture .marks rect { fill: none; stroke: var(--primary-color); stroke-width: 1.1; }
.picture .marks rect.whole { stroke-width: 1.5; }
nav li .picture { grid-column: 1; grid-row: 1 / span 2; height: 38px; max-width: 44px; place-self: center; }
nav li .name { grid-column: 2; font-size: 15px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
nav li .sub { grid-column: 2; color: var(--secondary-text-color); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
nav li.absent .name { color: var(--secondary-text-color); }
.badge {
  grid-row: 1 / span 2; grid-column: 3; align-self: center; min-width: 22px; height: 22px; padding: 0 7px;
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
.vrow { cursor: pointer; }
.vrow .state { cursor: inherit; }
.vrow .state:hover { color: inherit; text-decoration: none; }
.vmodule { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.vrow:hover { background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
.vname { min-width: 0; }
.vname .open { border: 0; background: transparent; padding: 0; cursor: pointer; text-align: left; color: inherit; font: inherit; max-width: 100%; }
.vname .open:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 4px; }
.vname .tag { margin-left: 6px; padding: 1px 7px; border-radius: 9px; font-size: 11px; background: var(--secondary-background-color); color: var(--secondary-text-color); white-space: nowrap; }
dialog .vfacts { display: grid; grid-template-columns: 130px 1fr; gap: 6px 16px; margin: 0 0 4px; }
dialog .vfacts dt { color: var(--secondary-text-color); }
dialog .vfacts dd { margin: 0; min-width: 0; overflow-wrap: anywhere; }
dialog .vfacts .sub { color: var(--secondary-text-color); font-size: 12px; display: block; }
dialog .inline { display: block; border: 0; background: transparent; padding: 0; margin-top: 2px; cursor: pointer; text-align: left; color: var(--primary-color); font: inherit; }
dialog .inline:hover { text-decoration: underline; }
dialog h3 { margin: 16px 0 6px; font-size: 14px; font-weight: 500; }
dialog .body:first-child { padding-top: 20px; max-height: 72vh; }
dialog .body > h3:first-child { margin-top: 0; }
dialog .vrules { margin: 0; padding: 0; list-style: none; display: grid; gap: 8px; }
dialog .vrules pre { margin: 0; padding: 8px 10px; border-radius: 8px; background: var(--secondary-background-color); font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 12px; white-space: pre-wrap; overflow-wrap: anywhere; }
dialog .actions { flex-wrap: wrap; }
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
.card.overview .picture { float: right; height: 88px; margin: 0 0 8px 16px; }
.card.overview p { margin: 0 0 10px; }
.card.overview p:last-child { margin-bottom: 0; }
.card.overview dl:last-child { margin-bottom: 0; }
.card.overview code { font-family: var(--ha-font-family-code, ui-monospace, monospace); font-size: 13px; overflow-wrap: anywhere; }
.card.overview dl { display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; margin: 0 0 10px; }
.card.overview dt { color: var(--secondary-text-color); }
.card.overview dd { margin: 0; }
.card.overview dt.sub { padding-left: 14px; }
.card.overview .note { color: var(--secondary-text-color); font-size: 13px; }
.card.overview .ok { color: var(--success-color, #43a047); }
.card.overview .bad { color: var(--error-color, #db4437); }
nav .empty { padding: 16px; color: var(--secondary-text-color); }
section { --pad: 16px; flex: 1; min-width: 0; overflow-y: auto; padding: var(--pad) var(--pad) 48px; container: page / size; }
/* the large picture of the module: it stays in sight while its rows scroll. Above them, and
   beside them where the page is wide enough for both. What sticks is measured from inside the
   page's padding, and so are the page's own units (cqh): hence the corrections by --pad */
.dock {
  position: sticky; top: calc(-1 * var(--pad)); z-index: 2; padding: 4px 6px 10px 14px; box-shadow: 0 3px 10px rgba(0,0,0,.14);
  display: grid; grid-template-columns: 1fr auto; grid-template-areas: "caption close" "picture picture";
  gap: 0 8px; align-items: center;
}
.dock .caption {
  grid-area: caption; min-width: 0; min-height: 36px; font-size: 13px; line-height: 18px;
  color: var(--secondary-text-color); display: flex; align-items: center;
}
.dock .caption span { overflow: hidden; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; }
.dock .caption b { color: var(--primary-text-color); font-weight: 500; }
.dock .icon-button { grid-area: close; }
.dock .picture.big { grid-area: picture; justify-self: center; height: min(38vh, 340px); height: min(42cqh, 340px); max-width: 100%; }
.dock .picture.over { cursor: pointer; }
.dock .legend {
  grid-area: legend; display: none; list-style: none; margin: 0; padding: 0;
  font-size: 12px; line-height: 22px; color: var(--secondary-text-color);
}
.dock .legend li { display: flex; align-items: center; gap: 6px; white-space: nowrap; }
.dock .legend .picture { width: 16px; height: 16px; flex: none; }
@container page (min-width: 760px) {
  .page.docked {
    display: grid; grid-template-columns: minmax(360px, 1fr) minmax(360px, 520px); gap: 0 16px;
    align-items: start; max-width: 1676px; margin: 0 auto;
  }
  .page.docked .cards { grid-column: 1; grid-row: 1; min-width: 0; }
  .page.docked .dock {
    grid-column: 2; grid-row: 1; margin: 0; box-shadow: none; padding: 4px 6px 12px 14px;
    top: 0; max-height: calc(100cqh + 48px - var(--pad));
    grid-template-rows: auto minmax(0, 1fr) auto;
    grid-template-areas: "caption close" "picture picture" "legend legend";
  }
  .page.docked .dock .caption { font-size: 14px; }
  .page.docked .dock .picture.big { width: 100%; height: 100%; min-height: 0; }
  .page.docked .dock .legend { display: flex; flex-wrap: wrap; gap: 0 18px; padding: 8px 8px 0 0; }
}
/* room for the rows as a table too */
@container page (min-width: 1152px) {
  .page.docked { grid-template-columns: minmax(776px, 1fr) minmax(360px, 560px); }
}
.row.marked, .details.marked { background: color-mix(in srgb, var(--primary-color) 9%, transparent); }
.row.flash { animation: flash 1.2s ease-out; }
@keyframes flash { from { background: color-mix(in srgb, var(--primary-color) 40%, transparent); } }
.card {
  background: var(--card-background-color); max-width: 1100px; margin: 0 auto 16px;
  border-radius: var(--ha-card-border-radius, 12px);
  border: 1px solid var(--ha-card-border-color, var(--divider-color));
}
.head { padding: 16px; display: grid; grid-template-columns: 1fr auto; gap: 8px 16px; }
.head > * { grid-column: 1; }
.head .zoom {
  grid-column: 2; grid-row: 1 / span 3; align-self: start; padding: 4px; border: 0; border-radius: 8px;
  background: none; cursor: zoom-in;
}
.head .zoom:hover, .head .zoom:focus-visible { background: rgba(127,127,127,.12); outline: none; }
.head .zoom .picture { height: 112px; }
/* a narrow page: the name takes the whole width; below it each fact puts its label above its
   value, so the facts need little width and flow around a large picture, then use the whole
   width again under it */
:host([narrow]) .head { display: block; }
:host([narrow]) .head .field { display: block; width: 100%; box-sizing: border-box; margin-top: 4px; }
:host([narrow]) .head .zoom { float: right; margin: 12px 0 4px 12px; padding: 2px; }
:host([narrow]) .head .zoom .picture { height: 128px; }
:host([narrow]) .facts { display: block; margin-top: 12px; }
:host([narrow]) .facts dt { font-size: 12px; }
:host([narrow]) .facts dd { margin: 0 0 8px; font-size: 14px; }
:host([narrow]) .head .meta { clear: both; }
/* as high as the six short facts beside it; the longer ones come after it */
:host([narrow]) .card.overview .picture { height: 112px; margin: 4px 0 0 12px; }
/* label and its short value on one line, the lines flow around the picture */
:host([narrow]) .card.overview dl { display: block; }
:host([narrow]) .card.overview dt, :host([narrow]) .card.overview dd { display: inline; }
:host([narrow]) .card.overview dd { margin-left: 6px; }
:host([narrow]) .card.overview dd::after { content: "\\A"; white-space: pre; }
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
dialog h2 { margin: 0; padding: 20px 24px 8px; font-size: 20px; font-weight: 400; overflow-wrap: anywhere; }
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
:host([narrow]) section { --pad: 8px; }
:host([narrow]) .vgrid.columns { display: none; }
/* inputs and outputs with less room than their table needs (a phone, or beside the large
   picture): each on three lines */
.cards { container: cards / inline-size; }
@container cards (max-width: 775.9px) {
  .grid.columns { display: none; }
  .grid.row {
    grid-template-columns: 1fr 60px 40px; gap: 8px 12px;
    grid-template-areas: "what enabled more" "name name name" "as state state";
  }
  .row .what { grid-area: what; }
  .row .name { grid-area: name; }
  .row .as { grid-area: as; }
  .row .state { grid-area: state; }
  .row .switch { grid-area: enabled; }
  .row .more { grid-area: more; }
}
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
    // the large picture: true or false as the user set it, null: where it has room beside the rows
    this._dock = undefined;
    // the input or output marked in the picture and among the rows: the one picked last, and
    // before it the one under the pointer
    this._marked = null;
    this._hovered = null;
    this._markedOf = null;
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
    this._textProblems = null;
    // a typed text that is what the file says by now is none
    if (TEXT_DRAFTS.get(this._entryId) === this._data?.text) TEXT_DRAFTS.delete(this._entryId);
    // a file that cannot be read has only its text to show
    if (this._data?.problems) this._tab = "file";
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

  // The file's text typed on the File tab and not saved; undefined when there is none.
  _textDraft() {
    return this._data?.text === undefined ? undefined : TEXT_DRAFTS.get(this._entryId);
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

  // what an input or output is shown as when the file gives it no keys of its own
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
        this._from = null;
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
      this._from = null;
      this._tab = tab;
      this._view = "list";
      this._renderHeader();
      this._renderBody();
    });
    const main = root.querySelector("main");
    main.addEventListener("input", (event) => this._onInput(event));
    main.addEventListener("change", (event) => this._onChange(event));
    main.addEventListener("click", (event) => this._onClick(event));
    main.addEventListener("focusin", (event) => {
      const row = this._rowOf(event.target);
      if (!row) return;
      this._mark(row.channel.key);
      // the browser brings a field into sight, but knows nothing of the picture above the rows
      this._intoSight(event.target);
    });
    // under the pointer of a mouse: a row marks its parts, a part of the large picture its row
    const point = (event) => {
      if (event.pointerType !== "mouse") return;
      // the rows scrolling under a pointer at rest is not the pointer going anywhere
      if (event.clientX === this._pointerAt?.[0] && event.clientY === this._pointerAt?.[1]) return;
      this._pointerAt = [event.clientX, event.clientY];
      const part = this._partAt(event);
      event.target.closest?.(".dock .picture.big")?.classList.toggle("over", Boolean(part));
      this._hover(part ?? this._rowOf(event.target)?.channel.key ?? null);
    };
    main.addEventListener("pointermove", point);
    main.addEventListener("pointerleave", () => this._hover(null));
    this._renderHeader();
  }

  _renderHeader() {
    const header = this.shadowRoot.querySelector("header");
    if (!header) return;
    const fromVariable = this._tab === "modules" && this._view === "module" && this._from;
    const inModule = fromVariable || (this._narrow && this._tab === "modules" && this._view === "module");
    const entries = this._entries || [];
    const count = this._edits.size;
    const typed = this._textDraft() !== undefined;
    const canEdit = Boolean(this._data?.modules);
    const label = count
      ? `${this._t("save")} (${count})`
      : this._data?.unapplied && canEdit
        ? this._t("applyFile")
        : this._t("save");
    header.innerHTML = `
      ${
        inModule
          ? `<button class="icon-button" data-action="back" title="${esc(this._t(fromVariable ? "backToVariable" : "back"))}">${icon("back")}</button>`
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
      <button class="button" data-action="discard" ${(count || typed) && !this._busy ? "" : "disabled"}>${esc(this._t("discard"))}</button>
      <button class="button primary" data-action="save" ${
        !this._busy && (typed || (canEdit && (count || this._data?.unapplied))) ? "" : "disabled"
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
      ["file", this._t("tabFile")],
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
      banners.innerHTML = `<div class="banner error"><div class="text">${esc(this._t("fileErrors"))}</div>
        <button class="button" data-action="reload">${esc(this._t("reload"))}</button></div>`;
      this._renderFile();
      return;
    }
    if (this._tab === "modules" && this._textDraft() !== undefined) {
      banners.innerHTML = `<div class="banner"><div class="text">${esc(this._t("textUnsaved"))}</div></div>`;
    } else if (data.unapplied) {
      banners.innerHTML = `<div class="banner"><div class="text">${esc(this._t("unapplied"))}</div></div>`;
    }
    if (this._tab === "file") {
      this._renderFile();
      return;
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
    // one kind of unsaved change at a time: a typed text first
    main.querySelector("section").inert = this._textDraft() !== undefined;
    this._renderList();
    this._renderModule();
  }

  // -- the file's text -----------------------------------------------------

  // Home Assistant's own code editor where the page has it, else a plain text box (``plain``).
  _renderFile(plain = false) {
    const main = this.shadowRoot.querySelector("main");
    const locked = this._edits.size > 0;
    const text = this._textDraft() ?? this._data.text;
    const code = !plain && Boolean(customElements.get("ha-code-editor"));
    main.className = "file";
    main.innerHTML = `<section>
      <div class="filenote ${locked ? "locked" : ""}">${esc(
        locked ? this._t("fileLocked", { n: this._edits.size }) : this._t("fileHint")
      )}</div>
      <div class="fileproblems" hidden></div>
      <div class="fileeditor">${
        code
          ? ""
          : `<pre class="gutter" aria-hidden="true"></pre><textarea
        spellcheck="false" autocomplete="off" autocapitalize="off" autocorrect="off" wrap="off"
        aria-label="${esc(this._data.file)}" ${locked ? "readonly" : ""}></textarea>`
      }</div>
      <div class="filecaret"></div></section>`;
    this._renderFileProblems();
    const typed = (value) => {
      const was = this._textDraft() !== undefined;
      if (value === this._data.text) TEXT_DRAFTS.delete(this._entryId);
      else TEXT_DRAFTS.set(this._entryId, value);
      if (was !== (this._textDraft() !== undefined)) this._renderHeader();
    };
    const saveKey = (event) => {
      if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "s") return false;
      event.preventDefault();
      if (!this._busy && this._textDraft() !== undefined) this._save();
      return true;
    };
    if (code) {
      try {
        const editor = document.createElement("ha-code-editor");
        editor.mode = "yaml";
        editor.hass = this._hass;
        editor.readOnly = locked;
        editor.autocompleteEntities = false;
        editor.autocompleteIcons = false;
        editor.value = text;
        editor.addEventListener("value-changed", (event) => {
          event.stopPropagation();
          typed(event.detail.value);
        });
        editor.addEventListener("keydown", saveKey);
        main.querySelector(".fileeditor").append(editor);
      } catch (_err) {
        this._renderFile(true);
      }
      return;
    }
    const area = main.querySelector("textarea");
    const gutter = main.querySelector(".gutter");
    area.value = text;
    area.setSelectionRange(0, 0);
    let lines = 0;
    const number = () => {
      const count = area.value.split("\n").length;
      if (count === lines) return;
      lines = count;
      gutter.textContent = Array.from({ length: count }, (_, index) => index + 1).join("\n");
    };
    const caret = () => {
      const before = area.value.slice(0, area.selectionStart).split("\n");
      main.querySelector(".filecaret").textContent = this._t("caret", {
        l: before.length,
        c: before[before.length - 1].length + 1,
      });
    };
    number();
    caret();
    area.addEventListener("scroll", () => {
      gutter.scrollTop = area.scrollTop;
    });
    area.addEventListener("input", () => {
      typed(area.value);
      number();
      caret();
    });
    for (const kind of ["keyup", "click", "focus"]) area.addEventListener(kind, caret);
    area.addEventListener("keydown", (event) => {
      if (saveKey(event)) return;
      if (area.readOnly || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
      let insert = null;
      if (event.key === "Tab" && !event.shiftKey) {
        insert = "  ";
      } else if (event.key === "Enter") {
        // a new line starts where its line does, as YAML wants it
        const start = area.value.lastIndexOf("\n", area.selectionStart - 1) + 1;
        insert = "\n" + area.value.slice(start, area.selectionStart).match(/^ */)[0];
      }
      if (insert === null) return;
      event.preventDefault();
      // as typed, so that undo takes it back; where that is not offered, put in place
      if (!document.execCommand("insertText", false, insert)) {
        area.setRangeText(insert, area.selectionStart, area.selectionEnd, "end");
        area.dispatchEvent(new Event("input"));
      }
    });
  }

  // What is wrong with the file's text, above it: the last refused save, else the file's own errors.
  _renderFileProblems() {
    const holder = this.shadowRoot.querySelector(".fileproblems");
    if (!holder) return;
    const problems = this._textProblems || this._data.problems || [];
    holder.hidden = !problems.length;
    holder.innerHTML = `${this._textProblems ? esc(this._t("textProblems")) : ""}<ul>${problems
      .map((problem) =>
        problem.line
          ? `<li><button data-line="${problem.line}"><b>${esc(this._t("line", { n: problem.line }))}</b>: ${esc(problem.message)}</button></li>`
          : `<li>${esc(problem.message)}</li>`
      )
      .join("")}</ul>`;
  }

  // Shows a line of the file's text: selected and in sight.
  _gotoLine(line) {
    const editor = this.shadowRoot.querySelector(".fileeditor ha-code-editor");
    if (editor) {
      // the editor builds itself a moment after it is put on the page
      const show = (tries) => {
        const view = editor.codemirror;
        if (!view) {
          if (tries) setTimeout(() => show(tries - 1), 100);
          return;
        }
        const at = view.state.doc.line(Math.min(Math.max(line, 1), view.state.doc.lines));
        const centred = view.constructor.scrollIntoView?.(at.from, { y: "center" });
        view.dispatch({
          selection: { anchor: at.from, head: at.to },
          ...(centred ? { effects: centred } : { scrollIntoView: true }),
        });
        view.focus();
      };
      show(30);
      return;
    }
    const area = this.shadowRoot.querySelector(".fileeditor textarea");
    if (!area) return;
    const lines = area.value.split("\n");
    const index = Math.min(Math.max(line, 1), lines.length) - 1;
    const start = lines.slice(0, index).reduce((sum, text) => sum + text.length + 1, 0);
    area.focus();
    area.setSelectionRange(start, start + lines[index].length);
    area.scrollTop = Math.max(0, index * 18 - area.clientHeight / 3);
  }

  // What the server refused: of a typed text on the File tab with its lines, else in a dialog.
  _refused(problems, request) {
    if (!("text" in request)) {
      this._showProblems(problems);
      return;
    }
    this.shadowRoot.querySelector("dialog").close();
    this._textProblems = problems;
    // the text stays as it is where it is in sight: its place and what can be undone are kept
    if (this._tab === "file" && this.shadowRoot.querySelector("main.file .fileproblems")) {
      this._renderFileProblems();
    } else {
      this._tab = "file";
      this._renderBody();
    }
    this._renderHeader();
    const first = problems.find((problem) => problem.line);
    if (first) this._gotoLine(first.line);
  }

  _matches(module) {
    const words = this._filter.trim().toLowerCase();
    if (!words) return true;
    const texts = [module.name, module.type, module.cib_address, module.id, module.var_prefix];
    for (const channel of module.channels) texts.push(channel.name, channel.var);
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
              ${picture(module.type)}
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

  _renderModule(keepScroll = false) {
    const section = this.shadowRoot.querySelector("section");
    if (!section || this._tab !== "modules") return;
    const scrolled = section.scrollTop;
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
    if (module.var_prefix) facts.push(fact("mVarPrefix", module.var_prefix, true));
    const warn = module.in_program ? "" : `<div class="meta"><span class="chip warn">${esc(this._t("notInProgram"))}</span></div>`;
    const small = picture(module.type, module.id);
    const docked = Boolean(small) && this._isDocked(section);
    if (this._markedOf !== module.id) {
      this._marked = this._hovered = null;
      this._markedOf = module.id;
    }
    const label = (text) => `title="${esc(this._t(text))}" aria-label="${esc(this._t(text))}"`;
    section.innerHTML = `<div class="page ${docked ? "docked" : ""}">
      ${
        docked
          ? `<aside class="card dock">
              <div class="caption"></div>
              <button class="icon-button" data-action="undock" ${label("picSmall")}>${icon("close")}</button>
              ${picture(module.type, module.id, true)}
              <ul class="legend">${[
                ["on", "picOn"],
                ["dis", "picDisabled"],
                ["unused", "notPlaced"],
                ["bad", "picUnavailable"],
              ]
                .map(
                  ([look, text]) =>
                    `<li><svg class="picture" viewBox="0 0 6 6" aria-hidden="true"><circle cx="3" cy="3" r="1.9" class="term ${look}"/></svg>${esc(
                      this._t(text)
                    )}</li>`
                )
                .join("")}</ul>
            </aside>`
          : ""
      }
      <div class="cards">
      <div class="card head">
        <label for="module-name">${esc(this._t("moduleName"))}</label>
        <input id="module-name" class="field" data-field="name" data-module-name
          value="${esc(this._current(module.id, null, "name"))}">
        ${small && !docked ? `<button class="zoom" data-action="dock" ${label("enlarge")}>${small}</button>` : ""}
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
      </div>
      </div></div>`;
    section.scrollTop = keepScroll ? scrolled : 0;
    this._markChanges();
    this._updateStates();
    this._showMarked();
  }

  // -- the large picture and what is marked in it ----------------------------

  _isDocked(section) {
    if (this._dock === undefined) {
      let saved = null;
      try {
        saved = localStorage.getItem(DOCK_KEY);
      } catch (_err) {
        // no storage: as if never set
      }
      this._dock = saved === "1" ? true : saved === "0" ? false : null;
    }
    const padding = parseFloat(getComputedStyle(section).paddingLeft) * 2 || 0;
    return this._dock ?? section.clientWidth - padding >= DOCK_BESIDE;
  }

  _setDock(docked) {
    this._dock = docked;
    try {
      localStorage.setItem(DOCK_KEY, docked ? "1" : "0");
    } catch (_err) {
      // kept for this visit only
    }
    this._renderModule(true);
  }

  // What was picked (clicked, touched, given the focus) is marked, whatever the pointer rests on.
  _mark(key) {
    if (this._marked === key && this._hovered === null) return;
    this._marked = key;
    this._hovered = null;
    this._showMarked();
  }

  _hover(key) {
    if (this._hovered === key) return;
    this._hovered = key;
    this._showMarked();
  }

  // Marks one input or output: its row, and its parts in the picture.
  _showMarked() {
    const section = this.shadowRoot.querySelector("section");
    const module = this._module(this._selected);
    if (!section || !module || this._tab !== "modules") return;
    const key = this._hovered ?? this._marked;
    const channel = key ? module.channels.find((item) => item.key === key) : null;
    for (const row of section.querySelectorAll(".row, .details")) {
      row.classList.toggle("marked", Boolean(channel) && (row.dataset.key ?? row.dataset.details) === key);
    }
    for (const drawing of section.querySelectorAll(".picture[data-live]")) {
      drawing.querySelector(".marks")?.remove();
      if (!channel) continue;
      let shapes = [...drawing.querySelectorAll("[data-on], [data-for]")].filter((shape) =>
        partKeys(shape).includes(key)
      );
      // one with no part of its own is somewhere in the module
      const whole = !shapes.length;
      if (whole) shapes = [...drawing.querySelectorAll(".body")];
      const marks = document.createElementNS(SVG_NS, "g");
      marks.setAttribute("class", "marks");
      for (const shape of shapes) {
        const box = shape.getBBox();
        const pad = whole ? 0 : 1.7;
        const mark = document.createElementNS(SVG_NS, "rect");
        mark.setAttribute("x", box.x - pad);
        mark.setAttribute("y", box.y - pad);
        mark.setAttribute("width", box.width + 2 * pad);
        mark.setAttribute("height", box.height + 2 * pad);
        mark.setAttribute("rx", whole ? shape.getAttribute("rx") || 2 : 2);
        if (whole) mark.setAttribute("class", "whole");
        marks.append(mark);
      }
      drawing.append(marks);
    }
    this._showCaption();
  }

  // What the large picture says above itself: the marked input or output, its name and state.
  _showCaption() {
    const caption = this.shadowRoot.querySelector(".dock .caption");
    const module = this._module(this._selected);
    if (!caption || !module) return;
    const key = this._hovered ?? this._marked;
    const channel = key ? module.channels.find((item) => item.key === key) : null;
    let html = `<span>${esc(this._t("picHint"))}</span>`;
    if (channel) {
      const enabled = this._current(module.id, key, "enabled") ?? channel.enabled_default;
      const state = channel.entity_id ? this._hass.states[channel.entity_id] : null;
      let status = "";
      if (!channel.placed) status = this._t("notPlaced");
      else if (!enabled) status = this._t("picDisabled");
      else if (state?.state === "unavailable") status = this._t("picUnavailable");
      else if (state) {
        status = this._hass.formatEntityState
          ? this._hass.formatEntityState(state)
          : `${state.state} ${state.attributes.unit_of_measurement || ""}`.trim();
      }
      const name = this._current(module.id, key, "name");
      html = `<span><b>${esc(channel.label)}</b>${name && name !== channel.label ? ` · ${esc(name)}` : ""}${
        status ? ` – ${esc(status)}` : ""
      }</span>`;
    }
    if (caption.innerHTML !== html) caption.innerHTML = html;
  }

  // The input or output whose part of the large picture is at the pointer, or nearest to it.
  _partAt(event) {
    const drawing = event.target.closest?.(".dock .picture.big");
    const module = this._module(this._selected);
    const matrix = drawing?.getScreenCTM();
    if (!module || !matrix) return null;
    const at = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const channels = new Map(module.channels.map((channel) => [channel.key, channel]));
    let best = null;
    for (const shape of drawing.querySelectorAll("[data-on], [data-for]")) {
      const keys = partKeys(shape).filter((key) => channels.has(key));
      if (!keys.length) continue;
      const box = shape.getBBox();
      const away = Math.hypot(
        Math.max(box.x - at.x, 0, at.x - box.x - box.width),
        Math.max(box.y - at.y, 0, at.y - box.y - box.height)
      );
      // a small part (a terminal, a light) is meant also a little beside it, and before the
      // large one it lies in (a button's half of the plate, a display)
      const small = box.width * box.height < 40;
      if (away > PART_REACH) continue;
      const rank = [Math.max(0, away - (small ? 1.5 : 0)), small ? 0 : 1, away];
      if (!best || firstLess(rank, best.rank)) best = { keys, rank };
    }
    if (!best) return null;
    // a terminal several share: the first whose entity is in use, or that the PLC program uses
    const used = (key) => channels.get(key).placed;
    const enabled = (key) => this._current(module.id, key, "enabled") ?? channels.get(key).enabled_default;
    return best.keys.find((key) => used(key) && enabled(key)) ?? best.keys.find(used) ?? best.keys[0];
  }

  // Brings a part of the page into sight, below the large picture where that stands above the
  // rows: the page moves no further than that needs.
  _intoSight(element) {
    const section = this.shadowRoot.querySelector("section");
    const view = section.getBoundingClientRect();
    const box = element.getBoundingClientRect();
    let top = view.top + 8;
    const dock = section.querySelector(".dock");
    if (dock) {
      const over = dock.getBoundingClientRect();
      if (over.left < box.right && over.right > box.left) top += dock.offsetHeight;
    }
    const bottom = view.bottom - 8;
    if (box.top < top) section.scrollTop -= top - box.top;
    else if (box.bottom > bottom) section.scrollTop += Math.min(box.bottom - bottom, box.top - top);
  }

  // Shows the row of an input or output: in sight, and lit for a moment.
  _reveal(key) {
    const row = this.shadowRoot.querySelector(`section .row[data-key="${CSS.escape(key)}"]`);
    if (!row) return;
    this._intoSight(row);
    row.classList.remove("flash");
    void row.offsetWidth;
    row.classList.add("flash");
  }

  _overviewHtml() {
    const data = this._data;
    const plc = data.plc || {};
    const entities = data.entities || {};
    const absent = data.modules.filter((module) => !module.in_program).length;
    const address = plc.host ? `${plc.host}${plc.port ? ":" + plc.port : ""}` : "";
    // one short fact per line: a long value would wrap on a phone
    const line = (label, value, sub = false) =>
      `<dt${sub ? ' class="sub"' : ""}>${esc(label)}</dt><dd${sub ? ' class="sub"' : ""}>${value}</dd>`;
    const count = (list) => data.variables.filter((variable) => variable.list === list).length;
    return `
      <div class="card overview">
        <h2>${esc(plc.title || "EPSNET")}</h2>
        ${picture(plc.type)}
        <dl>
          ${address ? line(this._t("ovPlc"), `<code>${esc(address)}</code>`) : ""}
          ${line(
            this._t("ovConnection"),
            `<span class="${plc.connected ? "ok" : "bad"}">${esc(
              this._t(plc.connected ? "ovConnected" : "ovNotConnected")
            )}</span>`
          )}
          ${plc.type ? line(this._t("ovType"), esc(plc.type)) : ""}
          ${line(this._t("ovModules"), esc(data.modules.length))}
          ${absent ? line(this._t("ovAbsent"), esc(absent), true) : ""}
          ${plc.unsupported ? line(this._t("ovUnsupported"), esc(plc.unsupported)) : ""}
          ${plc.unsupported ? line(this._t("ovCodes"), esc(plc.unsupported_codes), true) : ""}
          ${line(this._t("ovEnabled"), esc(entities.enabled ?? 0))}
          ${line(this._t("ovDisabled"), esc(entities.disabled ?? 0))}
          ${line(this._t("ovNames"), esc(this._t("ovNames_" + (plc.names || "none"))))}
          ${line(this._t("ovPause"), esc(this._t("ovPauseValue", { n: plc.scan_interval ?? "?" })))}
          ${
            plc.fast_scan_interval
              ? line(this._t("ovFast"), esc(this._t("ovFastValue", { m: plc.fast_scan_interval })))
              : ""
          }
        </dl>
      </div>
      <div class="card overview">
        <h2>${esc(this._t("ovFile"))}</h2>
        <p><code>${esc(data.file)}</code></p>
        <p>${esc(this._t(data.unapplied ? "ovFileUnapplied" : "ovFileApplied"))}</p>
        <dl>
          ${line(this._t("ovRules"), esc(data.rules ?? 0))}
          ${line(this._t("ovVariables"), esc(data.variables.length))}
          ${["io", "linked", "other", "custom"]
            .map((list) => line(this._t("vList_" + list), esc(count(list)), true))
            .join("")}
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
          ${chips("list", ["io", "linked", "other", "custom"], (value) => this._t("vList_" + value))}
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
            if (variable.channel) {
              const [moduleId, key] = variable.channel.split("/");
              const module = this._module(moduleId);
              const channel = module?.channels.find((item) => item.key === key);
              owner = `<span class="vmodule">${esc(module?.name ?? moduleId)}</span>
                <span class="sub">${esc(channel?.label ?? key)}${
                  variable.linked_by === "hand" ? " · " + esc(this._t("vByHand")) : ""
                }</span>`;
            }
            const access =
              variable.access === "read_write" ? "" : ` <span class="sub">${esc(this._t("vAccess_" + variable.access))}</span>`;
            return `<div class="vgrid vrow" data-var="${esc(variable.name)}">
              <div class="vname"><button class="open" title="${esc(this._t("vDetails"))}">${plcName(variable.name)}</button>${
                variable.list === "custom" ? `<span class="tag">${esc(this._t("vCustomTag"))}</span>` : ""
              }</div>
              <div class="vaddr">${esc(variable.address)}</div>
              <div class="vtype">${esc(variable.type)}${access}</div>
              <div class="vowner">${owner}</div>
              ${
                variable.entity_id
                  ? `<span class="state" data-entity="${esc(variable.entity_id)}"></span>`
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

  // One variable in full: where it is in the file, what it belongs to, what it is in Home
  // Assistant now, and the rules whose pattern takes it. Nothing is changed here.
  _showVariable(name) {
    const variable = this._data.variables.find((item) => item.name === name);
    if (!variable) return;
    const code = (text) => `<code>${esc(text)}</code>`;
    const fact = (label, value) => `<dt>${esc(this._t(label))}</dt><dd>${value}</dd>`;
    const access = variable.access === "read_write" ? "" : ` · ${esc(this._t("vAccess_" + variable.access))}`;
    const facts = [
      fact("dName", plcName(variable.name)),
      fact("colAddress", esc(variable.address)),
      fact("colType", `${esc(variable.type)}${access}`),
      fact("dList", `${esc(this._t("vListWhat_" + variable.list))} · ${code(variable.list)}`),
    ];
    let moduleId = null;
    let key = null;
    const go = (what, text) => `<button class="inline" data-go="${what}">${esc(this._t(text))}</button>`;
    if (variable.channel) {
      [moduleId, key] = variable.channel.split("/");
      const module = this._module(moduleId);
      const channel = module?.channels.find((item) => item.key === key);
      const how = [];
      if (variable.linked_as?.command) {
        how.push(this._t("vAs_command", { what: this._t("command_" + variable.linked_as.command) }));
      } else if (variable.linked_as?.event) {
        how.push(this._t("vAs_event", { what: this._t("event_" + variable.linked_as.event) }));
      }
      if (variable.linked_by) how.push(this._t(variable.linked_by === "hand" ? "vByHand" : "vByPattern"));
      facts.push(
        fact("dModule", `${esc(module?.name ?? moduleId)}${module ? go("module", "vShowModule") : ""}`),
        fact(
          "dChannel",
          `${esc(channel?.label ?? key)}${module ? go("channel", "vShowInModule") : ""}${
            how.length ? `<span class="sub">${esc(how.join(" · "))}</span>` : ""
          }`
        )
      );
    }
    const entity = variable.entity;
    const state = variable.entity_id ? this._hass.states[variable.entity_id] : null;
    const entityName = state?.attributes.friendly_name ?? entity?.name;
    const inHa = entity
      ? [
          fact("dName", entityName ? esc(entityName) : "–"),
          fact("dEntity", `${code(variable.entity_id)}${state ? go("entity", "showEntity") : ""}`),
          fact("dEnabled", esc(this._t(entity.disabled ? "dNo" : "dYes"))),
          fact("dEntityType", code(entity.type)),
          fact("dClass", entity.device_class ? code(entity.device_class) : "–"),
          fact("dUnit", entity.unit ? esc(entity.unit) : "–"),
        ]
      : [];
    // what else the rules set for it: only what is set
    const set = (entity && variable.settings) || {};
    const lines = {
      scale: ["dScale", (value) => esc(value)],
      precision: ["dPrecision", (value) => esc(value)],
      min: ["dMin", (value) => esc(value)],
      max: ["dMax", (value) => esc(value)],
      choices: [
        "dChoices",
        (value) =>
          Object.entries(value)
            .map(([number, text]) => `<div>${esc(number)}: ${esc(text)}</div>`)
            .join(""),
      ],
      no_value: ["dNoValue", (value) => esc(value.join(", "))],
      device: ["dDevice", (value) => esc(value)],
      fast: ["dFast", () => esc(this._t("dYes"))],
      text_encoding: ["dEncoding", (value) => code(value)],
      end_of_day: ["dEndOfDay", () => esc(this._t("dYes"))],
    };
    for (const [key, [label, show]] of Object.entries(lines)) {
      if (key in set) inHa.push(fact(label, show(set[key])));
    }
    if (state) {
      const shown = this._hass.formatEntityState ? this._hass.formatEntityState(state) : state.state;
      inHa.push(fact("colValue", esc(shown)));
    }
    const rules = variable.rules.length
      ? `<ul class="vrules">${variable.rules
          .map(
            (rule) =>
              `<li><pre>${esc(
                [`- match: ${yamlWord(rule.match)}`]
                  .concat(Object.entries(rule.sets).map(([name, value]) => `  ${name}: ${yamlValue(value)}`))
                  .join("\n")
              )}</pre></li>`
          )
          .join("")}</ul>${
          variable.rules.length > 1 ? `<div class="note" style="margin-left:0">${esc(this._t("vRulesLater"))}</div>` : ""
        }`
      : `<div>${esc(this._t("vRulesNone"))}</div>`;
    // no title: the first part's heading says what this is
    const dialog = this._dialog(
      "",
      `<h3>${esc(this._t("dPlcVar"))}</h3><dl class="vfacts">${facts.join("")}</dl>
       <h3>${esc(this._t("dHa"))}</h3>${
         inHa.length ? `<dl class="vfacts">${inHa.join("")}</dl>` : `<div>${esc(this._t("vNoEntity"))}</div>`
       }
       <h3>${esc(this._t("dRules"))}</h3>${rules}`,
      [{ text: this._t("close"), primary: true, run: (shown) => shown.close() }]
    );
    // not the scrolling text, which the browser would pick
    dialog.querySelector(".actions button").focus();
    const buttons = dialog.onclick;
    dialog.onclick = (event) => {
      const where = event.target.closest("[data-go]")?.dataset.go;
      if (!where) return buttons(event);
      dialog.close();
      if (where === "entity") return this._moreInfo(variable.entity_id);
      this._goto(moduleId, where === "channel" ? key : null);
      // the way back leads to this variable
      this._from = variable.name;
      this._renderHeader();
    };
  }

  // The module's page with one input or output marked and in sight.
  _goto(moduleId, key) {
    this._tab = "modules";
    this._selected = moduleId;
    this._view = "module";
    this._markedOf = this._selected;
    this._marked = key || null;
    this._hovered = null;
    this._renderHeader();
    this._renderBody();
    if (this._marked) this._reveal(this._marked);
  }

  _moreInfo(entityId) {
    this.dispatchEvent(
      new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true })
    );
  }

  _hasDetails(channel) {
    return "inverted" in channel || "events" in channel || "control" in channel;
  }

  _rowHtml(module, channel) {
    const id = module.id;
    const key = channel.key;
    const sub = [];
    if (channel.var) sub.push(plcName(channel.var));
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
          <div class="sub" title="${channel.var ? esc(`${this._t("colVar")}: ${channel.var}`) : ""}">${sub.join(" · ")}</div></div>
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
    this._updatePictures();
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
    this._updatePictures();
  }

  // What a picture tells of each input and output: on now, its entity disabled (as the page
  // has it, saved or not), not used by the PLC program, unavailable.
  _updatePictures() {
    for (const drawing of this.shadowRoot.querySelectorAll(".picture[data-live]")) {
      const module = this._module(drawing.dataset.live);
      if (!module) continue;
      const looks = new Map();
      for (const channel of module.channels) {
        const state = channel.entity_id && this._hass.states[channel.entity_id]?.state;
        let look = "";
        if (!channel.placed) look = "unused";
        else if (!(this._current(module.id, channel.key, "enabled") ?? channel.enabled_default)) look = "dis";
        else if (state === "unavailable") look = "bad";
        else if (state && state !== "unknown") {
          // an inverted input's entity is on while its terminal is off
          const active = state === "on" || Number(state) > 0;
          if (active !== Boolean(channel.inverted)) look = "on";
        }
        looks.set(channel.key, look);
      }
      for (const shape of drawing.querySelectorAll("[data-on], [data-for]")) {
        let look = looks.get(shape.dataset.on) || "";
        if (!shape.dataset.on) {
          // a part that shows the state of none (a sensor's terminals, a display): what all
          // of its inputs and outputs share, and never that they are on
          const shared = new Set(partKeys(shape).filter((key) => looks.has(key)).map((key) => looks.get(key)));
          look = shared.size === 1 ? [...shared][0] : "";
          if (look === "on") look = "";
        }
        for (const name of ["on", "dis", "unused", "bad"]) shape.classList.toggle(name, look === name);
      }
    }
    this._showCaption();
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
    const line = event.target.closest("[data-line]");
    if (line) {
      this._gotoLine(Number(line.dataset.line));
      return;
    }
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
    const dock = event.target.closest("[data-action=dock], [data-action=undock]");
    if (dock) {
      this._setDock(dock.dataset.action === "dock");
      return;
    }
    if (event.target.closest(".dock .picture.big")) {
      // a part of the large picture: its row comes into sight, ready to be named
      const key = this._partAt(event);
      if (key) {
        this._mark(key);
        this._reveal(key);
        // with a mouse; a touch would only bring up the keyboard over the row
        const mouse = event.pointerType
          ? event.pointerType === "mouse"
          : matchMedia("(hover: hover) and (pointer: fine)").matches;
        if (mouse) {
          this.shadowRoot
            .querySelector(`.row[data-key="${CSS.escape(key)}"] [data-field=name]`)
            ?.focus({ preventScroll: true });
        }
      }
      return;
    }
    // anywhere on a variable's row: its details, which have the way to its module and entity
    const variable = event.target.closest(".vrow[data-var]");
    if (variable) {
      this._showVariable(variable.dataset.var);
      return;
    }
    const picked = this._rowOf(event.target);
    if (picked) this._mark(picked.channel.key);
    const item = event.target.closest("nav li[data-module]");
    if (item) {
      this._from = null;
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
      this._moreInfo(state.dataset.entity);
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
    } else if (action === "back" && this._from) {
      const name = this._from;
      this._from = null;
      this._tab = "variables";
      this._view = "list";
      this._renderHeader();
      this._renderBody();
      this.shadowRoot.querySelector(`.vrow[data-var="${CSS.escape(name)}"]`)?.scrollIntoView({ block: "center" });
      this._showVariable(name);
    } else if (action === "back") {
      this._view = "list";
      this.shadowRoot.querySelector("main").className = this._view;
      this._renderHeader();
    } else if (action === "discard") {
      this._edits.clear();
      TEXT_DRAFTS.delete(this._entryId);
      this._textProblems = null;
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
    dialog.innerHTML = `${title ? `<h2>${esc(title)}</h2>` : ""}<div class="body">${body}</div>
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
      const typed = this._textDraft() !== undefined;
      await this._load();
      this._toast(this._t(typed && this._textDraft() !== undefined ? "fileChangedText" : "fileChanged"));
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
    const text = this._textDraft();
    const request = {
      entry_id: this._entryId,
      version: this._data.version,
      ...(text === undefined ? { edits: this._editList() } : { text }),
    };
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
      this._refused(result.problems, request);
      return;
    }
    const plan = result.plan;
    if (!plan && text !== undefined) {
      // the text is what runs already: only the file is written
      try {
        result = await this._hass.callWS({ type: "epsnet/editor/save", ...request });
      } catch (err) {
        await this._failed(err);
        return;
      }
      if (result.problems) {
        this._refused(result.problems, request);
        return;
      }
      TEXT_DRAFTS.delete(this._entryId);
      await this._load();
      this._toast(this._t("savedOnly"));
      return;
    }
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
        this._refused(result.problems, request);
        this._renderHeader();
        return;
      }
      dialog.close();
      this._edits.clear();
      if ("text" in request) TEXT_DRAFTS.delete(this._entryId);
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
