# Registro delle versioni

## 1.9.5
- Card, intestazione: i dati (umidità, vento, raffiche, pressione, nuvolosità, pioggia) ora si leggono anche con nebbia, neve e cielo nuvoloso. Pillole scure semitrasparenti, ombra del testo più marcata e sfondi chiari un po' più scuri.

## 1.9.4
- Card, intestazione animata: nuvole che scorrono lentamente sullo sfondo con cielo nuvoloso, poco nuvoloso, pioggia, neve, temporali, nebbia e vento (più scure quando piove); alone luminoso che pulsa con il sole.
- Card: le nuvole dell'icona ora ondeggiano davvero (prima l'animazione le spostava fuori posizione e restavano quasi ferme).

## 1.9.3
- Radar: nuova fonte **RainViewer**, ora predefinita (ultime 2 ore, un fotogramma ogni 10 minuti). La Protezione Civile resta disponibile dall'editor in "Fonte radar" oppure con `radar_source: dpc`.
- Radar: nuova mappa di base **Terreno** (immagine satellitare Esri scurita, con rilievi, laghi, confini e nomi delle località). Si sceglie in "Mappa di base" oppure con `radar_map: terrain`.
- Card, "Prossimi giorni": probabilità e millimetri di pioggia ora su una riga sotto il giorno, leggibili per intero sul PC (prima venivano troncati) e visibili anche sul telefono (prima erano nascosti).
- Radar: corretta la visualizzazione della pioggia. Le immagini della Protezione Civile contengono il valore dell'intensità codificato nel canale rosso, non i colori: la card le sovrapponeva così com'erano e si vedevano solo i temporali più forti. Ora la card colora ogni immagine con la scala della legenda, quindi si vede anche la pioggia debole e moderata.

## 1.9.2
- Tolto l'avviso di Home Assistant sulla costante deprecata `CONCENTRATION_MICROGRAMS_PER_CUBIC_METER` (sarà rimossa in HA 2027.8): ora si usa `UnitOfDensity`, con compatibilità per le versioni precedenti.

## 1.9.1
- Card, sul telefono: in "Prossimi giorni" la temperatura minima non finisce più sopra la barra (le colonne scalavano quando la pioggia era nascosta).
- Card: barre delle temperature allineate tra i giorni; il grafico del dettaglio del giorno si adatta alla larghezza dello schermo.
- Card, su touch: il giorno toccato non resta evidenziato dopo la chiusura del dettaglio.

## 1.9.0
- Nuovi sensori: **Indice UV** (con massimo di oggi e domani), **Zero termico**, **Quota neve (stima)**, **Pollini** (livello complessivo) e pollini di graminacee, betulla, ontano, olivo, artemisia, ambrosia.
- Entità `weather`: indice UV attuale e nelle previsioni orarie e giornaliere; attributi `zero_termico`, `quota_neve`, `uv_max_oggi`.
- Card: **dettaglio del giorno** (tocca un giorno nei "Prossimi giorni" per il grafico a fasce di 3 ore con vento e UV).
- Card: nuova sezione **Vento, UV e zero termico** con bussola del vento (scala Beaufort), indice UV con fascia di rischio, zero termico e quota neve.
- Card: **pollini** nella sezione Qualità dell'aria.
- Card: **sfondo animato** nell'intestazione (pioggia, neve, nebbia, lampi, vento, stelle), disattivabile con `animated: false`.
- Attribuzione dei dati con la dicitura richiesta da Arpa Piemonte ("Fonte: Arpa Piemonte - www.arpa.piemonte.it").
- Corretto: le temperature appena sotto zero non compaiono più come "-0°".

## 1.8.0
- Card: **grafico delle prossime ore** con la linea della temperatura (colorata in base ai gradi), le barre della pioggia in mm (o la probabilità, più chiara) e il cambio di giorno a mezzanotte. Si può tornare alla vista classica con `hourly_chart: false` o dall'editor visuale.
- README: anteprime della card e note legali.

## 1.7.0
- Nuovo sensore **Previsione domani**: descrizione in italiano della giornata di domani (cielo per fasce orarie, pioggia/neve, temporali, temperature, gelate, vento, allerta ARPA).
- Card: nuova sezione **Previsione per domani**.

## 1.6.0
- **Allerte meteo ARPA Piemonte** dal bollettino ufficiale CAP-XML: allerta complessiva, oggi, domani e pericolo in corso sul comune; zona trovata in automatico o scelta nelle opzioni.
- **Pioggia in arrivo** (previsione a 15 minuti): sensore binario, minuti alla pioggia, mm nella prossima ora.
- **Qualità dell'aria** (CAMS Copernicus): indice europeo, giudizio, PM10, PM2.5, ozono, NO₂.
- Card: sezioni Allerta, Pioggia in arrivo, Qualità dell'aria.
- Blueprint per notifiche su allerta e pioggia in arrivo.

## 1.5.0
- Card: ordine delle sezioni configurabile e sezioni apribili/chiudibili a tendina (stato ricordato nel browser).

## 1.4.0
- Radar: mappa di base di Home Assistant (proxy `map_tiles`, HA 2026.9+), con Esri come alternativa.
- Card: previsioni in alto, misure ARPA in fondo.

## 1.3.x
- Card: radar animato della Protezione Civile (Radar-DPC).

## 1.2.0
- Configurazione per **tutto il Piemonte**: ricerca del comune per nome o punto sulla mappa, più località, quota reale del comune per le previsioni.

## 1.1.0
- Card Lovelace inclusa (registrata in automatico), icona e logo.

## 1.0.0
- Prima versione: stazioni ARPA Piemonte e previsioni Open-Meteo ICON-2I.
