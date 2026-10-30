"""Sync and status operations for GORO."""

from typing import List, Tuple, Optional
from pathlib import Path
import asyncio


class SyncStatusActions:
    """Handle sync and status-related actions."""

    def __init__(self, app):
        """Initialize with app instance."""
        self.app = app

    async def action_sync_repo(self) -> None:
        """Sync the selected repository with detailed logging."""
        if not hasattr(self.app, 'selected_repo'):
            self.app.notify("No repository selected", severity="warning")
            return

        repo_name = self.app.selected_repo
        repo_path = Path(self.app.config.repos[repo_name].path)

        # Get the status bar instance
        status_bar = self.app.query_one("StatusBar")
        status_bar.log(f"Starting sync for {repo_name}...", "info")

        # Define git commands to run
        commands: List[Tuple[str, str]] = [
            ("git add .", "Adding changes"),
            ('git commit -m "goro Sync: Auto-commit by GORO" --allow-empty-message', "Committing changes"),
            ("git pull", "Pulling latest changes"),
            ("git push", "Pushing changes")
        ]

        for cmd, description in commands:
            status_bar.log(f"{description}...", "info")
            try:
                # Run the command
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    cwd=repo_path,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                    shell=True
                )

                # Capture and log output
                while True:
                    line = await process.stdout.readline()
                    if not line:
                        break
                    line = line.decode().strip()
                    if line:  # Only log non-empty lines
                        status_bar.log(f"  {line}", "debug")

                # Wait for process to complete
                await process.wait()

            except Exception as e:
                error_msg = f"Error running '{cmd}': {str(e)}"
                status_bar.log(error_msg, "error")
                self.app.notify(error_msg, severity="error")
                return

        # Success
        status_bar.log(f"Successfully synced {repo_name}", "success")
        self.app.notify(f"Successfully synced {repo_name}", title="Sync Complete")

    async def action_show_status(self) -> None:
        """Show git status for the selected repository."""
        if not hasattr(self.app, 'selected_repo'):
            self.app.notify("No repository selected", severity="warning")
            return

        repo_name = self.app.selected_repo
        repo_path = Path(self.app.config.repos[repo_name].path)

        # Get the status bar instance for logging
        status_bar = self.app.query_one("StatusBar")
        status_bar.log(f"Checking status for {repo_name}...", "info")

        try:
            # Run git status command
            process = await asyncio.create_subprocess_shell(
                "git status",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                shell=True
            )

            # Capture output
            output: List[str] = []
            while True:
                line = await process.stdout.readline()
                if not line:
                    break
                output.append(line.decode().strip())

            # Wait for process to complete
            await process.wait()

            # Show status in a dialog
            status_output = "\n".join(output)
            self.app.push_screen(StatusDialog(status_output, repo_name))

        except Exception as e:
            error_msg = f"Error checking status: {str(e)}"
            status_bar.log(error_msg, "error")
            self.app.notify(error_msg, severity="error")

    def action_sync_all(self) -> None:
        """Sync all repositories."""
        if not self.app.config.repos:
            self.app.notify("No repositories configured", severity="warning")
            return

        self.app.push_screen(SyncDialog(self.app.config))

    def action_clear_logs(self) -> None:
        """Clear the status bar logs."""
        status_bar = self.app.query_one("StatusBar")
        status_bar.rich_log.clear()
        status_bar.log("Logs cleared", "info")