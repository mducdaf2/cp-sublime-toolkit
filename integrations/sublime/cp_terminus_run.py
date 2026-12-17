import os
import tempfile
import sublime
import sublime_plugin


class CpTerminusRunCommand(sublime_plugin.WindowCommand):
    def run(self):
        view = self.window.active_view()
        if not view:
            return

        file_path = view.file_name()
        if not file_path or not file_path.lower().endswith(".cpp"):
            sublime.status_message("CP20: Please open a .cpp file first.")
            return

        if view.is_dirty():
            view.run_command("save")

        file_dir = os.path.dirname(file_path)
        cache_path = os.path.join(tempfile.gettempdir(), "cp_target.txt")
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write(file_path + "\n")

        panel = self.window.find_output_panel("Terminus")
        is_alive = (
            panel is not None
            and not panel.settings().get("terminus_view.finished", False)
        )

        def send_cmd():
            self.window.run_command("show_panel", {"panel": "output.Terminus"})
            p = self.window.find_output_panel("Terminus")
            if p is not None:
                self.window.focus_view(p)
            self.window.run_command(
                "terminus_send_string",
                {"string": "run\n", "visible_only": True},
            )

        if is_alive:
            send_cmd()
        else:
            self.window.run_command(
                "terminus_open",
                {
                    "cmd": "cmd.exe",
                    "cwd": file_dir,
                    "panel_name": "Terminus",
                    "focus": True,
                },
            )
            sublime.set_timeout(send_cmd, 450)