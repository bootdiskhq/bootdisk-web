// Workshop route keys encode source labels; they are not names printed on the CD.
function sourceLabel(entry) {
  const id = entry.source_entry ?? entry.entry;
  if (/^(?:[a-z0-9-]+--)?Feature(?:[0-9a-f]{2})+$/i.test(id)) return "Programomtale på CD-en";
  return /^(?:[a-z0-9-]+--)?Tool(?:[0-9a-f]{2})+$/i.test(id) ? "Verktøymenyen" : id;
}

/* Original RTF descriptions from the CD, as extracted by Ingest (bootdisk-source-documents-1).
 * The text is a source observation next to the menu description, never a replacement for it.
 * It is set as text, never parsed as HTML or RTF; `warning` is technical and not shown.
 * Every readable document gets its own closed box, also when the text equals the menu description. */
const RTF_PATH = /^store\/documents\/sha256\/([a-f0-9]{2})\/([a-f0-9]{64})\.rtf$/;

function sameSourceKey(a, b) {
  return Boolean(a && b) && a.manifest === b.manifest && a.entry === b.entry;
}

// Only Publish's own content-addressed store path becomes a link; anything else stays inert.
function publishedRtfPath(doc) {
  const original = doc.original ?? {};
  const match = RTF_PATH.exec(original.public_path ?? "");
  if (!match || match[1] !== match[2].slice(0, 2) || match[2] !== original.sha256 || doc.sha256 !== original.sha256) return null;
  if (original.media_type !== "application/rtf") return null;
  return original.public_path;
}

function formatFileSize(bytes) {
  if (!Number.isInteger(bytes) || bytes < 0) return null;
  if (bytes < 1024) return `${bytes} byte`;
  return `${new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 1 }).format(bytes / 1024)} kB`;
}

function sourceFileName(doc) {
  const name = String(doc.path ?? "").split(/[\\/]/).pop();
  return name || `${doc.original?.sha256 ?? "omtale"}.rtf`;
}

function renderSourceDocuments(entry, description) {
  const container = document.querySelector("#source-documents");
  if (!container) return;
  container.replaceChildren();
  // Whitespace-only differences are the same text; it is still readable, but labelled as such.
  const normalize = value => (value ?? "").replace(/\s+/g, " ").trim();
  const documents = (entry.source_documents ?? []).filter(doc => {
    if (!sameSourceKey(doc.key, entry.source_context?.key)) return false;
    return Boolean(publishedRtfPath(doc)) || (typeof doc.text === "string" && normalize(doc.text) !== "");
  });
  for (const doc of documents) {
    const href = publishedRtfPath(doc);
    const readable = typeof doc.text === "string" && normalize(doc.text) !== "";
    const block = document.createElement("div");
    block.className = "source-document";
    if (readable) {
      if (normalize(doc.text) === normalize(description)) {
        const note = document.createElement("p");
        note.className = "source-document-note";
        note.textContent = "Teksten i filen er den samme som menyomtalen over.";
        block.append(note);
      }
      // Native details/summary: closed by default, opened with click, Enter or Space, no script.
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = documents.length > 1 ? `Les tekstfilen fra CD-en (RTF): ${doc.path || sourceFileName(doc)}` : "Les tekstfilen fra CD-en (RTF)";
      const text = document.createElement("div");
      text.className = "rtf-source-text";
      text.textContent = doc.text;
      details.append(summary, text);
      block.append(details);
    } else {
      // Null, empty or blank text: the file may well hold text; it just cannot be shown yet.
      const note = document.createElement("p");
      note.className = "source-document-note";
      note.textContent = "Teksten i filen kan foreløpig ikke vises her, men originalfilen kan lastes ned.";
      block.append(note);
    }
    const file = document.createElement("p");
    file.className = "source-document-file";
    const meta = document.createElement("span");
    meta.className = "source-document-meta";
    meta.textContent = [doc.path || sourceFileName(doc), "RTF", formatFileSize(doc.original?.size)].filter(Boolean).join(" · ");
    if (href) {
      const link = document.createElement("a");
      link.href = href;
      link.download = sourceFileName(doc);
      link.type = "application/rtf";
      link.textContent = "Last ned originalfil";
      file.append(link, " ", meta);
    } else {
      meta.textContent = `${meta.textContent} · originalfilen er ikke tilgjengelig`;
      file.append(meta);
    }
    block.append(file);
    container.append(block);
  }
  container.hidden = !container.children.length;
}

