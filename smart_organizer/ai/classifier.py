import os
import re
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from smart_organizer.core.extractor import (
    extract_pdf_text,
    extract_docx_text,
    extract_text_file,
    detect_document_type_and_date,
    extract_image_metadata
)


class SmartClassifier:
    """Classifie intelligemment les documents et suggère des noms normalisés."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")

    def clean_name(self, text: str) -> str:
        """Nettoie un texte pour en faire un nom de fichier valide et propre."""
        text = re.sub(r'[\\/*?:"<>|]', "", text)
        text = re.sub(r"[\s_]+", "_", text)
        return text.strip("._-")

    def analyze_file(self, filepath: Path) -> Dict[str, Any]:
        """
        Analyse en profondeur le fichier (contenu, métadonnées, dates)
        et génère un sous-dossier de destination et un nouveau nom suggéré.
        """
        ext = filepath.suffix.lower()
        original_stem = filepath.stem
        mtime_date = datetime.fromtimestamp(filepath.stat().st_mtime).strftime("%Y-%m")

        result = {
            "original_path": str(filepath.resolve()),
            "original_name": filepath.name,
            "subfolder": "Divers",
            "suggested_name": filepath.name,
            "confidence": "medium",
            "extracted_info": {}
        }

        # 1. Traitement des PDFs et Documents textuels
        if ext in [".pdf", ".docx", ".txt", ".md"]:
            content = ""
            if ext == ".pdf":
                content = extract_pdf_text(filepath)
            elif ext == ".docx":
                content = extract_docx_text(filepath)
            elif ext in [".txt", ".md"]:
                content = extract_text_file(filepath)

            if content:
                doc_info = detect_document_type_and_date(content, original_stem)
                result["extracted_info"] = doc_info

                category = doc_info["category"]
                title = doc_info["suggested_title"] or original_stem
                date_str = doc_info["date"] or mtime_date

                # Nettoyage du titre
                title_clean = self.clean_name(title)
                new_stem = f"{date_str}_{title_clean}" if not original_stem.startswith(date_str) else original_stem

                result["subfolder"] = f"Documents/{category}" if category != "Autre" else "Documents"
                result["suggested_name"] = f"{new_stem}{ext}"
                result["confidence"] = "high"
            else:
                result["subfolder"] = "Documents"

        # 2. Traitement des Images
        elif ext in [".jpg", ".jpeg", ".png", ".webp", ".heic"]:
            metadata = extract_image_metadata(filepath)
            photo_date = None
            if "DateTimeOriginal" in metadata:
                try:
                    # Format EXIF habituel : YYYY:MM:DD HH:MM:SS
                    dt = datetime.strptime(metadata["DateTimeOriginal"][:10], "%Y:%m:%d")
                    photo_date = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass

            date_str = photo_date or mtime_date
            result["subfolder"] = f"Images/{date_str[:7]}"  # Ex: Images/2026-08
            # Si le nom est un nom générique d'appareil (IMG_..., DSC_...)
            if re.match(r"^(img|dsc|p|photo|screenshot|capture)[\d_-]+$", original_stem.lower()):
                result["suggested_name"] = f"Photo_{date_str}_{original_stem[-4:]}{ext}"
            else:
                result["suggested_name"] = filepath.name

        # 3. Audio & Musique
        elif ext in [".mp3", ".flac", ".wav", ".m4a", ".aac"]:
            result["subfolder"] = "Musique"
            result["suggested_name"] = filepath.name

        # 4. Vidéos
        elif ext in [".mp4", ".mkv", ".mov", ".avi"]:
            result["subfolder"] = "Vidéos"
            result["suggested_name"] = filepath.name

        # 5. Archives & Installateurs
        elif ext in [".zip", ".tar", ".gz", ".7z", ".rar"]:
            result["subfolder"] = "Archives"
        elif ext in [".deb", ".rpm", ".appimage", ".exe", ".msi"]:
            result["subfolder"] = "Installateurs"
        elif ext in [".py", ".js", ".ts", ".html", ".css", ".json", ".sh", ".c", ".cpp"]:
            result["subfolder"] = "Code"

        return result
