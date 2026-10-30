"""Main Textual application for GORO."""

from pathlib import Path
from typing import Optional

from rich.panel import Panel
from rich.table import Table
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import Header, Footer, Label

# Import widgets and dialogs
from ..widgets import RepoList, RepoDetails, StatusBar
from ..dialogs.repo_dialog import RepoDialog
from ..dialogs.confirm_dialog import ConfirmDialog
from ..dialogs.status_dialog import StatusDialog
from ..dialogs.sync_dialog import SyncDialog
from ...config import Config


class GRMApp(App):
    CSS_PATH = "../css/global.css"  # Fixed path to correct CSS location
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("a", "add_repo", "Add Repository"),
        ("r", "remove_repo", "Remove Repository"),
        ("s", "sync_repo", "Sync Repository"),
        ("S", "sync_all", "Sync All Repositories"),
        ("f2", "edit_repo", "Edit Repository"),
        ("t", "show_status", "Show Status"),
        ("c", "clear_logs", "Clear Logs"),
    ]

    def __init__(self):
        super().__init__()
        self.config = Config.load()
        self.selected_repo: Optional[str] = None

    def compose(self) -> ComposeResult:
        """Create child widgets for the goro."""
        with Container(classes="main-app"):
            yield Header(show_clock=True, id="header")

            # Main content area
            with Horizontal():
                # Left side - Repository list with header
                with Container(id="repo-container"):
                    yield Label("Repositories", classes="section-header")
                    yield RepoList(self.config.repos, id="repo-list")

                # Right side - Repository details
                yield RepoDetails(id="repo-details")

            # Status bar and footer
            status_bar = StatusBar(id="status-bar")
            status_bar.status = "Ready"
            yield status_bar
            yield Footer()

    def on_mount(self) -> None:
        """Handle app mount event."""
        self.title = "GORO"
        self.sub_title = f"Managing {len(self.config.repos)} repositories"

        # Initialize the repository list with all repositories
        if self.config.repos:
            repo_list = self.query_one("#repo-list", RepoList)
            repo_list.repos = self.config.repos

            # Select the first repository
            first_repo = next(iter(self.config.repos))
            self.selected_repo = first_repo
            details = self.query_one(RepoDetails)
            details.update_repo(self.config.repos[first_repo])

    def on_repo_list_selected(self, event: RepoList.Selected) -> None:
        """Handle repository selection."""
        self.selected_repo = event.repo_name
        repo = self.config.repos.get(self.selected_repo)
        if repo:
            details = self.query_one(RepoDetails)
            details.update_repo(repo)

        self.query_one(StatusBar).status = f"Selected: {self.selected_repo}"

