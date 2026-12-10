# Vurdering av v86 – 10. desember 2026

**Konklusjon:** egnet for en liten teknisk pilot. Ikke kvalifisert som generell kjøremotor for Bootdisks
Windows-programmer, og ingen ekte K-CD-programmer er kjørt i denne undersøkelsen.

Undersøkt upstream HEAD: `3d290f2fcdde31e41a70374fc87fc6ba19bc6849`, hentet med git ls-remote.

v86 emulerer en x86-PC med WebAssembly. Prosjektet dokumenterer DOS og eldre Windows som mulige gjester,
men uten 64-bit-støtte og med begrensninger. Det gir grunnlag for testing, ikke garanti for våre programmer.
K-CD-er med installasjonsfiler trenger et passende gjeste-OS; de er ikke nødvendigvis bootbare.
[README](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/Readme.md)

Den offisielle integrasjonen består av JS/WASM, BIOS og gjesteimage. Dette passer i prinsippet vår
statiske hosting, med klientens maskin som utfører emuleringen. Serverkostnaden er filoverføring;
oppstartstid, batteri/CPU og minne hos besøkende må måles.
[Minimalt eksempel](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/examples/basic.html)

API-et tilbyr start/stopp, destruksjon og tilstandslagring. Tilstander er bundet til maskinoppsett og
kan være versjonsavhengige. Asynkrone diskbilder kan bruke HTTP Range eller oppdelte filer. Vi trenger
ikke store disker eller tilstandslagring for den første tekniske demoen.
[API](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/v86.d.ts)

v86 har en BSD-lisens med krav om å bevare lisensinformasjon. BIOS, operativsystem, programfiler og
ferdige maskinbilder må vurderes separat. At en Windows-demo finnes på copy.sh er ikke dokumentasjon
på at Bootdisk kan distribuere det samme bildet.
[Lisens](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/LICENSE)

Gjesten skal ikke få et nettverksbackend i piloten. Prosjektet støtter flere slike backends, også
nettverksløsninger gjennom nettleseren, så fravær av vår egen relay-server er ikke alene tilstrekkelig kontroll.
[Nettverk](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/docs/networking.md)

Windows 9x/NT har egne oppsetts- og feilsøkingsguider. Det må gjennomføres en faktisk programtest med
et avklart OS-image før vi lover støtte for WinAmp, Director-menyer eller andre K-CD-programmer.
3D/DirectX-spill er ikke valgt som første mål.
[Windows 9x](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/docs/windows-9x.md),
[Windows NT](https://github.com/copy/v86/blob/3d290f2fcdde31e41a70374fc87fc6ba19bc6849/docs/windows-nt.md)

Beslutning: Claude får [arbeidsordren](../claude-v86-poc-work-order.md) for en ekte, liten bootdemo,
en tydelig merket kildepostreise og en separat startprofil. Ordinær publisering forblir uendret.
Dette konkretiserer roadmapens framtidige «Prøv i nettleseren»-pilot; det er ikke et vedtak om full utrulling.
