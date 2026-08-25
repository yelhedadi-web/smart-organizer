import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from pypdf import PdfReader
import docx
from PIL import Image
from PIL.ExifTags import TAGS


def extract_pdf_text(filepath: Path, max_pages: int = 3) -> str:
    """Extrait le texte des premières pages d'un PDF."""
    try:
        reader = PdfReader(str(filepath))
        text = []
        for page in reader.pages[:max_pages]:
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
        return "\n".join(text)
    except Exception:
        return ""


def extract_docx_text(filepath: Path, max_paragraphs: int = 30) -> str:
    """Extrait le texte d'un document Word .docx."""
    try:
        doc = docx.Document(str(filepath))
        return "\n".join([p.text for p in doc.paragraphs[:max_paragraphs] if p.text.strip()])
    except Exception:
        return ""


def extract_text_file(filepath: Path, max_lines: int = 50) -> str:
    """Extrait le début d'un fichier texte brut ou markdown."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            lines = [f.readline() for _ in range(max_lines)]
        return "".join(lines)
    except Exception:
        return ""


def extract_image_metadata(filepath: Path) -> Dict[str, Any]:
    """Extrait les métadonnées EXIF (date de prise de vue, appareil, etc.) d'une image."""
    metadata = {}
    try:
        with Image.open(filepath) as img:
            exif_data = img._getexif()
            if exif_data:
                for tag, value in exif_data.items():
                    tag_name = TAGS.get(tag, tag)
                    if tag_name in ["DateTimeOriginal", "DateTime", "Make", "Model"]:
                        metadata[tag_name] = str(value)
    except Exception:
        pass
    return metadata


def detect_document_type_and_date(text: str, filename: str) -> Dict[str, Any]:
    """
    Analyse heuristique du texte extrait pour déduire le type de document,
    l'émetteur potentiel et une date pertinente.
    """
    info = {"category": "Autre", "suggested_title": "", "date": None}
    lower_text = (text + " " + filename).lower()

    # 1. Détection de Factures / Reçus
    if any(k in lower_text for k in ["facture", "invoice", "reçu", "quittance", "total ttc", "montant dû", "prestation"]):
        info["category"] = "Factures"
        # Recherche de fournisseurs courants
        for provider in ["orange", "free", "sfr", "bouygues", "edf", "engie", "totalenergies", "amazon", "apple", "sncf", "uber", "paypal", "ovh", "hostinger"]:
            if provider in lower_text:
                info["suggested_title"] = f"Facture_{provider.capitalize()}"
                break
        if not info["suggested_title"]:
            info["suggested_title"] = "Facture"

    # 2. Devis & Artisanat
    elif any(k in lower_text for k in ["devis", "estimation", "proposition commerciale", "taux horaire", "devis n°"]):
        info["category"] = "Devis"
        info["suggested_title"] = "Devis"

    # 3. Cours & Éducation
    elif any(k in lower_text for k in ["cours", "chapitre", "devoir", "exercice", "td", "tp", "lycée", "université", "professeur", "examen", "matière", "physique", "chimie", "mathématiques", "histoire", "svt", "philosophie", "français"]):
        info["category"] = "Cours"
        for subject in ["Maths", "Physique", "Chimie", "SVT", "Histoire", "Geo", "Philo", "Francais", "Anglais", "Info", "NSI"]:
            if subject.lower() in lower_text:
                info["suggested_title"] = f"Cours_{subject}"
                break
        if not info["suggested_title"]:
            info["suggested_title"] = "Cours"

    # 4. Administratif & Banque / Impôts / Assurance / Salaires
    elif any(k in lower_text for k in ["bulletin de paie", "bulletin de salaire", "fiche de paie", "avis d'imposition", "impôt", "caf", "ameli", "sécurité sociale", "relevé de compte", "banque", "rib", "attestation", "contrat"]):
        info["category"] = "Administratif"
        if "paie" in lower_text or "salaire" in lower_text:
            info["suggested_title"] = "Fiche_Paie"
        elif "impot" in lower_text or "imposition" in lower_text:
            info["suggested_title"] = "Avis_Impot"
        elif "releve" in lower_text or "compte" in lower_text:
            info["suggested_title"] = "Releve_Bancaire"
        else:
            info["suggested_title"] = "Document_Administratif"

    # Extraction d'une date (format YYYY-MM-DD ou DD/MM/YYYY)
    date_match = re.search(r"\b(20\d{2})[-/.](0[1-9]|1[0-2])[-/.](0[1-9]|[12]\d|3[01])\b", text)
    if date_match:
        info["date"] = f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}"
    else:
        date_fr = re.search(r"\b(0[1-9]|[12]\d|3[01])[-/.](0[1-9]|1[0-2])[-/.](20\d{2})\b", text)
        if date_fr:
            info["date"] = f"{date_fr.group(3)}-{date_fr.group(2)}-{date_fr.group(1)}"

    return info
