import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import auto_update as au


class AutoUpdate(unittest.TestCase):
    def test_numeric_and_stable(self):
        refs="\n".join("abc refs/tags/"+t for t in
                       ["v1.9.1","v1.10.0","v2.0.0-rc1","v3.0","dev"])
        self.assertEqual(au.newest(refs),("v1.10.0","abc"))

    def test_no_downgrade_or_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"skills"/"skill"
            folder.mkdir(parents=True)
            (folder/"SKILL.md").write_text("Versión 2.0.0.","utf8")
            for tag in ("v2.0.0","v1.9.9"):
                with patch.object(au,"git",return_value="abc refs/tags/"+tag) as git:
                    self.assertEqual(au.update(folder),"VIGENTE v2.0.0")
                    git.assert_called_once()

    def test_network_failure(self):
        with patch.object(au,"update",side_effect=subprocess.TimeoutExpired("git",15)), patch("builtins.print"):
            self.assertEqual(au.main(),1)

    def test_changed_tag(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"skills"/"skill"
            folder.mkdir(parents=True)
            (folder/"SKILL.md").write_text("Versión 1.0.0.","utf8")
            with patch.object(au,"git",side_effect=["abc refs/tags/v2.0.0","","xyz"]):
                with self.assertRaisesRegex(ValueError,"Etiqueta modificada"):
                    au.update(folder)

    def test_not_on_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"skills"/"skill"
            folder.mkdir(parents=True)
            (folder/"SKILL.md").write_text("Versión 1.0.0.","utf8")
            with patch.object(au,"git",side_effect=["abc refs/tags/v2.0.0","","abc","",
                                                   subprocess.CalledProcessError(1,"git")]), \
                 patch.object(subprocess,"run") as install:
                with self.assertRaises(subprocess.CalledProcessError):
                    au.update(folder)
                install.assert_not_called()

