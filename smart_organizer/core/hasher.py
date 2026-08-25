import hashlib
from pathlib import Path
from typing import Dict, List, Tuple


def calculate_file_hash(filepath: Path, chunk_size: int = 65536) -> str:
    """Calcule le hash SHA-256 d'un fichier par blocs."""
    sha256 = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(chunk_size):
                sha256.update(chunk)
        return sha256.hexdigest()
    except (PermissionError, OSError):
        return ""


def find_duplicates(directory: Path, recursive: bool = True) -> Tuple[Dict[str, List[Path]], int]:
    """
    Recherche tous les fichiers en double dans un répertoire donné.
    Retourne un dictionnaire {hash: [fichiers]} et le total d'octets gaspillés.
    """
    # 1. Regroupement par taille d'abord (pour éviter de hasher tous les fichiers)
    size_map: Dict[int, List[Path]] = {}
    pattern = "**/*" if recursive else "*"

    for p in directory.glob(pattern):
        if p.is_file() and not p.is_symlink():
            try:
                size = p.stat().st_size
                if size > 0:  # Ignorer les fichiers vides pour les doublons stricts
                    size_map.setdefault(size, []).append(p)
            except (PermissionError, OSError):
                continue

    # 2. Hachage uniquement pour les fichiers de même taille
    hash_map: Dict[str, List[Path]] = {}
    for size, paths in size_map.items():
        if len(paths) > 1:
            for p in paths:
                file_hash = calculate_file_hash(p)
                if file_hash:
                    hash_map.setdefault(file_hash, []).append(p)

    # 3. Filtrer pour ne garder que les vrais doublons (>= 2 fichiers par hash)
    duplicates = {h: paths for h, paths in hash_map.items() if len(paths) > 1}

    # Calcul du stockage gaspillé (taille * (nb_copies - 1))
    wasted_bytes = 0
    for paths in duplicates.values():
        try:
            file_size = paths[0].stat().st_size
            wasted_bytes += file_size * (len(paths) - 1)
        except OSError:
            pass

    return duplicates, wasted_bytes
