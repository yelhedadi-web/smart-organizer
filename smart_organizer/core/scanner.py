from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


CATEGORY_EXTENSIONS: Dict[str, List[str]] = {
    "Documents": [".pdf", ".docx", ".doc", ".odt", ".txt", ".rtf", ".xlsx", ".xls", ".pptx", ".ppt", ".csv", ".md"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".tiff", ".ico", ".raw", ".psd"],
    "Audio": [".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".wma", ".opus"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"],
    "Code": [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".yaml", ".yml", ".sh", ".bash", ".c", ".cpp", ".rs", ".go", ".java", ".php", ".sql"],
    "Installateurs": [".deb", ".rpm", ".appimage", ".exe", ".msi", ".dmg", ".apk"]
}


def get_file_category(filepath: Path) -> str:
    """Détermine la catégorie principale d'un fichier selon son extension."""
    ext = filepath.suffix.lower()
    for category, extensions in CATEGORY_EXTENSIONS.items():
        if ext in extensions:
            return category
    return "Divers"


def format_size(size_bytes: int) -> str:
    """Formate une taille en octets en format lisible (Ko, Mo, Go)."""
    for unit in ["o", "Ko", "Mo", "Go", "To"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}" if unit != "o" else f"{size_bytes} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} Po"


def scan_directory(directory: Path, recursive: bool = False) -> Dict[str, Any]:
    """
    Scanne un répertoire et retourne des statistiques complètes :
    - Nombre total de fichiers
    - Taille totale
    - Répartition par catégorie
    - Liste des fichiers avec leurs détails
    """
    stats = {
        "directory": str(directory.resolve()),
        "total_files": 0,
        "total_size_bytes": 0,
        "total_size_formatted": "0 o",
        "categories": {cat: {"count": 0, "size_bytes": 0, "size_formatted": "0 o", "files": []} for cat in list(CATEGORY_EXTENSIONS.keys()) + ["Divers"]}
    }

    if not directory.exists() or not directory.is_dir():
        return stats

    pattern = "**/*" if recursive else "*"
    for item in directory.glob(pattern):
        # Ignorer les dossiers, symlinks et fichiers cachés / temporaires
        if item.is_file() and not item.is_symlink() and not item.name.startswith("."):
            try:
                size = item.stat().st_size
                mtime = datetime.fromtimestamp(item.stat().st_mtime)
                category = get_file_category(item)

                file_info = {
                    "path": str(item.resolve()),
                    "name": item.name,
                    "extension": item.suffix.lower(),
                    "size_bytes": size,
                    "size_formatted": format_size(size),
                    "modified": mtime.strftime("%Y-%m-%d %H:%M:%S"),
                    "category": category
                }

                stats["total_files"] += 1
                stats["total_size_bytes"] += size
                stats["categories"][category]["count"] += 1
                stats["categories"][category]["size_bytes"] += size
                stats["categories"][category]["files"].append(file_info)
            except (PermissionError, OSError):
                continue

    stats["total_size_formatted"] = format_size(stats["total_size_bytes"])
    for cat in stats["categories"].values():
        cat["size_formatted"] = format_size(cat["size_bytes"])

    return stats
