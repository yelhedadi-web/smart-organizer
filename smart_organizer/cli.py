import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Confirm
from rich import print as rprint
import time

from smart_organizer.core.scanner import scan_directory, format_size
from smart_organizer.core.hasher import find_duplicates
from smart_organizer.core.organizer import FileOrganizer
from smart_organizer.core.history import HistoryManager
from smart_organizer.core.watcher import start_watching

app = typer.Typer(
    help="🧠 SmartOrganizer - Assistant intelligent d'organisation locale et de nettoyage.",
    rich_markup_mode="rich"
)
console = Console()


@app.command("scan")
def scan_cmd(
    path: str = typer.Argument(".", help="Chemin du dossier à analyser"),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Scanner les sous-dossiers récursivement")
):
    """📊 Analyse un dossier et affiche sa composition, taille et catégories."""
    target_path = Path(path).expanduser().resolve()
    if not target_path.exists():
        console.print(f"[bold red]Erreur :[/bold red] Le dossier '{target_path}' n'existe pas.")
        raise typer.Exit(code=1)

    with console.status(f"[bold cyan]Analyse de {target_path}...[/bold cyan]"):
        stats = scan_directory(target_path, recursive=recursive)
        duplicates, wasted_bytes = find_duplicates(target_path, recursive=recursive)

    console.print(Panel.fit(
        f"[bold green]Dossier analysé :[/bold green] {target_path}\n"
        f"[bold white]Fichiers totaux :[/bold white] {stats['total_files']}  |  "
        f"[bold white]Taille totale :[/bold white] {stats['total_size_formatted']}\n"
        f"[bold yellow]Doublons trouvés :[/bold yellow] {len(duplicates)} groupes  |  "
        f"[bold yellow]Espace gaspillé :[/bold yellow] {format_size(wasted_bytes)}",
        title="✨ Résultat de l'analyse",
        border_style="cyan"
    ))

    # Tableau des catégories
    table = Table(title="📁 Répartition par Catégorie", header_style="bold magenta")
    table.add_column("Catégorie", style="cyan")
    table.add_column("Nombre de fichiers", justify="right", style="green")
    table.add_column("Taille", justify="right", style="yellow")

    for cat_name, cat_data in stats["categories"].items():
        if cat_data["count"] > 0:
            table.add_row(cat_name, str(cat_data["count"]), cat_data["size_formatted"])

    console.print(table)


@app.command("organize")
def organize_cmd(
    path: str = typer.Argument(".", help="Chemin du dossier à organiser"),
    apply: bool = typer.Option(False, "--apply", "-a", help="Appliquer directement sans mode simulation"),
    smart_rename: bool = typer.Option(True, "--smart-rename/--no-rename", help="Renommer intelligemment selon le contenu"),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Traiter récursivement")
):
    """🗂️ Organise et range automatiquement les fichiers avec prévisualisation sécurisée."""
    target_path = Path(path).expanduser().resolve()
    if not target_path.exists():
        console.print(f"[bold red]Erreur :[/bold red] Le dossier '{target_path}' n'existe pas.")
        raise typer.Exit(code=1)

    organizer = FileOrganizer(target_path)
    with console.status("[bold cyan]Calcul du plan d'organisation intelligent...[/bold cyan]"):
        plan = organizer.plan_organization(recursive=recursive, smart_rename=smart_rename)

    if not plan:
        console.print("[bold green]✅ Tout est déjà parfaitement ordonné ! Rien à déplacer.[/bold green]")
        return

    # Affichage du tableau de prévisualisation (Simulation / Dry Run)
    table = Table(title=f"📋 Prévisualisation des actions ({len(plan)} fichiers)", header_style="bold cyan")
    table.add_column("Fichier actuel", style="dim")
    table.add_column("Catégorie", style="magenta")
    table.add_column("Dossier de destination", style="green")
    table.add_column("Nouveau nom suggéré", style="bold yellow")

    for item in plan[:25]:  # Afficher les 25 premiers si la liste est longue
        table.add_row(
            item["source_name"],
            item["category"],
            item["subfolder"],
            item["destination_name"]
        )

    console.print(table)
    if len(plan) > 25:
        console.print(f"[dim]... et {len(plan) - 25} autres fichiers.[/dim]")

    # Si l'option --apply n'a pas été fournie, demander confirmation
    should_execute = apply
    if not should_execute:
        console.print("\n[bold yellow]Mode simulation par défaut.[/bold yellow]")
        should_execute = Confirm.ask("Voulez-vous exécuter ces déplacements maintenant ?")

    if should_execute:
        with console.status("[bold green]Application des déplacements sécurisés...[/bold green]"):
            result = organizer.execute_plan(plan)

        console.print(Panel.fit(
            f"[bold green]Organisation terminée avec succès ![/bold green]\n"
            f"Fichiers déplacés : [bold white]{result['successful']}/{result['total']}[/bold white]\n"
            f"ID de session : [bold cyan]{result['session_id']}[/bold cyan]\n"
            f"[dim](Pour annuler cette action à tout moment : smart-organizer undo {result['session_id']})[/dim]",
            title="🎉 Succès",
            border_style="green"
        ))
    else:
        console.print("[cyan]Opération annulée. Aucun fichier n'a été modifié.[/cyan]")