/* Bootdisk Web deliberately consumes presentation data rather than archive internals.
 * The frontend is disposable: Catalog owns identity and Publish owns web assets. */
function requestedEntry() {
  const parameters = new URLSearchParams(window.location.search);
  // Without an entry parameter index.html is the Bootdisk front page (landing.js).
  if (!parameters.has("entry")) return null;
  const requested = parameters.get("entry");
  // Entry ids become filenames only after strict validation; source values never become paths.
  if (!/^(?:[a-z0-9]+(?:-[a-z0-9]+)*--)?[a-z][a-z0-9]{0,63}$/i.test(requested)) throw Object.assign(new Error(`Invalid entry id: ${requested}`), { unknownEntry: true });
  return requested.toLowerCase();
}

function derivative(asset, kind = "thumbnail") {
  return asset?.derivatives?.find(item => item.kind === kind);
}

function assetFor(assets, kind) {
  return assets.find(asset => asset.kind === kind);
}

function statusLabel(status, identificationStatus, sourceStatus) {
  if (status === "pending" && sourceStatus === "documented") return "Oppgitt på CD-en";
  if (identificationStatus === "interpreted") return "Foreløpig identifisering";
  return { identified: "Identifisert", pending: "Venter på identifisering" }[status] ?? "Ukjent";
}

function entryName(entry) {
  return entry?.software_name ?? entry?.editorial_title ?? entry?.entry;
}

function preferredDescription(software, language = "nb-NO") {
  const descriptions = software?.descriptions ?? [];
  return descriptions.find(item => item.language === language)?.text ?? descriptions[0]?.text;
}

function bindArrowNavigation(previous, next) {
  document.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const destination = event.key === "ArrowLeft" ? previous : event.key === "ArrowRight" ? next : null;
    if (!destination) return;
    window.location.href = `index.html?entry=${encodeURIComponent(destination.entry)}`;
  });
}

function setMetadata(name, version, entry, curatedDescription) {
  const title = `${name}${version ? ` ${version}` : ""} — Bootdisk`;
  const description = curatedDescription ?? `${name}${version ? ` ${version}` : ""} fra ${entry.medium ?? "Bootdisk-arkivet"}, kildepost ${sourceLabel(entry)}.`;
  const url = new URL("index.html", "https://bootdisk.no/");
  url.searchParams.set("entry", entry.entry);
  document.title = title;
  document.querySelector("#page-description").content = description;
  document.querySelector("#canonical-url").href = url.href;
  document.querySelector("#og-title").content = title;
  document.querySelector("#og-description").content = description;
  document.querySelector("#og-url").content = url.href;
}

/* Bootdisk → collection → medium → entry. The registry only adds names and links; if it
 * cannot be read the entry still renders, with the archive as its parent. */
function breadcrumbTrail(entry, name, registry) {
  const trail = [{ label: "Bootdisk", href: "./" }];
  const collection = registry ? collectionForPublication(registry, entry.publication) : null;
  trail.push(collection ? { label: collection.title, href: collectionHref(collection) } : { label: "Alle kildeposter", href: "archive.html" });
  if (entry.medium) trail.push({ label: entry.medium, href: entry.medium_id ? `archive.html?medium=${encodeURIComponent(entry.medium_id)}` : "archive.html" });
  trail.push({ label: name, href: null });
  return trail;
}

function renderBreadcrumbs(trail) {
  const list = document.querySelector("#entry-breadcrumbs");
  list.replaceChildren(...trail.map(item => {
    const element = document.createElement("li");
    if (item.href) {
      const link = document.createElement("a");
      link.href = item.href;
      link.textContent = item.label;
      element.append(link);
    } else {
      element.textContent = item.label;
      element.setAttribute("aria-current", "page");
    }
    return element;
  }));
}

