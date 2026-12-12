# Lisenser

Dette er det vi har lest, ikke juridisk råd.

| Del | Lisens | Lokal test | Offentlig spredning |
| --- | --- | --- | --- |
| Winamp 2.77 | «Winamp Client License Agreement», Nullsoft | Godtatt av Stian 11.12.2026 | **Sperret** |
| Boxedwine | GPL-2.0-or-later | Ja | Krever kildekode og lisenstekst |
| Wine 11.0 | LGPL-2.1-or-later | Ja | Krever kildekode og lisenstekst |
| TinyCore-filer, skrifter og tillegg i Wine-pakken | Flere, ikke gjennomgått fil for fil | Ja | **Uavklart** |
| Emscripten-kode i motoren | MIT / NCSA | Ja | Krever lisenstekst |
| Testlyden | CC0, laget av Bootdisk | Ja | Ja |

## Winamp

Avtalen ligger i installasjonsfilen fra CD-en. Den kaller programmet «freeware». Det gir ikke rett til å dele det videre:

- Programmet kan kopieres og brukes personlig eller internt.
- Videre spredning krever skriftlig tillatelse fra Nullsoft (punkt 1).
- Programmet kan ikke endres (punkt 2). Programfilene i piloten er uendret; bare innstillinger er lagt til.
- Resultater av ytelsestester kan ikke publiseres uten samtykke (punkt 2). Derfor beskriver dokumentene
  pilotens nedlasting og oppstart, ikke hvor raskt Winamp arbeider.

Stian godtok vilkårene **bare for lokal test på egen Mac**. Godkjenningen dekker ikke publisering, en delt
testserver eller en kopi til andre.

**Publisering er sperret til** Bootdisk har skriftlig tillatelse fra den som har rettighetene i dag. Hvem det
er, er ikke undersøkt.

## Boxedwine og Wine

Ved offentlig spredning må Bootdisk også tilby kildekoden som hører til de spredte filene:

- Boxedwine: den låste commiten og byggeoppskriften i `scripts/prepare-boxedwine.py`.
- Wine-pakken: kildekode og byggeoppskrift for den eksakte versjon 59. Dette har vi ikke samlet.

Wine-pakken har også filer som ikke er merket som Wines egne og må gjennomgås: `ddraw/ddraw.dll` med shadere,
`system32/glide2x.dll`, `webgl/`, Liberation-skriftene og Font Awesome. Piloten bruker dem ikke bevisst.

Lisenstekstene for Boxedwine og Emscripten ligger i `lab/boxedwine/lisenser/` og følger pilotbygget.
