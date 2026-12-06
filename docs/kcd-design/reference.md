# Referansenotat: originalmenyen fra K-CD 18/2013

Grunnlag for designforsøket i [arbeidsordren](../claude-kcd-design-work-order.md).
Status: designforsøk, ikke godkjent produksjonsdesign.

## Hvilken referanse, og hvorfor 2013

Hovedreferansen er den bevarte HTML-menyen fra **K-CD 18/2013**, slik Bootdisk viser den under
`cd-meny/kcd-18-2013/`. 2013 er en **praktisk arbeidsantakelse** fra arbeidsordren, ikke et valg
Stian har gjort mellom 2001- og 2013-uttrykket. Det er den eldste menyen arkivet har bevart som
HTML; 2001-CD-ene hadde programbaserte menyer som ikke finnes som nettsider. Et 2001-uttrykk ville
måtte bygges på skjermbilder og omtaler, og er ikke prøvd her.

## Hvordan referansen ble undersøkt

1. **Direkte på bootdisk.no**, 6. desember 2026, i nettleser: `https://bootdisk.no/cd-meny/kcd-18-2013/default.html`.
   Sidens stilark (`html/main.css`) ble lest fra nettleserens beregnede regler, og fargene i de
   bevarte menygrafikkfilene ble målt.
2. **Lik lokal kopi.** Skjermbildene er tatt i Chromium 1280 × 900 px fra Birks lokale kopi av
   `cd-meny/`, fordi skyarbeidsplassen ikke kan nå bootdisk.no direkte. Kopien er byte-lik
   produksjonen for alle seks filene som er brukt (SHA-256, de første 16 tegnene):

   | Fil | Byte | SHA-256 (bootdisk.no = lokal kopi) |
   | --- | ---: | --- |
   | `default.html` | 8951 | `4ef32b01b56347ee` |
   | `html/topical03.html` | 7334 | `0fec94c8c3670a4e` |
   | `html/articles.html` | 7035 | `3fad1a1189774eda` |
   | `html/main.css` | 13152 | `96ec90be6e7c9feb` |
   | `index.html` («Om visningen») | 1667 | `d16beb155a7e31db` |
   | `archive.css` (Bootdisks arkivlag) | 1892 | `c93c4963d32669fc` |

   `cd-meny/menus.json` på bootdisk.no er 163 063 byte, samme størrelse som kopien.

Ingen filnavn er gjettet: alle sidene er nådd gjennom lenker som finnes i menyen.

## Referansesidene

| # | Side | Adresse | Skjermbilde |
| --- | --- | --- | --- |
| R1 | Menyforsiden | `cd-meny/kcd-18-2013/default.html` | [ref-01-forside.png](skjermbilder/referanse/ref-01-forside.png), [mobil](skjermbilder/referanse/ref-06-forside-375.png) |
| R2 | Programside (Aktuelt → MailStore Home) | `cd-meny/kcd-18-2013/html/topical03.html` | [ref-02-programside.png](skjermbilder/referanse/ref-02-programside.png) |
| R3 | Artikkelside (Artikler) | `cd-meny/kcd-18-2013/html/articles.html` | [ref-03-artikler.png](skjermbilder/referanse/ref-03-artikler.png) |
| R4 | «Om visningen» (arkivets forklaring) | `cd-meny/kcd-18-2013/index.html` | [ref-05-om-visningen.png](skjermbilder/referanse/ref-05-om-visningen.png) |

R3 er menyens artikkel-/kursside: CD 18/2013 har ingen egen kursside utenom «Videokurs», som har
samme oppsett. R4 sier at tekst, rekkefølge, bilder og utforming kommer fra platen (også feil),
at Bootdisk-feltet øverst og merknadene i parentes er lagt til av arkivet, og at installasjon,
søk, video og eksterne lenker er slått av.

## Observert i originalen

Verdiene kommer fra `html/main.css` og fra pikslene i de bevarte bildene under `gfx/`.

