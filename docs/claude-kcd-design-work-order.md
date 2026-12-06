# Arbeidsordre: Bootdisk med uttrykket fra original K-CD

Dato: 6. desember 2026. Oppdragsgiver: Stian. Teknisk gjennomgang: Birk.
Status: autorisert designforsøk, ikke godkjent produksjonsdesign.

## 1. Resultatet vi skal prøve

Lag en fungerende alternativ utgave av Bootdisk som visuelt gjenkjennes som Komputer for alles K-CD-menyer. Dagens papir/blå katalog er utgangspunktet for funksjonene, men må ikke begrense forsøket til noen nye farger. Bruk originalens komposisjon, navigasjon, grafiske detaljer og rytme der de fungerer for arkivet. Unngå et generisk «retro», Windows 95-skrivebord, terminaltema eller moderne kort-dashboard.

Stian skal kunne åpne en separat forhåndsvisning med ekte arkivinnhold, bla fra samling til CD og program, og vurdere uttrykket før noe erstattes på bootdisk.no. Dette oppdraget gir ikke tillatelse til merge eller opplasting.

## 2. Git, arbeidssted og leveranser

Repository: `bootdiskhq/bootdisk-web`.
Gren: `design/kcd-original-menu-prototype`, opprettet fra Web main `b46de748d1e571c6d55df09577349dd7fc042fd1` (Om prosjektet, PR 90).

Arbeidsordren ligger allerede på designgrenen. Fortsett der, i en isolert checkout/worktree. Hent siste origin/main og kontroller om den har endret seg før implementering. Dokumenter både faktisk base og testet head; flett inn nye relevante hovedgrenendringer uten å overskrive andre sitt arbeid. Ikke jobb i Stians aktive checkout, ikke bytt dens gren og ikke stopp eksisterende tjenester. Velg en ledig lokal port og oppgi adressen.

Lever:

1. Referansenotat med skjermbilder fra originalmenyen og konkrete designvalg.
2. Fungerende frontend på denne grenen, ikke bare en tegning.
3. Før/etter-bilder av de fem hovedvisningene, pluss mobilvisninger.
4. Testmatrise med faktisk kjørte tester, kjente avvik og presise reproduksjonssteg.
5. Utkast-PR mot main. Merk tydelig «designforsøk – ikke publiser». Ikke merge, aktiver auto-merge eller last opp.

Hvis Birk allerede har åpnet en utkast-PR med arbeidsordren, bruk den samme. Ikke opprett konkurrerende implementasjonsgrener eller PR-er.

## 3. Historisk referanse: se før du designer

Foreløpig hovedreferanse er den faktisk bevarte menyen fra K-CD 18/2013:
https://bootdisk.no/cd-meny/kcd-18-2013/default.html

Denne perioden er en praktisk arbeidsantakelse, ikke et valg Stian har gjort mellom 2001 og 2013. Gjør det eksplisitt i PR-en. Inspiser menyforsiden, en programside og en kurs-/artikkelside. Bruk lenkene som faktisk finnes; ikke gjett filnavn. Les også arkivets «Om visningen» for begrensninger. Hvis referansen ikke kan nås, bruk den bevarte lokale kopien fra Birk. Manglende referanse er et avvik; ikke oppfinn originalutseendet og kall det autentisk.

Notatet `docs/kcd-design/reference.md` skal vise:

- eksakt CD, nettadresse/fil og skjermbilde for hver referanse;
- hvilke farger, skrifttyper/fallbacker, rammer, knapper, navigasjonsmønstre og sideproporsjoner som faktisk er observert;
- hva prototypen gjengir, tilpasser eller velger bort, med begrunnelse;
- skillet mellom bevart originalgrafikk og ny CSS/HTML;
- eventuelle historiske feil som ikke skal kopieres inn i arkivfunksjonene.

Bruk originale menybilder og CD-omslag når de allerede er tilgjengelige gjennom arkivets data. Ikke lag AI-grafikk som skal se historisk ut. Ikke bruk magasinlogo som Bootdisks egen avsender: dette er Bootdisks arkiv, ikke en offisiell tjeneste fra utgiveren. Ingen lånt grafikk fra tilfeldige nettsider, nye eksterne fonter eller nye sporingsressurser.

## 4. Visningene og brukerreisen

Implementer en sammenhengende variant på alle offentlige sider. Vis spesielt:

