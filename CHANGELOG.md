# Registro delle versioni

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
