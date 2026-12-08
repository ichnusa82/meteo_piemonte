# Meteo Piemonte

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![GitHub release](https://img.shields.io/github/v/release/ichnusa82/meteo_piemonte)](https://github.com/ichnusa82/meteo_piemonte/releases)
[![Validate](https://github.com/ichnusa82/meteo_piemonte/actions/workflows/validate.yml/badge.svg)](https://github.com/ichnusa82/meteo_piemonte/actions/workflows/validate.yml)

<img src="custom_components/meteo_piemonte/brand/icon.png" width="96" align="right" alt="Meteo Piemonte">

Integrazione custom per Home Assistant che unisce:

- **Misure reali delle stazioni Arpa Piemonte** (API realtime ufficiale `utility.arpa.piemonte.it/api_realtime`): temperatura, umidità, pioggia cumulata 1/3/6/12/24 h, vento e raffica, neve, livello idrometrico.
- **Previsioni Open-Meteo** con il modello italiano **ICON-2I di ItaliaMeteo-ARPAE** (griglia 2 km, 3 giorni). I giorni dal 4° al 7° vengono completati con `best_match`.

Non serve nessuna chiave API.

## Installazione

### Con HACS (consigliato)

[![Apri HACS e aggiungi il repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ichnusa82&repository=meteo_piemonte&category=integration)

1. In HACS apri il menu ⋮ → *Repository personalizzati*, incolla `https://github.com/ichnusa82/meteo_piemonte` e scegli il tipo *Integrazione*.
2. Cerca **Meteo Piemonte** in HACS e installala.
3. Riavvia Home Assistant.

### Manuale

1. Scarica `meteo_piemonte.zip` dall'[ultima release](https://github.com/ichnusa82/meteo_piemonte/releases/latest) e scompattalo in `/config/custom_components/meteo_piemonte/`.
2. Riavvia Home Assistant.

### Configurazione

1. *Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Meteo Piemonte*.
2. Scegli la località in uno di questi due modi:
   - **Cerca il comune per nome**: comuni e frazioni di tutto il Piemonte (es. "Castagnole" → Castagnole delle Lanze, Castagnole Piemonte, Castagnole Monferrato…);
   - **Scegli un punto sulla mappa**: di default è la posizione di casa.
3. Scegli la stazione ARPA principale e quella per il vento. Sono ordinate per distanza e mostrano la quota e il dislivello rispetto al comune, utile in montagna.

Funziona in **tutto il Piemonte**: le stazioni ARPA coprono la regione con una stazione entro pochi km quasi ovunque. Le località a più di 25 km dalla stazione più vicina, cioè fuori regione, vengono rifiutate.
Puoi aggiungere l'integrazione **più volte**, una per ogni località (casa, seconda casa, montagna…). Ogni località ha il suo dispositivo e le sue entità.

Con la ricerca per nome le previsioni usano anche la **quota reale del comune**, per temperature più precise nelle valli e in montagna.

Stazione, modello e intervalli si cambiano da **Configura** sull'integrazione.

## Entità create

| Entità | Fonte |
|---|---|
| `weather.<nome>`: condizioni attuali e previsioni giornaliere (7 gg) e orarie | Open-Meteo, con misure ARPA se recenti |
| Temperatura, umidità, pioggia 1h/24h stazione (3h/6h/12h disattivati di default) | ARPA, stazione principale |
| Livello idrometrico / altezza neve, se la stazione li misura | ARPA, stazione principale |
| Vento, raffica, direzione (attributo `cardinale`) | ARPA, stazione vento |
| Ultimo dato ARPA (diagnostica) | ARPA |
| Temp. max/min, pioggia prevista e probabilità pioggia di oggi e domani | Open-Meteo |

Ogni sensore ARPA ha gli attributi `stazione`, `codice_stazione`, `quota_m`, `distanza_km` e `ora_misura`.

## Allerte meteo ARPA Piemonte

Dal **bollettino di allerta meteoidrologica** ufficiale (Centro Funzionale di Arpa Piemonte, formato CAP-XML, emesso ogni giorno entro le 13 e aggiornato in caso di allerta arancione o rossa):

| Entità | Contenuto |
|---|---|
| `Allerta meteo` | livello complessivo per la tua zona: `verde`, `gialla`, `arancione`, `rossa`. Negli attributi ci sono i fenomeni (idrogeologico, idraulico, temporali, neve, valanghe) per oggi e domani, gli effetti attesi e il link |
| `Allerta oggi` / `Allerta domani` | il livello più alto del giorno |
| `Pericolo in corso` | pericolo osservato sul comune, quando pluviometri o idrometri ARPA superano le soglie |

La **zona di allerta** (Piem-A … Piem-M) viene trovata in automatico dal comune della stazione principale. Si può anche scegliere a mano in *Configura*.

## Previsione per domani (testo)

Il sensore `Previsione domani` descrive in italiano la giornata di domani per la tua località. Il testo è composto dai dati orari del modello (ICON-2I):

- cielo nella notte, al mattino, nel pomeriggio e in serata (le fasce uguali vengono unite);
- pioggia o neve: quando, quanta e con che intensità, ed eventuali temporali;
- temperature minima e massima, con la variazione rispetto a oggi; gelate;
- vento e raffiche; l'eventuale allerta ARPA di domani.

Lo stato è una sintesi breve (es. *"Cielo coperto, pioggia nel pomeriggio, 2/9 °C"*). Il testo completo è nell'attributo `testo`, insieme a `minima`, `massima`, `pioggia_mm` e al dettaglio per `fasce`. Va bene anche per una notifica serale:

```yaml
message: "Domani: {{ state_attr('sensor.santena_previsione_domani', 'testo') }}"
```

## Pioggia in arrivo

Dalla previsione a 15 minuti di Open-Meteo (modelli ICON-D2 e AROME):

- `Pioggia in arrivo` (sensore binario): acceso se pioggia o neve sono previste entro 60 minuti;
- `Minuti alla pioggia` e `Pioggia prevista prossima ora` (mm).

## Qualità dell'aria

Dalla previsione europea **CAMS (Copernicus)** via Open-Meteo, griglia di circa 11 km:

- `Indice qualità dell'aria` (indice europeo) e `Qualità dell'aria` (buona, discreta, moderata, scadente, molto scadente, pessima), con il massimo previsto oggi e domani;
- `PM10`, `PM2.5`, `Ozono` e `Biossido di azoto` (quest'ultimo disattivato di default).

## Notifiche (blueprint)

Nella cartella `blueprints/automation/meteo_piemonte/` ci sono due blueprint da importare in HA:

- **allerta_meteo.yaml**: esegue le tue azioni (Telegram, notifica app…) quando cambia l'allerta, da un livello minimo che scegli tu;
- **pioggia_in_arrivo.yaml**: avvisa quando arriva la pioggia, con un intervallo minimo tra due avvisi.

Importali con un clic:

- Allerta meteo: [![Importa blueprint allerta](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fichnusa82%2Fmeteo_piemonte%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmeteo_piemonte%2Fallerta_meteo.yaml)
- Pioggia in arrivo: [![Importa blueprint pioggia](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fichnusa82%2Fmeteo_piemonte%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmeteo_piemonte%2Fpioggia_in_arrivo.yaml)

Oppure copia la cartella in `/config/blueprints/automation/` e vai in *Impostazioni → Automazioni → Blueprint*.

## Card inclusa

L'integrazione registra in automatico la card `custom:meteo-piemonte-card`: non serve aggiungere risorse in Lovelace. Dopo il riavvio la trovi in *Aggiungi card → Meteo Piemonte*, con editor visuale.

```yaml
type: custom:meteo-piemonte-card
entity: weather.meteo_piemonte
name: Santena          # opzionale
sections:              # ordine delle sezioni; togli una voce per nasconderla
  - current            # meteo attuale
  - alert              # allerta meteo ARPA
  - nowcast            # pioggia in arrivo
  - tomorrow           # previsione per domani (testo)
  - hourly             # prossime ore
  - daily              # prossimi giorni
  - radar
  - air                # qualità dell'aria
  - station            # misure stazione ARPA
collapsed:             # sezioni chiuse a tendina all'apertura (opzionale)
  - station
hours: 24
animated: true         # icone animate
```

**Ordine delle sezioni**: nell'editor visuale trascini le sezioni nella lista "Sezioni e ordine". Se ne togli una, non viene mostrata.

**Tendine**: tocca il titolo di una sezione (tutte tranne il meteo attuale) per chiuderla o riaprirla. La card si ricorda la scelta in quel browser. Con `collapsed` scegli quali sezioni partono chiuse. Se il radar è chiuso, l'animazione si ferma e non scarica immagini.

Le vecchie opzioni `show_hourly`, `show_daily`, `show_radar` e `show_station` funzionano ancora.

### Radar

La card include il **radar meteo nazionale della Protezione Civile** (Radar-DPC), centrato sulla località e animato (ultima ora, un fotogramma ogni 5 minuti, aggiornato da solo). Ci sono play/pausa, la barra del tempo e il collegamento alla web app ufficiale.

```yaml
radar_product: SRI     # SRI = intensità pioggia al suolo (mm/h) · VMI = riflettività massima
radar_zoom: 8          # 7–10
radar_frames: 12       # fotogrammi da 5 minuti (12 = ultima ora)
radar_height: 240      # px
radar_map: auto        # auto = mappa di Home Assistant (OSM, nomi in italiano), se manca Esri · esri
```

Con **Home Assistant 2026.9 o più recente** la mappa sotto il radar è la stessa di HA: OpenStreetMap passata attraverso il proxy integrato `map_tiles`, con nomi localizzati, scurita come la mappa di HA. Con versioni più vecchie, o con `radar_map: esri`, viene usata la mappa Esri grigio scuro.

I dati radar arrivano con circa 10–15 minuti di ritardo e sono pubblicati fino allo zoom 7: agli zoom maggiori l'immagine viene ingrandita.
Fonti: Radar-DPC – Dipartimento della Protezione Civile ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.it)); mappa © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors tramite Home Assistant, oppure Esri Dark Gray Canvas (© Esri, HERE, Garmin).

La card trova da sola i sensori ARPA dello stesso dispositivo. Toccando un riquadro si apre il dettaglio del sensore.
Se cambia versione e la card non si aggiorna, svuota la cache del browser o dell'app.

## Icona

L'icona e il logo sono in `custom_components/meteo_piemonte/brand/` e compaiono da **Home Assistant 2026.3** in poi.

## Nota sul ritardo dei dati ARPA

Le stazioni ARPA pubblicano dati **orari, con circa 3–4 ore di ritardo**. Per questo:

- le condizioni attuali dell'entità `weather` arrivano da Open-Meteo, che si aggiorna ogni 15 minuti;
- i valori ARPA sostituiscono quelli del modello **solo se la misura ha meno di 90 minuti**;
- i sensori ARPA mostrano sempre l'ultima misura disponibile e la sua ora in `ora_misura`.

Per pioggia caduta, livello del torrente e storico, i sensori ARPA sono il dato più affidabile. Per le automazioni "adesso" (ad esempio la temperatura esterna attuale) conviene usare `weather`.

## Tipi di stazione ARPA

Il codice tra parentesi quadre nel menu indica i sensori presenti:
`T` termometro · `H` igrometro · `P` pluviometro · `V` anemometro · `N` nivometro · `I` idrometro.

## Esempio: previsioni in un template

```yaml
action: weather.get_forecasts
target:
  entity_id: weather.meteo_piemonte
data:
  type: daily
response_variable: previsioni
```

Fonti dati: Arpa Piemonte – stazioni e bollettino di allerta ([note legali](https://www.arpa.piemonte.it/note-legali)), [Open-Meteo](https://open-meteo.com) (CC BY 4.0, uso non commerciale gratuito), ItaliaMeteo-ARPAE (ICON-2I), CAMS European Air Quality Forecast (Copernicus), Radar-DPC (CC BY-SA 4.0).

## Requisiti

- Home Assistant **2025.1** o successivo. Mappa di base del radar da HA: **2026.9+**. Icona nell'elenco integrazioni: **2026.3+**.
- Accesso a internet da Home Assistant: le fonti sono servizi pubblici, nessuna chiave API.

## Licenza

Codice rilasciato con licenza [MIT](LICENSE). I dati restano dei rispettivi fornitori, con le loro licenze (vedi *Fonti dati*).