| Visning | Krav |
| --- | --- |
| Bootdisk-forside | Tydelig Bootdisk-avsender, kort prosjektforklaring og inngang til samlingene. Behold siste endringer. Andre framtidige samlinger skal fortsatt passe inn. |
| Komputer for alle | La originalmenyens uttrykk være tydelig her. CD-ene grupperes etter år og kommer tidlig på siden. Vis eksisterende omslag når data tilbyr dem; ingen oppdiktede omslag. |
| Innhold på én CD / alle poster | Tett og oversiktlig liste. Behold søk, kombinerbare filtre for blant annet program, spill, kurs og år, alle dagens sorteringer, antall treff og nulltreff. Vis menneskelige navn, ikke tekniske ID-er som hovedtekst. |
| Kildepost | Original omtale, ikon/bilde, kilde/status og vedlegg skal være lett å finne. RTF kan utvides og originalen lastes ned. PDF-kurs og veiledninger hører under «Kurs/veiledninger», ikke som en løs primærlenke rett under tittelen. Behold eksisterende artikkel-/PDF-visning. |
| Siste endringer | Behold reell historikk, forklaringer, søk og filtre; ingen nye «oppdatert»-hendelser som skyldes design alene. |

Om prosjektet, kontaktskjema og 404 skal passe inn i samme offentlige skall. Kontaktkonfigurasjon, CAPTCHA, mottaker og eksisterende besøkstellerlogikk skal ikke endres. Ikke flytt kurateringsverktøy inn i den offentlige navigasjonen.

Flyten skal være: forside → samling → CD → kildepost → eventuelt original CD-meny → tilbake. Bevar søk, filtre, sortering og relevant side ved tilbake. Vis lenken til CD-meny bare der eksisterende kildebinding gir en gyldig rute. Arkivets nye design må ikke endre de bevarte originalmenyene under `cd-meny/`.

## 5. Ikke gjør design til en dataendring

Les før arbeid: README, `docs/retro-catalog.md`, `docs/url-contract.md`, `docs/frontend-data-contract.md`, `docs/archive-sort-filter.md`, `docs/cd-menu.md`, `docs/rtf-reading.md`, `docs/publication-content-sources.md`, `docs/public-updates.md` og relevant kontaktskjema-/tellerdokumentasjon.

Behold URL- og datakontraktene. Ingen endring av identiteter, statusregler, originalomtaler, versjoner, kildekoblinger, manifestbinding eller oppdateringshistorikk. Ingen ny parser, ingest-kjøring, katalogkuratering eller database. Ikke «fiks» tomme felt ved å gjette. Ukjent versjon skal fortsatt vises forståelig som «Ikke oppgitt». En menyillustrasjon er ikke nødvendigvis et skjermbilde av programmet.

Bruk eksisterende semantiske elementer og hendelser. Ikke erstatt lenker med klikkbare div-er, bind navigasjon bare til mus eller legg dekorasjon over funksjonelle kontroller. Ingen installasjonsknapp som påstår at programmet kan installeres fra arkivet hvis det ikke faktisk tilbys.

Hold CSS avgrenset til offentlige sider. Dagens kuratering, lokale adaptere og lagringskontroll skal ikke påvirkes. Ingen ny runtime, rammeverksmigrering eller byggekjede trengs. Oppdater releasebyggets filliste og cacheversjoner for filene som faktisk endres. Ikke rør private produksjonsfiler eller genererte arkivdata for å få tester til å bli grønne.

## 6. Bruk ekte data uten å legge arbeidsområdet i Git

Kontrollert produksjonssnapshot per 6. desember: 103 CD-er og 4645 kildeposter, med siste supplement på 36 poster. Birk har nøyaktige lokale stier i en separat overlevering. Bruk en isolert kopiert/bygget visning av dette snapshotet; ikke skriv tilbake til kilden. Ikke hardkod disse tallene i produktet.

Alle eksisterende filer som kreves av visningen må følge med: indeks, postdata, bilder, omslag, RTF, PDF-register, CD-menyregister og historikk. Manglende assets i en lokal testpakke må ikke feiltolkes som manglende originaler. Hvis du ikke har tilgang, lever klart merket prøvedatavisning og skriv «reell akseptanse ikke kjørt». Ikke rapporter at ekte data er testet fordi syntetiske tester er grønne.

Eksempler å ta med i ekte kontroll:

