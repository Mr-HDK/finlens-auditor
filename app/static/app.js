const form = document.querySelector("#review-form");
const languageSelect = document.querySelector("#language-select");
const evidenceInputs = [...document.querySelectorAll(".evidence-input")];
const sourceTruthInput = document.querySelector("#source_truth_files");
const resultsTitle = document.querySelector("#run-title");
const statusEl = document.querySelector("#status");
const runsEl = document.querySelector("#runs");
const stagesEl = document.querySelector("#stages");
const overviewEl = document.querySelector("#tab-overview");
const riskListEl = document.querySelector("#risk-list");
const documentListEl = document.querySelector("#document-list");
const exportsEl = document.querySelector("#tab-exports");
const metricDocs = document.querySelector("#metric-docs");
const metricRisks = document.querySelector("#metric-risks");
const metricQuality = document.querySelector("#metric-quality");
const metricOcr = document.querySelector("#metric-ocr");
const preflightSummary = document.querySelector("#preflight-summary");
const preflightWarnings = document.querySelector("#preflight-warnings");
const ocrBadge = document.querySelector("#ocr-badge");
const llmBadge = document.querySelector("#llm-badge");
const refreshRuns = document.querySelector("#refresh-runs");
const riskSeverityFilter = document.querySelector("#risk-severity-filter");
const riskStateFilter = document.querySelector("#risk-state-filter");
const docQualityFilter = document.querySelector("#doc-quality-filter");
const docTypeFilter = document.querySelector("#doc-type-filter");
const docOcrFilter = document.querySelector("#doc-ocr-filter");
const docFindingFilter = document.querySelector("#doc-finding-filter");

let pollTimer = null;
let currentRun = null;
let capabilities = null;
let currentLanguage = localStorage.getItem("finlens-language") || "fr";

