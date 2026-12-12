# Validering

Testet kode: commit `ba0e02db9e49c624dd0ed652674fe24ecec99433`, 12. desember 2026, på Stians Mac.
Commiten etter legger bare til dette dokumentet og skjermbildene.

**Ekte kjøring** betyr ferdig pilotbygg med ekte nettsted-snapshot, ekte Boxedwine, ekte Wine og Winamp 2.77 fra CD-en.
**Syntetisk** betyr oppdiktede filer uten Winamp.

## Tester

| Kjøring | Kjørt | Bestått | Feilet | Hoppet over |
| --- | --- | --- | --- | --- |
| Hele testsamlingen, med ekte pilotbygg og snapshot | 506 | 446 | 0 | 60 |
| – av dette ekte Winamp i Chromium (`test_boxedwine_pilot_browser.py`) | 18 | 18 | 0 | 0 |
| – av dette syntetisk (`test_boxedwine_pilot.py`) | 25 | 25 | 0 | 0 |

De som ble hoppet over, er ikke bestått: 59 krever PHP, og 1 krever en kopi av `bootdisk-catalog`. De gjelder
kontaktskjemaet, besøkstelleren og Catalog-kontrakten, som piloten ikke endrer.

```bash
BOOTDISK_BOXEDWINE_PILOT=dist/boxedwine-pilot python -m unittest tests.test_boxedwine_pilot_browser -v
python -m unittest tests.test_boxedwine_pilot -v
```

## Akseptanse i Chromium (ekte kjøring)

| Krav | Resultat |
| --- | --- |
| 1. Ingenting store før «Start», riktig versjon åpnes | Bestått. Før start hentes bare skript, stil og profil. |
| 2. Spill, pause, stopp, volum, tidsvisning | Bestått på maskinsignaler. **Ikke lyttet på.** |
| 3. Omstart, avslutt, dobbeltklikk, avbrutt nedlasting, ny start etter feil | Bestått. Alltid 0 eller 1 maskin. |
| 4. Manglende og feil filer, ukjent profil, tidsavbrudd, krasj | Bestått. Norsk feilmelding og «Prøv igjen». |
| 5. Tilbakeknapp, andre poster, søk, PDF og RTF | Bestått |
| 6. Forstørret, tastatur, fokus, redusert bevegelse, 320 og 375 px | Bestått |
| 7. Oppstart og minne | Målt under |
| 8. Release uten pilot, isolert kilde, reproduserbart bygg | Bestått. Motoren ble bygget på nytt fra en ren kopi av kildekoden, og Wine-filen ble lastet ned på nytt. Alle fire kjørefiler ble identiske. Samme installasjon av Emscripten ble brukt. |

Lyden tas opp ved utgangen til nettleseren. Opptaket av hele testlyden hadde ingen hull på 10 ms eller mer.
Pause og stopp ga stillhet. Laveste volum ga stillhet, og høyeste var tydelig sterkere enn utgangspunktet.

Under arbeidet ble et raskt klikk på spill-knappen noen ganger borte, fordi startkortet tonet ut over bildet.
Det er rettet. Etterpå virket 24 av 24 klikk rett etter oppstart.

## Nettlesere

| Nettleser | Resultat |
| --- | --- |
| Chromium (Playwright, uten skjerm) | Hele akseptansen |
| Firefox 162 (uten skjerm, egen tom profil) | Start, spill, pause, stopp, hurtigtast, `Esc`, forstørr, omstart og avslutt virker |
| WebKit på macOS (`WKWebView`) | Start, spill, pause, fortsett, forstørr og avslutt virker |
| Safari-appen | Ikke prøvd |
| Telefon | Ikke prøvd |

Firefox ble kjørt på den testede commiten. WebKit ble kjørt like før, uten den siste endringen i hvordan økten
venter på nedriving (`lab/boxedwine-core.js`). En ny WebKit-runde på commiten lot seg ikke gjennomføre fordi
skjermen på Macen var låst: WebKit bremser skjulte sider, og oppstarten stoppet med tidsavbrudd og «Prøv igjen».

Kontrollene i Firefox og WebKit ble kjørt med engangsskript som ikke er med i Git.

## Oppstart

Dette gjelder nedlasting og oppstart av piloten, ikke ytelsen til Winamp.

| | Kald | Varm |
| --- | --- | --- |
| Klikk på «Start» til Winamp er klart, lokal server | 7,4–7,5 s | 7,4–7,6 s |
| Samme med 50 Mbit/s og 20 ms forsinkelse | 24,0 s, der 16,3 s er nedlasting | ikke målt |

Tre kalde og tre varme starter på lokal server, én over simulert linje. Lokalt er nedlastingen så rask at
hurtiglageret ikke gir noen målbar gevinst.

- Første start henter 101 601 223 byte. Wine er 96,7 MB av dem.
- Med gzip på serveren kan motoren gå fra 3,4 til rundt 1,0 MB. Wine-filen er allerede pakket.
- Nettleserprosessen for siden brukte mellom 0,72 og 0,80 GB minne mens programmet kjørte.

## Nettverkstrafikk

Under en hel økt med start, avspilling, omstart og avslutning gikk alle forespørsler til den lokale serveren.
Kontrollen ser trafikken i nettleseren, ikke i operativsystemet.

## Lytteprøve (gjenstår)

Ingen har hørt på lyden. Slik gjør du det:

1. Åpne <http://localhost:8794/index.html?entry=kcd-16-2001--K38> på Macen, med lyden på.
2. Trykk «Start Winamp» og vent rundt ti sekunder.
3. Trykk på spill-knappen i Winamp. Du skal høre fire rolige akkorder på fire sekunder hver, 16 sekunder i alt.
4. Hør etter hakking, knitring, feil tempo eller forsinkelse når du trykker.
5. Prøv pause, stopp og volum. Trykk så «Forstørr» mens lyden spiller. Lyden skal fortsette.
6. Trykk «Avslutt» mens lyden spiller. Det skal bli stille med en gang.

Skriv ned nettleser, høyttaler eller hodetelefoner og hva du hørte.
