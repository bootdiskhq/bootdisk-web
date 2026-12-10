# Bootdisk bootdemo (teknisk demonstrasjon – ikke et program fra K-CD)

En liten bootbar x86-disk laget for v86-piloten. Egenutviklet for Bootdisk; ingen fremmed kode,
ingen BIOS-, DOS- eller Windows-filer. Kildekoden er `bootdemo.asm` (NASM, 16-bit real mode).

Hva den gjør:

- Sektor 0 er en vanlig oppstartssektor som leser fire sektorer med program fra samme disk (int 13h).
- Programmet tegner en tekstskjerm (80×25) med merket «Teknisk demonstrasjon - ikke et program fra K-CD».
- Viser kjøretid (BIOS-klokken), antall tastetrykk, siste tast med skannekode og en linje du kan skrive i.
- Teller oppstarter i sektor 7 på disken. En varm omstart av samme disk viser 2, 3 …; en helt ny økt
  fra uendret grunnimage viser 1. Slik kan testene se at «Start på nytt» virkelig er fersk.
- Venter med `HLT` mellom avbrudd, så en ledig maskin bruker lite CPU.

## Gjenskapbart bygg

```sh
nasm -f bin -o bootdemo.img bootdemo.asm
sha256sum bootdemo.img   # macOS: shasum -a 256 bootdemo.img
```

Forventet: 32 768 byte, SHA-256
`3a9724692ac4478cecf63c85ec3dbf605882374503125e74746f7ecfb5f70b35` (NASM 2.16.01; samme verdi står i
`../profiles.json`). Det ferdige imaget ligger i Git fordi det er lite og egenutviklet, slik at
forhåndsvisningen ikke krever NASM. `tests/test_v86_pilot.py` bygger det på nytt når NASM finnes og
krever byte-lik utdata.
