# Arbeidsordre: Winamp i Bootdisk med Boxedwine

Bestilt av Stian 11. desember 2026. Birk gjennomgår leveransen. Målet er en fungerende lokal PoC, ikke offentlig publisering.

## 1. Leveransen vi vil se

Fra en kildepost trykker leseren «Start Winamp». Etter en kort, diskret overgang i Bootdisks eksisterende stil åpner den ekte Winamp-applikasjonen i spilleren. Leseren skal kunne spille, pause og stoppe en kort lydfil, justere volum og se avspillingsposisjonen bevege seg. Et oppstartsbilde eller et tegnet Winamp-vindu er ikke godkjent leveranse.

Winamp er Stians førstevalg. Velg én liten, egnet klassisk versjon fra vårt bevarte CD-materiale; undersøk høyst tre kandidater før du begrunner valget. Katalogen har blant annet en kildepost for WinAmp 2.77 på K-CD 16/2001, men navn og menyversjon er bare spor: verifiser faktisk programfil og versjon. Ikke kall Winamp shareware eller demo uten støtte i den konkrete pakkens vilkår. Ingen automatisk erstatning med et annet program hvis Winamp ikke fungerer: lever presis feilanalyse og ett anbefalt alternativ til Birk.

Dette er programkjøring, ikke arbeid med K.EXE eller CD-menyene. v86-piloten i PR #92 og dens retteordre fortsetter separat. Denne leveransen skal ikke avhenge av at PR #92 er merget.

## 2. Git og arbeidsområde

- Repo: `bootdiskhq/bootdisk-web`. Bruk grenen `feat/boxedwine-winamp-poc` og samme utkast-PR som denne arbeidsordren. Hent siste head før arbeid. Ingen merge, auto-merge eller opplasting til bootdisk.no.
- Les README, frontend-/URL-kontraktene, `docs/kcd-design/release-check.md` og eksisterende spillerarbeid før endringer. PR #93 dokumenterer senere forstørrbar visning og direkte programstart; referer til beslutningene uten å overta eller endre den grenen.
- Bruk eget arbeidsområde, egen utmappe og ledig lokal port. Ikke endre Birks v86-forhåndsvisning på 8792, aktive innlesinger eller originalmedia. Mac-arbeidsroten er `/Users/stian/Bootdisk`; originalmedier finnes under `/Volumes/Projects/Project CDrom/DEMOCD/Komputer_For_Alle/Original/`. Les eksisterende inventarer før større søk eller uttrekk.
- Ingen ISO, installasjonspakke, runtime, privat config, nøkkel eller generert gjestefilsystem i Git. Kode, små syntetiske tester, metadata, lisenstekster og byggeoppskrift hører hjemme i Git.

## 3. Kilde, program og lyd

Registrer CD-ID, kildepost-ID, manifesthash, original filsti, størrelse og SHA-256 for valgt pakke/program. Beskriv installasjon eller utpakking og bevar originalen urørt. Installerte filer er derivater med dokumentert oppskrift, ikke erstatninger for originalfilene. Ikke endre kuratering, identifikasjonsstatus, original omtale eller offentlig endringshistorikk.

Les lisens-/readme-filene i den eksakte pakken og dokumenter hva lokal testing og eventuell offentlig distribusjon bygger på. Shareware/demo/gratis nedlasting er ikke i seg selv tillatelse til å legge en ferdig installasjon på nettet. Ikke godta nye avtaler på Stians vegne. Manglende offentlig distribusjonsgrunnlag skal vises som en konkret publiseringssperre, ikke skjules i ferdigmeldingen.

Lag selv en kort, liten testlyd eller bruk en lyd med eksplisitt egnet lisens. Bevar genereringsoppskrift eller kilde og lisens. Ingen musikk fra brukerens bibliotek eller tilfeldige CD-spor. Bruk eksempelvis WAV for første funksjonstest; ikke påstå MP3-støtte uten egen test.

## 4. Motor og kjørbar pakke