const I18N = {
  fr: {
    tagline: "Assistant de revue documentaire",
    language: "Langue",
    corpusTitle: "Corpus a analyser",
    selectFiles: "Selection fichiers",
    selectFolder: "Selection dossier",
    sourceTitle: "Source de verite",
    optional: "optionnel",
    sourceHint: "Contrat, budget ou reference",
    waitingCorpus: "Corpus en attente.",
    waitingCorpusTitle: "En attente du corpus",
    waitingCorpusDetail: "La revue affichera ici les priorites, la source de verite et les preuves faibles.",
    analysisMode: "Mode d'analyse IA",
    noLlm: "Sans LLM",
    localHeuristics: "Heuristiques locales",
    localGpuCpu: "GPU/CPU integre",
    serverApi: "Serveur/API",
    advancedSettings: "Parametres avances",
    model: "Modele",
    ocrLanguages: "Langues OCR",
    ocrChecking: "OCR: verification",
    llmUntested: "LLM: non teste",
    startReview: "Demarrer la revue",
    recentRuns: "Runs recents",
    refresh: "Rafraichir",
    newReview: "Nouvelle revue",
    statusReady: "pret",
    processedCorpus: "corpus traite",
    priorityRisks: "risques prioritaires",
    avgQuality: "qualite moyenne",
    ocrRequired: "OCR requis",
    overview: "Vue d'ensemble",
    riskQueue: "File de risques",
    allSeverities: "Toutes severites",
    high: "Haute",
    medium: "Moyenne",
    low: "Basse",
    allStates: "Tous les etats",
    todo: "A revoir",
    validated: "Valide",
    ignored: "Ignore",
    allQualities: "Toutes qualites",
    allTypes: "Tous types",
    allOcr: "Tous OCR",
    extractionOk: "Extraction OK",
    ocrError: "OCR / erreur",
    allSignals: "Tous signaux",
    withSignal: "Avec signal",
    withoutSignal: "Sans signal",
    blocked: "bloque",
    failed: "erreur",
    upload: "upload",
    queued: "en file",
    running: "en cours",
    completed: "termine",
    reviewBlocked: "Revue bloquee",
    unknownError: "Erreur inconnue",
    preparingReview: "Preparation de la revue",
    uploadPipeline: "Upload et lancement du pipeline.",
    ocrAvailable: "OCR: disponible",
    ocrPartial: "OCR: partiel",
    ocrUnknown: "OCR: inconnu",
    llmDisabled: "LLM: desactive",
    ollamaConnected: "Ollama: connecte",
    ollamaUnavailable: "Ollama: non joignable",
    apiConfigured: "API: configuree",
    apiMissing: "API: a renseigner",
    review: "Revue",
    docs: "docs",
    risks: "risques",
    uploadStage: "Upload",
    extractionStage: "Extraction",
    qualityStage: "Qualite",
    analysisStage: "Analyse",
    comparisonStage: "Comparaison",
    priority: "Priorite",
    highRiskCount: "risque(s) haute severite",
    noHighRisk: "Aucun risque haut",
    severitySummary: "moyens, {low} bas. Les signaux restent a valider par un auditeur.",
    sourceTruth: "Source de verite",
    comparisonActive: "Comparaison active sur le corpus.",
    comparisonInactive: "Aucune comparaison active.",
    weakEvidence: "Preuves faibles",
    manualControl: "Controle a faire avant toute conclusion finale.",
    llm: "LLM",
    heuristicLocal: "Analyse heuristique locale.",
    textSentProvider: "Texte envoye au fournisseur configure.",
    noRiskList: "Aucune file active",
    risksAfterAnalysis: "Les risques apparaitront apres l'analyse.",
    noRisk: "Aucun risque",
    noRiskFilter: "Aucun signal ne correspond aux filtres actuels.",
    action: "Action",
    noDocument: "Aucun document",
    docsWillAppear: "Le corpus analyse apparaitra ici.",
    noDocFilter: "Aucune piece ne correspond aux filtres actuels.",
    corpusRole: "Corpus de revue",
    docType: "Type",
    amount: "Montant",
    amountMissing: "Montant non detecte",
    date: "Date",
    dateMissing: "Non detectee",
    extraction: "Extraction",
    comparison: "Comparaison",
    showExtractedText: "Voir texte extrait",
    noExport: "Aucun export disponible",
    exportsAfterReview: "Les exports seront disponibles a la fin d'une revue.",
    jsonExport: "Export JSON",
    jsonExportDetail: "Schema complet, risk queue, progression et etats.",
    markdownExport: "Rapport Markdown",
    markdownExportDetail: "Executive summary et details documentaires.",
    selectCorpus: "Selectionner au moins une piece dans le corpus.",
    emptyFile: "Une piece est vide.",
    noSourceTruth: "Aucune source de verite: l'analyse se fera sans comparaison.",
    largeBatch: "Lot volumineux: faire un pilot batch avant analyse complete.",
    ocrPartialWarning: "OCR partiel: les scans peuvent rester bloques.",
    corpusPending: "Corpus en attente.",
    piecesCorpus: "piece(s) corpus",
    sources: "source(s)",
    comparisonOn: "comparaison active",
    comparisonOff: "sans comparaison",
    sourceTruthReference: "reference utilisee pour le corpus",
    inactive: "inactive",
    comparisonSignals: "signal(aux) de comparaison",
    noAutomaticSignal: "aucun signal automatique",
  },
  en: {
    tagline: "Document review assistant",
    language: "Language",
    corpusTitle: "Corpus to analyze",
    selectFiles: "Select files",
    selectFolder: "Select folder",
    sourceTitle: "Source of truth",
    optional: "optional",
    sourceHint: "Contract, budget, or reference",
    waitingCorpus: "Waiting for corpus.",
    waitingCorpusTitle: "Waiting for corpus",
    waitingCorpusDetail: "Priorities, source-of-truth status, and weak evidence will appear here.",
    analysisMode: "AI analysis mode",
    noLlm: "No LLM",
    localHeuristics: "Local heuristics",
    localGpuCpu: "Local GPU/CPU",
    serverApi: "Server/API",
    advancedSettings: "Advanced settings",
    model: "Model",
    ocrLanguages: "OCR languages",
    ocrChecking: "OCR: checking",
    llmUntested: "LLM: untested",
    startReview: "Start review",
    recentRuns: "Recent runs",
    refresh: "Refresh",
    newReview: "New review",
    statusReady: "ready",
    processedCorpus: "corpus processed",
    priorityRisks: "priority risks",
    avgQuality: "average quality",
    ocrRequired: "OCR required",
    overview: "Overview",
    riskQueue: "Risk queue",
    allSeverities: "All severities",
    high: "High",
    medium: "Medium",
    low: "Low",
    allStates: "All states",
    todo: "To review",
    validated: "Validated",
    ignored: "Ignored",
    allQualities: "All quality levels",
    allTypes: "All types",
    allOcr: "All OCR",
    extractionOk: "Extraction OK",
    ocrError: "OCR / error",
    allSignals: "All signals",
    withSignal: "With signal",
    withoutSignal: "Without signal",
    blocked: "blocked",
    failed: "error",
    upload: "upload",
    queued: "queued",
    running: "running",
    completed: "done",
    reviewBlocked: "Review blocked",
    unknownError: "Unknown error",
    preparingReview: "Preparing review",
    uploadPipeline: "Uploading and starting pipeline.",
    ocrAvailable: "OCR: available",
    ocrPartial: "OCR: partial",
    ocrUnknown: "OCR: unknown",
    llmDisabled: "LLM: disabled",
    ollamaConnected: "Ollama: connected",
    ollamaUnavailable: "Ollama: unavailable",
    apiConfigured: "API: configured",
    apiMissing: "API: missing",
    review: "Review",
    docs: "docs",
    risks: "risks",
    uploadStage: "Upload",
    extractionStage: "Extraction",
    qualityStage: "Quality",
    analysisStage: "Analysis",
    comparisonStage: "Comparison",
    priority: "Priority",
    highRiskCount: "high-severity risk(s)",
    noHighRisk: "No high risk",
    severitySummary: "medium, {low} low. Signals still require auditor validation.",
    sourceTruth: "Source of truth",
    comparisonActive: "Comparison active on the corpus.",
    comparisonInactive: "No comparison active.",
    weakEvidence: "Weak evidence",
    manualControl: "Manual validation is required before any final conclusion.",
    llm: "LLM",
    heuristicLocal: "Local heuristic analysis.",
    textSentProvider: "Text sent to the configured provider.",
    noRiskList: "No active queue",
    risksAfterAnalysis: "Risks will appear after analysis.",
    noRisk: "No risk",
    noRiskFilter: "No signal matches the current filters.",
    action: "Action",
    noDocument: "No document",
    docsWillAppear: "The analyzed corpus will appear here.",
    noDocFilter: "No document matches the current filters.",
    corpusRole: "Review corpus",
    docType: "Type",
    amount: "Amount",
    amountMissing: "Amount not detected",
    date: "Date",
    dateMissing: "Not detected",
    extraction: "Extraction",
    comparison: "Comparison",
    showExtractedText: "Show extracted text",
    noExport: "No export available",
    exportsAfterReview: "Exports will be available after a review completes.",
    jsonExport: "JSON export",
    jsonExportDetail: "Full schema, risk queue, progress, and states.",
    markdownExport: "Markdown report",
    markdownExportDetail: "Executive summary and document details.",
    selectCorpus: "Select at least one document in the corpus.",
    emptyFile: "One document is empty.",
    noSourceTruth: "No source of truth: analysis will run without comparison.",
    largeBatch: "Large batch: run a pilot batch before a full review.",
    ocrPartialWarning: "Partial OCR: scans may remain blocked.",
    corpusPending: "Waiting for corpus.",
    piecesCorpus: "corpus item(s)",
    sources: "source(s)",
    comparisonOn: "comparison active",
    comparisonOff: "without comparison",
    sourceTruthReference: "reference used for the corpus",
    inactive: "inactive",
    comparisonSignals: "comparison signal(s)",
    noAutomaticSignal: "no automatic signal",
  },
};

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const warnings = computePreflight().blocking;
  if (warnings.length) {
    renderPreflight();
    statusEl.textContent = statusLabel("blocked");
    return;
  }
  const formData = new FormData(form);
  formData.delete("evidence_files");
  formData.delete("source_truth_files");
  evidenceInputs.forEach((input) => {
    [...input.files].forEach((file) => {
      formData.append("evidence_files", file, file.webkitRelativePath || file.name);
    });
  });
  [...sourceTruthInput.files].forEach((file) => {
    formData.append("source_truth_files", file, file.name);
  });
  statusEl.textContent = statusLabel("upload");
  overviewEl.innerHTML = emptyState(t("preparingReview"), t("uploadPipeline"));

  const response = await fetch("/api/runs", { method: "POST", body: formData });
  if (!response.ok) {
    const error = await response.json();
    statusEl.textContent = statusLabel("failed");
    overviewEl.innerHTML = emptyState(t("reviewBlocked"), error.detail || t("unknownError"));
    return;
  }
  const payload = await response.json();
  watchRun(payload.run_id);
  loadRuns();
});

