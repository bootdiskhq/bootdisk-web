/* Kjøreramme: én Boxedwine-maskin i et eget, sandkasset dokument (uten allow-same-origin).
 *
 * Rammen henter ingenting selv (CSP: connect-src 'none'). Motor, Wine-filsystem og
 * programpakke kommer ferdig kontrollert fra foreldresiden gjennom én MessagePort. Når
 * foreldresiden fjerner rammen, forsvinner CPU-arbeid, lyd, tidtakere og lyttere med den. */
"use strict";
var Module;
(function () {
  let port = null;

  const tell = (type, extra) => { if (port) port.postMessage(Object.assign({ type }, extra)); };
  const fail = message => tell("feil", { message: String(message).slice(0, 300) });

  window.addEventListener("message", function receive(event) {
    if (event.source !== window.parent || !event.data || event.data.type !== "start" || !event.ports[0]) return;
    window.removeEventListener("message", receive);
    port = event.ports[0];
    boot(event.data);
  });

  // Escape er alltid veien ut, og når aldri gjesten. Registrert før motorens egne lyttere.
  window.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    tell("slipp");
  }, true);
  window.addEventListener("focus", () => {
    document.getElementById("canvas").focus({ preventScroll: true });
    tell("fokus", { on: true });
  });
  window.addEventListener("blur", () => tell("fokus", { on: false }));
  window.addEventListener("error", event => fail(event.message || "ukjent feil"));
  window.addEventListener("unhandledrejection", event => fail((event.reason && event.reason.message) || event.reason));

  function boot(job) {
    const screen = document.getElementById("boxedwine-webgl-canvas-0");
    const input = document.getElementById("canvas");
    let context = null;
    let shown = false;
    let closedTimer = null;

    // Ett ensfarget bilde er bare bakgrunnen: programmet er ikke kommet opp ennå, eller er lukket.
    const isBlank = pixels => {
      const first = pixels[0];
      for (let i = 1; i < pixels.length; i++) if (pixels[i] !== first) return false;
      return true;
    };

    function present(width, height, buffer) {
      if (screen.width !== width) screen.width = width;
      if (screen.height !== height) screen.height = height;
      context = context || screen.getContext("2d");
      context.putImageData(new ImageData(new Uint8ClampedArray(buffer), width, height), 0, 0);
      const blank = isBlank(new Uint32Array(buffer));
      if (!blank) {
        clearTimeout(closedTimer);
        closedTimer = null;
        if (!shown) {
          shown = true;
          setTimeout(() => {
            activate();
            tell("vises");
          }, 700); // da er alle vinduene tegnet
        }
      } else if (shown && !closedTimer) {
        closedTimer = setTimeout(() => tell("lukket"), 1500);
      }
    }

    // Motoren holder lyden av til første museklikk, og Winamp starter med equalizeren aktiv, så
    // hurtigtastene virker ikke. Brukeren har allerede trykket «Start»: ett klikk på den tomme
    // tittellinjen i hovedvinduet (run.activate) slår på begge deler, også uten mus.
    function activate() {
      if (typeof Module._boxedwineEmscriptenMouseButton !== "function") return;
      for (const down of [1, 0]) Module._boxedwineEmscriptenMouseButton(down, 0, run.activate[0], run.activate[1], 0);
    }

    const run = job.run;
    Module = {
      canvas: input,
      thisProgram: "./boxedwine",
      arguments: ["-root", "/root", "-zip", "/program.zip", "-zip", "/wine.zip",
        "-resolution", run.width + "x" + run.height, "-audioFreq", "22050", "-disableHideCursor",
        "/bin/wine", run.exe].concat(run.args),
      wasmBinary: job.wasm,
      boxedwineNetworking: { enabled: false },
      boxedwinePresentSoftwareFrame: present,
      print: () => {},
      printErr: () => {},
      onAbort: reason => fail("Motoren stoppet: " + reason),
      onExit: () => tell("lukket"),
      preRun: [function () {
        const FS = Module.FS;
        FS.mkdirTree("/root");
        FS.createDataFile("/", "program.zip", new Uint8Array(job.app), true, true, true);
        FS.createDataFile("/", "wine.zip", new Uint8Array(job.wine), true, true, true);
        job = null;
        tell("fase", { text: "Starter Wine og Winamp …" });
      }],
    };
    const url = URL.createObjectURL(new Blob([job.js], { type: "text/javascript" }));
    const script = document.createElement("script");
    script.src = url;
    script.onload = () => URL.revokeObjectURL(url);
    script.onerror = () => fail("Motorfilen kunne ikke startes.");
    document.body.append(script);
  }
})();
