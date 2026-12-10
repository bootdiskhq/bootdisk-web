# Validering av v86-piloten – 10. desember 2026

Utført av Claude i et skymiljø (Ubuntu 24.04.5, x86_64) på grenen `feat/v86-poc`.
Ingen opplasting, ingen merge. Birk gjennomgår; Stian ser piloten før en eventuell merge.

## Retting etter Birks gjennomgang av `ee63ef1` (10. desember)

Birk fant to P2-feil. Begge er rettet i `101eae2`, med regresjonstester som feiler på `ee63ef1`:

| Funn | Retting | Nye tester | På `ee63ef1` | På `101eae2` |
|---|---|---|---|---|
| Avslutt under omstart kunne starte en foreldet boot (`restart` sjekket ikke generasjonen etter teardown) | `Session` kontrollerer generasjonen etter hver asynkron grense, før hver tilstandsendring og før `create`; `quit` slipper filene før nedrivingen; en sen nedriving tømmer ikke skjermen til en nyere økt | 3 i Node (`LateTeardownTests`: restart→quit, restart→quit→ny start, dobbel omstart), 2 i Chromium (`test_04b`, `test_04c`) med deterministisk holdt `destroy` | 5 feiler | 5 bestått |
| Utdata gjennom alias kunne skrive inn i snapshotet (`site.resolve()` mot `output.absolute()`) | Både SITE og output løses kanonisk (`resolve()`: lenker, `..`, macOS `/var`→`/private/var`) før overlappskontrollen; ingenting opprettes før den | Nestet output, symlink-alias, symlink-forelder, `..`, alias/`..` til selve snapshotet (6 deltester), snapshot gitt via alias, legitim separat output bygget to ganger, uvedkommende mappe ikke erstattet | 5 tester feiler (7 deltester) | alle bestått |

To av feilene på `ee63ef1` er følgefeil: det gamle bygget skrev pilotfiler inn i prøvesnapshotet via aliaset, og
de senere testene som krever et urørt snapshot feilet derfor. Kjøringen av de nye testfilene mot den gamle koden
ga 43 kjørt, 12 feilet (`tests.test_v86_pilot` + `tests.test_v86_pilot_browser`). macOS-tilfellet `/var` er
dekket som symlink-forelder; det er ikke kjørt på en Mac.

## Eksakt testet kode

| | |
|---|---|
| Kodecommit (hele testpakken) | `101eae2` (første levering: `66bcf59`) |
| Endelig head | Se PR #92. Commiten etter `101eae2` endrer bare denne filen. |
| Emulator | v86 upstream `3d290f2fcdde31e41a70374fc87fc6ba19bc6849`, npm `v86@0.5.494` |
| WASM | `v86.wasm` 1 994 187 byte, SHA-256 `89743e8a7cceb91f8a702b0bd84b975711e7feacff7803f577cde3cb4087502a` |
| BIOS / VGA-BIOS | SeaBIOS `rel-1.16.2` fra v86 `bios/` på `3d290f2` |
| Gjesteminne | 32 MiB, VGA 2 MiB, ingen ACPI, ingen snapshot/tilstandsbilde |
| Nettleser | Chromium 158.0.8127.88 (Playwright 1.63.0, headless), Linux x86_64 |
| Firefox, Safari | **Ikke kjørt** (ikke installert i miljøet; nedlasting blokkert) |

### Hvorfor npm-pakken er riktig versjon

- `libv86.js` ble bygget på nytt fra `3d290f2` her (Closure Compiler v20210601) og ble **byte-lik** med npm-filen.
- npm-registerets SLSA-proveniens for `v86@0.5.494` peker på `copy/v86`, `refs/heads/master`, commit `3d290f2`.
  Signaturen er ikke kontrollert uavhengig her (sigstore er blokkert i miljøet); kan kjøres lokalt med
  `npm audit signatures`.
- Eget bygg av `v86.wasm` (rustc 1.97.0) ble *ikke* byte-likt med npm-filen; vi bruker npm-filen og låser den.

## Testresultater

| Kjøring | Kjørt | Bestått | Feilet | Hoppet |
|---|---:|---:|---:|---:|
| Hele pakken på `101eae2` (`python -m unittest discover -s tests -v`) | 506 | 501 | 0 | 5 |
| herav `tests.test_v86_pilot` (uten nettleser) | 28 | 28 | 0 | 0 |
| herav `tests.test_v86_pilot_browser` (Chromium, ekte emulering) | 15 | 15 | 0 | 0 |
| Til sammenligning: hele pakken på `66bcf59` (første levering) | 497 | 492 | 0 | 5 |

De fem hoppene er eldre tester som ikke gjelder piloten og ikke regnes som bestått: tre `RealArchiveAcceptance`
(krever `BOOTDISK_ARCHIVE_DATA`), én som krever hentet `origin/main`, og én som krever en Catalog-checkout.
Ingen pilottest er hoppet over. Ingen tester feiler på main i dette miljøet.

### Hva Chromium-testene viser (arbeidsordrens punkt 6)

1. **Før Start:** ingen forespørsel til kjørefiler eller disk, ingen `window.V86`, ingen worker. Etter Start:
   ekte oppstart (gjesteskjermen viser «Teknisk demonstrasjon - ikke et program fra K-CD»), og ekte tastetrykk
   («hei bootdisk», Backspace) vises av gjesten med riktig antall og skannekode.