| Element | Observert | Kilde |
| --- | --- | --- |
| Sidebakgrunn | `#0b3970` (rgb 11, 57, 112) med vertikal overgang fra `#031021` øverst (`sitebg.gif`, 702 px høy) og en lys flekk bak logoen (`lightspotbg.gif`) | `html {…}`, `body {…}` |
| Innholdsbredde | 960 px sentrert, innholdspanel 948 px | `#wrapper`, `#largecontent` |
| Logo og utgave | Bladets logo øverst til venstre; utgavelinjen «CD 18 / 2013» i Arial Narrow 11 px, `#98b5d6`, rett under logoen | `#logo`, `#issue` |
| Menylinje | Svart, blank «pille» (`#3a3a3a` → `#070707`) i en lys sølvramme (`#fcfdfd` → `#9ea1a3`), 93 px høy; menyvalgene er bilder med grå versaler i smal skrift | `#menu`, `menubg.png`, `gfx/menuitems/*.gif` |
| Aktivt menyvalg | Blått felt med hvit tekst og prikk: «• FORSIDE» | `frontpage_active-nb-no.gif`, `li.active` |
| Innholdspanel | Hvitt, runde hjørner nederst (`bottom.png`, `frontpagebottombg.png`) | `#contentfrontpage`, `#bottom` |
| Seksjonsoverskrift | Rød linje, `#e20007` øverst til `#6d0003` nederst, 36 px høy; hvit Lucida Sans 18 px, normal vekt | `.boxleft h1`, `redshort.gif`/`redfull.gif` |
| Brødtekst | Arial/Verdana 80 % (12,8 px) på siden, Lucida Sans 11–12 px i boksene, linjehøyde 16 px, farge `#0f2c42` | `body`, `#contentfrontpage p` |
| Store titler | Arial 1.9em normal vekt, `#0c2335` | `h1` |
| Artikkeltitler og -lenker | Mørkerød `#6f0003` | `#articlecontent h2`, `#articlecontent a` |
| Rammer | 1 px `#a9b6c1` rundt faktaboks og skjermbilde, 5 px luft rundt bildet | `ul.softwaredetails`, `img.softwareimage` |
| Sidemeny på programsider | Mørkt panel (`#1d2e3e`) med overskrift i versaler («AKTUELT», bilde) og lyse sølvknapper (`#ffffff` → `#e8e8e8`); valgt knapp er hvit, større og går inn i innholdsfeltet | `#sidemenu`, `menuitembg.png`, `menuitembigbg.png` |
| Verktøylinje | Lys boks med rund ramme over programinnholdet | `#toolbar`, `toolbarbg.gif` |
| Gul lapp | Notislapp med blå overskrift `#357cb1`, tekst `#0f2c42` | `#yellownote`, `yellownotes.png` |
| Søkefelt | Mørkt felt med hvit tekst | `#search input`, `search.gif` |
| Proporsjoner | Forside i tre kolonner (299 + 318 + 299 px); programside med sidemeny 290 px og innhold i to spalter à ca. 300 px | `#firstcol` … `#thirdcol`, `#sidemenuwrapper`, `#softwarecolone/two` |
| Fonter | Lucida Sans, Arial, Verdana, Arial Narrow; ingen nettfonter | `main.css` |

## Hva prototypen gjengir, tilpasser og velger bort

