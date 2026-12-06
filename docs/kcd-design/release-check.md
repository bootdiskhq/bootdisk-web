# Publiseringskontroll – 6. desember 2026

Stian har godkjent 2013-uttrykket med dekor og sidemeny og bedt om videreføring til publisering.
Claudes opprinnelige rapport gjelder c149869 (kode 75278e1); følgende rettinger kommer etter den.

## Rettet før publisering

- Forhåndsvisningsbyggeren avviser også undermapper i kodeprosjektet. Tidligere kunne eksempelvis
  `--output docs` passere og slette mappen. En regresjonstest kontrollerer at avvisningen skjer før sletting.
- Akseptansetesten med ekte data oppretter nå undermapper fra STATIC_FILES, inkludert api/.
- Bildekontrollen tillater dokumenterte, navngitte unntak i `supplemental_image_exceptions`.
  Ukjente poster, tom begrunnelse, ukjent manifest og unntak for poster som allerede har bildet avvises.
  Manglende bilder på andre poster stopper fortsatt byggingen, og opprinnelige bildekrav beholdes.

## Korrigert datagrunnlag

Alle 4645 kildepostfiler er byte-identiske med produksjonsgrunnlaget fra 5. desember.
Kun tekniske mediumopplysninger i index.json er rettet. Offentlig projeksjonsfingeravtrykk og
endringsregister er uendret; designoppdateringen oppretter ingen falske innholdsendringer.

- 14/2001 og 4/2002: fjernet de ubrukte supplementhenvisningene lagt til 5. desember.
  Ingen post bruker disse manifestene. De bevarte observasjonene er ikke slettet.
- 13/2001: supplementet krever ikon på alle sine poster, med to eksplisitte kildebegrensninger:
  I25 (Tiny Personal Firewall) har ikke et sikkert tilknyttet bilde; I37 (NVmax) har foreldet DTX-peker,
  gjenfunnet tekst, men intet gjenfunnet bilde. Ingen gjetning eller overføring fra en annen post.
- De 32 andre postene i supplementet må fortsatt ha ikon. De opprinnelige skjermbildekravene for
  de tre CD-ene er uendret og kontrollert av den ordinære releasebyggeren.

## Pakke

Ordinær build-release.py: 4645 poster, 8061 filer, én samling og 6189 endringshendelser i 20 utgivelser.
Alle tidligere publiserte originale CD-menyer beholdes uendret.
Opplastingsutvalget er seks HTML-sider, app.js, cd-uttrykk.css og data/index.json (ni filer).
Privat kontaktkonfigurasjon og besøkstellerens konfigurasjon er ikke med i utvalget.
Tidligere offentlige filer er sikkerhetskopiert, og frontendfilene er kontrollert mot b46de74 før erstatning.

Lokal kjørejournal og datakorreksjon: `local-results/kcd-design-release-2026-12-06/` i operatørens arbeidsområde.
