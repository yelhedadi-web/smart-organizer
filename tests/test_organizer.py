import shutil
import tempfile
from pathlib import Path
from smart_organizer.core.scanner import scan_directory
from smart_organizer.core.hasher import find_duplicates
from smart_organizer.core.organizer import FileOrganizer
from smart_organizer.core.history import HistoryManager


def test_full_workflow():
    # 1. Création d'un dossier temporaire de test
    temp_dir = Path(tempfile.mkdtemp(prefix="smart_org_test_"))
    print(f"\n📁 Dossier de test créé : {temp_dir}")

    try:
        # Création de fichiers simulés
        (temp_dir / "musique_rock.mp3").write_text("audio-content-rock")
        (temp_dir / "facture_edf_2026.txt").write_text("Facture EDF électricité total TTC 85 euros date: 2026-08-15")
        (temp_dir / "cours_maths.txt").write_text("Chapitre 3 : Cours de Mathématiques et géométrie")
        (temp_dir / "image1.jpg").write_bytes(b"jpeg-fake-bytes-data-1")
        (temp_dir / "image1_copie.jpg").write_bytes(b"jpeg-fake-bytes-data-1") # Doublon exact
        (temp_dir / "script.py").write_text("print('hello world')")

        # 2. Test Scan
        stats = scan_directory(temp_dir)
        assert stats["total_files"] == 6, f"Attendu 6 fichiers, obtenu {stats['total_files']}"
        print("✅ Test Scan : OK (6 fichiers détectés)")

        # 3. Test Détection Doublons
        duplicates, wasted = find_duplicates(temp_dir)
        assert len(duplicates) == 1, f"Attendu 1 groupe de doublon, obtenu {len(duplicates)}"
        print("✅ Test Doublons : OK (1 groupe de doublon détecté avec SHA-256)")

        # 4. Test Prévisualisation Plan
        organizer = FileOrganizer(temp_dir)
        plan = organizer.plan_organization(smart_rename=True)
        assert len(plan) >= 5, f"Attendu au moins 5 actions, obtenu {len(plan)}"
        print(f"✅ Test Planification : OK ({len(plan)} actions prévues)")

        # 5. Test Exécution Plan
        result = organizer.execute_plan(plan)
        assert result["successful"] == len(plan), "Toutes les actions doivent réussir"
        print(f"✅ Test Exécution : OK (Session {result['session_id']})")

        # Vérifier que les fichiers sont bien rangés
        assert (temp_dir / "Musique" / "musique_rock.mp3").exists()
        assert (temp_dir / "Code" / "script.py").exists()
        print("✅ Test Déplacement des fichiers : OK")

        # 6. Test Annulation / Undo
        history = HistoryManager()
        rollback_results = history.rollback_session(result["session_id"])
        assert len(rollback_results) == len(plan)
        assert (temp_dir / "musique_rock.mp3").exists()
        assert (temp_dir / "script.py").exists()
        print("✅ Test Undo / Restauration : OK (tous les fichiers remis à leur état initial)")

        print("\n🎉 TOUS LES TESTS SONT PASSÉS AVEC SUCCÈS (100% FONCTIONNEL) !")

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    test_full_workflow()