function sourceInvestigationExplanation(entry) {
  const catalog = entry.source_catalog;
  const key = entry.source_context?.key;
  if (!key || catalog?.key?.manifest !== key.manifest || catalog?.key?.entry !== key.entry) return null;
  const text = catalog?.file_association?.explanation?.explanation;
  return typeof text === "string" && text.trim() ? text : null;
}

/* «Åpne omtalen i CD-menyen» only when the static menu was built from this post's own
 * manifest (see cdMenuRoute in collection-core.js). Otherwise the post is unchanged. */
function renderCdMenuLink(entry, menus, addGuide) {
  const route = typeof cdMenuRoute === "function" ? cdMenuRoute(menus, entry) : null;
  if (!route) return;
  const paragraph = document.createElement("p");
  paragraph.className = "disc-menu-links";
  const link = document.createElement("a");
  link.href = route;
  link.className = "disc-menu-launch";
  link.textContent = "Åpne omtalen i CD-menyen →";
  const digest = menus.media[entry.medium_id].articles?.[entry.entry];
  if (typeof digest === "string" && /^[a-f0-9]{64}$/.test(digest)) {
    const article = document.createElement("a");
    article.className = "disc-menu-launch";
    article.href = `artikler/${digest}.pdf`;
    article.textContent = "Les artikkelen (PDF)";
    addGuide(article);
  }
  paragraph.append(link);
  document.querySelector(".entry-head").append(paragraph);
}

/* Designforsøket (cd-uttrykk.css): sidemeny med nabopostene på samme CD, slik programsidene i
 * K-CD-menyen viste valgene i samme del av menyen. Bygges bare fra den allerede lastede
 * indeksen, i indeksens rekkefølge; ingen nye forespørsler. */
const CD_SIDEMENU_REACH = 5;
function renderCdSidemenu(index, entry) {
  const menu = document.querySelector("#cd-sidemenu");
  if (!menu || !entry.medium_id) return;
  const rows = index.entries.filter(item => item.medium_id === entry.medium_id);
  const position = rows.findIndex(item => item.entry === entry.entry);
  if (position < 0) return;
  const start = Math.max(0, Math.min(position - CD_SIDEMENU_REACH, rows.length - (2 * CD_SIDEMENU_REACH + 1)));
  const shown = rows.slice(start, start + 2 * CD_SIDEMENU_REACH + 1);
  const label = entry.medium ?? rows[position].medium ?? entry.medium_id;
  const cdHref = `archive.html?medium=${encodeURIComponent(entry.medium_id)}`;
  const heading = menu.querySelector("#cd-sidemenu-medium");
  heading.textContent = label;
  heading.href = cdHref;
  menu.querySelector("#cd-sidemenu-position").textContent = `Post ${position + 1} av ${rows.length} på CD-en`;
  menu.querySelector("#cd-sidemenu-list").replaceChildren(...shown.map(row => {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = `index.html?entry=${encodeURIComponent(row.entry)}`;
    link.textContent = entryName(row);
    if (row.entry === entry.entry) link.setAttribute("aria-current", "page");
    item.append(link);
    return item;
  }));
  const all = menu.querySelector("#cd-sidemenu-all");
  all.href = cdHref;
  all.textContent = `Alle ${rows.length} poster på ${label}`;
  menu.hidden = false;
}

