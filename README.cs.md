# ha-epsnet

[English](README.md) · Česky

Vlastní integrace (custom integration) pro Home Assistant, která komunikuje s PLC Tecomat Foxtrot /
iNELS přímo protokolem EPSNET přes UDP, bez brány PLCComS.

Projekt není nijak spojen se společností Teco a.s. ani jí podporován; Tecomat, Foxtrot a iNELS
jsou její ochranné známky. Podpora EPSNET vznikla kvůli interoperabilitě. Běží na dvou
instalacích s centrálními jednotkami Foxtrot první generace (Home Assistant 2026.2 a novější);
co bylo kde vyzkoušené, najdete v části [Podporované moduly a centrální
jednotky](#podporované-moduly-a-centrální-jednotky). Zkušenosti z jiných instalací jsou vítané: otevřete integraci, zvolte **Nastavit →
Stáhnout diagnostiku** a soubor přiložte k hlášení (issue). Vaše vlastní názvy proměnných jsou
v něm skryté, pokud to nezměníte.

Moduly, které integrace zatím nezná, se jako zařízení nevytvoří. Najdete je i s kódy typů
v upozornění v **Opravách**, takže víte, co chybí.

## Co umí

- komunikuje přímo protokolem EPSNET přes UDP, PLCComS není potřeba
- při nastavení zjistí, které moduly CIB jsou připojené, a z konfigurace I/O uložené v programu
  PLC načte všechny kanály (vstupy a výstupy) podporovaných modulů
- pro každé PLC vede jeden **konfigurační soubor** (YAML), který říká, jak se PLC v Home
  Assistantu zobrazuje: názvy, co který kanál je, jak se který výstup ovládá a které
  proměnné mají entity. Soubor upravíte a použijete; do té doby se nic nemění
- mapu publikovaných proměnných (soubor `.pub` k programu) načte přímo z PLC, nebo z nahraného
  souboru: z ní jsou názvy z programu a povelové proměnné, přes které se výstupy ovládají
- ovládání bez povelových proměnných: relé, výstupy stmívačů a signalizační LED zápisem do výstupu
  nebo tlačítkem přímo na modulu; tlačítka nástěnných ovladačů lze stisknout z Home Assistantu
- krátký, dvojitý a dlouhý stisk tlačítka jako události pro automatizace
- entity pro světla, spínače, tlačítka, události, binární senzory, senzory, čísla, výběry, časy
  a data
- ostatní zveřejněné proměnné programu (příznaky, žádané hodnoty, povely) jako entity, které si
  povolíte podle potřeby a upravíte pravidly (jednotka, měřítko, rozsah, texty pro hodnoty)
- názvy a povolení entit změněné v Home Assistantu zapisuje zpět do konfiguračního souboru
- binární vstupy čte zvlášť a častěji (např. každých 100 ms), aby zachytila i krátký stisk tlačítka
- diagnostika a senzory s dobou čtení

## Podporované moduly a centrální jednotky

|  | Centrální jednotka | Vyzkoušeno |
| --- | --- | --- |
| ![CU2-01M](docs/modules/cu2-01m.svg) | iNELS 2 CU2-01M (firmware 7.2) | ano, instalace, na které integrace vzniká |
| ![Foxtrot](docs/modules/foxtrot-cp.svg) | Foxtrot CP-1049 | ano, druhá instalace |
|  | Jiné jednotky Foxtrot první generace | ne; měly by fungovat |
|  | Foxtrot 2 (CP-20xx) | ne |

|  | Modul | Vyzkoušeno | Poznámka |
| --- | --- | --- | --- |
| ![SA2-04M](docs/modules/sa2-04m.svg) | `SA2-04M` | ano | |
| ![SA2-012M](docs/modules/sa2-012m.svg) | `SA2-012M` | ano | |
| ![DA2-22M](docs/modules/da2-22m.svg) | `DA2-22M` | ano | |
| ![WSB2-20](docs/modules/wsb2-20.svg) | `WSB2-20` | ano | |
| ![WSB2-40](docs/modules/wsb2-40.svg) | `WSB2-40` | ano | |
| ![IM2-40B](docs/modules/im2-40b.svg) | `IM2-40B` | ano | |
| ![IM2-140M](docs/modules/im2-140m.svg) | `IM2-140M` | ano | |
| ![C-IT-0200I](docs/modules/c-it-0200i.svg) | `C-IT-0200I` | ano | |
| ![C-RC-0011R](docs/modules/c-rc-0011r.svg) | `C-RC-0011R` | ano: teplota, vlhkost, tlačítka | Tlačítko 1 až Tlačítko 5 jsou tlačítka pod displejem, zleva. Externí teplota (nevyzkoušená) je zpočátku zakázaná. |
| ![C-IR-0303M](docs/modules/c-ir-0303m.svg) | `C-IR-0303M` | entity se vytvoří, hodnoty neověřené | 3 vstupy, 3 analogové vstupy zobrazené jako teploty, 3 reléové výstupy, podle popisu modulu |

## Instalace

### Marketplace (Home Assistant 2026.11 a novější)

1. **Nastavení → Marketplace → Add from link** (přidat z odkazu), zadejte `ocervinka/ha-epsnet`
   a potvrďte.
2. Nainstalujte **Teco Foxtrot / iNELS 2 (EPSNET)**.
3. Restartujte Home Assistant.

### HACS (Home Assistant starší než 2026.11)

1. V HACS přidejte `https://github.com/ocervinka/ha-epsnet` jako vlastní repozitář (custom
   repository) s kategorií **Integration**.
2. Nainstalujte **Teco Foxtrot / iNELS 2 (EPSNET)**.
3. Restartujte Home Assistant.

### Ručně

Zkopírujte složku `custom_components/epsnet` do konfigurační složky Home Assistantu jako
`custom_components/epsnet` a restartujte Home Assistant.

## Nastavení

**Nastavení → Zařízení a služby → Přidat integraci**, hledejte *Teco*, *Foxtrot*, *iNELS* nebo
*EPSNET*.

1. **Vyberte PLC.** Integrace prohledá síť a vypíše nalezená PLC i s jejich typem. Vyberte to své
   a zvolte **Připojit**. Pokud se žádné nenajde (hledání funguje jen ve stejné síti, v jaké je
   Home Assistant), zadejte adresu PLC ručně. Oba porty UDP jsou v části *Rozšířené nastavení*
   a obvykle se nemění (port PLC `61682`, místní port `61681`).
2. **Počkejte.** Integrace se připojí, projde připojené moduly a načte názvy proměnných uložené
   v PLC. Typ PLC a počet modulů ukáže hned, jakmile je zjistí.
3. **Hotovo.** Home Assistant vypíše moduly a nabídne jejich přiřazení do místností. Všechno se
   jmenuje podle typu modulu a kanálu („SA2-012M 2B3C Relé 1“). Pokud chcete názvy
   z programu PLC, zvolte potom **Nastavit → Pojmenovat moduly a kanály**.

Home Assistant může PLC najít i sám: objeví se pak na stránce integrací pod *Zjištěno*
a po zvolení **Přidat** začne nastavení krokem 2.

Na další věci se nastavení ptá jen tehdy, když je z PLC samo nezjistí:

- **V PLC nejsou uložené názvy proměnných** (viz „Mapa proměnných“ níže): nahrajte soubor `.pub`
  k programu, nebo pokračujte bez něj. I bez názvů dostane každý kanál svou entitu;
  do výstupů se pak zapisuje přímo a ostatní proměnné programu integrace nezná.
- **PLC právě používá jiný program** (například programovací nástroj): zavřete ho a zkuste to
  znovu, nebo raději nahrajte soubor `.pub`.
- **Nahraný soubor neodpovídá žádnému z modulů** (žádná jeho proměnná není kanálem
  modulu): nejspíš je z jiného projektu. Nahrajte jiný, nebo ho použijte i tak, pokud program
  opravdu zveřejňuje jen své vnitřní proměnné. Budou z nich zakázané entity popsané níže.

Názvy proměnných se uloží do konfigurace integrace a samy se znovu nenačítají, protože jejich
čtení obsadí servisní spojení s PLC. Když PLC dostane nový program, objeví se upozornění
v **Nastavení → Opravy**, protože nový program mohl proměnné umístit v paměti PLC jinam. Dokud
na něj neodpovíte, jsou entity, které Home Assistant přes tyto proměnné spíná nebo nastavuje,
nedostupné (světla a zásuvky s povelovými proměnnými, čísla, výběry a další proměnné, které lze
nastavit), aby se nic nezapsalo na špatné místo. Zobrazené hodnoty mohou být i tak chybné. Když
upozornění ignorujete, skryje se a tyto entity zůstanou nedostupné. Upozornění nabídne načíst
názvy znovu z PLC (nebo nahrát nový soubor `.pub`, pokud názvy pocházejí ze souboru nebo v PLC žádné nejsou),
případně stávající názvy ponechat, když má nový program úplně stejné proměnné. Než se nově
načtené názvy použijí, ukáže, co změní (kolik entit přibude, ubude a kolik se jich nahradí),
a počká na potvrzení.

**Nastavit** u integrace nabízí:

- *Použít konfigurační soubor* (další kapitola);
- *Pojmenovat moduly a kanály* (viz „Názvy“ níže);
- *Znovu načíst názvy proměnných z PLC*, nebo *Načíst názvy proměnných ze souboru .pub*, když
  v PLC názvy nejsou nebo jsou zastaralé (program nahraný z Mosaicu). Soubor, který neodpovídá
  žádnému modulu PLC, integrace odmítne jako soubor z jiného projektu. Platí dvě výjimky: soubor,
  který vznikl z dosavadního smazáním řádků, přijme vždy, a pokud žádnému modulu neodpovídají ani
  dosavadní názvy, nahradí je jakýkoli jiný soubor;
- *Rychlost čtení*: pauza po přečtení všech hodnot (výchozí 500 ms) a interval čtení tlačítek
  a čidel (u nových instalací 100 ms); formulář ukazuje i doby čtení změřené na vaší instalaci;
- *Stáhnout diagnostiku*.

Adresu a porty změníte v nabídce integrace volbou pro změnu připojení (anglicky *Reconfigure*).

## Konfigurační soubor

Při prvním spuštění zapíše integrace pro každé PLC jeden soubor do konfigurační složky Home
Assistantu: `epsnet/<název PLC>.yaml` (přesnou cestu ukazuje **Nastavit**). Jsou v něm všechny
moduly, které program PLC používá, všechny jejich kanály (vstupy a výstupy) a proměnné programu. Soubor
je váš. Upravíte ho na stránce v Home Assistantu, která má pole pro názvy a nejběžnější
nastavení a editor celého textu souboru (viz „Editor“), nebo v čemkoli jiném (doplněk
*File editor* nebo *Studio Code Server*, Samba, SSH).

**Změněný soubor nic nedělá, dokud ho nepoužijete.** **Nastavit → Použít konfigurační soubor**
soubor přečte a zkontroluje ho celý:

- Soubor s chybami nic nezmění. Chyby se vypíšou s čísly řádků.
- Soubor bez chyb se porovná s tím, co právě běží. Uvidíte, kolik entit přibude, kolik se změní,
  kolik se odebere a kolik se nahradí entitou jiného typu a kolik se jich povolí a zakáže. Teprve
  po potvrzení se něco změní.
- Entita, kterou soubor už neobsahuje, se odebere. Kanál, ze kterého se stane entita
  jiného typu (z relé, které bylo spínač, se stane světlo), je nová entita: oblast, štítky, ikona a skrytí se
  přenesou, historie začíná znovu.

```yaml
version: 3
settings:
  text_encoding: auto

modules:
  - id: sa2-012m-1            # je součástí identity entit: neměňte ho
    type: SA2-012M
    cib_address: 2B3C         # adresa modulu na sběrnici
    name: Relé v garáži       # název zařízení v Home Assistantu
    var_prefix: GARAGE        # čím začínají názvy jeho proměnných (jen informace)
    channels:
      re1:
        name: Světlo v garáži
        var: state_GARAGE_light   # proměnná na tomto výstupu (jen informace)
        ha_type: light
        control: commands
        commands:
          on: GARAGE_light_ON
          off: GARAGE_light_OFF
      re2:
        name: Čerpadlo
        enabled: false
      sw1:
        name: Tlačítko na modulu 1
  - id: wsb2-40-1
    type: WSB2-40
    cib_address: 1A2B
    name: Ovladač v hale
    channels:
      up1:
        name: Tlačítko 1 nahoru
        events:
          single: scan
          long: scan
      temperature:
        name: Teplota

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
      name: Večírek
      enabled: true
```

### Moduly a kanály

Modul se v PLC hledá podle typu a `cib_address`. Jeho `id` (typ a pořadové číslo) je součástí
identity jeho entit, takže modul vyměněný za jiný stejného typu si entity ponechá: použití
souboru nabídne novou adresu. Modul, který do PLC přibude později, doplní do souboru nejbližší
použití souboru a upozorní na něj Opravy. Pokud u modulu nechcete žádné entity, napište mu
`channels: {}`; modul smazaný ze souboru se do něj doplní znovu. `var_prefix` říká, čím
v programu PLC začínají názvy proměnných modulu; zapisuje ho integrace a sám o sobě nic nemění.

Kanál je jeden vstup nebo výstup modulu. Každý má klíč daný typem modulu: `re1` (relé), `sw1`
(tlačítko přímo na modulu
relé nebo stmívače), `in1` (vstup), `out1` (výstup stmívače), `up1` / `down1` a `green1` / `red1`
(tlačítka a LED nástěnného ovladače), `ai1` (analogový vstup), `temperature`, `humidity` a další.
Kanál smazaný ze souboru entitu nemá.

Nový modul se zapíše se všemi kanály, které jeho typ má, tedy i s částí, kterou
program PLC teď nepoužívá (například teploměr nástěnného ovladače vypnutý v projektu). Takový
řádek entitu nedává a čeká: až program tu část začne používat, entita se objeví se jménem
z řádku. Editor tyto řádky zobrazuje šedě.

| Klíč | Význam |
| --- | --- |
| `name` | název entity. Home Assistant před něj dává název modulu |
| `var` | proměnná, kterou má program PLC na tomto kanálu; zapisuje ji integrace a sama o sobě nic nemění |
| `enabled` | `false`: entita je zakázaná; `true`: povolená. Bez klíče rozhoduje typ modulu (stavové příznaky a externí teplota pokojového ovladače jsou zpočátku zakázané) |
| `ha_type` | typ entity v Home Assistantu tam, kde je z čeho vybírat: relé je `switch` (spínač), nebo `light` (světlo). Bez klíče rozhodují pravidla (níže), jinak je to spínač |
| `device_class` | třída zařízení (device class) entity, tak jak ji zná Home Assistant. Vstup: kterákoli třída binárního senzoru (`motion`, `door`, `window`, `opening`, `smoke`, `moisture`…), nebo `button` pro tlačítko. Relé, které je spínač: `outlet` (zásuvka). Bez klíče rozhodují pravidla, jinak je vstup obyčejný binární senzor |
| `inverted` | `true` u vstupu, který je sepnutý při rozpojeném kontaktu |
| `control` | jak se výstup ovládá, viz „Ovládání výstupů“ |
| `commands` | povelové proměnné výstupu: `on`, `off`, `toggle`, `level` |
| `events` | které stisky tlačítka vyvolají událost, viz „Stisky tlačítek“ |

### Názvy

V Home Assistantu se zobrazuje jen `name:`. Při prvním spuštění dostane každý modul
a kanál obecný název v jazyce, který má Home Assistant v tu chvíli nastavený: „SA2-012M 2B3C“,
„Relé 1“, „Tlačítko 1 nahoru“. Názvy se mění jen tehdy, když je změníte vy:

- v souboru (a soubor použijete);
- v dialogu entity nebo zařízení v Home Assistantu (viz „Soubor se řídí Home Assistantem“);
- volbou **Nastavit → Pojmenovat moduly a kanály**, pro všechny moduly nebo pro jeden:
  - *podle jejich proměnných*: každý kanál dostane název své proměnné v programu PLC
    (`var:`), modul to, čím názvy jeho proměnných začínají (`var_prefix:`). U kanálu
    se vynechá název modulu, protože ho Home Assistant zobrazuje před ním: `GARAGE_light` modulu
    `GARAGE` je `light`. Kde proměnná není, zůstane název současný;
  - *podle modelu a kanálu*: znovu obecné názvy.

  Obě volby ukážou seznam „před → po“ a řeknou, kolik z přepisovaných názvů jste zadali sami.

Nový název nemění ID entity (`light.sa2_012m_2b3c_rele_1`): to Home Assistant vytvoří jednou,
když se entita objeví poprvé. Při použití souboru i při pojmenování lze zaškrtnout *Přejmenovat
také ID entit, kterým se změnil název*. Automatizace a dashboardy, které používají stará ID, je
pak potřeba upravit ručně.

### Soubor se řídí Home Assistantem

U názvů a u `enabled` platí poslední změna, ať jste ji udělali kdekoli:

- Entitě, kterou v Home Assistantu povolíte nebo zakážete, se v souboru hned zapíše
  `enabled: true` nebo `enabled: false`.
- Název zadaný v dialogu entity se zapíše do jejího `name:`. Stane se vlastním názvem entity
  v integraci, takže pole pro název v dialogu je zase prázdné a název ukazuje jako výchozí. Totéž
  platí pro název modulu zadaný v dialogu zařízení.
- Co jste změnili, když integrace neběžela, se zapíše při jejím dalším spuštění.
- Ostatní úpravy, které v souboru čekají na použití, zůstanou beze změny i s komentáři a dál
  čekají.
- Když soubor zrovna nejde přečíst (rozdělaná úprava), změna počká a zapíše se, jakmile soubor
  přečíst půjde.

ID entity, oblast, štítky, ikona a nastavení zobrazení zůstávají jen v Home Assistantu. Stejně
tak všechno, co nastavíte u entity pro stisk tlačítka a u entity událostí tlačítka: ty v souboru
vlastní klíče nemají.

### Editor

V postranním panelu je stránka **EPSNET**, kterou vidí jen správci. Má čtyři záložky. **Přehled** ukazuje
PLC, jeho typ a jestli je připojené, odkud jsou názvy proměnných, kolik má modulů a entit, kde je
konfigurační soubor a co obsahuje. **Proměnné** jsou seznam proměnných ze souboru k nahlédnutí:
hledáte podle názvu nebo adresy, filtrujete podle seznamu, ve kterém proměnná je, a podle
registru, a vidíte modul, ke kterému patří, a její hodnotu. Kliknutí na proměnnou ukáže zbytek:
jako co je navázaná, jakou má entitu v Home Assistantu, její typ, třídu zařízení, jednotku a co
dalšího jí nastavují pravidla, a pravidla, která pro ni platí. Odtud se dostanete na její kanál
v modulu a na její entitu. Nic se tam nemění. **Moduly** jsou
seznam modulů ze souboru.
U každého kanálu změníte název, jako co se zobrazuje a jestli je jeho entita povolená;
šipka na konci řádku otevře zbytek: `inverted`, události stisků tlačítka, způsob ovládání
výstupu a jeho povelové proměnné. V řádku je i jeho proměnná v programu PLC a aktuální
hodnota; kliknutím na hodnotu otevřete entitu.

**Soubor** je celý text souboru k úpravám, s číslovanými řádky: pravidla, seznamy proměnných
a všechno ostatní, pro co ostatní záložky nemají pole.

**Uložit** nejdřív ukáže, co se změní, stejně jako **Použít konfigurační soubor**, a po
potvrzení změny zapíše do souboru a soubor použije. Ze záložky **Moduly** se zapisují jen
změněné klíče: vaše komentáře a zbytek souboru zůstanou beze změny. Ze záložky **Soubor** se
text zapíše tak, jak jste ho napsali.

- Změny, které jste v souboru udělali ručně a ještě nepoužili, se použijí zároveň. Stránka na
  to před uložením upozorní.
- Text s chybami se neuloží: chyby se vypíšou s čísly řádků a kliknutím na chybu se dostanete
  na její řádek.
- Soubor, který už chyby obsahuje (změněný jinde), se zobrazí jen jako text i s chybami, dokud
  ho neopravíte a neuložíte.
- Změny na záložce **Moduly** a v textu se ukládají zvlášť: dokud jedno z nich má neuložené
  změny, druhé nejde upravovat.

### Ovládání výstupů

Program PLC své výstupy obvykle nastavuje v každém cyklu, takže hodnota zapsaná do takového
výstupu hned zmizí. Klíč `control:` říká, jak Home Assistant výstup ovládá:

| `control:` | Co Home Assistant udělá |
| --- | --- |
| `commands` | nastaví povelové proměnné výstupu a přepnutí nechá na programu. Zapíše ho integrace, když proměnné najde (níže) |
| `direct` | zapíše hodnotu přímo do výstupu a přečte ho zpět. Tak se ovládá i výstup bez tohoto klíče |
| `front_button` | moduly relé a stmívačů: stiskne tlačítko daného výstupu přímo na modulu (jen když výstup není v požadovaném stavu) a výstup přečte; pokud se nic nezměnilo, zapíše hodnotu jako u `direct` |
| `never` | nic: entita stav výstupu jen zobrazuje |

Pokud výstup u `direct` a `front_button` ani potom není v požadovaném stavu, řídí ho program
sám: entita ohlásí chybu a dál ukazuje skutečný stav.

**Povelové proměnné** se hledají podle názvu při načtení názvů proměnných. Pro výstup, jehož
proměnná se jmenuje `state_Lamp` (předpony uvedené pod `strip` se vynechají, zbude `Lamp`),
hledají vzory ze souboru:

| Proměnná | K čemu je |
| --- | --- |
| `Lamp_ON`, `Lamp_OFF` | Home Assistant jednu z nich nastaví na 1; program výstup přepne a proměnnou vynuluje |
| `Lamp_TRIG` | přepne výstup do opačného stavu; nastavuje se, jen když výstup není v požadovaném stavu |
| `Lamp` (číslo, jen u výstupů stmívačů) | úroveň v procentech |

Výstup dostane `control: commands`, když program má `_ON` a `_OFF`, nebo `_TRIG`, nebo úroveň.
Programy z FoxToolu je zveřejňují pro každý výstup. Pokud se ve vašem programu jmenují jinak,
upravte vzory pod `variables: find_commands:` a načtěte názvy znovu, nebo proměnné napište k výstupu
pod `commands:` sami; co jste napsali ručně, integrace nikdy nepřepíše.

**Tlačítka nástěnných ovladačů.** Každé tlačítko má vedle svého senzoru i entitu tlačítka
(„Tlačítko 1 nahoru stisk“). Když ji v Home Assistantu stisknete, zapíše se do vstupu krátký
stisk a program udělá totéž, co při stisku skutečného tlačítka. Pokojový ovladač C-RC-0011R je nemá:
co tam zapsaný stisk udělá, záleží na programu.

Změřeno na centrální jednotce CU2-01M (firmware 7.2), na modulech SA2-012M, SA2-04M a DA2-22M:
zapsaná hodnota ve výstupu zůstane tam, kde ho program sám nenastavuje (relé, LED, úroveň
stmívače), a nezůstane tam, kde ho nastavuje; tlačítko na modulu funguje s programem z FoxToolu
i s ručně psanými programy, které jím výstup přepínají. Jiné CPU nebo firmware se může chovat
jinak; dejte prosím vědět, co pozorujete.

### Stisky tlačítek

Tlačítko je binární senzor, který je sepnutý, dokud ho držíte. S klíčem `events:` dostane navíc
entitu událostí („Tlačítko 1 nahoru stisky“), na kterou mohou reagovat automatizace:

```yaml
      up1:
        name: Tlačítko 1 nahoru
        events:
          single: scan
          long: scan
          double: {counter: HALL_up1_double_count}
```

- `scan`: integrace sleduje vstup při rychlém čtení. Krátký stisk se ohlásí při uvolnění
  tlačítka, dlouhý po 0,8 s držení (krátký se pak už neohlásí). Stisk kratší než interval
  rychlého čtení může uniknout.
- `{counter: NÁZEV}`: stisky počítá program PLC v proměnné a událost se ohlásí pokaždé, když se
  číslo změní. Nic neunikne a o tom, co je dvojitý stisk, rozhoduje program. Dvojitý stisk jde
  získat jen takto.

Události může mít i vstup s `device_class: button`. Čidla pohybu a kontakty je nepotřebují: automatizace
reagují přímo na jejich binární senzory.

### Proměnné

Proměnné programu jsou pod `variables:` ve čtyřech seznamech. Tři z nich integrace zapisuje
znovu při každém načtení názvů; vaše jsou v nich jen `name:` a `enabled:`, a ty zůstávají:

- `io`: proměnné, které jsou kanálem některého modulu (kterým, říká `channel:`);
  vlastní entitu nemají;
- `linked`: proměnné, které kanál používá vedle své vlastní: povelové proměnné výstupu
  a počítadlo stisků tlačítka (kterého, říká `channel:`, a `linked_by:`, zda ji našel vzor, nebo
  byla nastavena ručně); vlastní entitu nemají;
- `other`: všechny ostatní. Každá se nabízí jako entita, která je **zakázaná**, dokud ji
  nepovolíte: povel se od stavového příznaku rozeznat nedá a program může zveřejňovat stovky
  proměnných. Zakázané entity se z PLC nečtou. Entita, kterou jste nikdy nepovolili, zmizí,
  jakmile program její proměnnou přestane zveřejňovat.

Seznam `custom` je pro proměnné, které popíšete sami (`var`, `address`, například `R 2040` nebo
`Y 0.3`, a `type`); ten integrace nepřepisuje nikdy.

| Proměnná | Entita |
| --- | --- |
| `BOOL` v paměti programu (`R`) | spínač: zapnutí zapíše 1, vypnutí 0 |
| číslo v paměti programu | číslo; výběr, když jí pravidlo dá `choices` |
| `TIME` | číslo (doba trvání v sekundách); čas dne s pravidlem `ha_type: time` |
| `TOD`, `DATE`, `DT` | čas, datum, datum a čas |
| `STRING` | senzor: zobrazuje text |
| zveřejněná jen pro čtení (`PUB_OUT`) nebo mimo paměť programu | binární senzor nebo senzor |

Tyto entity patří k zařízení, které představuje samotné PLC, pokud jim pravidlo neurčí jiné.

**Pravidla** nastavují vlastnosti všem proměnným, jejichž název odpovídá. `match` je celý název
bez ohledu na velikost písmen, `*` zastupuje libovolný počet znaků. Každá vlastnost se bere
z posledního pravidla, které ji nastavuje.

| Vlastnost | Význam |
| --- | --- |
| `ha_type` | typ entity v Home Assistantu: `light` / `switch` pro relé s touto proměnnou, `time` / `number` pro proměnnou `TIME` (čas dne, nebo doba trvání v sekundách) |
| `device_class` | třída zařízení z Home Assistantu, pokud ji entita má: `temperature`, `humidity`, `power`, `energy`… pro číslo, `motion`, `opening`, `moisture`… pro hodnotu zapnuto/vypnuto, `outlet` pro spínač, `button` pro vstup, který je tlačítko |
| `access: read_only` | entita hodnotu jen zobrazuje |
| `unit` | zobrazená jednotka |
| `scale` | hodnota v PLC vynásobená tímto číslem je zobrazená hodnota (`0.1` pro desetiny stupně) |
| `precision` | počet desetinných míst, 0 až 6 |
| `min`, `max` | rozsah, který lze nastavit |
| `choices` | texty pro celočíselné hodnoty: `0: "Vypnuto"`, `1: "Automaticky"` |
| `no_value` | hodnoty, které znamenají „žádná hodnota“, například `-40` bez připojeného čidla |
| `device` | název vlastního zařízení pro tyto entity |
| `fast` | `true`: po povolení entity se čte při rychlém čtení |
| `text_encoding` | znaková sada textu, pokud je jiná než v `settings` |
| `end_of_day` | `true`: 23:59:59 se do PLC zapíše jako 24:00:00 |

`ha_type` a `device_class` používají přímo slova z Home Assistantu, takže jejich možné hodnoty
najdete v jeho dokumentaci: třídy zařízení [binárního senzoru](https://www.home-assistant.io/integrations/binary_sensor/#device-class),
[senzoru](https://www.home-assistant.io/integrations/sensor/#device-class)
a [spínače](https://www.home-assistant.io/integrations/switch/#device-class). Pravidlo se
použije tam, kam se hodí, a jinde neudělá nic: `device_class: moisture` udělá z čísla vlhkost
v procentech a z hodnoty zapnuto/vypnuto čidlo mokro/sucho, relé nechá být. Vlastní klíč kanálu
má před pravidlem přednost. Číslo s třídou `temperature`, `humidity`, `moisture`,
`battery`, `illuminance` nebo `carbon_dioxide` dostane obvyklou jednotku té třídy (°C, %, lx,
ppm), když mu žádné pravidlo nedá `unit`; u ostatních tříd jednotku uveďte. Senzor s třídou
`energy`, `water` nebo `gas` se ukládá jako celkový stav počítadla, což potřebuje přehled
Energie.

Nový soubor začíná pravidly, podle kterých je relé světlo, když jeho proměnná obsahuje `light`,
`lamp`, `svetl` nebo `světl`, vstup čidlo pohybu, když obsahuje `pir`, `motion` nebo `pohyb`,
a kontakt, když obsahuje `magnet`. Pravidla si můžete upravit nebo smazat.

Čas dne 24:00:00 v PLC se zobrazí jako 23:59:59. Datum a čas je místní čas PLC a integrace ho
bere jako čas v časovém pásmu Home Assistantu. Texty se čtou jako UTF-8, pokud to platné UTF-8
je, jinak ve středoevropské znakové sadě (Windows-1250); `text_encoding` v `settings` nastaví
jednu znakovou sadu pro všechny. `STRING` delší než 239 znaků entitu nemá.

### Mapa proměnných

Mapa je soubor `.pub` k programu: seznam publikovaných proměnných s jejich názvy a adresami
v PLC. Z ní jsou tři seznamy proměnných, `var` každého kanálu (proměnná, která leží
na jeho adrese, ať se jmenuje jakkoli), `var_prefix` každého modulu a povelové proměnné. Žádný
`name:` nikdy nemění.

- **FoxTool** ukládá `.pub` do PLC při každém nahrání programu, takže ho tam nastavení najde.
- **Mosaic** ho ukládá do složky projektu v počítači, a jen když je v okně *Manažer projektu → Sw →
  Exportní soubory* (anglicky *Project manager → Sw → Export files*) zaškrtnutá volba *Assembler
  (.pub)*. Tento soubor nahrajte, až si o něj nastavení řekne.

Pokud dvě proměnné mapy ukazují na stejný vstupní nebo výstupní bit, integrace na to při startu
upozorní v logu a diagnostika je vypíše. Obvykle jde o chybu exportu (např. relé 9–12 modulu
s 12 relé dostala bajt relé 1–4). Soubor `.pub` exportujte znovu nebo ho opravte a načtěte znovu.

Když PLC dostane nový program, integrace to pozná (změní se kontrolní součet programu), počká,
až programovací nástroj skončí, a konfiguraci I/O přečte znovu. Pokud se změnila, integrace se
znovu načte. Do té doby jsou entity modulů nedostupné.

Procházení PLC a načítání mapy používají dočasný port UDP, takže se FoxTool, Mosaic i Firmware
Updater mohou k PLC připojit, i když Home Assistant běží (výhradní spojení s PLC je obsazené jen
několik minut při načítání mapy).

Diagnostický soubor stáhnete v **Nastavit → Stáhnout diagnostiku**. Obsahuje i konfiguraci, která
je právě použitá. Volba *Skrýt názvy proměnných* je zaškrtnutá, takže soubor můžete sdílet
veřejně: vlastní slova v názvech proměnných se nahradí značkami `w1`, `w2`… a názvy zobrazované
v Home Assistantu se očíslují („name 1“). Když zaškrtnutí zrušíte, zůstanou v souboru skutečné
názvy. Volba se zapamatuje.

### Přechod z verze 0.7

S konfiguračním souborem je entita určená svým modulem a kanálem, už ne názvem
proměnné. Při prvním spuštění verze 0.8 se proto entity modulů vytvoří znovu, **s novými ID
a bez historie**, a ty původní se odeberou. Automatizace, dashboardy a skripty, které je
používají, je potřeba přepsat na nové entity. Entity ostatních proměnných programu si ID
i historii ponechají.

### Přechod z verze 0.8

Konfigurační soubor má nově `version: 3`. Soubor zapsaný verzí 0.8 (`version: 1`) si integrace
při startu upraví sama. Změní se jen přejmenovaná slova; komentáře a dosud nepoužité úpravy
zůstanou a žádná entita nepřibude, nezmizí ani se nepřejmenuje:

| Verze 1 | Verze 3 |
| --- | --- |
| `own`, `inputs_outputs`, `attached`, `free` | `custom`, `io`, `linked`, `other` |
| `attach` | `find_commands` |
| `used_by`, `by` u proměnné | `channel`, `linked_by` |
| `program_name` u modulu | `var_prefix` |
| `program_name` u kanálu | `var` |
| `access: never_write` v pravidle | `access: read_only` |
| `as: switch`, `as: light` | `ha_type: switch`, `ha_type: light` |
| `as: duration`, `as: time_of_day` | `ha_type: number`, `ha_type: time` |
| `as: contact` | `device_class: opening` |
| `as:` s jakýmkoli jiným slovem (`motion`, `door`, `outlet`, `button`…) | `device_class:` se stejným slovem |

`device_class` z pravidla se nově použije i u proměnných programu, nejen u vstupů modulů:
pravidlo, které podle vzoru dělalo ze vstupů `motion` nebo `moisture`, dá tu třídu i proměnné,
která vzoru odpovídá. Počítadlo, které používá událost stisku tlačítka, se přesune z `other`
do `linked`. Verze 0.8 soubor verze 3 nepřečte: návrat k ní vyžaduje zálohu Home Assistantu
z doby před aktualizací.

## Omezení

- Jen moduly CIB; moduly na interní sběrnici CPU zahrnuté nejsou.
- Když se konfiguraci I/O z programu PLC nepodaří přečíst, integrace moduly nezná: konfigurační
  soubor nevznikne a entity mají jen proměnné programu.
- Bez mapy proměnných se do výstupů zapisuje přímo, což funguje jen tam, kde program výstup sám
  nenastavuje (viz „Ovládání výstupů“).
- Texty (`STRING`) se jen zobrazují. Strukturované proměnné entity nemají.
- Složené entity (termostat z žádané hodnoty, teploty a režimu; žaluzie ze dvou relé) zatím
  nejsou.

## Jazyky

Obrazovky nastavení, volby, upozornění a názvy diagnostických senzorů jsou anglicky, česky
a slovensky; Home Assistant použije jazyk z vašeho uživatelského profilu. Obecné názvy modulů
a kanálů („Relé 1“, „Relay 1“) se do konfiguračního souboru zapíšou jednou, v jazyce,
který má Home Assistant při prvním spuštění; pojmenování *podle modelu a kanálu* je zapíše znovu
v aktuálním jazyce.

Další podrobnosti (diagnostika, senzory s dobou čtení, testy) jsou v [anglickém README](README.md).

## Viz také

Nepoužíváte Home Assistant, nebo potřebujete libovolné proměnné PLC v MQTT u starších zařízení,
která MQTT nepodporují? [plccoms-mqtt-bridge](https://github.com/ocervinka/plccoms-mqtt-bridge)
propojí PLCComS od Teco s MQTT brokerem (openHAB, Node-RED, Home Assistant MQTT).

## Licence

[MIT](LICENSE)