languageSelect.value = currentLanguage;
languageSelect.addEventListener("change", () => {
  currentLanguage = languageSelect.value;
  localStorage.setItem("finlens-language", currentLanguage);
  applyLanguage();
  renderPreflight();
  updateLlmBadge();
  if (currentRun) {
    renderRun();
  } else {
    renderOverview();
  }
});

evidenceInputs.forEach((input) => input.addEventListener("change", renderPreflight));
sourceTruthInput.addEventListener("change", renderPreflight);
form.querySelectorAll('input[name="llm_mode"]').forEach((input) => {
  input.addEventListener("change", () => {
    updateLlmBadge();
    renderPreflight();
  });
});

refreshRuns.addEventListener("click", loadRuns);
[riskSeverityFilter, riskStateFilter].forEach((input) => input.addEventListener("change", renderRisks));
[docQualityFilter, docTypeFilter, docOcrFilter, docFindingFilter].forEach((input) => {
  input.addEventListener("change", renderDocuments);
});

document.querySelectorAll(".tab").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.add("hidden"));
    button.classList.add("active");
    document.querySelector(`#tab-${button.dataset.tab}`).classList.remove("hidden");
  });
});

async function loadCapabilities() {
  try {
    const response = await fetch("/api/capabilities");
    capabilities = await response.json();
    const ocrReady = capabilities.ocr.tesseract_available && capabilities.ocr.pdf_renderer_available;
    ocrBadge.textContent = ocrReady ? t("ocrAvailable") : t("ocrPartial");
    ocrBadge.className = `badge ${ocrReady ? "ok" : "warn"}`;
    updateLlmBadge();
  } catch {
    ocrBadge.textContent = t("ocrUnknown");
    ocrBadge.className = "badge warn";
  }
}