- `index.html?entry=kcd-13-2001--I1`: AdAware, gjenfunnet menyikon og lang omtale med avsnitt.
- `index.html?entry=kcd-16-2001--K38`: WinAmp, PDF-veiledning og RTF.
- `index.html?entry=K37`: historisk kort URL.
- én HTML-basert CD fra 2013 med kildepost ↔ originalmeny;
- en reell post uten bilde, en med ukjent versjon og en med kildeavvik.

Bekreft de faktiske egenskapene før eksemplene føres som bestått. Test også en lang tittel, flere vedlegg, lang originaltekst og norsk æøå. Prøvedata skal være tydelig merket og aldri lastes opp til produksjon.

## 7. Akseptanse: design og funksjon

En fungerende side er ikke automatisk en vellykket designleveranse. Stian må kunne se slektskapet med originalen side ved side. Bevar samtidig informasjonsmengden: CD-er synlige på første skjerm, kompakte arkivrader og godt lesbar brødtekst. Rapporter antall synlige CD-er/rader ved samme vindusstørrelse før og etter; ikke skjul et stort tap av oversikt bak «mer autentisk».

Kjør relevante eksisterende tester og nye nettleserkontroller for endret navigasjon/layout. Følg repoets nåværende README/CI, ikke historiske testtall fra andre ordre. Kjør faktisk Chromium der dette kreves. Hoppede tester er ikke beståtte tester. Ikke fjern eller svekk funksjonstester for å få det nye designet gjennom.

Kontrollmatrisen skal minst dekke:

1. Hele reisen ovenfor, direkte URL og nettleserens tilbake/frem.
2. Samtidig søk/type/år/status/sortering; nulltreff og tilbake til samme utvalg.
3. Samme poststatus og tellinger i liste og detalj før/etter.
4. Bilder/omslag, gode plassholdere og ingen ødelagte bilder.
5. RTF åpne/lukke med tastatur, uendret nedlastingsmål og lesbare avsnitt.
6. PDF/kurssamling, artikler og CD-menylenker til riktig kildepost og riktig CD.
7. Desktop 1280 og 1440 px, nettbrett 768 px, mobil 375 og 320 px; 200 % zoom. Ingen utilsiktet horisontal rulling i Bootdisk-sidene. Bevar originalmenyens dokumenterte unntak.
8. Tastatur hele veien, synlig fokus, overskriftsstruktur, skjemaetiketter, forståelige feil og tekstkontrast på minst WCAG AA-nivå. Ingen automatisk lyd, blink eller tvungen animasjon.
9. Dårlige/manglende data og nettverksfeil uten at navigasjonen låses.
10. Bygget statisk pakke, riktige asset-stier/cacheversjoner, uendret kontakt-/telleratferd og ingen kurator-/prøvedata i offentlig pakke.
11. Reelt snapshot i full størrelse. Ingen ny uthenting av tusenvis av postfiler ved åpning av arkivoversikten. Rapporter nye nettverkskall eller merkbar ytelsesendring.

For hvert punkt: bestått/feilet/ikke kjørt, kommando eller trinn, datasett, nettleser og skjermbildesti. Lever skjermbilder med samme størrelse og data før/etter. Testresultatet må gjelde den siste head-en i PR-en.

## 8. Dokumentasjon og ferdigmelding

Skriv `docs/kcd-design/validation.md` med testet head/base, reelle testtall, datagrunnlag, avvik og lokal startkommando. Dokumenter hvordan eksisterende build brukes med eksternt dataområde. Ingen lokale absoluttstier, passord, FTP-profiler, CAPTCHA-nøkler, mottakerkonfigurasjon, store CD-filer eller genererte kataloger inn i Git. Små nødvendige designressurser skal ha kilde og begrunnelse.

Lag et kort beslutningsnotat for den foreslåtte designretningen, merket «Foreslått». Ikke skriv om historiske ADR-er eller marker designvalget som vedtatt før Stian har sett det. Hvis du mener en datakontrakt må endres, meld et konkret behov; ikke gjør det skjult i design-PR-en.

Ferdigmeldingen skal inneholde PR-lenke, faktisk head, forhåndsvisningsadresse, hovedreferanse, skjermbilder, testresultater og alle gjenstående avvik. Ingen «ferdig» uten fungerende lokal forhåndsvisning, eller en presis forklaring på hva du ikke fikk kjørt. Birk gjennomgår leveransen; Stian godkjenner uttrykket; merge og produksjon vurderes deretter separat.
