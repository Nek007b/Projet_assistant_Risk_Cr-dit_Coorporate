/**
 * script.js — Assistant Risques Bancaires
 * Gère : upload, drag & drop, appel API Flask, progression, téléchargement
 */

const API_URL = "http://localhost:5000";

// ── Références DOM ────────────────────────────────────────
const dropZone      = document.getElementById("dropZone");
const fileInput     = document.getElementById("fileInput");
const dropIdle      = document.getElementById("dropIdle");
const dropReady     = document.getElementById("dropReady");
const fileName      = document.getElementById("fileName");
const fileMeta      = document.getElementById("fileMeta");
const fileIcon      = document.getElementById("fileIcon");
const btnRemove     = document.getElementById("btnRemove");
const btnAnalyze    = document.getElementById("btnAnalyze");
const progressSection = document.getElementById("progressSection");
const progressLabel = document.getElementById("progressLabel");
const progressBar   = document.getElementById("progressBar");
const resultSection = document.getElementById("resultSection");
const resultFileName= document.getElementById("resultFileName");
const btnDownload   = document.getElementById("btnDownload");
const btnNew        = document.getElementById("btnNew");
const errorBanner   = document.getElementById("errorBanner");
const errorMessage  = document.getElementById("errorMessage");
const statusDot     = document.getElementById("statusDot");
const statusLabel   = document.getElementById("statusLabel");
const step1         = document.getElementById("step1");
const step2         = document.getElementById("step2");
const step3         = document.getElementById("step3");
const step4         = document.getElementById("step4");

// Année dans le footer
document.getElementById("year").textContent = new Date().getFullYear();

// ── État de l'application ─────────────────────────────────
let fichierSelectionne = null;
let urlTelechargement  = null;

// ── Vérification du serveur au démarrage ─────────────────
window.addEventListener("load", verifierServeur);

async function verifierServeur() {
  try {
    const res = await fetch(`${API_URL}/`, { signal: AbortSignal.timeout(3000) });
    if (res.ok) {
      setStatut("actif", "Serveur connecté");
    }
  } catch {
    setStatut("erreur", "Serveur hors ligne");
  }
}

// ── Drag & Drop ───────────────────────────────────────────
dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("survol");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("survol");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("survol");
  const fichiers = e.dataTransfer.files;
  if (fichiers.length > 0) {
    traiterFichier(fichiers[0]);
  }
});

dropZone.addEventListener("click", (e) => {
  // Éviter d'ouvrir le sélecteur si on clique sur "supprimer"
  if (e.target.closest(".btn-remove")) return;
  if (!fichierSelectionne) {
    fileInput.click();
  }
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    traiterFichier(fileInput.files[0]);
  }
});

// ── Traitement du fichier sélectionné ────────────────────
function traiterFichier(fichier) {
  const extensionsAutorisees = [".pdf", ".docx", ".doc"];
  const ext = "." + fichier.name.split(".").pop().toLowerCase();

  if (!extensionsAutorisees.includes(ext)) {
    afficherErreur(`Format non supporté : ${ext}. Utilisez PDF, DOCX ou DOC.`);
    return;
  }

  if (fichier.size > 50 * 1024 * 1024) {
    afficherErreur("Fichier trop volumineux. Maximum : 50 Mo.");
    return;
  }

  fichierSelectionne = fichier;
  cacherErreur();

  // Afficher la prévisualisation
  fileName.textContent = fichier.name;
  fileMeta.textContent = `${(fichier.size / 1024).toFixed(0)} Ko · ${ext.toUpperCase().replace(".", "")}`;
  fileIcon.textContent = ext.toUpperCase().replace(".", "");

  dropIdle.style.display = "none";
  dropReady.style.display = "block";
  dropZone.classList.add("fichier-present");
  btnAnalyze.disabled = false;
}

// ── Supprimer le fichier sélectionné ─────────────────────
btnRemove.addEventListener("click", (e) => {
  e.stopPropagation();
  reinitialiserUpload();
});