function updateLlmBadge() {
  const mode = selectedLlmMode();
  if (mode === "none") {
    llmBadge.textContent = t("llmDisabled");
    llmBadge.className = "badge";
    return;
  }
  if (mode === "ollama") {
    const ready = capabilities?.llm?.ollama?.available;
    llmBadge.textContent = ready ? t("ollamaConnected") : t("ollamaUnavailable");
    llmBadge.className = `badge ${ready ? "ok" : "warn"}`;
    return;
  }
  const configured = capabilities?.llm?.openai_compatible_configured;
  llmBadge.textContent = configured ? t("apiConfigured") : t("apiMissing");
  llmBadge.className = `badge ${configured ? "ok" : "warn"}`;
}

async function loadRuns() {
  const response = await fetch("/api/runs");
  const payload = await response.json();
  runsEl.innerHTML = "";
  payload.runs.forEach((run) => {
    const button = document.createElement("button");
    button.className = "run-link";
    button.type = "button";
    button.innerHTML = `<strong>${run.id}</strong><br>${statusLabel(run.status)} | ${run.document_count} ${t("docs")} | ${run.risk_count || 0} ${t("risks")}`;
    button.addEventListener("click", () => watchRun(run.id));
    runsEl.appendChild(button);
  });
}

function watchRun(runId) {
  clearInterval(pollTimer);
  resultsTitle.textContent = `${t("review")} ${runId}`;
  poll(runId);
  pollTimer = setInterval(() => poll(runId), 1800);
}

async function poll(runId) {
  const response = await fetch(`/api/runs/${runId}`);
  if (!response.ok) return;
  currentRun = await response.json();
  renderRun();
  if (["completed", "failed"].includes(currentRun.status)) {
    clearInterval(pollTimer);
    loadRuns();
  }
}

