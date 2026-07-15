"""
config/settings.py
──────────────────
Charge toutes les variables d'environnement depuis .env
et expose les constantes utilisées dans tout le projet.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Chargement du fichier .env ────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent

# Cherche le .env sous plusieurs noms possibles (Windows peut poser problème)
for nom_env in [".env", "_env", "env", ".env.txt"]:
    chemin_env = BASE_DIR / nom_env
    if chemin_env.exists():
        load_dotenv(chemin_env)
        break
else:
    load_dotenv(BASE_DIR / ".env")

# ── Clé et modèle Cohere ─────────────────────────────────
COHERE_API_KEY: str = os.getenv("COHERE_API_KEY", "")
COHERE_MODEL: str   = os.getenv("COHERE_MODEL", "command-r-plus")

if not COHERE_API_KEY:
    raise ValueError(
        "❌ COHERE_API_KEY manquante. "
        "Ouvre le fichier .env et colle ta clé API Cohere."
    )

# ── Paramètres du modèle ─────────────────────────────────
MAX_TOKENS: int    = 4000     # longueur max de la réponse générée
TEMPERATURE: float = 0.2      # 0 = précis/factuel, 1 = créatif

# ── Taille des chunks (découpage du document) ────────────
# Cohere command-r-plus supporte 128k tokens (~100 000 mots)
# On découpe quand même pour garder des appels propres
CHUNK_SIZE: int    = 8000     # caractères par chunk

# ── Chemins des dossiers ─────────────────────────────────
UPLOAD_FOLDER: Path  = BASE_DIR / "uploads"
OUTPUT_FOLDER: Path  = BASE_DIR / "outputs"
CONFIG_FOLDER: Path  = BASE_DIR / "config"
TEMPLATE_PATH: Path  = CONFIG_FOLDER / "structure_template.json"

# Création automatique des dossiers s'ils n'existent pas
UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

# ── Extensions de fichiers autorisées ────────────────────
ALLOWED_EXTENSIONS: set = {".pdf", ".docx", ".doc"}

# ── Flask ────────────────────────────────────────────────
FLASK_PORT: int = int(os.getenv("FLASK_PORT", 5000))
FLASK_ENV: str  = os.getenv("FLASK_ENV", "development")
DEBUG: bool     = FLASK_ENV == "development"