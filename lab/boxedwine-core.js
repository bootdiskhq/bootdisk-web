/* Boxedwine-pilot: ren logikk uten DOM (profiler, stier, økt). Brukes av
 * lab/boxedwine-spiller.js i nettleseren og av tests/test_boxedwine_pilot.py via Node.
 * Se docs/boxedwine-winamp/profil.md. */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.BootdiskBoxedwine = api;
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const SCHEMA = "bootdisk-boxedwine-profiles-1";
  const ID = /^[a-z0-9][a-z0-9-]{0,63}$/;
  const ENTRY = /^(?:[a-z0-9]+(?:-[a-z0-9]+)*--)?[A-Za-z][A-Za-z0-9]{0,63}$/;
  const SHA256 = /^[0-9a-f]{64}$/;
  const MANIFEST = /^sha256:[0-9a-f]{64}$/;
  const COMMIT = /^[0-9a-f]{40}$/;
  // Bare kontrollerte filer i pilotpakken. Ingen adresse kommer noen gang fra nettadressen.
  const PATH = /^lab\/boxedwine\/kjorefiler\/[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}$/;
  const GUEST_EXE = /^C:\\[A-Za-z0-9 ._\\-]+\.exe$/;
  const GUEST_ARG = /^(?:\/ADD|C:\\[A-Za-z0-9 ._\\-]+)$/;
  const MAX_BYTES = 128 * 1024 * 1024;
  const ENGINE_KEYS = ["js", "wasm"];

  function resourceErrors(where, res) {
    const errors = [];
    if (!res || typeof res !== "object") return [where + ": mangler"];
    if (typeof res.path !== "string" || !PATH.test(res.path) || res.path.includes("..")) errors.push(where + ": ugyldig sti");
    if (typeof res.sha256 !== "string" || !SHA256.test(res.sha256)) errors.push(where + ": ugyldig SHA-256");
    if (!Number.isInteger(res.size) || res.size <= 0 || res.size > MAX_BYTES) errors.push(where + ": ugyldig størrelse");
    return errors;
  }

  function profileErrors(p) {
    const errors = [];
    const id = p && p.id;
    if (typeof id !== "string" || !ID.test(id)) return ["profil med ugyldig ID"];
    const b = p.binding || {};
    if (typeof b.entry !== "string" || !ENTRY.test(b.entry)) errors.push("ugyldig kildepost");
    if (typeof b.source_manifest !== "string" || !MANIFEST.test(b.source_manifest)) errors.push("ugyldig manifest");
    for (const key of ["installer", "program"]) {
      if (!SHA256.test((b[key] || {}).sha256 || "") || !Number.isInteger((b[key] || {}).size)) errors.push(key + ": mangler hash eller størrelse");
    }
    errors.push(...resourceErrors("programpakke", p.package));
    const r = p.run || {};
    if (typeof r.exe !== "string" || !GUEST_EXE.test(r.exe) || r.exe.includes("..")) errors.push("ugyldig programsti");
    if (!Array.isArray(r.args) || r.args.some(a => typeof a !== "string" || !GUEST_ARG.test(a) || a.includes(".."))) errors.push("ugyldige argumenter");
    if (!Number.isInteger(r.width) || !Number.isInteger(r.height) || r.width < 320 || r.width > 1024 || r.height < 200 || r.height > 768) errors.push("ugyldig oppløsning");
    if (!Array.isArray(r.activate) || r.activate.length !== 2 || !r.activate.every(Number.isInteger) || r.activate[0] < 0 || r.activate[1] < 0 || r.activate[0] >= r.width || r.activate[1] >= r.height) errors.push("ugyldig aktiveringspunkt");
    if (r.network !== "ingen") errors.push("piloten tillater ikke nettverk");
    if (r.persist !== false) errors.push("piloten lagrer ikke gjestedata");
    for (const key of ["stall_timeout_seconds", "start_timeout_seconds"]) if (!Number.isInteger(r[key]) || r[key] < 1 || r[key] > 300) errors.push("ugyldig " + key);
    if (p.status !== "forsok") errors.push("ukjent teststatus");
    return errors.map(text => id + ": " + text);
  }

  function validateRegistry(data) {
    const errors = [];
    const profiles = new Map();
    if (!data || typeof data !== "object" || data.schema !== SCHEMA) return { ok: false, errors: ["ukjent profilregister"], profiles };
    const engine = data.engine || {};
    if (!COMMIT.test(engine.commit || "")) errors.push("motor: mangler fast commit");
    for (const key of ENGINE_KEYS) errors.push(...resourceErrors("motor." + key, (engine.files || {})[key]));
    errors.push(...resourceErrors("wine", data.wine));
    if (!Array.isArray(data.profiles)) errors.push("profiles mangler");
    for (const p of Array.isArray(data.profiles) ? data.profiles : []) {
      const found = profileErrors(p);
      if (!found.length && profiles.has(p.id)) found.push(p.id + ": dobbel ID");
      if (found.length) errors.push(...found);
      else profiles.set(p.id, p);
    }
    return { ok: errors.length === 0, errors, profiles, engine, wine: data.wine };
  }

  /** Profilen for én bestemt kildepost, eller null (ingen knapp). Både post-ID og manifest
   * må stemme: en senere innlesing av samme post gir ikke stilltiende samme startknapp. */
  function profileForEntry(registry, entry) {
    if (!registry || !registry.ok || !entry) return null;
    const key = (entry.source_context || {}).key || {};
    for (const p of registry.profiles.values()) {
      if (p.binding.entry !== entry.entry || p.binding.source_manifest !== key.manifest) continue;
      const installer = (entry.occurrences || []).some(o => o.artifact_id === "artifact:sha256:" + p.binding.installer.sha256);
      if (installer) return p;
    }
    return null;
  }

  function resourcesFor(registry, profile) {
    return [
      Object.assign({ key: "js", name: "motoren" }, registry.engine.files.js),
      Object.assign({ key: "wasm", name: "motoren (WebAssembly)" }, registry.engine.files.wasm),
      Object.assign({ key: "app", name: "programpakken" }, profile.package),
      Object.assign({ key: "wine", name: "Wine-filsystemet" }, registry.wine),
    ];
  }

  function resourceUrl(path, baseHref) {
    if (typeof path !== "string" || !PATH.test(path) || path.includes("..")) throw new Error("Ugyldig ressurssti.");
    const base = new URL(baseHref);
    const url = new URL(path, base);
    if (url.origin !== base.origin) throw new Error("Ressurs utenfor nettstedet.");
    return url.href;
  }

  function toHex(buffer) {
    return Array.from(new Uint8Array(buffer), b => b.toString(16).padStart(2, "0")).join("");
  }

  function formatBytes(n) {
    if (n >= 1e6) return (n / 1e6).toFixed(1).replace(".", ",") + " MB";
    return Math.round(n / 1e3) + " kB";
  }

  /** Økt: klar → laster → starter → kjører → avsluttet | lukket | feil. Høyst én maskin.
   *
   * Hver asynkrone grense kan ha sluppet til Avslutt, ny start eller omstart. Derfor får hver
   * operasjon et generasjonsnummer, og nummeret kontrolleres etter hver await før tilstand
   * endres eller en maskin lages. En foreldet operasjon rydder bare etter seg selv. */
  class Session {
    constructor(deps) {
      this.deps = deps;
      this.state = "klar";
      this.generation = 0;
      this.machine = null;
      this.assets = null;
      this.closing = null;
    }

    get live() { return this.machine ? 1 : 0; }
    get busy() { return this.state === "laster" || this.state === "starter" || this.state === "kjører"; }
    current(generation) { return generation === this.generation; }

    set(state, detail) {
      this.state = state;
      this.deps.onState(state, detail || null);
    }

    async start() {
      if (this.busy) return false;
      return this.run(++this.generation);
    }

    /** Ny maskin fra de samme, uendrede grunnfilene. */
    async restart() {
      if (this.state !== "kjører" && this.state !== "starter") return false;
      const generation = ++this.generation;
      this.set("starter");
      await this.teardown();
      if (!this.current(generation)) return false;
      return this.run(generation);
    }

    async run(generation) {
      let machine = null;
      try {
        if (!this.assets) {
          this.set("laster");
          const assets = await this.deps.load(generation);
          if (!this.current(generation)) return false;
          this.assets = assets;
        }
        if (this.state !== "starter") this.set("starter");
        machine = await this.deps.create(this.assets, generation);
        if (!this.current(generation)) {
          await this.deps.destroy(machine);
          return false;
        }
        this.machine = machine;
        await this.deps.ready(machine, generation);
        if (!this.current(generation)) return false;
        this.set("kjører");
        return true;
      } catch (error) {
        if (!this.current(generation)) return false;
        await this.stop("feil", error);
        return false;
      }
    }

    /** Avslutt, feil eller at programmet selv lukket seg. Slipper maskin og filer. */
    async stop(state, detail) {
      const generation = ++this.generation;
      this.deps.abort();
      this.assets = null;
      await this.teardown();
      if (!this.current(generation)) return false;
      this.set(state || "avsluttet", detail);
      return true;
    }

    async teardown() {
      const machine = this.machine;
      this.machine = null;
      // Alle som river ned, venter på samme nedriving. Ellers kunne en ny start slippe forbi.
      if (machine) this.closing = Promise.resolve(this.deps.destroy(machine));
      await this.closing;
    }
  }

  return { SCHEMA, validateRegistry, profileForEntry, resourcesFor, resourceUrl, toHex, formatBytes, Session };
});