function renderRun() {
  const run = currentRun;
  statusEl.textContent = statusLabel(run.status);
  const summary = run.summary;
  metricDocs.textContent = `${summary.evidence_processed}/${summary.evidence_total}`;
  metricRisks.textContent = summary.risk_total;
  metricQuality.textContent = summary.quality_average ?? "-";
  metricOcr.textContent = summary.ocr_required;
  renderStages();
  renderOverview();
  renderRisks();
  renderDocuments();
  renderExports();
}

function renderStages() {
  if (!currentRun?.stages) {
    stagesEl.innerHTML = "";
    return;
  }
  stagesEl.innerHTML = Object.entries(currentRun.stages)
    .map(([name, stage]) => {
      const total = stage.total || 0;
      const progress = total ? Math.round((stage.processed / total) * 100) : 0;
      return `
        <div class="stage ${escapeHtml(stage.status)}">
          <div>
            <strong>${labelStage(name)}</strong>
            <span>${escapeHtml(stage.status)}</span>
          </div>
          <progress max="100" value="${progress}"></progress>
        </div>
      `;
    })
    .join("");
}

function renderOverview() {
  if (!currentRun) {
    overviewEl.innerHTML = emptyState(t("waitingCorpusTitle"), t("waitingCorpusDetail"));
    return;
  }
  const summary = currentRun.summary;
  const high = summary.severity_distribution.high || 0;
  const medium = summary.severity_distribution.medium || 0;
  const low = summary.severity_distribution.low || 0;
  overviewEl.innerHTML = `
    <section class="overview-grid">
      <article class="insight">
        <span>${t("priority")}</span>
        <strong>${high ? `${high} ${t("highRiskCount")}` : t("noHighRisk")}</strong>
        <p>${medium} ${t("severitySummary").replace("{low}", low)}</p>
      </article>
      <article class="insight">
        <span>${t("sourceTruth")}</span>
        <strong>${summary.source_truth_processed}/${summary.source_truth_total}</strong>
        <p>${summary.comparison_enabled ? t("comparisonActive") : t("comparisonInactive")}</p>
      </article>
      <article class="insight">
        <span>${t("weakEvidence")}</span>
        <strong>${summary.quality_distribution.weak || 0} weak / ${summary.quality_distribution.blocked || 0} blocked</strong>
        <p>${t("manualControl")}</p>
      </article>
      <article class="insight">
        <span>${t("llm")}</span>
        <strong>${escapeHtml(summary.llm_mode)}</strong>
        <p>${summary.llm_mode === "none" ? t("heuristicLocal") : t("textSentProvider")}</p>
      </article>
    </section>
  `;
}

function renderRisks() {
  if (!currentRun) {
    riskListEl.innerHTML = emptyState(t("noRiskList"), t("risksAfterAnalysis"));
    return;
  }
  const severity = riskSeverityFilter.value;
  const state = riskStateFilter.value;
  const risks = currentRun.risk_queue.filter((risk) => {
    return (severity === "all" || risk.severity === severity) && (state === "all" || risk.review_state === state);
  });
  riskListEl.innerHTML = risks.length
    ? risks.map(renderRisk).join("")
    : emptyState(t("noRisk"), t("noRiskFilter"));
}

function renderRisk(risk) {
  return `
    <article class="risk-card ${escapeHtml(risk.severity)}">
      <div class="risk-main">
        <span class="severity">${escapeHtml(risk.severity)}</span>
        <div>
          <strong>${escapeHtml(risk.title)}</strong>
          <p>${escapeHtml(risk.file_name)}</p>
          <small>${escapeHtml(risk.detail)}</small>
        </div>
      </div>
      <p class="action"><strong>${t("action")}:</strong> ${escapeHtml(risk.action)}</p>
      ${risk.evidence ? `<pre class="evidence">${escapeHtml(risk.evidence)}</pre>` : ""}
      <div class="review-actions">
        ${reviewButtons(risk.id, risk.review_state)}
      </div>
    </article>
  `;
}

