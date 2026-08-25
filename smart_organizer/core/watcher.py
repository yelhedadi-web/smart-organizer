import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent
from smart_organizer.core.organizer import FileOrganizer


class FolderWatchHandler(FileSystemEventHandler):
    """Surveille les nouveaux fichiers déposés dans le dossier et les trie automatiquement."""

    def __init__(self, target_dir: Path, smart_rename: bool = True):
        super().__init__()
        self.target_dir = target_dir
        self.smart_rename = smart_rename
        self.organizer = FileOrganizer(target_dir)

    def _is_file_ready(self, filepath: Path, retries: int = 5, delay: float = 1.0) -> bool:
        """S'assure que le téléchargement ou la copie du fichier est terminée avant de le déplacer."""
        if not filepath.exists() or filepath.is_dir() or filepath.name.startswith("."):
            return False
        
        # Ignorer les extensions temporaires de navigateurs (.crdownload, .part, .tmp)
        if filepath.suffix.lower() in [".crdownload", ".part", ".tmp", ".download"]:
            return False

        last_size = -1
        for _ in range(retries):
            try:
                current_size = filepath.stat().st_size
                if current_size == last_size and current_size > 0:
                    return True
                last_size = current_size
            except OSError:
                pass
            time.sleep(delay)
        return True

    def on_created(self, event):
        if not event.is_directory:
            filepath = Path(event.src_path)
            # Ne traiter que les fichiers situés directement à la racine du dossier surveillé
            if filepath.parent.resolve() == self.target_dir.resolve():
                if self._is_file_ready(filepath):
                    time.sleep(0.5)
                    plan = self.organizer.plan_organization(recursive=False, smart_rename=self.smart_rename)
                    file_plan = [p for p in plan if p["source"] == str(filepath.resolve())]
                    if file_plan:
                        self.organizer.execute_plan(file_plan)


def start_watching(target_dir: Path, smart_rename: bool = True):
    """Lance la surveillance en arrière-plan d'un répertoire."""
    event_handler = FolderWatchHandler(target_dir, smart_rename=smart_rename)
    observer = Observer()
    observer.schedule(event_handler, str(target_dir), recursive=False)
    observer.start()
    return observer
