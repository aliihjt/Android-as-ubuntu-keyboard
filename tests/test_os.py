"""AI Workspace (os/): the image recipe and its files fit together."""
import configparser
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OS = os.path.join(ROOT, "os")
FILES = os.path.join(OS, "files")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def in_image(path):
    """True if the overlay (os/files) puts this absolute path into the image."""
    return os.path.exists(os.path.join(FILES, path.lstrip("/")))


class ContainerfileTest(unittest.TestCase):
    def test_copy_sources_exist(self):
        for src in re.findall(r"^COPY (\S+) ", read(OS, "Containerfile"), re.M):
            self.assertTrue(os.path.exists(os.path.join(ROOT, src)), src)

    def test_enabled_units_are_in_the_overlay(self):
        units = re.search(r"systemctl enable ([^&\\]+)", read(OS, "Containerfile")).group(1).split()
        for u in units:
            self.assertTrue(in_image("/usr/lib/systemd/system/" + u), u)


class OverlayTest(unittest.TestCase):
    def test_scripts_are_executable(self):
        scripts = [os.path.join(FILES, "usr/bin/ai-workspace")]
        d = os.path.join(FILES, "usr/libexec/ai-workspace")
        scripts += [os.path.join(d, n) for n in os.listdir(d)]
        for s in scripts:
            self.assertTrue(os.access(s, os.X_OK), s)
            self.assertTrue(read(s).startswith("#!/bin/bash"), s)

    def test_units_run_files_that_exist(self):
        d = os.path.join(FILES, "usr/lib/systemd/system")
        for name in os.listdir(d):
            for cmd in re.findall(r"^ExecStart=-?(\S+)", read(d, name), re.M):
                if cmd.startswith(("/usr/bin/rpm-ostree", "/usr/bin/flatpak")):
                    continue  # part of Fedora Silverblue
                self.assertTrue(in_image(cmd), f"{name}: {cmd}")
            if name.endswith(".timer"):
                self.assertTrue(os.path.exists(os.path.join(d, name[:-6] + ".service")), name)

    def test_launchers(self):
        d = os.path.join(FILES, "usr/share/applications")
        for name in os.listdir(d):
            c = configparser.ConfigParser(interpolation=None)
            c.optionxform = str
            c.read(os.path.join(d, name), encoding="utf-8")
            e = c["Desktop Entry"]
            self.assertEqual(e["Type"], "Application")
            exe = e["Exec"].split()[0]
            self.assertIn(exe, ("ai-workspace", "chromium-browser", "/usr/libexec/ai-workspace/first-login-start"))
            if e["Icon"] == "ai-workspace":
                self.assertTrue(in_image("/usr/share/icons/hicolor/scalable/apps/ai-workspace.svg"))

    def test_dock_and_shortcut(self):
        conf = read(FILES, "etc/dconf/db/local.d/00-ai-workspace")
        for app in re.findall(r"'(ai-workspace-[a-z]+\.desktop)'", conf):
            self.assertTrue(in_image("/usr/share/applications/" + app), app)
        path = re.search(r"custom-keybindings=\['([^']+)'\]", conf).group(1)
        self.assertIn("[" + path.strip("/") + "]", conf)
        self.assertIn("command='ai-workspace ask-window'", conf)

    def test_helper_commands(self):
        helper = read(FILES, "usr/bin/ai-workspace")
        for cmd in ("status", "update", "rollback", "windows", "ask", "ask-window", "setup"):
            self.assertRegex(helper, r"\n  %s\)" % re.escape(cmd))
        # the first-login script and Claude's PC guide it relies on
        self.assertTrue(in_image("/usr/libexec/ai-workspace/first-login"))
        self.assertTrue(in_image("/usr/share/ai-workspace/claude/CLAUDE.md"))
        self.assertTrue(in_image("/usr/share/ai-workspace/claude/.claude/settings.json"))


class HostScriptsTest(unittest.TestCase):
    def test_no_dnf_on_the_image(self):
        # dnf can't install on AI Workspace, and the image already has the packages
        marker = "/usr/share/ai-workspace/image-info"
        self.assertIn(f"if [ ! -e {marker} ]; then", read(ROOT, "host", "setup.sh"))
        look = read(ROOT, "host", "macos-look.sh")
        self.assertIn(marker, look)
        self.assertNotIn("sudo dnf install -y gnome-shell-extension", look)


if __name__ == "__main__":
    unittest.main()