function renderDocuments() {
  if (!currentRun) {
    documentListEl.innerHTML = emptyState(t("noDocument"), t("docsWillAppear"));
    return;
  }
  syncDocTypeFilter();
  const documents = currentRun.results.filter((item) => {
    const qualityOk = docQualityFilter.value === "all" || item.quality.grade === docQualityFilter.value;
    const typeOk = docTypeFilter.value === "all" || item.analysis.document_type === docTypeFilter.value;
    const needsOcr = ["ocr_required", "ocr_empty", "error"].includes(item.extraction.status);
    const ocrOk = docOcrFilter.value === "all" || (docOcrFilter.value === "needs_ocr" ? needsOcr : !needsOcr);
    const hasFinding = (item.analysis.findings || []).length > 0 || item.audit.risk_count > 0;
    const findingOk = docFindingFilter.value === "all" || (docFindingFilter.value === "with" ? hasFinding : !hasFinding);
    return qualityOk && typeOk && ocrOk && findingOk;
  });
  documentListEl.innerHTML = documents.length
    ? documents.map(renderDocument).join("")
    : emptyState(t("noDocument"), t("noDocFilter"));
}

function renderDocument(item) {
  const doc = item.document;
  const quality = item.quality;
  const analysis = item.analysis;
  const audit = item.audit;
  const amount = audit.primary_amount ? `${audit.primary_amount.raw}` : t("amountMissing");
  return `
    <article class="doc-card ${escapeHtml(audit.severity)}">
      <div class="doc-head">
        <div>
          <span class="severity">${escapeHtml(audit.severity)}</span>
          <h3>${escapeHtml(doc.file_name)}</h3>
          <p>${escapeHtml(doc.role === "source_truth" ? t("sourceTruth") : t("corpusRole"))} | ${escapeHtml(doc.relative_path || doc.file_name)}</p>
          <p>${escapeHtml(analysis.summary || "Synthese non disponible")}</p>
        </div>
        <span class="pill">${quality.grade} ${quality.score}/100</span>
      </div>
      <dl class="doc-facts">
        <div><dt>${t("docType")}</dt><dd>${escapeHtml(analysis.document_type || "unknown")}</dd></div>
        <div><dt>${t("amount")}</dt><dd>${escapeHtml(amount)}</dd></div>
        <div><dt>${t("date")}</dt><dd>${escapeHtml(audit.primary_date || t("dateMissing"))}</dd></div>
        <div><dt>${t("extraction")}</dt><dd>${escapeHtml(item.extraction.status)} / ${escapeHtml(item.extraction.method)}</dd></div>
      </dl>
      <p class="action"><strong>${t("action")}:</strong> ${escapeHtml(audit.action)}</p>
      ${analysis.comparison ? `<p class="comparison-note"><strong>${t("comparison")}:</strong> ${escapeHtml(comparisonLabel(analysis.comparison))}</p>` : ""}
      <details>
        <summary>${t("showExtractedText")}</summary>
        <pre class="preview">${escapeHtml(item.text_preview || "")}</pre>
      </details>
    </article>
  `;
}

function renderExports() {
  if (!currentRun) {
    exportsEl.innerHTML = emptyState(t("noExport"), t("exportsAfterReview"));
    return;
  }
  exportsEl.innerHTML = `
    <div class="export-grid">
      <a class="export-card" href="/api/runs/${currentRun.id}/export.json" target="_blank">
        <strong>${t("jsonExport")}</strong>
        <span>${t("jsonExportDetail")}</span>
      </a>
      <a class="export-card" href="/api/runs/${currentRun.id}/report.md" target="_blank">
        <strong>${t("markdownExport")}</strong>
        <span>${t("markdownExportDetail")}</span>
      </a>
    </div>
  `;
}

function reviewButtons(targetId, activeState) {
  return ["todo", "validated", "ignored"]
    .map((state) => {
      const label = { todo: t("todo"), validated: t("validated"), ignored: t("ignored") }[state];
      return `<button class="state-btn ${activeState === state ? "active" : ""}" type="button" onclick="setReviewState('${escapeAttr(targetId)}','${state}')">${label}</button>`;
    })
    .join("");
}

async function setReviewState(targetId, state) {
  if (!currentRun) return;
  const response = await fetch(`/api/runs/${currentRun.id}/review-state`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ target_id: targetId, state }),
  });
  if (response.ok) {
    currentRun = await response.json();
    renderRun();
  }
}

window.setReviewState = setReviewState;

