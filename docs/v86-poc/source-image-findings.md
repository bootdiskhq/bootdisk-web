# Originalbilder: undersøkelse 10. desember 2026

Dette er en kildeundersøkelse, ikke en publisert bilderetting og ikke en oppgave til v86-piloten.

Utgangspunkt: 39 poster uten registrert screenshot på 13/2001 (37), 14/2001 (1) og 4/2002 (1).
Bevarte originalfiler, DTX-oppføringer, Director-score og ressursbiblioteker er lest uten å kjøre EXE-ene.
Kandidater er sporet etter introduksjonssidene og dekodet med eksisterende Publish-rasterdekoder,
med kildecontainer, ressurs, ramme/kanal og kontrollsummer beholdt lokalt.

## Bekreftede eksempler

| Kildepost | Originalcontainer / BITD | Ramme / kanal | Visuell kontroll |
|---|---|---|---|
| 13/2001 I1 – AdAware | VConst.cct / 3230 | 545 / 2 | Ad-aware-programvindu |
| 13/2001 I14 – FlashGet | VConst.cct / 2417 | 406 / 6 | Add new download-dialog, knyttet til FlashGet-leksjonen |
| 13/2001 I25 – Tiny Personal Firewall | VConst.cct / 5077 | 660 / 3 | Tiny Personal Firewall-dialog |
| 4/2002 I13 – Recover4all | K-CN.DCR / 673 | 751 / 2 | Recover4all-programvindu |

Ingen av disse bildene er generert av AI eller tatt fra en annen CD. De er originale rasterressurser
fra de bevarte leksjonssidene. Ingen er lastet opp eller omklassifisert i katalogen i denne undersøkelsen.

## Årsak og begrensninger

workshop_introductions.inspect velger introduksjonsbildet først. Neste ramme undersøkes bare dersom
introduksjonen mangler et bilde. Dermed stopper den ved illustrasjonsikonet selv når senere leksjoner
inneholder programvinduer. En post kan trenge både ikon og screenshot fra forskjellige kildeposisjoner.

Det er ikke trygt å velge første eller største bitmap etter introduksjonen:

- FlashGets første kandidat er en nettleserside fra en nedlastingsøvelse; neste er selve programdialogen.
- Samme skrivebordsbakgrunn går igjen i File Investigator, FreshIcons og Tiny Personal Firewall.
  Flere leksjonssider er sammensatte illustrasjoner av flere spriter.
- NVmax-søk fant en generell 640×480-ressurs uten tilhørende tekst; den er ikke godkjent som programbilde.
- Properties Plus har fortsatt kjent navne-/tekstkonflikt og skal ikke godkjennes ut fra nærhet i score.
- K7 Tiny Personal Firewall er en menypost uten Folder/Label og uten direkte Shot.jpg/Ikon.bmp.
  Kobling til I25 må dokumenteres fra menyens faktiske handling, ikke bare likt navn.

Alle 39 er inkludert i lokal undersøkelsesrapport; kandidatfunn er ikke det samme som 39 godkjente bilder.
Fire eksempler er visuelt bekreftet; resten krever kvalifisert bildevalg eller komposisjon før publisering.

Neste implementering hører til Ingest/Publish: egne, testede regler for leksjonsbilder med riktig
seksjonsgrense og programbinding, bevarte ressurser og tydelig skille mellom screenshot, illustrasjon
og rekonstruert leksjonsside. Behold ikonene. Ikke kjør emulator og kall nye skjermdumper originalbilder.

Operatørens rårapport, rasteruttrekk og kjøreoppskrift ligger utenfor Git i
`local-results/source-images-v86-2026-12-10/`. Original-CD-filer og kandidatbilder skal ikke følge denne PR-en.
