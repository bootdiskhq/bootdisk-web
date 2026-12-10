# v86-pilot: lokal forhåndsvisning

Forsøk etter [arbeidsordren](../claude-v86-poc-work-order.md). Ikke publisert og ikke godkjent for publisering.
Resultater: [validation.md](validation.md). Beslutning og neste steg: [beslutningsnotat.md](beslutningsnotat.md).
Profilkontrakten: [profilkontrakt.md](profilkontrakt.md). Lisenser: [../../lab/v86/lisenser/LISENSER.md](../../lab/v86/lisenser/LISENSER.md).

## Hva som finnes

| Fil | Rolle |
|---|---|
| `lab/v86.html`, `lab/v86-player.js`, `lab/v86.css` | Spilleren i Bootdisk-designet: Start, Pause/Fortsett, Start på nytt, Avslutt |
| `lab/v86-core.js` | Ren logikk: profiler, stier, kontrollsummer, øktregler (prøves også i Node) |
| `lab/provepost.html` | Oppdiktet kildepost merket PRØVEDATA, med «Prøv i nettleseren» |
| `lab/v86-entry-link.js` | Legges inn på ekte detaljsider bare i pilotbygget; viser en knapp kun ved eksplisitt profil |
| `lab/v86/profiles.json` | Pilotens startprofiler og låste kjørefiler (SHA-256, størrelse, kilde, lisens) |
| `lab/v86/demo/bootdemo.asm`, `bootdemo.img` | Egen bootbar disk (32 KiB) med kildekode og byggeoppskrift |
| `lab/v86/lisenser/` | Lisenstekster og kildehenvisninger som følger pilotpakken |
| `scripts/fetch-v86-runtime.py` | Henter v86 0.5.494 og BIOS, avviser feil kontrollsum |
| `scripts/build-v86-pilot.py` | Lager et eget pilotbygg av et ferdig nettsted; den ordinære releasen er uendret |

## Kjør lokalt (macOS eller Linux)

Fra en egen arbeidskopi av grenen `feat/v86-poc`, for eksempel `~/Bootdisk/local-results/web-v86-poc`:

```sh
git fetch origin && git checkout feat/v86-poc && git pull
python3 scripts/fetch-v86-runtime.py            # ca. 4,2 MB fra npm og GitHub, kontrolleres
python3 tests/synthetic_catalog.py /tmp/bootdisk-v86-provedata --entries 200 --media 5
python3 scripts/build-v86-pilot.py /tmp/bootdisk-v86-provedata --output dist/v86-pilot
python3 -m http.server --directory dist/v86-pilot 8792
```

Åpne <http://localhost:8792/lab/provepost.html> og trykk «Prøv i nettleseren», deretter «Start demonstrasjon».
Klikk på den blå skjermen og skriv; Esc slipper tastaturet. Bruk `localhost` (eller HTTPS): kontrollsummene
regnes med Web Crypto, som nettleseren bare gir i en sikker kontekst. Over vanlig HTTP på en annen
adresse sier spilleren fra i stedet for å starte.

Med det ekte, skrivebeskyttede snapshotet i stedet for PRØVEDATA (kopierer ingenting fra snapshotet og
skriver aldri dit; bare `index.html` kopieres til pilotbygget):

```sh
python3 scripts/build-v86-pilot.py ~/Bootdisk/local-results/kcd-design-release-2026-12-06/site \
  --output dist/v86-pilot-ekte --link-site
python3 -m http.server --directory dist/v86-pilot-ekte 8793
```

`dist/` ignoreres av Git. Pilotbygget skal ikke lastes opp.

## Tester

```sh
python3 -m unittest tests.test_v86_pilot -v            # uten nettleser
python3 -m unittest tests.test_v86_pilot_browser -v    # Chromium, ekte emulering
```

Nettlesertestene krever Playwright med Chromium og at kjørefilene er hentet; ellers hoppes de over (hopp er
ikke bestått). `V86_PILOT_SCREENSHOTS=mappe` lagrer skjermbilder, `V86_PILOT_REPORT=fil.json` lagrer målingene.

## Hosting (vanlig statisk webhotell)

- Ingen serverkode, database, relé eller tredjeparts-CDN. Bare statiske filer fra samme nettsted.
- WASM hentes som vanlig fil og kompileres med `WebAssembly.compile`; MIME-typen `application/wasm` er derfor
  **ikke** påkrevd. Diskene hentes i sin helhet: **ingen Range/206**.
- Ingen COOP/COEP og ingen endring av globale headere. Pilotsidene har sin egen CSP i `<meta>`:
  `connect-src 'self'`, `script-src 'self' 'wasm-unsafe-eval'` og `worker-src blob:`. Den siste trengs fordi
  v86 lager en liten tidtaker-worker fra en blob-URL (upstream `src/main.js`, `register_yield`).
- Krever HTTPS (eller localhost) for Web Crypto. Domeneshop er **ikke verifisert**: ingen av disse kravene er
  prøvd på webhotellet.
