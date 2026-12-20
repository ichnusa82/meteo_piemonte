# Meteo Piemonte

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![GitHub release](https://img.shields.io/github/v/release/ichnusa82/meteo_piemonte)](https://github.com/ichnusa82/meteo_piemonte/releases)
[![Validate](https://github.com/ichnusa82/meteo_piemonte/actions/workflows/validate.yml/badge.svg)](https://github.com/ichnusa82/meteo_piemonte/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

<img src="custom_components/meteo_piemonte/brand/icon.png" width="96" align="right" alt="Meteo Piemonte">

**Il meteo del Piemonte in Home Assistant, con i dati ufficiali.**
Misure reali delle stazioni **Arpa Piemonte**, previsioni del modello italiano **ICON-2I**, **allerte meteo ARPA**, **pioggia in arrivo**, **qualità dell'aria e pollini**, **indice UV**, **zero termico** e **radar animato** (RainViewer o Protezione Civile), tutto in un'unica integrazione con la sua card.

Funziona in tutti i comuni del Piemonte. Non serve nessuna chiave API.

## Anteprima

<p align="center">
  <img src="assets/card.png" width="380" alt="Card Meteo Piemonte - tema chiaro, pioggia e allerta gialla">
  &nbsp;
  <img src="assets/card-scura.png" width="380" alt="Card Meteo Piemonte - tema scuro, cielo sereno">
</p>

<p align="center">
  <img src="assets/card-radar.png" width="380" alt="Radar RainViewer su mappa terreno, intestazione animata - tema chiaro">
  &nbsp;
  <img src="assets/card-radar-scura.png" width="380" alt="Radar RainViewer su mappa terreno - tema scuro">
</p>

## Cosa fa

| | |
|---|---|
| 🌡️ **Stazioni ARPA** | temperatura, umidità, pioggia caduta, vento, neve e livello dei torrenti misurati dalla stazione più vicina |
| 📅 **Previsioni** | oggi, prossime ore (con grafico) e 7 giorni con ICON-2I di ItaliaMeteo-ARPAE (griglia 2 km); tocca un giorno per vederne l'andamento |
| 📝 **Previsione per domani** | un testo in italiano che descrive la giornata di domani, utile anche per le notifiche |
| ⚠️ **Allerte meteo** | il bollettino ufficiale di allerta di Arpa Piemonte per la tua zona, con i fenomeni previsti |
| 🌧️ **Pioggia in arrivo** | avviso e minuti mancanti alla pioggia, con la previsione a 15 minuti |
| 🍃 **Qualità dell'aria** | indice europeo, PM10, PM2.5 e ozono (CAMS Copernicus) |
| 🌼 **Pollini** | graminacee, betulla, ontano, olivo, artemisia e ambrosia, con livello da assenti a molto alti |
| 🌬️ **Vento e UV** | bussola del vento con scala Beaufort, indice UV con fascia di rischio |
| 🏔️ **Zero termico e quota neve** | quota dello zero termico e stima della quota neve, utili per valli e montagna |
| 📡 **Radar** | radar animato centrato sulla tua località: RainViewer oppure Protezione Civile, su mappa di HA, grigio scuro o terreno |
| 🃏 **Card inclusa** | card pronta con editor visuale, sezioni da riordinare e chiudere a tendina, sfondo animato (nuvole in movimento, pioggia, neve, nebbia, temporale, sole, stelle), tema chiaro e scuro |
| 🔔 **Blueprint** | notifiche pronte per allerta meteo e pioggia in arrivo |

## Installazione

### Con HACS (consigliato)

[![Apri HACS e aggiungi il repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ichnusa82&repository=meteo_piemonte&category=integration)

1. In HACS apri il menu ⋮ → *Repository personalizzati*, incolla `https://github.com/ichnusa82/meteo_piemonte` e scegli il tipo *Integrazione*.
2. Cerca **Meteo Piemonte** in HACS e installala.
3. Riavvia Home Assistant.

### Manuale

1. Scarica `meteo_piemonte.zip` dall'[ultima release](https://github.com/ichnusa82/meteo_piemonte/releases/latest) e scompattalo in `/config/custom_components/meteo_piemonte/`.
2. Riavvia Home Assistant.

## Configurazione

[![Aggiungi l'integrazione](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=meteo_piemonte)

1. *Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Meteo Piemonte*.
2. Scegli la località:
   - **cerca il comune per nome**: comuni e frazioni di tutto il Piemonte;
   - oppure **scegli un punto sulla mappa** (di default la posizione di casa).
3. Scegli la stazione ARPA principale e quella per il vento. Sono ordinate per distanza, con quota e dislivello rispetto al comune.

Puoi aggiungere l'integrazione **più volte**, una per ogni località (casa, seconda casa, montagna…). Con la ricerca per nome le previsioni usano anche la **quota reale del comune**, per temperature più precise in valle e in montagna.

Stazione, modello, zona di allerta e intervalli si cambiano da **Configura** sull'integrazione.

## La card

La card `custom:meteo-piemonte-card` si registra da sola: non serve aggiungere risorse. Dopo il riavvio la trovi in *Aggiungi card → Meteo Piemonte*, con editor visuale.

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
  - daily              # prossimi giorni (tocca un giorno per il dettaglio)
  - wind               # vento, UV e zero termico
  - radar              # radar precipitazioni
  - air                # qualità dell'aria
  - station            # misure stazione ARPA
collapsed:             # sezioni chiuse a tendina all'apertura (opzionale)
  - station
hours: 24
hourly_chart: true     # grafico temperatura e pioggia nelle prossime ore
animated: true         # icone e sfondo animati
```

- **Ordine**: nell'editor visuale trascini le sezioni nella lista "Sezioni e ordine"; se ne togli una non viene mostrata.
- **Dettaglio del giorno**: in "Prossimi giorni" tocca un giorno per aprire il grafico a fasce di 3 ore, con vento massimo, raffiche e UV; toccalo di nuovo per chiuderlo.
- **Sfondo animato**: nuvole che scorrono, pioggia, neve, nebbia, lampi, vento, alone del sole o stelle nell'intestazione, secondo il tempo attuale. Si spegne con `animated: false` e rispetta l'impostazione "riduci animazioni" del dispositivo.
- **Grafico prossime ore**: linea della temperatura e barre della pioggia, che scorrono insieme alle icone. Con `hourly_chart: false` torni alla vista classica.
- **Tendine**: tocca il titolo di una sezione per chiuderla o riaprirla. La card ricorda la scelta in quel browser.
- Toccando un riquadro della stazione si apre il dettaglio del sensore.

> Se avevi già scelto le sezioni nell'editor, le nuove (ad esempio **Vento, UV e zero termico**) non compaiono da sole: aggiungile dalla lista "Sezioni e ordine".

### Radar

Radar animato con play/pausa, barra per scorrere i fotogrammi e collegamento al sito della fonte. Le fonti sono due e si scelgono nell'editor in **"Fonte radar"**:

- **RainViewer** (predefinita): ultime 2 ore, un fotogramma ogni 10 minuti. Uso gratuito solo personale; zoom massimo 7, quindi a zoom più alti l'immagine è un po' sfumata.
- **Protezione Civile** (Radar-DPC): un fotogramma ogni 5 minuti, dati con circa 10–15 minuti di ritardo. Prodotti SRI (intensità della pioggia al suolo) o VMI (riflettività massima).

```yaml
radar_source: rainviewer   # rainviewer · dpc
radar_product: SRI         # solo dpc: SRI = intensità pioggia al suolo · VMI = riflettività massima
radar_zoom: 8              # 7–10
radar_frames: 12           # fotogrammi (RainViewer 10 min, Protezione Civile 5 min)
radar_height: 240          # px
radar_map: auto            # auto = mappa di Home Assistant · terrain = terreno · esri = grigio scuro
```

**Mappa di base**: con `auto` e Home Assistant 2026.9 o più recente è la mappa di HA, altrimenti la mappa Esri grigio scuro. Con `terrain` è l'immagine satellitare scurita, con rilievi, laghi, confini e nomi delle località.

## Entità create

| Entità | Fonte |
|---|---|
| `weather.<nome>`: condizioni attuali, previsioni orarie e giornaliere (7 gg) | Open-Meteo, con misure ARPA se recenti |
| Temperatura, umidità, pioggia 1 h / 24 h (3/6/12 h disattivati di default) | ARPA, stazione principale |
| Livello idrometrico, altezza neve (se la stazione li misura) | ARPA, stazione principale |
| Vento, raffica, direzione | ARPA, stazione vento |
| Temperatura max/min, pioggia e probabilità di pioggia di oggi e domani | Open-Meteo |
| Previsione domani (testo) | Open-Meteo ICON-2I |
| Allerta meteo, Allerta oggi, Allerta domani, Pericolo in corso | Bollettino di allerta Arpa Piemonte |
| Pioggia in arrivo (binario), Minuti alla pioggia, Pioggia prevista prossima ora | Open-Meteo 15 minuti (ICON-D2, AROME) |
| Indice e categoria qualità dell'aria, PM10, PM2.5, Ozono, NO₂ (disattivato) | CAMS Copernicus |
| Pollini (livello complessivo) e pollini di graminacee, betulla, ontano, olivo, artemisia, ambrosia (granuli/m³) | CAMS Copernicus |
| Indice UV (con massimo di oggi e domani) | Open-Meteo |
| Zero termico e Quota neve (stima) | Open-Meteo |

Ogni sensore ARPA ha gli attributi `stazione`, `codice_stazione`, `quota_m`, `distanza_km` e `ora_misura`.

L'entità `weather` espone anche `uv_index` e gli attributi `zero_termico`, `quota_neve` e `uv_max_oggi`; le previsioni orarie e giornaliere includono l'indice UV.

### Pollini, UV e quota neve

- **Pollini**: concentrazioni previste da CAMS, disponibili solo nella stagione dei pollini (fuori stagione risultano assenti). I livelli (assenti, bassi, moderati, alti, molto alti) usano soglie indicative per ciascun tipo.
- **Indice UV**: fasce OMS: basso (0–2), moderato (3–5), alto (6–7), molto alto (8–10), estremo (11+).
- **Quota neve**: è una **stima**, calcolata come zero termico meno circa 300 m. La quota reale dipende dall'intensità delle precipitazioni e dall'aria nei bassi strati.

### Allerte meteo

Arrivano dal **bollettino di allerta meteoidrologica** ufficiale (Centro Funzionale di Arpa Piemonte), emesso ogni giorno entro le 13. Il livello è `verde`, `gialla`, `arancione` o `rossa`; negli attributi ci sono i fenomeni di oggi e domani (idrogeologico, idraulico, temporali, neve, valanghe), gli effetti attesi e il link al bollettino.

La **zona di allerta** (Piem-A … Piem-M) viene trovata in automatico; si può cambiare a mano in *Configura*.

### Previsione per domani

Il sensore `Previsione domani` descrive la giornata: cielo nelle varie fasce, pioggia o neve (quando e quanta), temporali, temperature e variazione rispetto a oggi, gelate, vento e l'eventuale allerta. Lo stato è una sintesi breve; il testo completo è nell'attributo `testo`.

Esempio per una notifica serale (sostituisci il nome con quello del tuo sensore):

```yaml
message: "Domani: {{ state_attr('sensor.NOME_previsione_domani', 'testo') }}"
```

## Notifiche (blueprint)

Due blueprint pronti, da importare con un clic:

- **Allerta meteo**: esegue le tue azioni (Telegram, notifica app…) quando cambia l'allerta, da un livello minimo che scegli tu.
  [![Importa blueprint allerta](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fichnusa82%2Fmeteo_piemonte%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmeteo_piemonte%2Fallerta_meteo.yaml)
- **Pioggia in arrivo**: avvisa quando sta per piovere, con un intervallo minimo tra due avvisi.
  [![Importa blueprint pioggia](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fichnusa82%2Fmeteo_piemonte%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmeteo_piemonte%2Fpioggia_in_arrivo.yaml)

## Da sapere

**Ritardo dei dati ARPA.** Le stazioni pubblicano dati orari con circa 3–4 ore di ritardo. Per questo le condizioni attuali dell'entità `weather` vengono da Open-Meteo (aggiornato ogni 15 minuti) e i valori ARPA le sostituiscono solo se la misura ha meno di 90 minuti. Per pioggia caduta, livello dei torrenti e storico i sensori ARPA restano il dato più affidabile.

**Tipi di stazione.** Il codice tra parentesi quadre nel menu indica i sensori presenti: `T` termometro · `H` igrometro · `P` pluviometro · `V` anemometro · `N` nivometro · `I` idrometro.

**Card non aggiornata** dopo un aggiornamento? Svuota la cache del browser o dell'app.

## Requisiti

- Home Assistant **2025.1** o successivo (icona nell'elenco integrazioni da 2026.3, mappa di base del radar da 2026.9).
- Accesso a internet da Home Assistant: le fonti sono servizi pubblici gratuiti.

## Fonti dati

- Fonte: Arpa Piemonte - [www.arpa.piemonte.it](https://www.arpa.piemonte.it): stazioni e bollettino di allerta (CC BY 4.0, [note legali](https://www.arpa.piemonte.it/note-legali))
- [Open-Meteo](https://open-meteo.com) (CC BY 4.0, uso non commerciale gratuito) con il modello ICON-2I di ItaliaMeteo-ARPAE
- CAMS European Air Quality Forecast (Copernicus): qualità dell'aria e pollini
- Radar: [RainViewer](https://www.rainviewer.com) (uso personale) oppure Radar-DPC, Dipartimento della Protezione Civile ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.it))
- Mappa: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors tramite Home Assistant, Esri Dark Gray Canvas oppure Esri World Imagery (© Esri, Maxar, Earthstar Geographics)

## Note legali

Questa integrazione **non è ufficiale**: non è realizzata, approvata o sostenuta da Arpa Piemonte, ItaliaMeteo-ARPAE, Open-Meteo, Copernicus, RainViewer, Esri o dal Dipartimento della Protezione Civile.

Fonte: Arpa Piemonte - [www.arpa.piemonte.it](https://www.arpa.piemonte.it) (licenza [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.it)). I dati delle stazioni sono mostrati come pubblicati da ARPA. L'integrazione li **elabora**: li unisce alle previsioni del modello, ne ricava le condizioni attuali e i testi descrittivi, e indica il livello di allerta più alto della zona. Queste elaborazioni sono dell'autore, non di ARPA.

Le informazioni di allerta sono una sintesi a scopo informativo. **Fa fede solo il bollettino ufficiale** di Arpa Piemonte, raggiungibile dal link presente nella card e negli attributi del sensore, e per le decisioni contano le indicazioni della Protezione Civile e del proprio Comune.

Pollini, quota neve e indice UV sono previsioni di modello con valori indicativi: non sostituiscono i bollettini ufficiali né il parere del medico.

I dati sono forniti "così come sono", senza garanzia di completezza, esattezza o continuità del servizio.

## Licenza

Codice rilasciato con licenza [MIT](LICENSE). I dati restano dei rispettivi fornitori, con le loro licenze.
