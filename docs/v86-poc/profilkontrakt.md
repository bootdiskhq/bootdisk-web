# Startprofil-kontrakt for v86-piloten (`bootdisk-v86-profiles-1`)

Eid av piloten og lagret i `lab/v86/profiles.json`. Ikke en del av Catalog- eller frontend-datakontrakten,
og den endrer ingen identifikasjonsstatus: at noe kjører sier ingenting om hva en kildepost er.

## Registeret

| Felt | Krav |
|---|---|
| `schema` | `bootdisk-v86-profiles-1` |
| `emulator.upstream_commit` | Fast 40-tegns commit (nå `3d290f2…`). Aldri `latest`. |
| `emulator.npm_package`, `npm_tarball_sha256`, `npm_integrity` | Pakken kjørefilene hentes fra, låst |
| `runtime.libv86`, `runtime.wasm`, `runtime.bios`, `runtime.vga_bios` | `path`, `sha256`, `size`, `source`, `license` |

## En profil

| Felt | Krav |
|---|---|
| `id` | `^[a-z0-9][a-z0-9-]{0,63}$`, unik |
| `type` | `teknisk_demo` eller `ekte_kildepost` |
| `binding` | `kind`; for ekte poster `entry_id`, `manifest` og eventuelt `artifact`. En teknisk demo kan ikke ha `entry_id`. |
| `emulator_commit` | Må være lik registerets commit |
| `resources` | Nøyaktig én disk (`hda`, `fda` eller `cdrom`) med `path`, `sha256`, `size` |
| `machine` | `memory_mib` 8–128 (piloten: 32), `vga_memory_mib`, `boot`, `acpi`, `network: "ingen"`, `mouse`, `sound`, `persist: false` |
| `ready_text` | Tekst som må stå på gjesteskjermen før økten regnes som startet |
| `start_timeout_seconds` | Tidsgrense for nedlasting og oppstart hver for seg |
| `rights` | Rettighetsgrunnlaget, i klartekst |
| `verified` | Bare for ekte poster: `true` først når en faktisk programtest er bestått og dokumentert |
| `test_status` | Hvor teststatus er dokumentert |

## Regler i koden (`lab/v86-core.js`)

- Bare parameteren `profil` leses fra adressen, og bare med en kjent ID. Disk-URL, proxy-URL, HTML eller
  skript fra adressen brukes aldri; andre parametre ignoreres.
- Ressursstier må matche `^v86/(runtime|demo)/[a-z0-9][a-z0-9._-]{0,63}$`, ligge på samme opphav og under
  `lab/v86/`. Ugyldige registre avvises i sin helhet.
- Hver fil kontrolleres mot størrelse og SHA-256 før bruk; `libv86.js` lastes med Subresource Integrity.
- En ekte kildepost får knapp bare når profilen er `ekte_kildepost`, har `entry_id`, `manifest`, `rights` og
  `verified: true`. **Ingen ekte poster har profil i denne piloten**, så ingen ekte post får knapp.
