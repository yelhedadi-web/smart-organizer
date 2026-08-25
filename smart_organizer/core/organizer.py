import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
from smart_organizer.ai.classifier import SmartClassifier
from smart_organizer.core.history import HistoryManager


class FileOrganizer:
    """Moteur principal d'organisation des fichiers."""

    def __init__(self, target_directory: Path):
        self.target_dir = target_directory.resolve()
        self.classifier = SmartClassifier()
        self.history = HistoryManager()

    def _get_unique_destination(self, dest_path: Path) -> Path:
        """Évite d'écraser un fichier existant en ajoutant un suffixe (1), (2), etc."""
        if not dest_path.exists():
            return dest_path
        
        stem = dest_path.stem
        suffix = dest_path.suffix
        parent = dest_path.parent
        counter = 1

        while dest_path.exists():
            dest_path = parent / f"{stem}_{counter}{suffix}"
            counter += 1
        return dest_path

    def plan_organization(self, recursive: bool = False, smart_rename: bool = True) -> List[Dict[str, Any]]:
        """
        Analyse les fichiers et produit un plan détaillé d'actions (prévisualisation).
        Ne modifie aucun fichier sur le disque.
        """
        plan = []
        pattern = "**/*" if recursive else "*"

        for item in self.target_dir.glob(pattern):
            if item.is_file() and not item.is_symlink() and not item.name.startswith("."):
                # Ne pas déplacer la base de données d'historique si elle est dans le dossier
                if item.name.endswith(".db"):
                    continue

                analysis = self.classifier.analyze_file(item)
                subfolder = analysis["subfolder"]
                new_name = analysis["suggested_name"] if smart_rename else item.name

                dest_folder = self.target_dir / subfolder
                dest_file = dest_folder / new_name

                # Vérifier si un déplacement ou renommage est nécessaire
                needs_action = (item.parent != dest_folder) or (item.name != new_name)

                if needs_action:
                    plan.append({
                        "source": str(item.resolve()),
                        "source_name": item.name,
                        "destination_folder": str(dest_folder.resolve()),
                        "destination_name": new_name,
                        "destination": str(dest_file.resolve()),
                        "subfolder": subfolder,
                        "category": analysis["extracted_info"].get("category", subfolder.split("/")[0]),
                        "action": "RENAME_MOVE" if item.name != new_name else "MOVE",
                        "size_bytes": item.stat().st_size
                    })
        return plan

    def execute_plan(self, plan: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Exécute les déplacements et renommages prévus et enregistre les transactions
        dans l'historique SQLite pour permettre un 'Undo' total.
        """
        session_id = self.history.create_session()
        successful = 0
        failed = 0
        errors = []

        for item in plan:
            src = Path(item["source"])
            dest = Path(item["destination"])

            try:
                if src.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    final_dest = self._get_unique_destination(dest)

                    shutil.move(str(src), str(final_dest))
                    self.history.log_operation(
                        session_id=session_id,
                        source=src,
                        destination=final_dest,
                        action_type=item["action"]
                    )
                    successful += 1
            except Exception as e:
                failed += 1
                errors.append({"file": item["source_name"], "error": str(e)})

        return {
            "session_id": session_id,
            "total": len(plan),
            "successful": successful,
            "failed": failed,
            "errors": errors
        }