| Fra originalen | I prototypen | Hvorfor |
| --- | --- | --- |
| Mørk blå side med lys flekk | **Gjengitt** med CSS-overganger (`#020b18` → `#0b3970`, lys ellipse bak toppen) | Gir den tydeligste gjenkjennelsen. Ny CSS, ikke `sitebg.gif`. |
| Bladets logo | **Valgt bort.** BOOTDISK står som tekst på logoplassen, med «digital programvarehistorie» der utgavelinjen sto | Arbeidsordren: magasinlogoen skal ikke være Bootdisks avsender. |
| Svart menylinje i sølvramme, aktiv fane med «•» | **Gjengitt** med CSS. Menyvalgene er tekst i versaler med smal systemskrift, ikke bilder | Tekst kan leses, oversettes, forstørres og nås med tastatur. Prikken gjør at aktiv side ikke bare vises med farge. |
| Hvitt panel med runde hjørner nederst | **Gjengitt** | |
| Røde seksjonslinjer | **Gjengitt** på seksjonene på samling, kildepost og om prosjektet. Topprødt er mørket litt (`#d7121b` i stedet for `#e20007`) | Hvit tekst skal ha minst 4,5:1 i kontrast også øverst i overgangen (5,3:1). |
| Tre kolonner med røde bokser på forsiden | **Tilpasset**: samlingsboksen har rød linje; «Samlinger» og «Sist lagt til» bruker de mørkerøde artikkeloverskriftene, ellers ble det rødt på rødt | Behold siste endringer og plass til flere samlinger. |
| Mørk sidemeny med sølvknapper | **Tilpasset** to steder: (1) hvert CD-år på samlingssiden er et sidemenypanel med CD-ene som sølvknapper; (2) kildeposten har en sidemeny med nabopostene på samme CD, der gjeldende post er hvit og går inn i innholdet som i R2. Panelet er blåere enn `#1d2e3e` for å henge sammen med sidebakgrunnen | Dette er originalens viktigste navigasjonsmønster. Sidemenyen viser 11 poster i indeksens rekkefølge og lenker til hele CD-en; den bruker ikke menygruppene i dataene, fordi mange heter tekniske ting som `tools` og `KProgram`. |
| Faktaboks og skjermbilde med blågrå ramme | **Gjengitt** (`#a9b6c1`, 5 px luft rundt bildet) | |
| Verktøylinje | **Tilpasset** som rammen rundt arkivets søk, filtre og sortering | |
| Gul lapp | **Gjengitt** for Bootdisk-merknaden på forsiden, kildeposten og arkivet og for «Om kildepostene» på samlingen | Den skiller arkivets egen stemme fra kildeteksten. |
| Mørkt søkefelt | **Gjengitt** i toppfeltet | |
| Små skrifter (11–12 px) | **Valgt bort.** Brødtekst 15 px, tabeller 14 px | Lesbarhet og 200 % zoom. |
| Fast bredde 960 px | **Valgt bort.** Opptil 1120 px, flytende ned til 320 px | Arkivtabellen trenger bredden; mobil må fungere. |
| Installer-knapper, søk i artikkelregisteret, eksterne lenker, video | **Valgt bort** | Arkivet tilbyr ikke installasjon eller disse tjenestene (se R4). |
| Menyvalg som bilder | **Valgt bort** | Tilgjengelighet. |

## Bevart originalgrafikk og ny CSS/HTML

- **Ingen** originalgrafikk fra menyen er brukt i prototypens utseende. Alt skall, alle linjer,
  knapper og bakgrunner er ny CSS i `cd-uttrykk.css`, laget etter målingene over. Stilarket
  henter ingen bilder eller fonter (`url(`, `@import` og `@font-face` finnes ikke, og en test
  krever det).
- Bevart originalgrafikk vises som før **bare som innhold**: menyikoner og menybilder fra
  kildepostenes egne data (`store/`), og de bevarte originalmenyene under `cd-meny/`.
  En menyillustrasjon er ikke nødvendigvis et skjermbilde av programmet, og bildeteksten
  «Originalt bilde fra CD-menyen» står uendret.
- **CD-omslag**: datakontrakten har fortsatt ingen omslagsbilder for medier. CD-ene vises med den
  typografiske etiketten som før. Ingen omslag er funnet på eller tegnet.
- `cd-meny/` er ikke endret og laster ikke det nye stilarket. Originalmenyene ser ut akkurat som før.
- Ny HTML: bare sidemenyen på kildeposten (`<nav id="cd-sidemenu">` i `index.html`, fylt av `app.js`).

## Historiske feil som ikke tas med

- Menyvalg og overskrifter som bilder uten alternativ tekst (originalen har tomme lenker i menyen,
  se R1). Prototypen bruker tekst.
- Lenker til installasjon og nettsteder som ikke virker i arkivet. Prototypen viser ingen
  installasjonsknapp.
- Fast 960 px bredde som gir sidelengs rulling på mobil. Originalmenyene beholder dette som et
  dokumentert unntak (de ruller sidelengs i `.bd-original`), Bootdisk-sidene gjør det ikke.
- Svak kontrast i noen originale tekster (for eksempel `#98b5d6` 11 px på mørk blå og grå
  menytekst i bilder). Prototypen bruker `#c3d5ea` på `#0b3970` (7,7:1).
- Tekstfeil i originalen (for eksempel «…for alle., De ligger …» i R3) står uendret i
  originalmenyen og påvirker ikke arkivet.
