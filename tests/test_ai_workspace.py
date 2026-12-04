"""AI Workspace (github.com/aliihjt/ai-workspace) runs these scripts from its system image."""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = "/usr/share/ai-workspace/image-info"


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class NoDnfOnTheImageTest(unittest.TestCase):
    # dnf can't install on AI Workspace, and its image already has the packages
    def test_setup(self):
        s = read("host", "setup.sh")
        self.assertIn(f"if [ ! -e {MARKER} ]; then", s)
        guarded = s.split(f"if [ ! -e {MARKER} ]; then", 1)[1].split("\nfi\n", 1)[0]
        self.assertIn("sudo dnf install", guarded)
        self.assertNotIn("sudo ", s.split(f"if [ ! -e {MARKER} ]; then", 1)[1].split("\nfi\n", 1)[1]
                         .split('cat <<EOF2', 1)[0])

    def test_macos_look(self):
        look = read("host", "macos-look.sh")
        self.assertIn(MARKER, look)
        self.assertNotIn("sudo dnf install", look.replace('|| sudo dnf install -y "$@"', ""))


if __name__ == "__main__":
    unittest.main()
