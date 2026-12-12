/* Boxedwine-pilot: «Start Winamp» på den ene kvalifiserte kildeposten.
 *
 * Lastes bare i pilotbygget (scripts/build-boxedwine-pilot.py legger den inn i index.html der).
 * På alle andre sider og poster gjør skriptet ingenting synlig. Før brukeren trykker Start
 * hentes bare profilregisteret; motor, Wine og program hentes fra pilotpakken etter klikket og
 * brukes bare når størrelse og SHA-256 stemmer. */
(function () {
  "use strict";
  const Core = window.BootdiskBoxedwine;
  const root = document.documentElement;
  const PROFILES = "lab/boxedwine/profiles.json";
  const FRAME = "lab/boxedwine/kjorer.html";
  const requested = new URLSearchParams(location.search).get("entry");
  if (!Core || !requested || !/^[A-Za-z0-9-]{1,128}$/.test(requested)) return;

  const getJson = url => fetch(url, { credentials: "same-origin", redirect: "error", cache: "no-cache" })
    .then(response => { if (!response.ok) throw new Error(url + ": " + response.status); return response.json(); });

  Promise.all([getJson(PROFILES), getJson("data/" + requested.toLowerCase() + ".json")]).then(([data, entry]) => {
    const registry = Core.validateRegistry(data);
    const profile = Core.profileForEntry(registry, entry);
    root.dataset.boxedwineProfil = profile ? profile.id : "ingen";
    if (profile) mount(registry, profile);
    else if (!registry.ok) console.warn("Boxedwine-piloten er slått av:", registry.errors.join("; "));
  }).catch(() => { root.dataset.boxedwineProfil = "ingen"; });

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function button(id, text) {
    const node = element("button", "", text);
    node.type = "button";
    node.id = id;
    return node;
  }

  function mount(registry, profile) {
    const columns = document.querySelector(".entry-columns");
    if (!columns) return;
    const name = profile.label;
    const resources = Core.resourcesFor(registry, profile);
    const total = resources.reduce((sum, res) => sum + res.size, 0);

    const section = element("section", "boxedwine");
    section.id = "boxedwine";
    section.setAttribute("aria-labelledby", "boxedwine-heading");
    const heading = element("h2", "section-bar", "Prøv programmet i nettleseren");
    heading.id = "boxedwine-heading";
    const trial = element("span", "boxedwine-trial", "Forsøk");
    heading.append(" ", trial);

    const stage = element("div", "boxedwine-stage");
    stage.style.setProperty("--gjest-bredde", profile.run.width);
    stage.style.setProperty("--gjest-hoyde", profile.run.height);
    const card = element("div", "boxedwine-card");
    const title = element("p", "boxedwine-title");
    const detail = element("p", "boxedwine-detail");
    const progress = element("progress", "boxedwine-progress");
    progress.setAttribute("aria-label", "Nedlasting");
    const start = button("boxedwine-start", "Start " + name);
    start.className = "boxedwine-start";
    card.append(title, detail, progress, start);
    const screen = element("div", "boxedwine-screen");
    stage.append(screen, card);

    const controls = element("div", "boxedwine-controls");
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", "Styring av spilleren");
    const enlarge = button("boxedwine-forstorr", "Forstørr");
    const restart = button("boxedwine-omstart", "Start på nytt");
    const quit = button("boxedwine-avslutt", "Avslutt");
    controls.append(enlarge, restart, quit);
    const hint = element("p", "boxedwine-hint");
    const status = element("p", "boxedwine-status");
    status.setAttribute("role", "status");
    const touch = element("p", "boxedwine-touch", "Laget for mus og tastatur. På mobil kan du starte og se programmet, men knappene i Winamp er små og berøring er ikke ferdig testet.");
    section.append(heading, stage, controls, hint, status, touch);
    columns.prepend(section);

    let controller = null;
    let frameFocused = false;
    let enlarged = false;
    let measure = null;
    let startedAt = 0;

    const TEXT = {
      klar: [name, profile.summary + " Nedlasting ved start: " + Core.formatBytes(total) + "."],
      avsluttet: [name + " er avsluttet", "Ingenting er lagret. Du kan starte på nytt når du vil."],
      lukket: [name + " ble lukket", "Programmet ble lukket inne i spilleren, og maskinen er stoppet. Ingenting er lagret."],
      feil: ["Kunne ikke kjøre " + name, ""],
      laster: ["Laster ned", ""],
      starter: ["Starter " + name, "Starter maskinen …"],
    };

    function render(state, problem) {
      root.dataset.boxedwineState = state;
      root.dataset.boxedwineInstances = String(session.live);
      section.dataset.state = state;
      const running = state === "kjører";
      const busy = state === "laster" || state === "starter";
      if (!running) {
        title.textContent = TEXT[state][0];
        detail.textContent = problem ? problem.message || String(problem) : TEXT[state][1];
      }
      card.setAttribute("aria-hidden", running ? "true" : "false");
      start.hidden = busy || running;
      start.textContent = state === "klar" ? "Start " + name : state === "feil" ? "Prøv igjen" : "Start " + name + " igjen";
      progress.hidden = state !== "laster";
      restart.hidden = !running;
      quit.hidden = !(busy || running);
      quit.textContent = busy ? "Avbryt" : "Avslutt";
      enlarge.hidden = !running && !enlarged;
      controls.hidden = !(busy || running || enlarged);
      status.textContent = { laster: "Laster ned " + name + ".", starter: "Starter " + name + ".", "kjører": name + " kjører.",
        avsluttet: name + " er avsluttet.", lukket: name + " ble lukket.", feil: "Feil: " + detail.textContent }[state] || "";
      if (!busy && !running) frameFocused = false;
      renderHint();
    }

    function renderHint() {
      hint.hidden = session.state !== "kjører";
      hint.textContent = frameFocused
        ? "Trykk på spill-knappen i " + name + " for å høre testlyden. Esc tar deg tilbake til siden."
        : "Klikk i bildet for å bruke " + name + ". Trykk på spill-knappen i programmet for å høre testlyden.";
      section.classList.toggle("has-guest-focus", frameFocused);
    }

    // ---- Nedlasting og kontroll ----------------------------------------------------------

    async function fetchVerified(res, signal, stallMs, onBytes) {
      let timer;
      let stalled = false;
      const local = new AbortController();
      const forward = () => local.abort();
      signal.addEventListener("abort", forward);
      const alive = () => {
        clearTimeout(timer);
        timer = setTimeout(() => { stalled = true; local.abort(); }, stallMs);
      };
      try {
        alive();
        const response = await fetch(Core.resourceUrl(res.path, document.baseURI), { signal: local.signal, credentials: "same-origin", redirect: "error" });
        if (!response.ok) throw new Error("Fant ikke " + res.name + " (HTTP " + response.status + "). Pilotpakken er ufullstendig.");
        const bytes = new Uint8Array(res.size);
        const reader = response.body.getReader();
        let received = 0;
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          alive();
          if (received + value.length > res.size) {
            local.abort();
            throw new Error("Feil størrelse på " + res.name + ". Filen er ikke brukt.");
          }
          bytes.set(value, received);
          received += value.length;
          onBytes(value.length);
        }
        clearTimeout(timer);
        if (received !== res.size) throw new Error("Feil størrelse på " + res.name + ". Filen er ikke brukt.");
        const digest = Core.toHex(await crypto.subtle.digest("SHA-256", bytes));
        if (digest !== res.sha256) throw new Error("Kontrollsummen for " + res.name + " stemmer ikke. Filen er ikke brukt.");
        return bytes.buffer;
      } catch (error) {
        if (stalled) throw new Error("Nedlastingen av " + res.name + " stoppet opp. Sjekk nettforbindelsen og prøv igjen.");
        if (error instanceof TypeError) throw new Error("Fikk ikke hentet " + res.name + ". Sjekk nettforbindelsen og prøv igjen.");
        throw error;
      } finally {
        clearTimeout(timer);
        signal.removeEventListener("abort", forward);
      }
    }

    async function load() {
      if (!(window.crypto && crypto.subtle)) throw new Error("Piloten må åpnes over HTTPS eller fra localhost for å kunne kontrollere filene.");
      const mine = controller = new AbortController();
      let loaded = 0;
      const show = () => {
        if (controller !== mine || session.state !== "laster") return;
        progress.max = total;
        progress.value = loaded;
        detail.textContent = loaded < total ? Core.formatBytes(loaded) + " av " + Core.formatBytes(total) : "Kontrollerer filene …";
      };
      show();
      try {
        const buffers = await Promise.all(resources.map(res => fetchVerified(res, mine.signal, profile.run.stall_timeout_seconds * 1000, count => {
          loaded += count;
          show();
        })));
        measure.lastetMs = Math.round(performance.now() - startedAt);
        measure.byte = loaded;
        return Object.fromEntries(resources.map((res, index) => [res.key, buffers[index]]));
      } catch (error) {
        mine.abort(); // første feil stopper resten av nedlastingen
        throw error;
      }
    }

    // ---- Maskinen ------------------------------------------------------------------------

    function create(assets) {
      const frame = document.createElement("iframe");
      frame.className = "boxedwine-frame";
      frame.title = name + " (kjører i Boxedwine)";
      frame.setAttribute("sandbox", "allow-scripts"); // eget, tomt opphav: ingen tilgang til siden
      frame.allow = "autoplay";
      const channel = new MessageChannel();
      const machine = { frame, port: channel.port1, timer: null, settle: null };
      machine.ready = new Promise((resolve, reject) => { machine.settle = { resolve, reject }; });
      machine.ready.catch(() => {});
      machine.timer = setTimeout(() => machine.settle.reject(new Error(name + " kom ikke opp innen " + profile.run.start_timeout_seconds + " sekunder. Prøv igjen.")),
        profile.run.start_timeout_seconds * 1000);
      channel.port1.onmessage = event => receive(machine, event.data);
      frame.addEventListener("load", () => {
        if (!frame.contentWindow) return;
        // Kopier, ikke overføring: grunnfilene beholdes urørt for ren omstart.
        frame.contentWindow.postMessage({ type: "start", run: profile.run, js: assets.js, wasm: assets.wasm, app: assets.app, wine: assets.wine }, "*", [channel.port2]);
      }, { once: true });
      frame.src = FRAME;
      screen.replaceChildren(frame);
      root.dataset.boxedwineStartet = String(Number(root.dataset.boxedwineStartet || 0) + 1);
      return machine;
    }

    function receive(machine, message) {
      if (session.machine !== machine) return; // sene meldinger fra en fjernet maskin
      if (message.type === "fase") {
        if (session.state === "starter") detail.textContent = message.text;
      } else if (message.type === "vises") {
        machine.settle.resolve();
      } else if (message.type === "feil") {
        console.error("Boxedwine:", message.message);
        const error = new Error("Emulatoren stoppet med en feil. Prøv igjen.");
        if (session.state === "kjører") session.stop("feil", error);
        else machine.settle.reject(error);
      } else if (message.type === "lukket") {
        if (session.state === "kjører") finish("lukket");
      } else if (message.type === "fokus") {
        frameFocused = message.on === true && session.state === "kjører";
        renderHint();
      } else if (message.type === "slipp") {
        enlarge.focus();
      }
    }

    function destroy(machine) {
      clearTimeout(machine.timer);
      machine.port.onmessage = null;
      machine.port.close();
      machine.frame.remove();
      machine.settle.resolve();
    }

    async function ready(machine) {
      await machine.ready;
      clearTimeout(machine.timer);
    }

    const session = new Core.Session({ load, create, ready, destroy, abort: () => controller && controller.abort(), onState: render });

    async function launch(action) {
      measure = {};
      startedAt = performance.now();
      const begun = action();
      const ok = await begun;
      if (!ok) return;
      measure.klarMs = Math.round(performance.now() - startedAt);
      root.dataset.boxedwineMaling = JSON.stringify(measure);
      // Flytt bare fokus når brukeren ikke har gått videre til noe annet på siden.
      if (document.activeElement === document.body || section.contains(document.activeElement)) session.machine.frame.focus();
    }

    async function finish(state) {
      setEnlarged(false);
      if (await session.stop(state)) start.focus({ preventScroll: true });
    }

    // ---- Størrelse, fokus og tastatur -------------------------------------------------------

    // Bare CSS endres: rammen flyttes aldri i dokumentet, for det ville startet den på nytt.
    let hidden = [];
    function setEnlarged(on) {
      if (enlarged === on) return;
      enlarged = on;
      section.classList.toggle("is-enlarged", on);
      root.classList.toggle("boxedwine-enlarged", on);
      enlarge.textContent = on ? "Vanlig størrelse" : "Forstørr";
      enlarge.setAttribute("aria-pressed", String(on));
      if (on) {
        for (let node = section; node !== document.body; node = node.parentElement) {
          for (const other of node.parentElement.children) if (other !== node && !other.inert && other.tagName !== "SCRIPT") { other.inert = true; hidden.push(other); }
        }
      } else {
        for (const other of hidden) other.inert = false;
        hidden = [];
      }
      root.dataset.boxedwineForstorret = String(on);
    }

    start.addEventListener("click", () => {
      launch(() => session.start());
      quit.focus({ preventScroll: true });
    });
    restart.addEventListener("click", () => {
      launch(() => session.restart());
      quit.focus({ preventScroll: true });
    });
    quit.addEventListener("click", () => finish("avsluttet"));
    enlarge.addEventListener("click", () => setEnlarged(!enlarged));
    section.addEventListener("keydown", event => {
      // Piltastene blar ellers mellom kildeposter (app.js) og ville avsluttet programmet.
      if (event.key.startsWith("Arrow")) event.stopPropagation();
      if (event.key === "Escape" && enlarged) {
        setEnlarged(false);
        enlarge.focus();
      }
    });
    // Også når siden legges i tilbakebufferen: ingen lyd eller CPU-bruk etter navigasjon.
    window.addEventListener("pagehide", () => { if (session.busy) finish("avsluttet"); });

    render("klar");
    setEnlarged(false);
  }
})();
