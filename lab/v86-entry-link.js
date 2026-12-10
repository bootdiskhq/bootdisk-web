/* Bootdisk v86-pilot: «Prøv i nettleseren» på en ekte kildepost.
 * Lastes bare i pilotbygget (scripts/build-v86-pilot.py legger det inn i index.html der).
 * En ekte post får en knapp først når lab/v86/profiles.json har en eksplisitt, startbar
 * profil for nøyaktig denne posten. Uten profil vises ingenting: ingen død eller
 * misvisende knapp. Ingen emulatorfiler lastes her. */
(function () {
  "use strict";
  const Core = window.BootdiskV86Core;
  const ENTRY_ID = /^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/;
  const entryId = new URLSearchParams(location.search).get("entry");
  const root = document.documentElement;
  if (!Core || !entryId || !ENTRY_ID.test(entryId)) return;

  fetch("lab/v86/profiles.json", { credentials: "same-origin", redirect: "error" })
    .then(response => response.ok ? response.json() : null)
    .then(data => {
      const registry = data ? Core.validateRegistry(data) : null;
      const profile = registry && registry.ok ? Core.profileForEntry(registry, entryId) : null;
      root.dataset.v86EntryProfile = profile ? profile.id : "ingen";
      if (!profile) return;
      const host = document.querySelector(".entry-description");
      if (!host) return;
      const box = document.createElement("div");
      box.className = "v86-launch";
      const link = document.createElement("a");
      link.className = "v86-launch-button";
      link.href = "lab/v86.html?profil=" + encodeURIComponent(profile.id);
      link.textContent = "Prøv i nettleseren";
      const note = document.createElement("p");
      note.className = "v86-launch-note";
      note.textContent = "Forsøk. Kjører i nettleseren din med v86 etter at du trykker Start.";
      box.append(link, note);
      host.appendChild(box);
    })
    .catch(() => { root.dataset.v86EntryProfile = "ingen"; });
})();