function reinitialiserUpload() {
  fichierSelectionne = null;
  fileInput.value    = "";

  dropIdle.style.display  = "block";
  dropReady.style.display = "none";
  dropZone.classList.remove("fichier-present");
  btnAnalyze.disabled = true;
  cacherErreur();
}

// ── Lancer l'analyse ──────────────────────────────────────
btnAnalyze.addEventListener("click", lancerAnalyse);

async function lancerAnalyse() {
  if (!fichierSelectionne) return;

  // Masquer les sections précédentes
  cacherErreur();
  resultSection.style.display   = "none";
  progressSection.style.display = "block";
  btnAnalyze.disabled = true;

  // Réinitialiser les étapes
  [step1, step2, step3, step4].forEach(s => s.classList.remove("actif", "fait"));
  progressBar.style.width = "0%";

  const formData = new FormData();
  formData.append("fichier", fichierSelectionne);

  try {
    // Étape 1 : Lecture
    setProgression(step1, "Lecture du document...", 10);

    const reponse = await fetch(`${API_URL}/analyser`, {
      method: "POST",
      body: formData,
    });

    // Simulation visuelle des étapes
    await attendre(800);
    finirEtape(step1);
    setProgression(step2, "Analyse par l'IA (Cohere)...", 40);

    await attendre(1200);
    finirEtape(step2);
    setProgression(step3, "Génération du fichier Word...", 80);

    await attendre(600);
    finirEtape(step3);
    setProgression(step4, "Finalisation...", 100);

    if (!reponse.ok) {
      const erreur = await reponse.json();
      throw new Error(erreur.erreur || "Erreur serveur inconnue.");
    }

    // Récupérer le fichier Word en blob
    const blob = await reponse.blob();
    const nomFichier = extraireNomFichier(reponse) || "rapport_genere.docx";

    // Créer l'URL de téléchargement
    if (urlTelechargement) URL.revokeObjectURL(urlTelechargement);
    urlTelechargement = URL.createObjectURL(blob);

    await attendre(400);
    step4.classList.add("actif");

    // Afficher le résultat
    progressSection.style.display = "none";
    resultSection.style.display   = "block";
    resultFileName.textContent     = nomFichier;
    btnDownload.href               = urlTelechargement;
    btnDownload.download           = nomFichier;

    setStatut("actif", "Rapport généré");

  } catch (erreur) {
    progressSection.style.display = "none";
    btnAnalyze.disabled = false;
    afficherErreur(erreur.message || "Une erreur est survenue. Vérifiez que le serveur est démarré.");
    setStatut("erreur", "Erreur");
  }
}

// ── Nouveau fichier ───────────────────────────────────────
btnNew.addEventListener("click", () => {
  resultSection.style.display = "none";
  reinitialiserUpload();
  setStatut("actif", "Serveur connecté");
  if (urlTelechargement) {
    URL.revokeObjectURL(urlTelechargement);
    urlTelechargement = null;
  }
});

// ── Utilitaires ───────────────────────────────────────────
function setProgression(etape, label, pourcent) {
  progressLabel.textContent  = label;
  progressBar.style.width    = pourcent + "%";
  etape.classList.add("actif");
}

function finirEtape(etape) {
  etape.classList.remove("actif");
  etape.classList.add("fait");
}

function setStatut(type, label) {
  statusDot.className   = `status-dot ${type}`;
  statusLabel.textContent = label;
}

function afficherErreur(msg) {
  errorMessage.textContent  = msg;
  errorBanner.style.display = "flex";
}

function cacherErreur() {
  errorBanner.style.display = "none";
}

function attendre(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function extraireNomFichier(reponse) {
  const disposition = reponse.headers.get("Content-Disposition");
  if (!disposition) return null;
  const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
  return match ? match[1].replace(/['"]/g, "") : null;
}