/* Bootdisk v86-pilot: ren logikk uten DOM (profiler, stier, kontrollsummer, øktstyring).
 * Brukes av lab/v86-player.js i nettleseren og av tests/test_v86_pilot.py via Node.
 * Se docs/v86-poc/profilkontrakt.md. */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.BootdiskV86Core = api;
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const SCHEMA = "bootdisk-v86-profiles-1";
  const PROFILE_ID = /^[a-z0-9][a-z0-9-]{0,63}$/;
  // Bare kontrollerte, relative stier under lab/v86/runtime eller lab/v86/demo.
  const RESOURCE_PATH = /^v86\/(runtime|demo)\/[a-z0-9][a-z0-9._-]{0,63}$/;
  const SHA256 = /^[0-9a-f]{64}$/;
  const COMMIT = /^[0-9a-f]{40}$/;
  const TYPES = new Set(["teknisk_demo", "ekte_kildepost"]);
  const RUNTIME_KEYS = ["libv86", "wasm", "bios", "vga_bios"];
  const DISK_KEYS = new Set(["hda", "fda", "cdrom"]);
  const MAX_RESOURCE_BYTES = 64 * 1024 * 1024;

  function isSafeResourcePath(path) {
    if (typeof path !== "string" || !RESOURCE_PATH.test(path)) return false;
    if (path.includes("..") || path.includes("//")) return false;
    return true;
  }

  function checkResource(where, res, errors) {
    if (!res || typeof res !== "object") { errors.push(where + ": mangler"); return; }
    if (!isSafeResourcePath(res.path)) errors.push(where + ": ugyldig sti");
    if (typeof res.sha256 !== "string" || !SHA256.test(res.sha256)) errors.push(where + ": ugyldig SHA-256");
    if (!Number.isInteger(res.size) || res.size <= 0 || res.size > MAX_RESOURCE_BYTES) errors.push(where + ": ugyldig størrelse");
  }

  /** Startbar betyr: kan få en aktiv knapp. En ekte kildepost krever eksplisitt binding,
   * rettighetsgrunnlag og bestått test. Ingen ekte poster er startbare i denne piloten. */
  function isStartable(profile) {
    if (!profile || !TYPES.has(profile.type)) return false;
    if (profile.type === "teknisk_demo") return true;
    const b = profile.binding || {};
    return typeof b.entry_id === "string" && b.entry_id.length > 0 &&
      typeof b.manifest === "string" && b.manifest.length > 0 &&
      typeof profile.rights === "string" && profile.rights.length > 0 &&
      profile.verified === true;
  }

  function validateRegistry(data) {
    const errors = [];
    const profiles = new Map();
    if (!data || typeof data !== "object") return { ok: false, errors: ["profilregisteret er ikke et objekt"], profiles };
    if (data.schema !== SCHEMA) errors.push("ukjent skjema");
    const emu = data.emulator || {};
    if (!COMMIT.test(emu.upstream_commit || "")) errors.push("emulator: mangler fast commit");
    const runtime = data.runtime || {};
    for (const key of RUNTIME_KEYS) checkResource("runtime." + key, runtime[key], errors);
    if (!Array.isArray(data.profiles)) errors.push("profiles mangler");
    for (const p of data.profiles || []) {
      const id = p && p.id;
      if (typeof id !== "string" || !PROFILE_ID.test(id)) { errors.push("profil med ugyldig ID"); continue; }
      if (profiles.has(id)) { errors.push(id + ": dobbel ID"); continue; }
      const before = errors.length;
      if (!TYPES.has(p.type)) errors.push(id + ": ukjent type");
      if (p.emulator_commit !== emu.upstream_commit) errors.push(id + ": annen emulatorversjon enn registeret");
      const res = p.resources || {};
      const disks = Object.keys(res);
      if (disks.length !== 1 || !DISK_KEYS.has(disks[0])) errors.push(id + ": krever nøyaktig én disk (hda, fda eller cdrom)");
      for (const k of disks) checkResource(id + "." + k, res[k], errors);
      const m = p.machine || {};
      if (!Number.isInteger(m.memory_mib) || m.memory_mib < 8 || m.memory_mib > 128) errors.push(id + ": ugyldig minne");
      if (m.network !== "ingen") errors.push(id + ": piloten tillater ikke nettverk");
      if (m.persist !== false) errors.push(id + ": piloten lagrer ikke gjestedata");
      if (typeof p.ready_text !== "string" || p.ready_text.length < 4) errors.push(id + ": mangler ready_text");
      if (p.type === "teknisk_demo" && (p.binding || {}).entry_id) errors.push(id + ": en teknisk demo kan ikke bindes til en ekte kildepost");
      if (errors.length === before) profiles.set(id, p);
    }
    return { ok: errors.length === 0, errors, profiles, runtime, emulator: emu };
  }

  /** Les profil-ID fra adressen. Bare parameteren «profil» brukes; alt annet ignoreres,
   * og ingen sti, URL, HTML eller skript fra adressen brukes noen gang. */
  function resolveProfile(registry, search) {
    const params = new URLSearchParams(search || "");
    const all = params.getAll("profil");
    if (all.length === 0) return { error: "mangler" };
    if (all.length > 1) return { error: "ugyldig" };
    const id = all[0];
    if (!PROFILE_ID.test(id)) return { error: "ugyldig" };
    const profile = registry.profiles.get(id);
    if (!profile) return { error: "ukjent" };
    if (!isStartable(profile)) return { error: "ikke-startbar" };
    return { profile };
  }

  /** Profil for en ekte kildepost, eller null. Null betyr: ingen knapp. */
  function profileForEntry(registry, entryId) {
    if (!registry || !registry.profiles || typeof entryId !== "string") return null;
    for (const p of registry.profiles.values()) {
      if (p.type === "ekte_kildepost" && (p.binding || {}).entry_id === entryId && isStartable(p)) return p;
    }
    return null;
  }

  /** Alle ressurser en økt trenger, i fast rekkefølge. */
  function resourcesFor(registry, profile) {
    const list = RUNTIME_KEYS.map(key => Object.assign({ key }, registry.runtime[key]));
    for (const [key, res] of Object.entries(profile.resources)) list.push(Object.assign({ key, disk: true }, res));
    return list;
  }

  /** Avvis alt som ikke ligger på samme opphav og under lab/v86/. */
  function resolveResourceUrl(path, baseHref) {
    if (!isSafeResourcePath(path)) throw new Error("ugyldig ressurssti");
    const base = new URL(baseHref);
    const url = new URL(path, base);
    if (url.origin !== base.origin) throw new Error("ressurs utenfor nettstedet");
    const dir = base.pathname.replace(/[^/]*$/, "");
    if (!url.pathname.startsWith(dir + "v86/")) throw new Error("ressurs utenfor piloten");
    return url.href;
  }

  function toHex(buffer) {
    const bytes = new Uint8Array(buffer);
    let out = "";
    for (let i = 0; i < bytes.length; i++) out += bytes[i].toString(16).padStart(2, "0");
    return out;
  }

  function hexToBase64(hex) {
    let bin = "";
    for (let i = 0; i < hex.length; i += 2) bin += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
    return (typeof btoa === "function" ? btoa(bin) : Buffer.from(bin, "binary").toString("base64"));
  }

  function formatBytes(n) {
    if (n >= 1024 * 1024) return (n / (1024 * 1024)).toFixed(1).replace(".", ",") + " MB";
    if (n >= 1024) return Math.round(n / 1024) + " kB";
    return n + " byte";
  }

  /** Øktstyring. Avhengighetene (lasting, oppretting) settes inn slik at reglene kan prøves
   * uten nettleser; i nettleseren er de ekte v86-kall. Maks én maskin; en ny start eller et
   * sent lastesvar etter Avslutt forkastes ved hjelp av et generasjonsnummer. */
  function Session(deps) {
    this.deps = deps;
    this.state = "klar";
    this.generation = 0;
    this.machine = null;
    this.assets = null;
    this.live = 0;
  }

  Session.prototype.set = function (state, detail) {
    this.state = state;
    if (this.deps.onState) this.deps.onState(state, detail || null);
  };

  Session.prototype.start = async function () {
    if (this.state === "laster" || this.state === "starter" || this.state === "kjører" || this.state === "pause") return false;
    const gen = ++this.generation;
    this.set("laster");
    try {
      if (!this.assets) {
        const assets = await this.deps.load(gen);
        if (!this.current(gen)) return false;
        this.assets = assets;
      }
      await this.boot(gen);
      return this.current(gen);
    } catch (err) {
      if (!this.current(gen)) return false;
      await this.teardown();
      if (!this.current(gen)) return false;
      this.set("feil", err);
      return false;
    }
  };

  /** Hver asynkron grense kan ha sluppet til en Avslutt, en ny start eller en ny omstart.
   * Generasjonen kontrolleres derfor før hver tilstandsendring og før en maskin lages;
   * en foreldet operasjon gjør ingenting mer og rører aldri en nyere økt. */
  Session.prototype.current = function (gen) {
    return gen === this.generation;
  };

  Session.prototype.boot = async function (gen) {
    if (!this.current(gen)) return;
    this.set("starter");
    const machine = await this.deps.create(this.assets, gen);
    if (!this.current(gen)) { await this.deps.destroy(machine); return; }
    this.machine = machine;
    this.live++;
    await this.deps.ready(machine, gen);
    if (!this.current(gen)) return;
    this.set("kjører");
  };

  Session.prototype.pause = function () {
    if (this.state !== "kjører" || !this.machine) return false;
    this.deps.stop(this.machine);
    this.set("pause");
    return true;
  };

  Session.prototype.resume = function () {
    if (this.state !== "pause" || !this.machine) return false;
    this.deps.run(this.machine);
    this.set("kjører");
    return true;
  };

  /** Helt fersk økt: ny maskin fra uendret grunnimage, ikke varm omstart. */
  Session.prototype.restart = async function () {
    if (!this.assets || !(this.state === "kjører" || this.state === "pause" || this.state === "feil")) return false;
    const gen = ++this.generation;
    this.set("starter");
    await this.teardown();
    if (!this.current(gen)) return false; // Avslutt eller ny start mens den gamle maskinen ble revet ned
    try {
      await this.boot(gen);
      return this.current(gen);
    } catch (err) {
      if (!this.current(gen)) return false;
      await this.teardown();
      if (!this.current(gen)) return false;
      this.set("feil", err);
      return false;
    }
  };

  Session.prototype.quit = async function () {
    const gen = ++this.generation;
    if (this.deps.abort) this.deps.abort();
    this.assets = null; // slipp emulator, BIOS og disk fra minnet
    await this.teardown();
    if (!this.current(gen)) return; // en ny start kom mens nedrivingen pågikk
    this.set("avsluttet");
  };

  Session.prototype.teardown = async function () {
    const machine = this.machine;
    this.machine = null;
    if (machine) {
      this.live--;
      await this.deps.destroy(machine);
    }
  };

  return {
    SCHEMA, isSafeResourcePath, validateRegistry, resolveProfile, profileForEntry, isStartable,
    resourcesFor, resolveResourceUrl, toHex, hexToBase64, formatBytes, Session,
  };
});
