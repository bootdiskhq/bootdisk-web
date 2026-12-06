# Beslutningsnotat: Bootdisk med uttrykket fra K-CD-menyene

**Status: Designretningen godkjent av Stian 6. desember 2026.** 2013-uttrykket, dekor og sidemeny beholdes.
Tekniske rettinger og publiseringskontroll utføres før merge og produksjon. Historiske ADR-er og `docs/retro-catalog.md` er ikke endret.

## Spørsmål

Skal de offentlige Bootdisk-sidene få et uttrykk som gjenkjennes som Komputer for alles egne
K-CD-menyer, i stedet for dagens lyse papir/blå katalog?

## Forslag

Ta utgangspunkt i menyen fra K-CD 18/2013 ([referansenotat](reference.md)) og legg uttrykket som
et eget stilark, `cd-uttrykk.css`, oppå dagens katalog:

- mørk blå side med lys flekk, BOOTDISK på logoplassen, blank svart menylinje i sølvramme med
  aktiv fane «• SIDE»;
- hvitt innholdspanel, røde seksjonslinjer, blågrå rammer og gul notislapp for arkivets egne
  merknader;
- CD-årene på samlingssiden som mørke sidemenypaneler med CD-ene som sølvknapper;
- kildeposten med en sidemeny for CD-en, som programsidene på K-CD-en.

Funksjoner, data, adresser og tekster er de samme som på main. Den eneste nye HTML-en er
sidemenyen på kildeposten.

## Hvorfor

- Slektskapet er tydelig side ved side med originalen (se skjermbildene i
  [validation.md](validation.md)), uten å låne bladets logo eller grafikk.
- Oversikten holdes: samme antall CD-er på første skjerm på desktop (28 ved 1280 × 900), én
  arkivrad mindre (8 mot 9), og samme antall CD-er på mobil (5 ved 375 × 760).
- Det kan skrus av: fjernes `cd-uttrykk.css` og sidemenyen, er sidene som på main.

## Kostnader og risiko

- Mer dekor (overganger og skygger) enn retro-katalogen, som bevisst var uten.
- Toppfeltet er 14 px høyere på desktop og 11 px på mobil enn på main.
- Lucida Sans finnes på Mac og Windows; Linux faller tilbake til DejaVu Sans, som er bredere.
- Sidemenyen viser nabopostene i indeksrekkefølge, ikke CD-ens egne menyavdelinger. Menygruppene
  i dataene har tekniske navn (`tools`, `KProgram`, `Spil`); å vise dem som overskrifter ville
  krevet menneskelige navn fra Catalog. Det er meldt som behov, ikke endret.

## Alternativer

1. **Behold retro-katalogen** (main). Mest nøktern, minst gjenkjennelig.
2. **Dette forslaget**, 2013-uttrykket.
3. **Et 2001-uttrykk.** De eldste CD-ene hadde programbaserte menyer som ikke er bevart som HTML.
   Det må bygges fra skjermbilder, og er ikke prøvd.

## Vurderingspunkter ved godkjenningen

- Om 2013-uttrykket er riktig periode (godkjent 6. desember 2026).
- Om nivået av dekor er riktig, eller om noe bør tones ned (lys flekk, skygger, gul lapp).
- Om sidemenyen på kildeposten skal bli, og om den bør vise CD-ens menyavdelinger når Catalog
  kan gi menneskelige navn på dem.
