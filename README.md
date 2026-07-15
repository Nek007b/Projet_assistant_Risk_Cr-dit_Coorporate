# 🏦 Assistant IA — Direction des Risques Bancaires

> Outil interne d'analyse automatique de rapports mensuels de crédit.  
> Dépose un fichier PDF ou Word → l'IA génère un rapport Word structuré en quelques minutes.

---

## 📋 Table des matières

- [Aperçu](#aperçu)
- [Structure du projet](#structure-du-projet)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Configuration](#configuration)
- [Lancement](#lancement)
- [Utilisation](#utilisation)
- [Lancer les tests](#lancer-les-tests)
- [Structure du rapport généré](#structure-du-rapport-généré)
- [Dépannage](#dépannage)

---

## Aperçu

Chaque mois, la Direction des Risques Bancaires reçoit un rapport de 50+ pages contenant les crédits accordés et refusés. Cet assistant automatise l'analyse et génère un fichier Word structuré prêt à relire et réorganiser.

**Flux de traitement :**
```
PDF / Word  →  Extraction du texte  →  Analyse Cohere IA  →  Génération Word  →  Téléchargement
```

**Rapport généré contient :**
1. Page de titre (mois + direction)
2. Contexte Général
3. Analyse des Résultats (KPI, montants, taux)
4. Observations par Équipe
5. Motifs de Refus
6. Conclusion et Points d'Action

---

## Structure du projet

```
assistant_bancaire/
│
├── app/                        # Interface web
│   ├── index.html              # Page principale (glisser-déposer)
│   ├── style.css               # Thème Société Générale
│   └── script.js               # Logique front-end
│
├── core/                       # Logique IA
│   ├── extractor.py            # Extraction texte PDF / Word
│   ├── prompt_builder.py       # Construction des prompts Cohere
│   ├── analyzer.py             # Appels API Cohere
│   └── generator.py            # Génération fichier Word
│
├── config/                     # Configuration
│   ├── settings.py             # Paramètres et chemins
│   ├── structure_template.json # Structure du rapport (sections)
│   └── template_rapport.docx   # Template Word de base
│
├── uploads/                    # Fichiers temporaires (vidé après traitement)
├── outputs/                    # Rapports Word générés
├── tests/                      # Tests unitaires
│   ├── test_extractor.py
│   ├── test_analyzer.py
│   └── test_generator.py
│
├── server.py                   # Serveur Flask
├── requirements.txt            # Dépendances Python
├── .env                        # Clé API (ne jamais partager)
└── README.md
```

---

## Prérequis

- Python **3.10** ou supérieur
- Un compte **Cohere** (gratuit) → [dashboard.cohere.com](https://dashboard.cohere.com)
- Un navigateur web moderne (Chrome, Firefox, Edge)

---

## Installation

**1. Cloner ou télécharger le projet**
```bash
cd Desktop
# Créer le dossier si pas encore fait
mkdir assistant_bancaire
cd assistant_bancaire
```

**2. Créer un environnement virtuel (recommandé)**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

**3. Installer les dépendances**
```bash
pip install -r requirements.txt
```

---

## Configuration

**1. Récupérer ta clé API Cohere**
- Aller sur [dashboard.cohere.com/api-keys](https://dashboard.cohere.com/api-keys)
- Créer une clé API gratuite
- Copier la clé

**2. Coller la clé dans le fichier `.env`**
```env
COHERE_API_KEY=colle_ta_cle_ici
COHERE_MODEL=command-r-plus
FLASK_ENV=development
FLASK_PORT=5000
```

**3. Personnaliser la structure du rapport (optionnel)**

Le fichier `config/structure_template.json` contrôle ce que l'IA génère pour chaque section.  
Tu peux modifier les `prompt_instruction` de chaque section pour affiner les résultats.

---

## Lancement

**1. Démarrer le serveur Flask**
```bash
# Depuis la racine du projet
python server.py
```

Tu dois voir :
```
==================================================
  Assistant Bancaire IA
  Direction des Risques Bancaires
==================================================
  Serveur : http://localhost:5000
  Mode    : développement
==================================================
```

**2. Ouvrir l'interface web**

Ouvre le fichier `app/index.html` dans ton navigateur.  
*(Double-clic sur le fichier ou glisser dans le navigateur)*

---

## Utilisation

1. **Déposer le fichier** — glisser-déposer ton PDF ou Word dans la zone prévue
2. **Cliquer sur "Analyser"** — l'IA lit et analyse le document
3. **Télécharger le rapport** — le fichier Word est généré automatiquement
4. **Relire et réorganiser** — ouvrir le Word et ajuster si nécessaire

> ⏱️ Temps moyen de traitement : **2 à 5 minutes** selon la taille du document

---

## Lancer les tests

```bash
# Tester l'extraction PDF / Word
python tests/test_extractor.py

# Tester l'analyse et les prompts
python tests/test_analyzer.py

# Tester la génération Word
python tests/test_generator.py
```

Résultat attendu : **20/20 tests réussis ✅**

---

## Structure du rapport généré

| Section | Contenu |
|---|---|
| **Page de titre** | Mois, année, direction |
| **Contexte Général** | Environnement du mois, volume d'activité |
| **Analyse des Résultats** | Crédits accordés/refusés, montants, taux, répartition par type |
| **Observations par Équipe** | Résultats et commentaires de chaque équipe |
| **Motifs de Refus** | Classement des raisons de refus du plus au moins fréquent |
| **Conclusion et Points d'Action** | Synthèse + actions prioritaires pour le mois suivant |

---

## Dépannage

**❌ "Serveur hors ligne" dans l'interface**
→ Vérifier que `python server.py` est bien lancé dans le terminal

**❌ "Clé API Cohere invalide"**
→ Vérifier le fichier `.env` — la clé doit être sur la ligne `COHERE_API_KEY=`

**❌ "Impossible d'extraire le texte"**
→ Le fichier PDF est peut-être scanné (image). Essayer avec un PDF natif ou un fichier Word.

**❌ Le Word généré est vide**
→ Vérifier que le fichier source contient du texte lisible et non protégé.

**❌ Erreur `ModuleNotFoundError`**
→ Relancer `pip install -r requirements.txt` avec l'environnement virtuel activé.

---

## Technologies utilisées

| Technologie | Rôle |
|---|---|
| Python 3.10+ | Langage principal |
| Flask | Serveur web |
| Cohere `command-r-plus` | Analyse IA du document |
| PyMuPDF | Extraction texte PDF |
| python-docx | Lecture Word + génération rapport |
| HTML / CSS / JS | Interface web |

---

*Projet développé par Nek Rodolphe Guindogba*  
*Data Scientist - Direction des Risques Bancaires — Usage interne*"# Projet_assistant_Risk_Cr-dit_Coorporate" 
