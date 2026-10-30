"""Repository CRUD operations for GORO."""

from typing import Optional, Tuple, Any
from pathlib import Path

from textual.app import ComposeResult
from textual.widgets import Static

from goro.config import Config


class RepoActions:
    """Handle repository add, remove, and edit actions."""

    def __init__(self, app):
        """Initialize with app instance."""
        self.app = app
        self.config = app.config

    async def action_add_repo(self) -> Optional[Static]:
        """Add a new repository."""
        async def handle_dialog_result(result: Tuple[str, Path] | None) -> None:
            if not result:
                return  # User cancelled

            name, path = result

            # Check for duplicate name
            if name in self.config.repos:
                yield self._create_notification(
                    f"A repository with name '{name}' already exists",
                    "error"
                )
                return

            try:
                # Add the new repository
                self.config.add_repo(name, str(path))
                self.config.save()

                yield self._create_status(f"Added repository: {name}")

            except ValueError as e:
                yield self._create_notification(str(e), "error")

        # Show the dialog
        return await self._show_dialog(RepoDialog(mode="add"), handle_dialog_result)

    async def action_remove_repo(self) -> Optional[Static]:
        """Remove the selected repository."""
        if not hasattr(self.app, 'selected_repo'):
            yield self._create_notification("No repository selected", "warning")
            return None

        async def remove_repo(confirmed: bool) -> None:
            if confirmed:
                try:
                    # Remove the repository
                    repo_name = self.app.selected_repo
                    self.config.remove_repo(repo_name)
                    self.config.save()

                    yield self._create_status(f"Removed repository: {repo_name}")

                except Exception as e:
                    yield self._create_notification(
                        f"Error removing repository: {str(e)}", "error"
                    )

        # Create and show the dialog
        dialog = ConfirmDialog(
            f"Are you sure you want to remove '{self.app.selected_repo}'?",
            confirm_text="Remove",
            cancel_text="Cancel"
        )

        # Show the dialog and wait for result
        return await self._show_dialog(dialog, remove_repo)

    async def action_edit_repo(self) -> Optional[Static]:
        """Edit the selected repository."""
        if not hasattr(self.app, 'selected_repo'):
            yield self._create_notification("No repository selected", "warning")
            return None

        repo = self.config.repos[self.app.selected_repo]

        async def handle_dialog_result(result: Tuple[str, str, Path] | None) -> None:
            if not result:
                return  # User cancelled

            old_name, new_name, new_path = result

            try:
                # If name changed, check for duplicates
                if old_name != new_name and new_name in self.config.repos:
                    yield self._create_notification(
                        f"A repository with name '{new_name}' already exists",
                        "error"
                    )
                    return

                # Check for duplicate path
                for repo_name, repo in self.config.repos.items():
                    if repo_name != old_name and Path(repo.path).resolve() == new_path:
                        yield self._create_notification(
                            f"A repository at this path already exists with name '{repo_name}'",
                            "error"
                        )
                        return

                # Remove the old repository if name changed
                if old_name != new_name:
                    self.config.remove_repo(old_name)

                # Add/update the repository
                self.config.add_repo(new_name, str(new_path))
                self.config.save()

                yield self._create_status(f"Updated repository: {new_name}")

            except Exception as e:
                yield self._create_notification(
                    f"Error updating repository: {str(e)}", "error"
                )

        # Show the dialog
        return await self._show_dialog(
            RepoDialog(mode="edit", repo_name=self.app.selected_repo, repo_path=repo.path),
            handle_dialog_result
        )

    @staticmethod
    def _create_notification(message: str, severity: str) -> None:
        """Create a notification message."""
        # This would be called on the app instance
        return None  # Placeholder - notifications handled by app

    @staticmethod
    def _create_status(message: str) -> None:
        """Create a status message."""
        # This would update the status bar
        return None  # Placeholder - status updates handled by app

    async def _show_dialog(self, dialog, callback) -> Optional[Static]:
        """Show a dialog and wait for result."""
        self.app.push_screen(dialog)
        return Static()  # Placeholder implementation