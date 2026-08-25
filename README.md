# 🧠 SmartOrganizer

> **Assistant intelligent d'organisation locale, nettoyage de stockage et tri par IA avec sécurité zéro-perte (Undo SQLite).**

---

## ✨ Fonctionnalités Clés

1. **📊 Analyse & Statistiques Instantanées :**
   - Scanne n'importe quel dossier (`Téléchargements`, `Bureau`, etc.).
   - Calcule la répartition de stockage par type (Documents, Images, Audio, Vidéos, Archives, Code, Installateurs).

2. **🔍 Détection & Nettoyage de Doublons (SHA-256) :**
   - Hachage cryptographique pour trouver les vrais fichiers identiques.
   - Calcul de l'espace gaspillé et suppression sécurisée des copies en 1 clic/commande.

3. **🤖 Tri & Renommage Intelligent :**
   - Extraction de texte dans les PDF, Word (.docx) et métadonnées d'images.
   - Détection automatique du type de document (Factures, Devis, Cours, Administratif) et dates.
   - Normalisation propre des noms de fichiers (`2026-08_Facture_EDF.pdf`).

4. **🛡️ Sécurité Absolue & Système Undo :**
   - **Mode Simulation (Dry-run)** par défaut : prévisualisation avant toute action.
   - **Historique SQLite complet** : chaque session peut être intégralement annulée (`smart-organizer undo`).

5. **🖥️ Double Interface :**
   - **CLI interactive** moderne avec tableaux colorés et barres de progression (`Rich` + `Typer`).
   - **Dashboard Web local** responsive et fluide (`FastAPI` + `Tailwind CSS`).

6. **👀 Surveillance en Temps Réel (Daemon Watcher) :**
   - Surveille un dossier en arrière-plan et range automatiquement tout nouveau fichier téléchargé.

---

## 🚀 Installation & Démarrage Rapide

```bash
# 1. Aller dans le dossier du projet
cd /home/yacine/smart-organizer

# 2. Activer l'environnement virtuel
source venv/bin/activate
```

---

## 💻 Utilisation en Ligne de Commande (CLI)

### 1. Scanner un dossier
```bash
smart-organizer scan ~/Téléchargements
```

### 2. Organiser avec prévisualisation sécurisée
```bash
# Mode interactif avec confirmation
smart-organizer organize ~/Téléchargements

# Appliquer directement
smart-organizer organize ~/Téléchargements --apply
```

### 3. Trouver et nettoyer les doublons
```bash
# Afficher les doublons et l'espace gaspillé
smart-organizer duplicates ~/Téléchargements

# Nettoyer les doublons (garde l'original)
smart-organizer duplicates ~/Téléchargements --clean
```

### 4. Annuler une opération (Undo)
```bash
# Annuler la dernière session
smart-organizer undo

# Ou annuler une session spécifique
smart-organizer undo <session_id>
```

### 5. Voir l'historique
```bash
smart-organizer history
```

### 6. Lancer la surveillance automatique en temps réel
```bash
smart-organizer watch ~/Téléchargements
```

---

## 🌐 Tableau de Bord Web

Lancez l'interface graphique locale dans votre navigateur :

```bash
smart-organizer ui --port 8000
```
Puis ouvrez [http://127.0.0.1:8000](http://127.0.0.1:8000) dans votre navigateur.

---

## 📁 Structure du Projet

```
smart-organizer/
├── smart_organizer/
│   ├── core/
│   │   ├── scanner.py      # Scan & catégorisation
│   │   ├── hasher.py       # Détection doublons SHA-256
│   │   ├── extractor.py    # Extraction PDF / DOCX / EXIF
│   │   ├── organizer.py    # Moteur de tri & sécurité
│   │   ├── history.py      # Base SQLite & Rollback Undo
│   │   └── watcher.py      # Daemon de surveillance temps réel
│   ├── ai/
│   │   └── classifier.py   # Analyse sémantique & suggestions de nom
│   ├── web/
│   │   ├── app.py          # API FastAPI
│   │   └── templates/
│   │       └── index.html  # Dashboard moderne Tailwind
│   └── cli.py              # CLI Typer / Rich
├── tests/
│   └── test_organizer.py   # Suite de tests automatisés
├── pyproject.toml
└── requirements.txt
```