async function render() {
  const entryId = requestedEntry();
  if (!entryId) {
    // Forsiden: «Forside» er gjeldende side i hovedmenyen.
    document.querySelector('.site-nav a[href="./"]')?.setAttribute("aria-current", "page");
    return;
  }
  const dataUrl = `data/${entryId}.json`;
  const registryRequest = typeof loadRegistry === "function" ? loadRegistry().catch(error => { console.warn(error); return null; }) : Promise.resolve(null);
  const menusRequest = typeof loadCdMenus === "function" ? loadCdMenus() : Promise.resolve(null);
  const [response, indexResponse] = await Promise.all([fetch(dataUrl, { cache: "no-cache" }), fetch("data/index.json", { cache: "no-cache" })]);
  if (!response.ok) throw Object.assign(new Error(`Cannot load ${dataUrl}: ${response.status}`), { unknownEntry: response.status === 404 });
  if (!indexResponse.ok) throw new Error(`Cannot load archive index: ${indexResponse.status}`);
  const [entry, index] = await Promise.all([response.json(), indexResponse.json()]);
  const software = entry.software?.[0];
  const name = software?.software_name ?? entry.editorial_title ?? entry.entry;
  const curatedVersion = software?.version && software.version !== "unknown" ? software.version : null;
  const discVersion = entry.source_context?.version?.value;
  const knownVersion = curatedVersion || discVersion;
  const version = knownVersion ?? "Ikke oppgitt";
  const description = entry.source_context?.description?.value ?? preferredDescription(software);
  const sourceEntry = sourceLabel(entry);

  document.querySelector("#source-context").textContent = `${entry.publication ?? "KOMPUTER FOR ALLE"} · ${entry.medium ?? "K-CD 15/2001"} · ${sourceEntry}`;
  document.querySelector("#software-name").textContent = name;
  document.querySelector("#software-version").textContent = !curatedVersion && discVersion ? `Versjon oppgitt på CD-en: ${discVersion}` : knownVersion ? `versjon ${version}` : version;
  const descriptionElement = document.querySelector("#software-description");
  if (description) descriptionElement.textContent = description;
  else descriptionElement.textContent = "Ingen entydig omtale er hentet fra CD-en ennå.";
  document.querySelector("#description-label").hidden = !entry.source_context?.description;
  renderSourceDocuments(entry, description);
  const notes = [];
  if (entry.curation_status === "pending" && entry.source_catalog?.status !== "documented") notes.push("Navnet er hentet fra CD-menyen. Programidentitet, versjon og utgave er ikke bekreftet.");
  const sourceIssues = entry.source_context?.issues?.value ?? [];
  if (sourceIssues.includes("shared_warning_control_not_runtime_tested")) notes.push("Programfilen finnes på CD-en. Den gamle installasjonsmenyen har overlappende knapper; klikkoppførselen er ikke testet. Bildet er original menyillustrasjon fra CD-en.");
  const investigation = sourceInvestigationExplanation(entry);
  if (investigation) notes.push(investigation);
  if (!investigation && sourceIssues.some(issue => issue !== "shared_warning_control_not_runtime_tested")) notes.push("CD-menyen har motstridende eller manglende filhenvisninger. Innholdstilknytningen må undersøkes nærmere.");
  const note = document.querySelector("#source-note");
  note.textContent = notes.join(" ");
  note.hidden = !notes.length;
  document.querySelector("#fact-name").textContent = name;
  document.querySelector("#fact-version").textContent = version;
  document.querySelector("#fact-entry").textContent = sourceEntry;
  document.querySelector("#fact-medium").textContent = entry.medium ?? "—";
  document.querySelector("#fact-status").textContent = statusLabel(entry.curation_status, software?.status, entry.source_catalog?.status);
  setMetadata(name, knownVersion, entry, description);
  renderBreadcrumbs(breadcrumbTrail(entry, name, await registryRequest));
  document.querySelector("#fact-kind").textContent = ({application: "Program", game: "Spill", course: "Kurs / veiledning", image_collection: "Bildesamling", font_collection: "Skriftpakke", reference: "Oppslagsverk"})[software?.content_kind] ?? "Ukjent";
  document.querySelector("#fact-distribution").textContent = ({full: "Fullversjon", demo: "Demo", trial: "Prøveversjon", update: "Oppdatering", unknown: "Ukjent"})[software?.distribution_kind] ?? "Ukjent";

  const position = index.entries.findIndex(item => item.entry === entry.entry);
  if (position < 0) throw new Error(`Entry missing from archive index: ${entry.entry}`);
  const previous = index.entries[position - 1];
  const next = index.entries[position + 1];
  if (previous) {
    const link = document.querySelector("#previous-entry");
    link.href = `index.html?entry=${encodeURIComponent(previous.entry)}`;
    link.textContent = `← ${entryName(previous)}`;
    link.setAttribute("aria-label", `Forrige post: ${entryName(previous)} (${sourceLabel(previous)})`);
    link.title = entryName(previous);
    link.hidden = false;
  }
  if (next) {
    const link = document.querySelector("#next-entry");
    link.href = `index.html?entry=${encodeURIComponent(next.entry)}`;
    link.textContent = `${entryName(next)} →`;
    link.setAttribute("aria-label", `Neste post: ${entryName(next)} (${sourceLabel(next)})`);
    link.title = entryName(next);
    link.hidden = false;
  }
  bindArrowNavigation(previous, next);
  renderCdSidemenu(index, entry);

  const icon = assetFor(entry.assets ?? [], "icon") ?? assetFor(entry.assets ?? [], "screenshot");
  const shot = assetFor(entry.assets ?? [], "screenshot");
  const iconImage = derivative(icon) ?? icon?.original;
  const shotImage = derivative(shot) ?? shot?.original;
  if (iconImage?.public_path) {
    const iconElement = document.querySelector("#software-icon");
    iconElement.src = iconImage.public_path;
    iconElement.alt = "";
    iconElement.hidden = false;
  }
  if (shotImage?.public_path) {
    const screenshot = document.querySelector("#software-shot");
    screenshot.src = shotImage.public_path;
    screenshot.alt = `Bilde fra CD-menyen: ${name}`;
    document.querySelector("#screenshot-frame").hidden = false;
  }
  const guides = document.querySelector("#entry-guides");
  function addGuide(link) {
    const item = document.createElement("li");
    item.append(link);
    guides.querySelector("ul").append(item);
    guides.hidden = false;
  }
  const course = entry.course_pdf ?? entry.article_pdf;
  if (course && /^[a-f0-9]{64}$/.test(course.sha256) && entry.occurrences?.some(
    file => file.path === course.source_path && file.artifact_id === "artifact:sha256:" + course.sha256
  )) {
    const link = document.createElement("a");
    link.className = "disc-menu-launch";
    link.href = `${entry.course_pdf ? "kurs" : "artikler"}/${course.sha256}.pdf`;
    link.textContent = entry.course_pdf ? "Les kurset (PDF)" : "Les artikkelen (PDF)";
    addGuide(link);
  }
  for (const pdf of entry.source_pdfs ?? []) {
    if (!/^[a-f0-9]{64}$/.test(pdf.sha256) || !entry.occurrences?.some(
      o => o.path === pdf.source_path && o.artifact_id === "artifact:sha256:" + pdf.sha256
    ) || [entry.course_pdf?.sha256, entry.article_pdf?.sha256].includes(pdf.sha256)) continue;
    const link = document.createElement("a");
    link.href = `store/pdf/${pdf.sha256}.pdf`;
    link.textContent = /årsregister/i.test(entry.editorial_title) ? "Les årsregisteret (PDF)" :
      entry.source_pdfs.length === 1 ? `Les ${name} (PDF)` : pdf.source_path.split("/").pop();
    addGuide(link);
  }
  renderCdMenuLink(entry, await menusRequest, addGuide);
  document.querySelector("main").setAttribute("aria-busy", "false");
}

