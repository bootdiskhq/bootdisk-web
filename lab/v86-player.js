/* Bootdisk v86-pilot: spilleren på lab/v86.html.
 * Ingenting av emulatoren, BIOS eller disken lastes før brukeren trykker «Start demonstrasjon».
 * Alle filer kommer fra pilotpakken på samme nettsted og kontrolleres mot SHA-256 i
 * lab/v86/profiles.json før bruk. Gjesten får ikke nettverk, mus, lyd eller lagring. */
(function () {
  "use strict";
  const Core = window.BootdiskV86Core;
  const $ = id => document.getElementById(id);

  const el = {
    intro: $("v86-intro"), title: $("v86-title"), label: $("v86-label"), summary: $("v86-summary"),
    size: $("v86-size"), memory: $("v86-memory"), error: $("v86-profile-error"), player: $("v86-player"),
    status: $("v86-status"), detail: $("v86-detail"), screen: $("v86-skjerm"), inner: $("v86-screen-inner"),
    start: $("v86-start"), pause: $("v86-pause"), restart: $("v86-restart"), quit: $("v86-quit"),
    keyhint: $("v86-keyhint"), back: $("v86-back"), measure: $("v86-measure"),
  };

  let registry = null;
  let profile = null;
  let controller = null;
  let libv86Promise = null;
  let measure = null;

  const STATE_TEXT = {
    klar: "Klar. Ingenting er lastet ned ennå.",
    laster: "Laster ned og kontrollerer emulatorfilene …",
    starter: "Starter maskinen …",
    kjører: "Maskinen kjører.",
    pause: "Pause. Maskinen står stille.",
    avsluttet: "Avsluttet. Maskinen er stoppet og fjernet.",
    feil: "Kunne ikke starte demonstrasjonen.",
  };

  function setState(state, detail) {
    document.documentElement.dataset.v86State = state;
    document.documentElement.dataset.v86Instances = String(session.live);
    el.player.dataset.state = state;
    el.status.textContent = STATE_TEXT[state] || state;
    el.detail.textContent = detail ? norskFeil(detail) : "";
    el.detail.hidden = !detail;
    const active = state === "kjører" || state === "pause";
    el.start.hidden = active || state === "laster" || state === "starter";
    el.start.disabled = state === "laster" || state === "starter";
    el.start.textContent = state === "feil" ? "Prøv igjen" : (state === "avsluttet" ? "Start demonstrasjon igjen" : "Start demonstrasjon");
    el.pause.hidden = !active;
    el.pause.textContent = state === "pause" ? "Fortsett" : "Pause";
    el.pause.setAttribute("aria-pressed", state === "pause" ? "true" : "false");
    el.restart.hidden = !(active || (state === "feil" && session.assets));
    el.quit.hidden = state === "klar" || state === "avsluttet";
    el.screen.hidden = !(active || state === "starter");
    el.screen.setAttribute("aria-label", state === "pause" ? "Emulert skjerm (pause)" : "Emulert skjerm. Klikk eller trykk her for å sende tastetrykk til maskinen.");
    const keyboard = state === "kjører" && document.activeElement === el.screen;
    if (session.machine) session.machine.keyboard_set_enabled(keyboard);
    document.body.classList.toggle("v86-keyboard-active", keyboard);
    if (state === "kjører") fitScreen();
  }

  function norskFeil(err) {
    if (!err) return "";
    if (typeof err === "string") return err;
    return err.message || String(err);
  }

  // ---- Lasting --------------------------------------------------------------------------

  async function sha256(buffer) {
    if (!(window.crypto && crypto.subtle)) {
      throw new Error("Nettleseren gir ikke tilgang til kontrollsummer her. Piloten må åpnes over HTTPS eller fra localhost.");
    }
    return Core.toHex(await crypto.subtle.digest("SHA-256", buffer));
  }

  async function fetchVerified(res, signal, onBytes) {
    const url = Core.resolveResourceUrl(res.path, document.baseURI);
    let response;
    try {
      response = await fetch(url, { signal, redirect: "error", credentials: "same-origin" });
    } catch (err) {
      if (err && err.name === "AbortError") throw err;
      throw new Error("Fikk ikke kontakt med nettstedet for å hente " + fileName(res.path) + ". Sjekk nettforbindelsen og prøv igjen.");
    }
    if (!response.ok) throw new Error("Mangler " + fileName(res.path) + " (HTTP " + response.status + "). Pilotpakken er ufullstendig.");
    const buffer = await response.arrayBuffer();
    onBytes(buffer.byteLength);
    if (buffer.byteLength !== res.size) throw new Error(fileName(res.path) + " har feil størrelse (" + buffer.byteLength + " byte, ventet " + res.size + "). Filen er ikke brukt.");
    if (await sha256(buffer) !== res.sha256) throw new Error(fileName(res.path) + " stemmer ikke med forventet kontrollsum. Filen er ikke brukt.");
    return buffer;
  }

  function fileName(path) { return path.split("/").pop(); }

  function loadLibv86(res) {
    if (window.V86) return Promise.resolve();
    if (libv86Promise) return libv86Promise;
    const url = Core.resolveResourceUrl(res.path, document.baseURI);
    libv86Promise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = url;
      script.integrity = "sha256-" + Core.hexToBase64(res.sha256);
      script.onload = () => window.V86 ? resolve() : reject(new Error("libv86.js lastet, men emulatoren mangler."));
      script.onerror = () => {
        script.remove();
        libv86Promise = null;
        reject(new Error("libv86.js mangler eller stemmer ikke med forventet kontrollsum. Filen er ikke brukt."));
      };
      document.head.appendChild(script);
    });
    return libv86Promise;
  }

  async function load() {
    controller = new AbortController();
    const signal = controller.signal;
    const list = Core.resourcesFor(registry, profile);
    const t0 = performance.now();
    let loaded = 0;
    const total = list.reduce((n, r) => n + r.size, 0);
    let failed = false;
    const progress = bytes => {
      loaded += bytes;
      if (failed || session.state !== "laster") return;
      el.detail.hidden = false;
      el.detail.textContent = "Lastet " + Core.formatBytes(loaded) + " av " + Core.formatBytes(total) + ".";
    };
    const timeoutMs = (profile.start_timeout_seconds || 30) * 1000;
    let timer;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => {
        controller.abort();
        reject(new Error("Nedlastingen tok mer enn " + (timeoutMs / 1000) + " sekunder. Prøv igjen."));
      }, timeoutMs);
    });
    try {
      const work = Promise.all(list.map(res => res.key === "libv86"
        ? loadLibv86(res).then(() => { progress(res.size); return null; })
        : fetchVerified(res, signal, progress)));
      const buffers = await Promise.race([work, timeout]).catch(err => {
        // Første feil vinner: stopp de andre nedlastingene, og la dem ikke overskrive meldingen.
        failed = true;
        controller.abort();
        throw err;
      });
      const byKey = {};
      list.forEach((res, i) => { byKey[res.key] = buffers[i]; });
      const module = await WebAssembly.compile(byKey.wasm);
      const diskKey = list.find(r => r.disk).key;
      measure = { downloadMs: Math.round(performance.now() - t0), bytes: total, transferred: transferredBytes() };
      return { module, bios: byKey.bios, vga_bios: byKey.vga_bios, diskKey, disk: byKey[diskKey] };
    } catch (err) {
      if (err && err.name === "AbortError") throw new Error("Nedlastingen ble avbrutt.");
      throw err;
    } finally {
      clearTimeout(timer);
    }
  }

  function transferredBytes() {
    let n = 0;
    for (const e of performance.getEntriesByType("resource")) {
      if (e.name.includes("/v86/runtime/") || e.name.includes("/v86/demo/")) n += e.transferSize || 0;
    }
    return n;
  }

  // ---- Maskinen -------------------------------------------------------------------------

  function resetScreen() {
    el.inner.textContent = "";
    const text = document.createElement("div");
    text.className = "v86-text";
    text.setAttribute("aria-hidden", "true");
    const canvas = document.createElement("canvas");
    canvas.className = "v86-canvas";
    canvas.setAttribute("aria-hidden", "true");
    el.inner.append(text, canvas);
    el.inner.style.transform = "";
    el.screen.style.height = "";
  }

  function create(assets) {
    resetScreen();
    const m = profile.machine;
    const options = {
      wasm_fn: env => WebAssembly.instantiate(assets.module, env).then(instance => instance.exports),
      memory_size: m.memory_mib * 1024 * 1024,
      vga_memory_size: m.vga_memory_mib * 1024 * 1024,
      screen_container: el.inner,
      bios: { buffer: assets.bios.slice(0) },
      vga_bios: { buffer: assets.vga_bios.slice(0) },
      acpi: !!m.acpi,
      autostart: true,
      disable_mouse: true,
      disable_speaker: true,
    };
    // Ny kopi av grunnimaget hver gang: endringer i en økt følger aldri med til neste.
    options[assets.diskKey] = { buffer: assets.disk.slice(0) };
    const emulator = new window.V86(options);
    emulator.keyboard_set_enabled(document.activeElement === el.screen);
    window.__bootdiskV86Started = (window.__bootdiskV86Started || 0) + 1;
    return emulator;
  }

  function screenText() {
    const text = el.inner.querySelector(".v86-text");
    return text ? text.textContent : "";
  }

  function ready(emulator, gen) {
    const timeoutMs = (profile.start_timeout_seconds || 30) * 1000;
    const t0 = performance.now();
    return new Promise((resolve, reject) => {
      const check = () => {
        if (gen !== session.generation) return resolve();
        if (screenText().includes(profile.ready_text)) {
          if (measure) measure.bootMs = Math.round(performance.now() - t0);
          showMeasure();
          return resolve();
        }
        if (performance.now() - t0 > timeoutMs) {
          return reject(new Error("Maskinen viste ikke oppstartsbildet innen " + (timeoutMs / 1000) + " sekunder. Prøv «Start på nytt» eller «Prøv igjen»."));
        }
        setTimeout(check, 100);
      };
      check();
    });
  }

  async function destroy(emulator) {
    try { emulator.keyboard_set_enabled(false); } catch (e) { /* allerede borte */ }
    try { await emulator.destroy(); } catch (e) { /* allerede borte */ }
    // En sen nedriving av en gammel maskin skal ikke tømme skjermen til en nyere økt.
    if (!session.machine && session.state !== "starter") el.inner.textContent = "";
    document.documentElement.dataset.v86Instances = String(session.live);
  }

  function showMeasure() {
    if (!measure) return;
    el.measure.hidden = false;
    el.measure.textContent = "Første nedlasting " + Core.formatBytes(measure.bytes) +
      " (" + measure.downloadMs + " ms" + (measure.transferred ? ", " + Core.formatBytes(measure.transferred) + " overført" : ", fra hurtigbuffer") +
      "), oppstart til første skjermbilde " + (measure.bootMs != null ? measure.bootMs + " ms" : "–") + ".";
    document.documentElement.dataset.v86Measure = JSON.stringify(measure);
  }

  const session = new Core.Session({
    load, create, ready, destroy,
    stop: emulator => emulator.stop(),
    run: emulator => emulator.run(),
    abort: () => controller && controller.abort(),
    onState: setState,
  });

  // ---- Skalering --------------------------------------------------------------------------

  function fitScreen() {
    const text = el.inner.querySelector(".v86-text");
    if (!text || !text.offsetWidth) return;
    const avail = el.screen.clientWidth;
    const scale = Math.min(1, avail / text.offsetWidth);
    el.inner.style.transform = scale < 1 ? "scale(" + scale.toFixed(4) + ")" : "";
    el.screen.style.height = Math.ceil(text.offsetHeight * scale) + "px";
  }

  if (window.ResizeObserver) new ResizeObserver(() => fitScreen()).observe(el.player);

  // ---- Tastatur -----------------------------------------------------------------------------

  el.screen.addEventListener("focus", () => {
    if (!session.machine) return;
    session.machine.keyboard_set_enabled(session.state === "kjører");
    document.body.classList.toggle("v86-keyboard-active", session.state === "kjører");
  });
  el.screen.addEventListener("blur", () => {
    if (session.machine) session.machine.keyboard_set_enabled(false);
    document.body.classList.remove("v86-keyboard-active");
  });
  el.screen.addEventListener("mousedown", () => el.screen.focus());
  // Esc slipper tastaturet før v86 ser tasten. Lytteren ligger i fangstfasen på window.
  window.addEventListener("keydown", event => {
    if (event.key === "Escape" && document.activeElement === el.screen) {
      event.preventDefault();
      event.stopImmediatePropagation();
      (el.pause.hidden ? el.quit : el.pause).focus();
    }
  }, true);

  // ---- Knapper ----------------------------------------------------------------------------

  el.start.addEventListener("click", () => { session.start().then(ok => { if (ok) el.screen.focus(); }); });
  el.pause.addEventListener("click", () => {
    if (session.state === "pause") { session.resume(); el.screen.focus(); } else session.pause();
  });
  el.restart.addEventListener("click", () => { session.restart().then(ok => { if (ok) el.screen.focus(); }); });
  el.quit.addEventListener("click", () => { session.quit().then(() => el.start.focus()); });
  window.addEventListener("pagehide", () => { session.quit(); });

  // ---- Profil ------------------------------------------------------------------------------

  function profileError(text) {
    el.error.hidden = false;
    el.error.textContent = text;
    el.intro.hidden = true;
    el.player.hidden = true;
    document.documentElement.dataset.v86State = "ugyldig-profil";
  }

  async function init() {
    let data;
    try {
      const response = await fetch("v86/profiles.json", { credentials: "same-origin", redirect: "error" });
      if (!response.ok) throw new Error("HTTP " + response.status);
      data = await response.json();
    } catch (err) {
      return profileError("Fant ikke startprofilene for piloten. Ingenting er startet.");
    }
    registry = Core.validateRegistry(data);
    if (!registry.ok) return profileError("Startprofilene er ugyldige (" + registry.errors.join("; ") + "). Ingenting er startet.");
    const found = Core.resolveProfile(registry, location.search);
    if (found.error) {
      const msg = {
        mangler: "Ingen startprofil er valgt. Gå til prøveposten og velg «Prøv i nettleseren».",
        ugyldig: "Adressen har en ugyldig startprofil. Bare kjente profiler kan startes.",
        ukjent: "Ukjent startprofil. Bare kjente, kontrollerte profiler kan startes.",
        "ikke-startbar": "Denne profilen er ikke godkjent for start ennå.",
      }[found.error];
      return profileError(msg + " Ingenting er lastet ned eller startet.");
    }
    profile = found.profile;
    el.title.textContent = profile.title;
    el.label.textContent = profile.label;
    el.summary.textContent = profile.summary;
    const total = Core.resourcesFor(registry, profile).reduce((n, r) => n + r.size, 0);
    el.size.textContent = Core.formatBytes(total);
    el.memory.textContent = profile.machine.memory_mib + " MiB";
    if (profile.binding && profile.binding.kind === "provepost") {
      el.back.href = profile.binding.sample_page;
      el.back.hidden = false;
      el.back.addEventListener("click", event => {
        // Tilbake i historikken bevarer prøvepostens visning; ellers vanlig lenke.
        if (document.referrer && new URL(document.referrer).pathname.endsWith("/" + profile.binding.sample_page)) {
          event.preventDefault();
          history.back();
        }
      });
    }
    el.intro.hidden = false;
    el.player.hidden = false;
    setState("klar");
  }

  init();
})();
