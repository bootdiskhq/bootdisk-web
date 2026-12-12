# Avvik og valg til Birk

## Sperrer publisering

1. **Winamp kan ikke spres videre** uten skriftlig tillatelse fra rettighetshaveren. [Detaljer](lisenser.md).
2. **Wine-pakken er ikke gjennomgått** fil for fil, og tilhørende kildekode er ikke samlet.
3. **Domeneshop er ikke testet.** Piloten trenger ingen spesielle headere, men er bare kjørt fra `localhost`.
4. **Eget domene for motoren** bør på plass før bred offentlig bruk.

## Avvik fra arbeidsordren

5. **Ingen har lyttet.** Lyden er målt ved utgangen til nettleseren. [Lytteprøven](validering.md#lytteprøve-gjenstår) gjenstår.
6. **Selve Safari er ikke prøvd.** Piloten er prøvd i WebKit på samme Mac. Automatisering av Safari krever en
   sikkerhetsinnstilling som Stian må slå på selv.
7. **Mobil er prøvd som smal skjerm i Chromium, ikke på en telefon.** Knappene i Winamp blir svært små. Siden sier det.
8. **Nedlastingen er 101,6 MB.** Nesten alt er Wine. Etter første gang kan nettleseren bruke hurtiglageret.
9. **Wine-pakken er ferdigbygd av andre.** Eldre versjoner er fjernet fra boxedwine.org, så adressen kan slutte å
   virke. Ta vare på den kontrollerte filen; `--wine-zip` bruker den.
10. **Registreringsvinduet er slått av** med Winamps egen innstilling. Det kunne ikke brukes uten nett.
11. **Ett automatisk klikk** på tittellinjen i Winamp ved oppstart slår på lyden og gjør hurtigtastene aktive.
    Uten det måtte leseren klikke i vinduet først. Det starter ikke avspilling.

12. **Skjult fane under oppstart** kan gi tidsavbrudd etter 90 sekunder. Det skjedde i WebKit med låst skjerm.
    Leseren får «Prøv igjen».

## Funn underveis

- **Volumkontrollen virket ikke** med Winamps vanlige lydutgang (`out_wave.dll`): knotten flyttet seg, men lyden var
  like høy. Piloten bruker derfor `out_ds.dll`, som ligger i samme installasjonsfil. Der virker volumet.
- **Boxedwine sier ikke fra når programmet lukkes.** Spilleren oppdager det ved at skjermen blir ensfarget i 1,5 sekunder.
- **Et program som ikke finnes i pakken**, gir tidsavbrudd, ikke en egen feilmelding.

## Birks funn på PR #92

Koden er skrevet for seg og bruker ikke noe derfra. Begge feilene har egne tester her:

- sen start etter «Avslutt» under omstart: `SessionRaceTests`, og med ekte Winamp i `LifecycleTests`
- utmappe som peker inn i snapshotet: `BuildIsolationTests`, også gjennom lenker i foreldremapper og `..`

## Kort sammenlignet med v86

| | Boxedwine (denne) | v86 (PR #92, lest som referanse) |
| --- | --- | --- |
| Kjører | Windows-programmet på Wine | En hel PC med eget operativsystem |
| Leseren møter | Programmet direkte | Operativsystemet, så programmet |
| Egner seg for | Windows-programmer som Wine støtter | Programmer som trenger ekte DOS eller Windows |
| Trenger Windows-lisens | Nei | Ja, hvis gjesten er Windows |

Winamp er ikke prøvd i v86, så dette sier ikke hvilken som er best. De løser ulike behov.
