# Beslutningsnotat: v86-piloten (10. desember 2026)

## Bevist

- v86 (`3d290f2`, npm 0.5.494) starter en egen bootbar x86-disk i Chromium fra Bootdisks egne statiske filer,
  i det godkjente designet, uten server, relé eller CDN. Gjesten svarer på ekte tastetrykk.
- Livssyklusen virker i praksis: ingenting lastes før Start, Pause stopper gjesteklokken, «Start på nytt» gir en
  ny maskin fra uendret grunnimage (oppstartstelleren på disken står på 1, mens en varm omstart ville vist 2),
  Avslutt fjerner maskinen og tidtaker-workeren, og et sent svar etter Avslutt starter ingenting.
- Kjørefilene kan låses og kontrolleres: feil fil, feil størrelse eller feil kontrollsum stopper oppstarten med en
  norsk melding, og et nytt forsøk virker uten å laste siden på nytt.
- Første nedlasting er 2,4 MB; oppstart fra klikk til første skjermbilde er under ett sekund lokalt (se validation.md).
- Den ordinære releasen tar ikke med piloten; den har et eget bygg.

## Ikke bevist

- At noe program fra K-CD kjører. Ingen ekte program er prøvd.
- Windows 9x/NT, DOS-programmer, lyd, mus, 3D/DirectX i v86: ikke prøvd i denne piloten. Upstreams dokumentasjon
  nevner slike gjester, men det er ikke prøvd med våre programmer og er ingen støttepåstand.
- Oppførsel på Domeneshop, i Firefox og i Safari: ikke kjørt.
- Redistribusjon til publikum: v86 og SeaBIOS har lisenser som tillater det, men SeaBIOS (LGPL-3.0) krever at
  vi legger ved eller tilbyr kildekoden. Det er ikke gjort for publisering.

## Status

| Område | Status |
|---|---|
| Windows | Ikke prøvd. Ingen Windows-image er lastet ned eller brukt. Krever eget, avklart grunnlag. |
| DOS / FreeDOS | Ikke prøvd. Ingen kandidat er kvalifisert (se under). |
| 3D/DirectX | Ikke prøvd og ikke et mål. |
| Lyd | Slått av i piloten (`disable_speaker`). |
| Mus | Slått av (`disable_mouse`); ingen musefangst eller fullskjerm. |
| Nettverk | Ingen adapter. Upstream legger alltid inn et ne2k-kort i maskinen, men uten adapter går ingen pakker ut; CSP `connect-src 'self'` stopper også alt annet. |
| Redistribusjon | Lokal forhåndsvisning: ja. Offentlig: ikke før SeaBIOS-kilden er lagt ved og Stian godkjenner. |

## Ett ekte K-CD-program: hva som mangler

Ingen kandidat kunne kvalifiseres i denne runden. For et første, lite DOS-program med FreeDOS mangler:

1. **Programmet:** et konkret DOS-program fra en K-CD med dokumentert tillatelse til å distribuere det fra
   bootdisk.no (lisensfil på CD-en eller fra rettighetshaver), og en kildepost/manifest-binding i Catalog.
2. **Gjeste-OS:** en bestemt FreeDOS-versjon (GPL, kilde tilgjengelig) bygget som et lite diskbilde med en
   gjenskapbar oppskrift, kontrollsum og kildetilbud.
3. **Profil:** `ekte_kildepost` med `entry_id`, `manifest`, `rights` og, etter en faktisk test, `verified: true`.

Windows-programmer (WinAmp, Director-menyer) krever et Windows-image og er et eget, senere forsøk.

**Anbefalt neste steg:** Birk velger ett lite DOS-program med avklarte vilkår; Claude lager FreeDOS-diskbildet og
profilen etter samme mønster og kjører samme Chromium-tester mot det.