@app.command("duplicates")
def duplicates_cmd(
    path: str = typer.Argument(".", help="Chemin du dossier à analyser"),
    clean: bool = typer.Option(False, "--clean", help="Supprimer les copies en double et garder l'original"),
    recursive: bool = typer.Option(True, "--recursive/--flat", help="Rechercher dans les sous-dossiers")
):
    """🔍 Détecte les doublons stricts (SHA-256) et libère de l'espace disque."""
    target_path = Path(path).expanduser().resolve()
    with console.status("[bold cyan]Recherche et hachage des doublons...[/bold cyan]"):
        duplicates, wasted_bytes = find_duplicates(target_path, recursive=recursive)

    if not duplicates:
        console.print("[bold green]✅ Aucun doublon détecté ! Votre stockage est optimisé.[/bold green]")
        return

    console.print(Panel.fit(
        f"[bold yellow]Doublons trouvés :[/bold yellow] {len(duplicates)} groupes de fichiers identiques\n"
        f"[bold green]Espace récupérable :[/bold green] {format_size(wasted_bytes)}",
        title="⚠️ Doublons détectés",
        border_style="yellow"
    ))

    table = Table(title="Fichiers identiques", header_style="bold yellow")
    table.add_column("Groupe", justify="center")
    table.add_column("Fichiers originaux & copies", style="dim")

    for i, (file_hash, paths) in enumerate(list(duplicates.items())[:15], 1):
        paths_str = "\n".join([f"• {p.relative_to(target_path) if p.is_relative_to(target_path) else p}" for p in paths])
        table.add_row(f"#{i}", paths_str)

    console.print(table)

    if clean:
        if Confirm.ask(f"Supprimer les doublons pour récupérer {format_size(wasted_bytes)} ? (Le premier fichier de chaque groupe sera conservé)"):
            freed = 0
            count = 0
            for paths in duplicates.values():
                # Garder le premier (original), supprimer les suivants
                for p in paths[1:]:
                    try:
                        sz = p.stat().st_size
                        p.unlink()
                        freed += sz
                        count += 1
                    except Exception as e:
                        console.print(f"[red]Erreur sur {p}: {e}[/red]")
            console.print(f"[bold green]✨ {count} fichiers doublons supprimés ! {format_size(freed)} libérés.[/bold green]")


@app.command("undo")
def undo_cmd(
    session_id: Optional[str] = typer.Argument(None, help="ID de la session à annuler (optionnel, prend la dernière par défaut)")
):
    """⏪ Annule une session d'organisation et remet les fichiers à leur place initiale."""
    history = HistoryManager()
    with console.status("[bold cyan]Restauration des fichiers...[/bold cyan]"):
        results = history.rollback_session(session_id)

    if not results:
        console.print("[yellow]Aucune session à annuler ou session introuvable.[/yellow]")
        return

    success_count = sum(1 for r in results if r["success"])
    console.print(f"[bold green]⏪ Annulation réussie : {success_count}/{len(results)} fichiers restaurés à leur emplacement d'origine.[/bold green]")


@app.command("history")
def history_cmd():
    """📜 Affiche l'historique des sessions d'organisation."""
    history = HistoryManager()
    sessions = history.get_recent_sessions()
    if not sessions:
        console.print("[dim]Aucun historique d'organisation enregistré.[/dim]")
        return

    table = Table(title="📜 Sessions d'organisation récentes", header_style="bold cyan")
    table.add_column("Session ID", style="bold green")
    table.add_column("Date / Heure", style="yellow")
    table.add_column("Nombre de fichiers", justify="right", style="white")
    table.add_column("Statut", style="magenta")

    for s in sessions:
        table.add_row(s["session_id"], s["timestamp"][:19], str(s["count"]), s["status"])

    console.print(table)


@app.command("watch")
def watch_cmd(
    path: str = typer.Argument(".", help="Chemin du dossier à surveiller (ex: ~/Téléchargements)"),
    smart_rename: bool = typer.Option(True, "--smart-rename/--no-rename", help="Renommer intelligemment")
):
    """👀 Surveille un dossier en temps réel et range automatiquement les nouveaux fichiers."""
    target_path = Path(path).expanduser().resolve()
    console.print(Panel.fit(
        f"[bold green]Surveillance active en temps réel de :[/bold green] {target_path}\n"
        f"Chaque nouveau fichier déposé sera instantanément classé.\n"
        f"[dim]Appuyez sur Ctrl+C pour arrêter.[/dim]",
        title="👀 Daemon SmartOrganizer",
        border_style="green"
    ))
    observer = start_watching(target_path, smart_rename=smart_rename)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        console.print("\n[yellow]Surveillance arrêtée.[/yellow]")
    observer.join()


@app.command("ui")
def ui_cmd(
    port: int = typer.Option(8000, "--port", "-p", help="Port pour l'interface web"),
    host: str = typer.Option("127.0.0.1", "--host", help="Hôte d'écoute")
):
    """🌐 Lance le tableau de bord Web moderne dans votre navigateur."""
    import uvicorn
    console.print(f"[bold green]🚀 Lancement de l'interface Web sur :[/bold green] [bold cyan]http://{host}:{port}[/bold cyan]")
    uvicorn.run("smart_organizer.web.app:app", host=host, port=port, reload=False)


def main():
    app()


if __name__ == "__main__":
    main()
