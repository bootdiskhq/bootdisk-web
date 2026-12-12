# Profil og teknikk

Alle låste verdier ligger i [`lab/boxedwine/profiles.json`](../../lab/boxedwine/profiles.json). Her står hvor de kommer fra.

## Kilde

| | |
| --- | --- |
| CD | K-CD 16/2001, `kcd-16-2001` |
| Kildepost | `kcd-16-2001--K38`, «WinAmp 2.77» |
| Manifest | `sha256:2469ed45e79164ee5a98f3130e9eff126f207fb5b250e7375544ff6ad1a976fd` |
| Original fil | `WinAmp/winamp277_full.exe`, 1 741 654 byte, SHA-256 `ec7735d8e23375d95d1166f43e2cc542ec75590ef792ce780372b73eaa8006a7` |
| Program | `winamp.exe`, filversjon 2.7.7.0, 640 000 byte, SHA-256 `e31ec8fcf4d930083a3a66bbf98591d5ea8b52ddcae362202182461149ec834c` |

Vurderte kandidater: 2.74 (K-CD 7/2001), 2.77 (valgt) og 2.78 (K-CD 6/2002). 2.77 ble valgt fordi
posten, CD-menyen og filversjonen er enige om versjonen, og hele originalfilen er bevart.

Kuratering, identifikasjonsstatus, omtale og historikk er ikke endret. Posten har fortsatt
`runtime_verified: false` i dataene. Å endre den er en kuratorbeslutning.

## Utpakking

[`scripts/nsis145.py`](../../scripts/nsis145.py) leser filene rett ut av installasjonsprogrammet
(NSIS 1.45). Veiviseren kjøres ikke. Bare dette blir med:

- `winamp.exe` og `whatsnew.txt`
- `in_wave.dll` (WAV), `out_ds.dll` og `out_wave.dll` (lyd ut) og `vis_nsfs.dll` (følger grunnprogrammet)

AOL-tilbudet, Windows Media-pakken, AVS, MP3-avspilleren, demosporet, Winamp Agent og resten er utelatt.
Programfilene er uendret. I tillegg skriver oppskriften tre små filer:

| Fil | Hvorfor |
| --- | --- |
| `Winamp.ini` | Vindusplassering, minileseren lukket, ingen versjonssjekk, lyd via DirectSound |
| `windows/winamp.ini` | `NeedReg=0`: registreringsvinduet vises ikke. Ingen registrering er sendt eller forfalsket. |
| `winamp.m3u` | Spillelisten med testlyden. Den spiller ikke av seg selv. |

**Testlyden** er laget av Bootdisk: fire akkorder à fire sekunder, 22 050 Hz mono WAV, CC0.
Oppskriften er [`make-boxedwine-testlyd.py`](../../scripts/make-boxedwine-testlyd.py).
MP3 er ikke prøvd, og piloten lover det ikke.

## Motor og Wine

| Del | Fastlåst |
| --- | --- |
| Boxedwine | commit `067162a7582b4ceddbf4795463b4d0dcfb250598`, måltype `release`, én tråd |
| Emscripten | 5.0.7, emsdk `5ae2b4675db7bf3f066f9b2c74f6e45837e2c0dd` |
| `boxedwine.js` | 305 828 byte, `107a388af6004f9791607f40facb2c9dbd03fe5d3c5af91711d4369b934f6b70` |
| `boxedwine.wasm` | 3 113 905 byte, `4f6c40fee4587970a39e66c8741f3c429f984c716c79e763afcefc913ceed8f4` |
| Wine 11.0 med filsystem | <https://boxedwine.org/v2/59/TinyCore15Wine11.0-web.zip>, 96 712 100 byte, `eebff2c16a56800d8f7377055fb36860ca0ee5bfb942023c122c9fe66aeea7c1` |

Motoren er bygget to ganger fra to ulike mapper med identisk resultat. Wine-filsystemet er ferdigbygd av
Boxedwine-prosjektet; vi har ikke bygget det selv.

## Krav til webserveren

| Krav | Trengs? |
| --- | --- |
| HTTPS | Ja, eller `localhost`. Kontrollsummene beregnes med Web Crypto. |
| MIME | `text/html`, `text/css`, `text/javascript` for siden. WASM hentes som vanlige byte, så `application/wasm` er ryddig, men ikke nødvendig. |
| Range-forespørsler | Nei |
| Tråder, SharedArrayBuffer, COOP/COEP | Nei. Det var grunnen til å velge varianten med én tråd. |
| Endrede headere i produksjon | Nei |
| Domeneshop | **Ikke testet** |

## Økt

`klar → laster → starter → kjører → avsluttet | lukket | feil`, med høyst én maskin.

Hver operasjon har et generasjonsnummer som kontrolleres etter hver asynkrone grense, og alle som river ned en
maskin, venter på samme nedriving. En nedlasting eller oppstart som kommer for sent, rydder etter seg og starter ingenting.

- **Start på nytt** lager en ny maskin fra de samme, uendrede filene i minnet.
- **Avslutt**, lukking inne i Winamp, navigasjon og feil fjerner rammen. Da forsvinner prosessorbruk, lyd, tidtakere og lyttere.
- **Forstørr** endrer bare CSS. Maskinen starter ikke på nytt.
- Det finnes ingen «Pause» for emulatoren. Pause er knappen i Winamp.
- Ingenting lagres: ikke innstillinger, filer eller plassering.

## Avgrensning

- Motoren kjører i en `iframe` med bare `allow-scripts`: eget, tomt opphav uten tilgang til siden, informasjonskapsler eller lagring.
- Rammen har `connect-src 'none'`. Siden henter og kontrollerer filene og sender dem inn. Boxedwines nettverk er slått av.
- Startprofilen gjelder bare når post-ID, manifest og installasjonsfil stemmer. Fra nettadressen leses bare post-ID.
- Tastatur og mus går til Winamp bare når bildet har fokus. `Esc` går alltid tilbake til siden og når aldri Winamp.

**Grensene for dette:** Sandkassen er nettleserens, ikke en egen maskin. Rammen kan dele prosess med siden, og et
program som låser seg, kan gjøre fanen treg. Før mange får kjøre programmer offentlig, bør motoren ligge på et eget
domene uten innhold fra Bootdisk, med egne headere. Wine og Boxedwine bør da følges opp for sikkerhetsfeil.
