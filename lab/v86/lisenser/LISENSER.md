# Lisenser og kilder i v86-pilotpakken

Gjelder pilotbygget fra `scripts/build-v86-pilot.py`. Ingen Windows-, DOS- eller K-CD-filer er med.
Emulatoren og BIOS-en har egne lisenser; v86s lisens dekker ikke resten.

| Fil i pakken | Størrelse | SHA-256 | Kilde | Lisens |
|---|---:|---|---|---|
| `lab/v86/runtime/libv86.js` | 360 207 | `512855811e6888bc85dbd3d7a3b0b54f28232d9eb0ec7252bd9f01cc60691d04` | npm `v86@0.5.494` (`package/build/libv86.js`), bygget av copy/v86 CI fra commit `3d290f2fcdde31e41a70374fc87fc6ba19bc6849` | BSD-2-Clause ([v86-LICENSE.txt](v86-LICENSE.txt)); deler av floppy-emuleringen fra QEMU under MIT ([v86-LICENSE.MIT.txt](v86-LICENSE.MIT.txt)) |
| `lab/v86/runtime/v86.wasm` | 1 994 187 | `89743e8a7cceb91f8a702b0bd84b975711e7feacff7803f577cde3cb4087502a` | samme npm-pakke (`package/build/v86.wasm`) | BSD-2-Clause; innebygd Berkeley SoftFloat 3e (BSD-3-Clause, [softfloat-LICENSE.txt](softfloat-LICENSE.txt)) og zstd 1.4.5-dekoder (BSD, [zstd-LICENSE.txt](zstd-LICENSE.txt)) |
| `lab/v86/runtime/seabios.bin` | 131 072 | `73e3f359102e3a9982c35fce98eb7cd08f18303ac7f1ba6ebfbe6cdc1c244d98` | copy/v86 `bios/seabios.bin` på commit `3d290f2` (SeaBIOS `rel-1.16.2`, oppsett [seabios.config.txt](seabios.config.txt)) | LGPL-3.0 ([seabios-COPYING.LESSER.txt](seabios-COPYING.LESSER.txt), med GPL-3.0 [seabios-COPYING.txt](seabios-COPYING.txt)) |
| `lab/v86/runtime/vgabios.bin` | 36 352 | `a4bc0d80cc3ca028c73dafa8fee396b8d054ce87ebd8abfbd31b06b437607880` | copy/v86 `bios/vgabios.bin` på commit `3d290f2` (SeaVGABIOS fra SeaBIOS `rel-1.16.2`) | LGPL-3.0 (som over) |
| `lab/v86/demo/bootdemo.img` | 32 768 | `3a9724692ac4478cecf63c85ec3dbf605882374503125e74746f7ecfb5f70b35` | egenutviklet, bygget fra `lab/v86/demo/bootdemo.asm` med NASM | Bootdisk (egen kode) |
| `lab/*.html`, `lab/*.js`, `lab/v86.css`, `lab/v86/profiles.json` | – | se `v86-pilot-manifest.json` | dette repoet | Bootdisk (egen kode) |

npm-tarballen `v86-0.5.494.tgz` har SHA-256 `dca62ce13eed80cb3733251103c3770d3ef6e778bdff73cde429b885efef95d4`
og npm-integritet `sha512-ADC7I/RMC7u/FSgYv8d68I3DkL2+drxalZsjMXKqJ/XIbM62KvHvk4mFAjavloQSH0svkFY72EUzg5RM34BQug==`.
npm-proveniensen (SLSA v1) for pakken peker på `copy/v86@refs/heads/master`, commit `3d290f2`.

## Kildekode

- v86: <https://github.com/copy/v86/tree/3d290f2fcdde31e41a70374fc87fc6ba19bc6849>. `libv86.js` er
  bygget på nytt fra denne commiten i Claudes miljø og ble byte-lik med npm-filen. `v86.wasm` ble
  ikke byte-lik ved eget bygg (annen Rust-versjon/optimalisering); den brukes slik npm-pakken leverer den.
- SeaBIOS: <https://github.com/coreboot/seabios/tree/rel-1.16.2> med v86s `bios/seabios.config`.
  LGPL-3.0 krever at mottakere kan få tilsvarende kildekode. **Før en eventuell offentlig publisering
  må vi enten legge SeaBIOS-kildearkivet (rel-1.16.2) ved pakken eller ha et skriftlig tilbud om kilde.**
  Lenken over er tilstrekkelig for lokal forhåndsvisning, ikke avklart for publisering.
- Bootdemo: `lab/v86/demo/bootdemo.asm` i denne pakken.

## Ikke med

Ingen nettverksrelé, ingen 9p-filsystem, ingen tilstandsbilder (snapshots), ingen debug-bygg,
ingen `v86-fallback.wasm` og ingen filer fra copy.sh. Ingen gjeste-OS.