Utgangspunkt: [Boxedwine](https://github.com/danoon2/Boxedwine), [offisielle demoer](https://www.boxedwine.org/demo/). Demoene er referanse, ikke filer vi ukritisk kopierer eller hotlinker. Upstream beskriver Wine-basert Windows-kjøring og en WebAssembly-variant, men også begrensninger i webytelse/lyd. Verifiser den valgte webutgaven, ikke bare native-versjonens egenskaper.

Lås Boxedwine-commit/versjon, Wine-versjon, JS/WASM, gjestefilsystem og øvrige avhengigheter med kilde-URL, størrelse, SHA-256 og lisens. Lag én dokumentert hente-/byggekommando som avviser avvik før bruk, og et separat pilotbygg fra et eksisterende nettsted. Bruk kontrollerte lokale filer ved kjøring, ingen CDN eller ekstern emulator-/strømmetjeneste.

Velg den enkleste webvarianten som faktisk spiller lyden tilfredsstillende. Dokumenter krav til HTTPS, MIME, Range, tråder, SharedArrayBuffer og eventuelle COOP/COEP-headere. Ikke endre globale produksjonsheadere eller kontaktskjema/CAPTCHA. Hvis særskilte headere kreves, isoler piloten og begrunn det. Domeneshop-støtte er «ikke testet» til den faktisk er kontrollert.

Automatisk start skal åpne Winamp, ikke Wine-skrivebord, filvelger eller installasjonsveiviser. Bevar programmets autentiske utseende. La nødvendige programdialoger fungere innenfor spillerflaten. Ikke beskjær bort feil/dialoger for å få skjermbildet til å se ferdig ut.

## 5. Design og overgang

Bruk dagens godkjente Bootdisk-design: eksisterende mørkeblå ramme, navigasjon, røde seksjonslinjer, typografi og knapper. Ingen ny designprofil eller stor animert «oppstart av PC».

Ved start: en rolig overgang på omtrent 150–250 ms mellom introduksjon, lastestatus og spiller, for eksempel en kort innfading innenfor samme ramme. Stabil layout uten hopp. Vis ærlig fremdrift: bytes der de kan måles, ellers navngitt fase; ingen oppdiktet prosent. `prefers-reduced-motion` skal slå av overgangen. Ingen lyd eller store runtime-/programnedlastinger før brukerens startklikk.

Spilleren skal ha ren omstart og Avslutt, og tilby en større, proporsjonal visning med synlig retur. Enkel «Forstørr» / «Vanlig størrelse» er nok; fullskjerm er ikke obligatorisk i denne PoC-en. Forstørring skal ikke starte programmet på nytt. Skill Winamps avspillingspause fra eventuell pause av hele emulatoren; ikke vis en emulatorpause som ikke faktisk stopper kjøringen og lyden.

Tastatur/mus går bare til gjesten når spilleren har fokus. Escape gir en tydelig vei ut, og vanlig søk/navigasjon fungerer ellers. Ingen automatisk musefangst, utklippstavle eller tilgang til brukerfiler. Mobil får korrekt layout og ærlig beskjed om eventuelt tastatur-/musbehov; ikke lov full mobilstøtte uten test.

## 6. Økt, binding og avgrensning

Maks én instans per spiller. Ren omstart gjenoppretter uendret grunnpakke; ingen lagring mellom besøk i første PoC. Avslutt, navigasjon og feil skal stoppe CPU-arbeid, lyd, workers, tidtakere og inputlyttere. Et sent lastesvar skal ikke gjenopplive avsluttet program. Test start→avslutt→start og omstart→avslutt med kontrollerte forsinkelser.

Ingen gjestenettverk, relay eller bro til vertens filer. Kontroller faktisk nettverkstrafikk. Dokumenter isolasjonens grenser og behovet for separat origin før eventuell bred offentlig kjøring; en iframe alene er ikke en sikkerhetsgaranti.

Startprofilen binder programmet til eksakt kildepost, manifest og programhash, sammen med motor, Wine, argumenter og teststatus. Tillat bare kjente profiler og lokale kontrollerte ressursstier. Ingen EXE-, disk-, script- eller proxy-URL fra query-parametre. Knappen vises bare på den kvalifiserte posten i pilotbygget; andre poster får ingen knapp. Vis «Forsøk» tydelig, uten å gjøre en ekte kildepost til prøvedata. Eventuell separat presentasjon med syntetiske data merkes PRØVEDATA og må ikke late som den er en ekte CD-post.

Ordinært releasebygg skal fortsatt utelate pilot, program, Wine og Boxedwine. Kilde-/utdatamapper må sammenlignes etter kanonisk stioppløsning, inkludert symlink-foreldre og `..`; bygget skal aldri skrive i snapshotet. Se Birks to konkrete funn på PR #92 og legg tilsvarende regresjonsvern her der relevant.

## 7. Akseptanse: ekte kjøring

Kjør testene mot den ferdige pilotpakken, ikke bare løse utviklingsfiler. Chromium med faktisk Boxedwine er obligatorisk; prøv Firefox og Safari når tilgjengelig og merk det som ikke er kjørt.

1. Ingen runtime, programnedlasting eller lyd før Start. Riktig Winamp-versjon åpner og kan brukes.
2. Testfilen gir faktisk hørbar lyd; spill/pause/stopp, volum og tidsvisning virker. Automatisk test av knappetrykk alene beviser ikke lyd. Dokumenter både maskinelle signaler og manuell lytting, samt eventuell hakking og forsinkelse.
3. Ren omstart, Avslutt, dobbeltklikk, avbrutt nedlasting, forsinket teardown og ny start etter feil gir én eller null instanser som forventet. Ingen lyd etter avslutning/navigasjon.
4. Manglende/feil WASM, Wine- eller programfil, feil hash, ukjent profil og tidsavbrudd gir forståelig norsk feil og nytt forsøk.
5. Kildepost → spiller → tilbake bevarer riktig post. Urelaterte kildeposter, søk, bilder, PDF/RTF, originalmenyer og historikk er uendret.
6. Normal/forstørret visning, tastatur/fokus, redusert bevegelse, desktop og 320/375 px. Ingen helsiderulling sidelengs eller skjulte kontrollknapper.
7. Mål kald/varm oppstart til brukbar applikasjon og til lyd, første overførte bytes, gjesteminne og praktisk respons. Ikke bruk størrelsen på WASM alene som total nedlasting.
8. Test standard release uten pilot, pilotbygg med ekte snapshot, kildeisolasjon og en dokumentert gjenskapning fra rene inputfiler. Hoppede tester er ikke beståtte.

## 8. Overlevering

Lever samme utkast-PR med eksakt testet head, bygge-/startkommando, forhåndsvisningslenke, program-/runtimeprofil, lisenser, avvik og testtall (kjørt/bestått/feilet/hoppet). Lever skjermbilder før start, Winamp i bruk, forstørret spiller og en feiltilstand; gjerne en kort skjermopptak med testlyden dersom verktøyene tillater det.

Skill «Winamp fungerer lokalt» fra «klart for offentlig publisering». Sammenlign kort med v86 uten å hevde at v86 er dårligere før samme program er prøvd der. Ikke start et generelt emulatorrammeverk eller migrer arkivet som del av forsøket. Birk ettergår kilder og kjører piloten; Stian vurderer utseende og opplevelse før eventuell merge/publisering.