function computePreflight() {
  const evidenceFiles = evidenceInputs.flatMap((input) => [...input.files]);
  const sourceTruthFiles = [...sourceTruthInput.files];
  const files = [...evidenceFiles, ...sourceTruthFiles];
  const totalSize = files.reduce((sum, file) => sum + file.size, 0);
  const extensions = new Map();
  files.forEach((file) => {
    const ext = file.name.includes(".") ? file.name.split(".").pop().toLowerCase() : "unknown";
    extensions.set(ext, (extensions.get(ext) || 0) + 1);
  });
  const blocking = [];
  const warnings = [];
  if (!evidenceFiles.length) blocking.push(t("selectCorpus"));
  if (files.some((file) => file.size === 0)) blocking.push(t("emptyFile"));
  if (!sourceTruthFiles.length) warnings.push(t("noSourceTruth"));
  if (totalSize > 500 * 1024 * 1024) warnings.push(t("largeBatch"));
  if ([...extensions.keys()].some((ext) => ["pdf", "png", "jpg", "jpeg", "tif", "tiff"].includes(ext)) && capabilities) {
    const ocrReady = capabilities.ocr.tesseract_available && capabilities.ocr.pdf_renderer_available;
    if (!ocrReady) warnings.push(t("ocrPartialWarning"));
  }
  return { evidenceFiles, sourceTruthFiles, files, totalSize, extensions, blocking, warnings };
}

function renderPreflight() {
  const info = computePreflight();
  if (!info.files.length) {
    preflightSummary.textContent = t("corpusPending");
    preflightWarnings.innerHTML = "";
    return;
  }
  const extText = [...info.extensions.entries()].map(([ext, count]) => `${count} ${ext}`).join(", ");
  const comparison = info.sourceTruthFiles.length ? t("comparisonOn") : t("comparisonOff");
  preflightSummary.textContent = `${info.evidenceFiles.length} ${t("piecesCorpus")} | ${info.sourceTruthFiles.length} ${t("sources")} | ${formatBytes(info.totalSize)} | ${comparison}`;
  preflightWarnings.innerHTML = [...info.blocking, ...info.warnings]
    .map((warning) => `<li>${escapeHtml(warning)}</li>`)
    .join("");
}

function syncDocTypeFilter() {
  if (!currentRun) return;
  const existing = new Set([...docTypeFilter.options].map((option) => option.value));
  const types = [...new Set(currentRun.results.map((item) => item.analysis.document_type || "unknown"))].sort();
  types.forEach((type) => {
    if (!existing.has(type)) {
      const option = document.createElement("option");
      option.value = type;
      option.textContent = type;
      docTypeFilter.appendChild(option);
    }
  });
}

function selectedLlmMode() {
  return form.querySelector('input[name="llm_mode"]:checked').value;
}

function labelLlmMode(mode) {
  return { none: t("noLlm"), ollama: "Ollama local", openai_compatible: t("serverApi") }[mode] || mode;
}

function labelStage(stage) {
  return {
    upload: t("uploadStage"),
    extraction: t("extractionStage"),
    quality: t("qualityStage"),
    analysis: t("analysisStage"),
    comparison: t("comparisonStage"),
  }[stage] || stage;
}

function statusLabel(status) {
  return {
    idle: t("statusReady"),
    queued: t("queued"),
    upload: t("upload"),
    running: t("running"),
    completed: t("completed"),
    failed: t("failed"),
    blocked: t("blocked"),
  }[status] || status;
}

function comparisonLabel(comparison) {
  if (comparison.role === "source_truth") return t("sourceTruthReference");
  if (!comparison.enabled) return t("inactive");
  const risks = (comparison.checks || []).filter((check) => check.status === "risk").length;
  return risks ? `${risks} ${t("comparisonSignals")}` : t("noAutomaticSignal");
}

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function emptyState(title, detail = "") {
  return `<div class="empty friendly-empty"><strong>${escapeHtml(title)}</strong>${detail ? `<p>${escapeHtml(detail)}</p>` : ""}</div>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("`", "&#096;");
}

loadCapabilities().then(renderPreflight);
loadRuns();
applyLanguage();
renderOverview();

function t(key) {
  return I18N[currentLanguage]?.[key] || I18N.fr[key] || key;
}

function applyLanguage() {
  document.documentElement.lang = currentLanguage;
  languageSelect.value = currentLanguage;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
  });
}