2. **Pause/Fortsett:** gjesteklokken står stille under pause og går videre etterpå. **Start på nytt:** oppstarts-
   telleren på disken er 1 (varm omstart av samme disk gir 2, kontrollert i Node), tastetrykk 0, skrevet tekst borte.
   **Avslutt:** 0 maskiner, tom skjerm, ingen worker, ingen nye forespørsler. **Tre raske Start-klikk:** én maskin,
   én nedlasting av WASM. **Avslutt under nedlasting:** WASM-svaret holdes tilbake og slippes etter Avslutt; ingen
   maskin startes.
3. **Nettverk:** bare egne statiske filer fra samme opphav, ingen WebSocket, ingen Range-forespørsler. Navigasjon
   tilbake til prøveposten stopper worker og CPU-bruk.
4. **Feil:** manglende WASM eller BIOS (404), feil diskinnhold (kontrollsum), feil størrelse (VGA-BIOS) og forfalsket
   `libv86.js` (SRI) gir hver sin norske melding, ingen maskin, og «Prøv igjen» virker uten å laste siden. Søket i
   toppen fungerer etterpå. Ukjent, ugyldig og manglende profil, `../../etc/passwd`, en copy.sh-URL som profil og
   et registeret med ekstern WASM-sti avvises før noe lastes.
5. **Kildepostreisen:** arkivsøk → ekte post (PRØVEDATA-katalog) uten profil → ingen knapp, ingen kjørefiler →
   tilbake beholder søket. En tenkt, verifisert profil (bare i testen) gir knappen. Prøvepost → spiller → tilbake
   viser prøveposten uendret.
6. **Tastatur:** tastene går bare til gjesten mens skjermen har fokus. Esc flytter fokus til Pause og slipper
   tastaturet; senere taster når ikke gjesten. Søkefeltet får sine tegn. Tab inn på skjermen gir tastaturet tilbake.
   Status har `role="status"`; VM-teksten er `aria-hidden`. 320 og 375 px: ingen sidelengs rulling, skjermen skaleres.
7. **Pakken:** testene bruker pilotbygget fra `scripts/build-v86-pilot.py`, servert av en vanlig statisk server.
   Den ordinære releasen tar ikke med piloten (filliste, verifikator og offentlige sider kontrollert).
8. **Målinger:** under.

## Målinger (Chromium, lokal server, samme maskin)

| | Kald hurtigbuffer | Varm (etter Avslutt og omlasting) |
|---|---:|---:|
| Nedlastede bytes (pilotfiler) | 2 554 586 (2,4 MB) | 0 overført (fra hurtigbuffer) |
| Nedlasting + kontroll | 57 ms | 39 ms |
| Oppstart til første gjesteskjerm | 378 ms | 245 ms |
| Klikk til «Maskinen kjører» | 907 ms | 361 ms |

Første nedlasting: `libv86.js` 360 207 + `v86.wasm` 1 994 187 + `seabios.bin` 131 072 + `vgabios.bin` 36 352 +
`bootdemo.img` 32 768 byte. Over internett blir tiden avhengig av linjen; ikke målt mot Domeneshop.

CPU-tid i hovedtråden per 3 sekunder (Chrome DevTools `TaskDuration`): kjørende ledig gjest 0,17 s, pause 0,06 s,
etter Avslutt 0,00 s. Bootdemoen venter med `HLT`, så dette sier lite om et tyngre program.

## Skjermbilder

Faktisk gjesteoppstart og kildepostreisen, tatt av testene på `66bcf59` (alle i `/mnt/project-files/v86-poc/`):

- [Prøvepost med «Prøv i nettleseren»](skjermbilder/01-provepost-desktop.png)
- [Spilleren før Start](skjermbilder/02-spiller-for-start.png)
- [Gjesten kjører og har fått tastetrykk](skjermbilder/03-gjest-kjorer-tastatur.png)
- [Pause](skjermbilder/04-pause.png)
- [Feil kontrollsum gir ærlig feil](skjermbilder/05-feil-kontrollsum.png)
- [Ekte post uten profil: ingen knapp](skjermbilder/06-ekte-post-uten-profil.png)
- [Spilleren på 320 px](skjermbilder/08-spiller-320.png)

Skjermbildene viser ny dokumentasjon fra et forsøk, ikke originale CD-bilder.

## Ikke kjørt

- Firefox og Safari.
- Reell fullskalakontroll med det eksterne snapshotet (`kcd-design-release-2026-12-06/site`): ikke tilgjengelig fra
  skymiljøet. Oppskrift med `--link-site` står i [README.md](README.md).
- Domeneshop (HTTPS, MIME, CSP i praksis): **ikke verifisert på webhotellet**.
- Fysisk mobil/nettbrett.

## Avvik fra arbeidsordren

- **Kjørefilene ligger ikke i Git.** De hentes med `scripts/fetch-v86-runtime.py` og kontrolleres mot låste
  kontrollsummer; pilotbygget tar dem med. Bootdemoens 32 KiB-image ligger i Git (egen kode, lite) sammen med kilden.
- **Ingen musefangst eller fullskjerm.** Bootdemoen trenger ikke mus; det enkleste og tryggeste var å slå mus av.
- **Bootdemoens tekst er uten «ø».** VGA-tegnsettet CP437 har ikke ø; tekstene er formulert uten.
- **`worker-src blob:` i pilotsidenes CSP.** Påvist behov: v86 lager tidtaker-workeren fra en blob-URL. Gjelder bare
  `lab/`-sidene; ingen globale headere er endret.
- **SeaBIOS-kilde for publisering:** lenket, ikke lagt ved. Må ordnes før offentlig kjøring (se lisensoversikten).
- **`scripts/verify-deployment.py`** krever nå at fire pilotfiler svarer 404 i produksjon. Ingen andre eksisterende
  skript, sider, Catalog- eller Ingest-filer er endret.
