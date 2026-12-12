# Boxedwine-pilot: Winamp på kildeposten

Et lokalt forsøk: leseren trykker «Start Winamp» på [WinAmp 2.77 fra K-CD 16/2001](http://localhost:8794/index.html?entry=kcd-16-2001--K38),
og det ekte programmet fra CD-en kjører i siden, med lyd, uten installasjon og uten noe Windows-skrivebord.

| Spørsmål | Svar |
| --- | --- |
| Virker Winamp lokalt? | **Ja.** Spill, pause, stopp, volum og posisjon er prøvd med ekte program i Chromium. |
| Har noen lyttet? | **Nei.** Lyden er bare målt. Se [lytteprøven](validering.md#lytteprøve-gjenstår). |
| Klart for offentlig publisering? | **Nei.** Winamp kan ikke spres videre uten skriftlig tillatelse. Se [lisenser](lisenser.md). |

## Bygg og start

Krever Python 3.12, `git`, `make` og rundt 3 GB ledig plass første gang.
Installasjonsfilen hentes fra vår egen kopi av CD-en og leses bare.

```bash
python scripts/prepare-boxedwine.py --installer "/sti/til/WinAmp/winamp277_full.exe"
python scripts/build-boxedwine-pilot.py SITE --output dist/boxedwine-pilot --link-site
python scripts/serve-boxedwine-pilot.py dist/boxedwine-pilot --port 8794
```

- `prepare-boxedwine.py` bygger Boxedwine fra en fast commit, henter Wine-filsystemet og lager
  programpakken. Alt må stemme med størrelse og SHA-256 i
  [`profiles.json`](../../lab/boxedwine/profiles.json); ellers skrives ingen kjørefiler.
- `SITE` er et ferdig Bootdisk-nettsted. Det leses bare. `--link-site` lenker til filene i stedet for å kopiere dem.
- Resultatet inneholder Winamp og Wine og skal bli på maskinen. Mappene `build/` og `dist/` er utenfor Git.

Den ordinære releasen (`build-release.py`) kjenner ikke til piloten. Deploykontrollen
(`verify-deployment.py`) feiler hvis pilotfiler ligger offentlig.

## Dokumenter

- [Profil og teknikk](profil.md): kilde, hasher, utpakking, økt og avgrensning
- [Validering](validering.md): tester, målinger, nettlesere og lytteprøve
- [Lisenser](lisenser.md): hva som er avklart, og hva som sperrer publisering
- [Avvik til Birk](avvik.md): det som ikke ble som bestilt, og valg som bør vurderes

## Skjermbilder

| Før start | Winamp i bruk |
| --- | --- |
| ![Før start](skjermbilder/1-for-start.png) | ![Winamp spiller testlyden](skjermbilder/2-winamp-spiller.png) |
| **Forstørret** | **Feil ved lasting** |
| ![Forstørret](skjermbilder/3-forstorret.png) | ![Feil](skjermbilder/4-feil.png) |
| **Mobil (375 px) før start** | **Mobil med Winamp** |
| ![Mobil før start](skjermbilder/5-mobil-for-start.png) | ![Mobil med Winamp](skjermbilder/6-mobil-winamp.png) |
