# Arbeidsordre: liten v86-pilot i Bootdisk

Bestilt av Stian 10. desember 2026. Birk har undersøkt prosjektet og anbefaler en avgrenset teknisk pilot.
Dette er godkjenning til å utvikle og demonstrere forsøket, ikke til å publisere det eller hevde at K-CD-programmene er kompatible.

## 1. Git og avgrensning

Repo: bootdiskhq/bootdisk-web. Bruk grenen `feat/v86-poc`, opprettet fra main `9d636a8` etter godkjent K-CD-design.
Fortsett i samme utkast-PR som arbeidsordren; hent grenen før du starter. Ingen endring direkte på main,
ingen merge/auto-merge og ingen opplasting. Behold det godkjente designet fra PR 91.
Les README, docs/kcd-design/release-check.md, docs/url-contract.md, docs/frontend-data-contract.md,
docs/public-updates.md og docs/v86-poc/assessment.md først.

Lever en fungerende emulator, ikke bare en tegnet PC eller en iframe til copy.sh.
Ikke endre Ingest, Catalog, kildeidentiteter, kuratering, omtalene, bilder eller offentlig endringshistorikk.
Birk tar bildekildene videre separat. Ikke kjør gamle installasjonsprogrammer direkte på vertsmaskinen.

## 2. Den minste nyttige demonstrasjonen

Lag en egen forsøksside med Bootdisks nåværende design, f.eks. `lab/v86.html`.
Den skal starte en faktisk x86-maskin med v86 etter at brukeren trykker «Start demonstrasjon».

Obligatorisk og selvstendig første mål: en liten egenutviklet, bootbar x86-demonstrasjon som viser tekst
og reagerer på tastetrykk i den emulerte maskinen. Bevar kildekode og en gjenskapbar byggeoppskrift.
Merk den klart «Teknisk demonstrasjon – ikke et program fra K-CD». Dette gjør PoC-en leverbar uten å
vente på Windows-lisens eller gamle programfiler. En slik bootdemo beviser bare motor og integrasjon.

Neste nivå er ønskelig, men ikke grunn til å gjøre første pilot stor: ett faktisk historisk program,
hvis både program og gjeste-OS har dokumenterte vilkår som tillater den planlagte bruken. Vurder et
lite DOS-program med FreeDOS først. Ikke anta at FreeDOS kjører Windows-programmer. Dersom ingen
kandidat kan kvalifiseres, dokumenter presist hva som mangler og lever den fungerende tekniske demoen.
Ingen Windows-disk, MS-DOS-image eller full K-CD skal lastes ned fra tilfeldige arkiver eller legges
åpent ut fordi den finnes i copy.sh-demoen. Lokal bruk av brukerens egen Windows-kopi er et separat,
senere forsøk og krever at grunnlaget og bruken avklares.

Vis hvordan en kildepost kan få «Prøv i nettleseren» og gå til spilleren, med en liten separat
prøvepost merket PRØVEDATA. Ikke heng bootdemoen på en ekte WinAmp-/FlashGet-post og lat som programmet
kjører. En ekte post får først en aktiv knapp når den har en eksplisitt, kontrollert startprofil.
Manglende profil skal ikke gi en død eller misvisende knapp. Den ordinære produksjonspakken skal
fortsatt utelate pilot, prøvedata og emulatorfiler som standard; lag et eksplisitt eget pilotbygg.

## 3. Motor, avhengigheter og hosting

Undersøkt v86-head: `3d290f2fcdde31e41a70374fc87fc6ba19bc6849`.
Bruk en fast identifisert versjon. Hvis en annen er nødvendig, oppgi commit, grunn og gjenta kontrollene.
Ikke bind leveransen til den bevegelige `latest`-taggen. Registrer URL, SHA-256, størrelse og lisens for
JS, WASM, BIOS, VGA BIOS og demonstrasjonsimage. v86s lisens dekker ikke automatisk resten.
Ta med nødvendige lisens- og kildehenvisninger i pilotpakken. Store disker og lokale filer skal ikke i Git.
En nedlastings-/byggeoppskrift skal verifisere forventede kontrollsummer før bruk og avvise avvik.

Bruk statisk JS/WASM i nettleseren. Ikke legg inn Node-server, PHP-tjeneste, database eller ekstern
emulatortjeneste. Ingen hotlinking til copy.sh eller tredjeparts-CDN ved kjøring. Alle nødvendige
kjørefiler skal komme fra den kontrollerte pilotpakken etter brukerens startklikk.
Mål størrelsen på første nedlasting. Hold demonstrasjonsimaget lite; mål hele oppstarten på kald cache.
Oppgi minnegrense (start gjerne 32–64 MiB), WASM/BIOS-versjon og eventuell snapshot-binding.

Test fra vanlig HTTP/HTTPS-hosting, ikke bare utviklingsserver med spesialegenskaper. Dokumenter
WASM MIME-type, eventuelle CSP-/CORS-krav og om valgte filer krever Range/206. For små bilder kan
full nedlasting være nok. Ikke krev COOP/COEP eller endre globale serverheadere uten et konkret,
påvist behov; ikke endre kontakt/CAPTCHA for å få piloten til å virke. Serverkrav som ikke kan prøves
lokalt skal stå som «ikke verifisert på webhotellet», ikke som bestått.

## 4. Brukerflyt og levetid

