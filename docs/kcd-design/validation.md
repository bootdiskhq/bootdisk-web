# Validering: designforsøk med K-CD-uttrykket

**Designforsøk – ikke publiser.** Grenen er ikke godkjent for merge eller opplasting.

| | |
| --- | --- |
| Base | Web main `b46de748d1e571c6d55df09577349dd7fc042fd1` (PR #90). origin/main var uendret da arbeidet startet og da det ble avsluttet, 6. desember 2026. |
| Testet head | Se PR-en; testene og kontrollene under er kjørt på den siste head-en der (`HEAD_PLACEHOLDER`). |
| Nettleser | Chromium (Playwright 1.65.3, build chromium-1243, Linux), Python 3.13 |
| Referanse | [reference.md](reference.md) |
| Forslag | [beslutningsnotat.md](beslutningsnotat.md) (Foreslått) |

## Datagrunnlag

**Reelt produksjonssnapshot**, 5. desember 2026: 4645 kildeposter på 103 CD-er,
oppdateringsregister v4, 44 originale CD-menyer og 8061 publiserte filer (bilder, RTF, 309 PDF-er).
Kilden er Birks lokale overlevering (`workshop-release-2026-12-05/merged` med registre, og
eksisterende bildelagre og PDF-er fra tidligere bygg). Kilden er bare lest, aldri skrevet til.

Snapshotet er kontrollert mot bootdisk.no samme dag: `data/index.json` (9 101 444 byte),
`data/public-updates.json` og `data/kcd-13-2001--i1.json` har samme SHA-256 som produksjonen.
Alle 8061 filer som postene viser til ble funnet; ingen mangler.

Kontrollene er kjørt i skyen mot en kopi av dataområdet **uten de 309 PDF-ene** (1,2 GB). Der
er PDF-ene erstattet med små plassholdere slik at lenkene svarer. Lenkene og plasseringen er
kontrollert; PDF-innholdet er kontrollert bare som at filen finnes i Mac-forhåndsvisningen.
Samme frontend og samme databyte ligger i forhåndsvisningen på Mac-en.

Ingen tall fra snapshotet er hardkodet i produktet. Ingen data, kontrakter, statusregler,
originalomtaler, kildekoblinger eller historikk er endret.

## Lokal forhåndsvisning

Dataområdet ligger utenfor Git, med symbolske lenker til Birks filer. Sett sammen og start:

```sh
python3 scripts/kcd_design_preview.py DATAOMRÅDE --output FORHÅNDSVISNING --expected-entries 4645
python3 -m http.server 8797 --bind 127.0.0.1 --directory FORHÅNDSVISNING
```

`DATAOMRÅDE` har `data/`, `store/`, `cd-meny/` og `public-updates.json`.
`kcd_design_preview.py` kopierer sidene fra `STATIC_FILES` i `build-release.py`, kjører den
eksisterende kontraktkontrollen (`frontend_contract.validate_frontend_data`) og lenker inn data,
filer og menyer uten å kopiere dem. Den lager ingen sitemap eller ZIP; resultatet skal aldri
lastes opp.

**Hvorfor ikke `build-release.py` direkte:** main sin releaseport stopper på dette snapshotet med
«Supplemental image requirements must cover exactly the added manifests» for kcd-13-2001,
kcd-14-2001 og kcd-4-2002. De tre CD-ene har et `supplemental_manifests`-felt fra
bildesupplementet 5. desember, men ikke det tilhørende `supplemental_image_requirements`.
Supplementet ble publisert utenom denne porten. Det er et forhold mellom data og releasebygg,
ikke design, og er ikke endret her. Birk/Codex bør avgjøre om porten eller dataene skal rettes.

## Testsuite

`python -m unittest discover -s tests -v` (som CI), `CURATOR_CHROMIUM` satt til Chromium:

SUITE_PLACEHOLDER

## Kontrollmatrise (reelt snapshot)

Kontrollskriptene ligger utenfor repoet og kjører Chromium mot en lokal server, én for main
(`for`) og én for grenen (`etter`), med samme data. «Bestått» betyr kjørt og grønt.

| # | Krav | Resultat | Hvordan |
| --- | --- | --- | --- |
| 1 | Reisen forside → samling → CD → kildepost → original CD-meny → tilbake, direkte URL, tilbake/frem | **Bestått** | Klikk på «Utforsk Komputer for alle», K-CD 18/2013, MailStore Home og «Åpne omtalen i CD-menyen» (`cd-meny/kcd-18-2013/html/topical03.html`). Menyens lenke tilbake går til `index.html?entry=kcd-18-2013--topical03`. Tilbake, tilbake, frem gir post → CD → post. Direkte URL for alle sidene i punkt 7. |
| 2 | Søk + type + år + status + sortering samtidig; nulltreff; tilbake til samme utvalg | **Bestått** | `archive.html?q=win&type=application&year=2001&status=source_documented&sort=name` gir «3 av 4645 poster»; etter klikk på første post og tilbake står alle fem verdiene og tellingen uendret. `q=zzzqqqxxx` gir nulltreffboksen og «0 av 4645 poster». Likt på main. |
| 3 | Samme status og tellinger i liste og detalj før/etter | **Bestått** for tre statuser | Første rad med status identifisert, foreløpig og oppgitt på CD-en: samme navn og status i tabell og faktaboks. Det reelle snapshotet har ingen poster med «Venter på identifisering», så den statusen er bare testet på prøvedata. 11 eksempelposter (under) har identisk tittel, versjon, status, bilder, merknad, vedlegg og lenker før og etter. Samlingen viser 103 CD-er og 4 645 kildeposter, som main. |
| 4 | Bilder/omslag, plassholdere, ingen knekte bilder | **Bestått** | 12 sider × 6 bredder: 0 synlige bilder som er lastet uten innhold. Bilder med `loading=lazy` utenfor skjermen er ikke lastet og ikke talt. Posten uten bilde (`kcd-1-2001--K16`) viser ingen bilderamme. Data har ingen CD-omslag, så ingen vises. |
| 5 | RTF med tastatur, uendret nedlasting, lesbare avsnitt | **Bestått** | K38: Tab til «Les tekstfilen fra CD-en (RTF)», Enter åpner, Enter lukker; teksten har avsnittene fra filen. Nedlastingen peker fortsatt på `store/documents/sha256/40/40dc…b47.rtf`. Lang omtale med avsnitt: AdAware (3 avsnittsskift) og 2 Larabie Fonts (22). |
| 6 | PDF/kurs, artikler, CD-menylenker til riktig post og CD | **Bestått** | K38: «Les WinAmp 2.77 (PDF)» under «Kurs/Veiledninger», ikke under tittelen. K25 Digitalkameraskolen: «Les kurset (PDF)». kcd-16-2012--tool07: to PDF-er under Kurs/Veiledninger og CD-menylenke til `cd-meny/kcd-16-2012/html/tool07.html`. Sidemenyen viser gjeldende post på riktig CD (MailStore Home på K-CD 18/2013). |
| 7 | 1440, 1280, 768, 375, 320 px og 200 % zoom (640 px); ingen sidelengs rulling | **Bestått** på 12 sider × 6 bredder, og **ALLPOSTS_PLACEHOLDER** | Forside, samling, arkiv (alle, én CD, filtrert), tre kildeposter, K37, oppdateringer, om prosjektet, 404 og ukjent post. 200 % zoom er målt som 640 px bredde (samme CSS-bredde som 1280 px ved 200 %). Originalmenyene under `cd-meny/` beholder sitt dokumenterte unntak og er uendret. |
| 8 | Tastatur, synlig fokus, overskrifter, etiketter, feil, kontrast AA, ingen bevegelse | **Bestått** | 45 Tab-trykk på K38: hvert stopp har synlig fokus; rekkefølgen er toppfelt → brødsmuler → omtale → RTF → PDF → forrige/neste → sidemeny. Overskrifter: én h1 per side, h2 for seksjoner, h3 under. Kontrast: hvit på rødt ≥ 5,3:1, hvit på blått ≥ 5,0:1, `#c3d5ea` på `#0b3970` 7,7:1, brødtekst `#0f2c42` på hvitt 14:1 (`test_text_on_the_red_and_blue_bars_meets_aa`). Ingen animasjon, overgang eller blink i stilarket. Skjemaetiketter og feil på kontaktskjemaet er uendret (`test_contact_browser` grønn). |
| 9 | Dårlige/manglende data og nettverksfeil | **Bestått** | Ukjent post gir feilvisning, ingen sidemeny og ingen låst navigasjon. Sidemenyen bygges bare når posten finnes i indeksen. De eksisterende feiltestene (samling, arkiv, oppdateringer, RTF) er grønne. |
| 10 | Statisk pakke, asset-stier, cacheversjoner, kontakt/teller uendret, ingen kurator-/prøvedata | **Bestått** | `cd-uttrykk.css` er lagt til `STATIC_FILES`. Nye cacheversjoner: `cd-uttrykk.css?v=cduttrykk1`, `app.js?v=cduttrykk1`. Ingen andre filer endret innhold. `api/kontakt.php`, `contact*.js` og `visit-counter*` er ikke rørt. Kuratorsidene laster ikke stilarket. |
| 11 | Reelt snapshot i full størrelse; ingen ny uthenting av postfiler; nettverkskall | **Bestått** | Arkivoversikten henter `data/index.json`, `collections.json` og `cd-meny/menus.json`, og ingen postfiler, som main. Ett kall mer enn main: det nye stilarket (17 mot 16). Kildeposten henter én postfil, som før; sidemenyen bruker indeksen som allerede er lastet. Ingen eksterne kall. |

### Synlig oversikt, samme vindu og data

| Måling | main | grenen |
| --- | ---: | ---: |
| CD-er helt synlige på samlingen, 1280 × 900 | 28 | 28 |
| Første CD fra toppen, 1280 × 900 | 410 px | 433 px |
| Rader på én CD (K-CD 18/2013), 1280 × 900 | 9 | 8 |
| Søkerader (`q=winamp`), 1280 × 900 | 10 | 9 |
| Rader i hele arkivet, 1280 × 900 | 8 | 8 |
| Oppdateringer synlige på forsiden, 1280 × 900 | 3 | 3 |
| Samme tall ved 1440 × 900 | likt 1280 | likt 1280 |
| CD-er helt synlige på samlingen, 375 × 760 | 5 | 5 |
| Rader på én CD, 375 × 760 | 1 | 0 (første rad starter nederst på skjermen) |
| Toppfeltets høyde (`main` fra toppen), 1280 / 375 | 91 / 167 px | 105 / 178 px |

### Eksempelposter

| Post | Egenskap kontrollert | Før = etter |
| --- | --- | --- |
| `kcd-13-2001--I1` AdAware | gjenfunnet menyikon, lang omtale med avsnitt | ja |
| `kcd-16-2001--K38` WinAmp 2.77 | RTF, PDF-veiledning under Kurs/Veiledninger | ja |
| `K37` Winamp | historisk kort URL, versjon 2.76 | ja |
| `kcd-18-2013--topical03` MailStore Home | HTML-CD 2013, kildepost ↔ originalmeny | ja |
| `kcd-1-2001--K16` Intercent 3.20 | ingen bilder | ja |
| `K25` Digitalkameraskolen | ukjent versjon vises «Ikke oppgitt», kurs-PDF | ja |
| `kcd-1-2000--K1D2` Laid Back | kildeavvik med merknad om kilden | ja |
| `kcd-16-2012--tool07` Macrium Reflect Free | flere vedlegg (to PDF-er) | ja |
| `kcd-14-2006--K1` Microsoft® Office Professional Plus 2007 Beta2 | lengste tittel (46 tegn) | ja; se avvik |
| `kcd-1-2001--K42` 2 Larabie Fonts | lengste originaltekst (4606 tegn) | ja |
| `kcd-4-2000--K3D1` Årsregister 1999 | æøå i tittel | ja |

## Skjermbilder

Samme data og vindusstørrelse før og etter, i `skjermbilder/`. `for/` er main `b46de74`,
`etter/` er grenen. 1280 × 900 og 375 × 760 px, første skjerm.

| Visning | Adresse | Før | Etter |
| --- | --- | --- | --- |
| Forside | `index.html` | `for-01-forside-{1280,375}.png` | `etter-01-forside-…` |
| Komputer for alle | `collection.html?collection=komputer-for-alle` | `for-02-samling-…` | `etter-02-samling-…` |
| Én CD | `archive.html?medium=kcd-18-2013` | `for-03-cd-…` | `etter-03-cd-…` |
| Kildepost | `index.html?entry=kcd-16-2001--K38` | `for-05-post-winamp-…` | `etter-05-post-winamp-…` |
| Siste endringer | `updates.html` | `for-07-oppdateringer-…` | `etter-07-oppdateringer-…` |
| Filtrert arkiv | `archive.html?type=game&year=2001&sort=title-asc` | `for-04-arkiv-filter-…` | `etter-04-arkiv-filter-…` |
| Kildepost med lang omtale | `index.html?entry=kcd-13-2001--I1` | `for-06-post-adaware-…` | `etter-06-post-adaware-…` |
| Om prosjektet | `om-prosjektet.html` | `for-08-om-prosjektet-…` | `etter-08-…` |
| 404 | `404.html` | `for-09-404-…` | `etter-09-404-…` |

Referansebildene av originalmenyen står i `skjermbilder/referanse/`, se [reference.md](reference.md).

## Kjente avvik

1. **Mindre oversikt i lister**: én rad færre på én CD og i søkeresultater ved 1280 × 900, og
   første CD-rad på mobil starter nederst på første skjerm. Toppfeltet er 14 px (desktop) og
   11 px (mobil) høyere enn main. Antall CD-er på første skjerm er det samme.
2. **Sidemenyen følger indeksens rekkefølge**, ikke CD-ens menyavdelinger. Se beslutningsnotatet.
3. **Lucida Sans** finnes ikke på Linux; der brukes DejaVu Sans, som er bredere. Skjermbildene er
   tatt på Linux. På Mac brukes Lucida Grande.
4. **Fokusrekkefølge på kildeposten**: sidemenyen står til venstre, men kommer etter innholdet når
   man tabber. Det er valgt slik at omtalen nås først.
5. **Statusen «Venter på identifisering»** finnes ikke i det reelle snapshotet og er bare testet på prøvedata.
6. **Lange ord i originalomtaler**: `kcd-14-2006--K1` ga sidelengs rulling ved 320 px på main.
   Grenen bryter lange ord i omtalen (`overflow-wrap: anywhere`).
7. **Tre tester feiler på main i dette miljøet og feiler likt på grenen**, se testsuiten.
8. **releaseporten og snapshotet**, se «Hvorfor ikke `build-release.py` direkte».
9. **PDF-innhold** er ikke åpnet i skyen, se datagrunnlaget.

## Reproduksjon

1. Bygg dataområdet (Birks overlevering) med `data/`, `store/`, `cd-meny/`, `public-updates.json`.
2. `python3 scripts/kcd_design_preview.py DATAOMRÅDE --output /tmp/kcd-etter --expected-entries 4645`
3. Samme på main (`git worktree add /tmp/web-main b46de74`, kopier skriptet inn midlertidig) til `/tmp/kcd-for`.
4. Server begge: `python3 -m http.server 8801 --directory /tmp/kcd-for` og `8802 … /tmp/kcd-etter`.
5. Åpne adressene i tabellen over i 1280 × 900 og 375 × 760 og sammenlign.
