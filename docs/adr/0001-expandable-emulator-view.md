# Web ADR-0001: Forstørrbar emulatorvisning

## Status

Godkjent retning av Stian 10. desember 2026. Implementering utsatt til etter den første v86-piloten (PR #92). Dette er en komponentlokal beslutning for bootdisk-web, ikke godkjenning av offentlig emulatordrift.

## Bakgrunn

Den lokale bootdemoen fungerer med Pause, Start på nytt og Avslutt, men skjermflaten er liten. Brukeren trenger å kunne forstørre gjestens bilde slik at tekst og programmer blir praktisk brukbare.

## Beslutning

Spilleren skal senere få en tydelig «Forstørr»-knapp som utvider visningen innenfor nettleservinduet. «Vanlig størrelse» går tilbake. Nettleserens fullskjerm kan tilbys som et ekstra brukerinitiert valg der det støttes; forstørret visning skal også virke uten Fullscreen API.

- Skaler gjestens bilde proporsjonalt til tilgjengelig bredde og høyde, uten beskjæring eller forvrengning. Bevar lesbar tekst og skarpe piksler; kontroller både tekstmodus og grafikkmodus.
- Bruk samme kjørende emulatorinstans. Endring av visningsstørrelse skal ikke starte om, endre gjesteoppløsning, miste gjestedata eller endre pause/avslutningstilstand.
- Pause/Fortsett, Start på nytt, Avslutt og retur til vanlig størrelse skal være lett tilgjengelige også i utvidet visning. Visningen må ha en tydelig vei ut med tastatur.
- Tastatur skal fortsatt bare gå til gjesten når spilleren har fokus. Escape må slippe gjestefokus; eventuell nettleserfullskjerm og fokusretur må testes sammen slik at brukeren ikke blir fanget.
- Forstørring gir ikke automatisk musefangst eller fullskjerm. Mobilvisningen skal passe skjermen, men skal ikke love berøringstastatur eller kompatibilitet som ikke finnes.

## Avgrensning og konsekvenser

Dette endrer bare presentasjonen av emulatoren. Kildeposter, originalbilder, kuratering, startprofiler og lagring påvirkes ikke. Gjesten kjører videre med samme minne og ressurser. Ingen ny implementasjon kreves for å lukke de to eksisterende gjennomgangsfunnene i PR #92. Ekte programstøtte og offentlig publisering vurderes separat.

## Akseptanse ved senere implementering

Test normal → forstørret → normal mens gjesten kjører og mens den er pauset; behold synlig innhold og gjestetilstand uten ny instans. Test vindusendring, tekst/grafikk, tastatur, fokusretur, alle kontrollknapper og 320/375 px uten sidelengs siderulling. Test fullskjerm inn/ut og avvist eller manglende Fullscreen API dersom fullskjerm tilbys. Registrer faktiske nettlesere og begrensninger.

## Oppfølging

Se [roadmap: forstørrbar emulatorvisning](../roadmap-to-1.0.md#senere--forstørrbar-emulatorvisning-avtalt-10-desember-2026). Ingen dato er satt.