Vis kort hva som skal startes og at dette er et forsøk. Før klikk skal ingen emulator, BIOS eller disk
lastes ned, og ingen emulering eller lyd starte. Ha «Pause/Fortsett», «Start på nytt» og «Avslutt».
«Start på nytt» skal gi en helt fersk økt fra uendret grunnimage, ikke bare en varm omstart som beholder
endringer. Ingen gjestedata lagres mellom besøk i denne første piloten.

Ved avslutning, navigasjon bort eller feil: stopp instansen, frigjør hendelseslyttere/minne og slipp
mus/tastatur. Maks én maskin per side; dobbeltklikk på Start må ikke gi to instanser. La et sent
lastesvar etter Avslutt forbli avsluttet. Startfeil og tidsavbrudd må gi nyttig norsk feilmelding og
mulighet til å forsøke igjen uten å laste hele katalogen på nytt.

Tastaturet skal bare sendes til gjesten mens spilleren har fokus. Søket, Tab-navigasjon og tilbake
skal fungere utenfor spilleren. Musefangst/fullskjerm bare etter brukerhandling, med synlig vei ut.
Forklar tastaturbehov på mobil; ikke lov full mobilspillbarhet. Layouten må passe 320/375 px uten at
hele nettsiden ruller sidelengs. Skjermlesere skal få status/knapper uten konstant annonsering av VM-tekst.

## 5. Isolasjon og startprofil

Gjesten skal være uten nettverksforbindelse: ingen relay, Wisp, fetch-backend, modem eller 9p-bro til
vertens filer. Verifiser dette mot den valgte v86-versjonen og i nettverkstesten, ikke bare ved å skjule
nettverksfeltet. Ingen kamera, mikrofon, automatisk utklippstavle, konto eller filtilgang i piloten.
Ikke kall emuleringen en full sikkerhetsgaranti. Vis hvordan et eventuelt separat origin/iframe kan
brukes før offentlig kjøring av vilkårlige tredjepartsprogrammer. En iframe alene er ikke en ferdig
sikkerhetsvurdering, og ingen globale sikkerhetsinnstillinger skal svekkes.

Lag en liten eksplisitt profilkontrakt eid av piloten: profil-ID, type (teknisk demo/ekte kildepost),
eventuell kildepost/manifest/artefaktbinding, emulatorversjon, ressurser med hash/størrelse, minne,
startvalg, rettighetsgrunnlag og faktisk teststatus. Ikke endre katalogens identifikasjonsstatus fordi
noe kjører. Ikke aksepter disk-URL, proxy-URL, HTML eller script fra query-parametre. Kun kjente profiler
og kontrollerte lokale ressursstier; avvis ukjent ID, path traversal og uventede eksterne adresser.

## 6. Tester som skal kjøres

Kjør relevante eksisterende tester og legg til reelle Chromium-tester for piloten. Ikke bruk en
mock-emulator som eneste bevis. Test og dokumenter:

1. Ingen emulatorkall eller store nedlastinger før Start; ekte gjesteoppstart og faktisk tastaturrespons.
2. Pause/Fortsett, ren ny økt, Avslutt, to raske startklikk og avslutning mens nedlasting pågår.
3. Ingen nettverksrelay, ekstern runtime eller bakgrunnsemulering etter Avslutt/navigasjon.
4. Manglende WASM/BIOS/disk, feil ressurs-hash og feil profil gir ærlige feil uten død katalog.
5. Vanlige arkivsider, ekte kildepost uten profil og prøvedata → spiller → tilbake beholder innhold og søk.
6. Tastaturfokus inn/ut, Escape fra fangst, 320/375 px, desktop og fornuftig CPU-bruk ved pause.
7. Samme pilotpakke som skal overleveres, ikke bare løse utviklingsfiler. Standard release utelater piloten.
8. Kald/varm oppstartstid, nedlastede bytes, valgt gjesteminne, og testet browser/OS på faktisk maskin.

Chromium er obligatorisk. Prøv Firefox og Safari når tilgjengelig; manglende kjøring er «ikke kjørt».
Dersom en test allerede feiler på main, vis samme reproduksjon der. Ingen hoppede tester teller som bestått.
Hold testdata klart atskilt fra vårt virkelige arkiv. Reell fullskalakontroll bruker eksternt snapshot;
uten tilgang skal den stå som ikke kjørt.

## 7. Leveranse og ferdigmelding

- Samme utkast-PR på grenen, med kode, kildekode til demoen, lisensoversikt og bygg/testoppskrift.
- docs/v86-poc/validation.md: nøyaktig head, motorversjon, kjørte/beståtte/feilede/hoppede tester,
  nettverksmåling, lokal startkommando og skjermbilder av faktisk gjesteoppstart og kildepostreisen.
- Kort beslutningsnotat: hva er bevist, hva er ikke bevist, og konkret neste steg for ett ekte K-CD-program.
- Tydelig status for Windows, 3D/DirectX, lyd og redistribusjon; ikke presenter generelle støttepåstander
  som om de er prøvd med våre programmer. En v86-skjermdump er ny dokumentasjon, ikke originalt CD-bilde.
- Ingen kontakt med upstream eller nye upstream-issues/PR-er fra denne ordren. v86s README sier at
  AI-skrevne issues/PR-er normalt ikke tas imot; arbeidet vårt skal ligge i Bootdisk-repoet.

Birk gjennomgår leveransen. Stian får se piloten før eventuell merge og publisering på bootdisk.no.