render().catch(error => {
  console.error(error);
  // A failed entry must not keep the front page's title or canonical URL.
  document.title = "Arkivposten ble ikke funnet — Bootdisk";
  document.querySelector("#canonical-url")?.remove();
  const robots = document.createElement("meta");
  robots.name = "robots";
  robots.content = "noindex";
  document.head.append(robots);
  document.querySelector("#software-name").textContent = error.unknownEntry ? "Fant ikke arkivposten" : "Kunne ikke laste arkivpost";
  document.querySelector("#software-version").textContent = error.unknownEntry ? "Lenken er ugyldig eller utdatert." : "Sjekk at frontend-data og /store er tilgjengelig.";
  document.querySelector("#source-context").textContent = "ARKIVPOST";
  document.querySelector("#software-description").textContent = "Gå til alle kildeposter for å finne det du lette etter.";
  const documents = document.querySelector("#source-documents");
  if (documents) documents.hidden = true;
  const alert = document.querySelector("#entry-error");
  alert.textContent = error.unknownEntry ? "Det finnes ingen arkivpost med denne adressen." : "Arkivposten kunne ikke lastes.";
  alert.hidden = false;
  document.querySelector(".window").hidden = true;
  document.querySelector(".entry-navigation").hidden = true;
  document.querySelector("main").setAttribute("aria-busy", "false");
});
