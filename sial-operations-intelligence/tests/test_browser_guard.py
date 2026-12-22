from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from browser_guard import reserve


class Guard(unittest.TestCase):
    def test_two_runs(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"test.guard"
            a,b="a"*32,"b"*32
            self.assertEqual(reserve(p,"claim",a,1),"CLAIMED")
            self.assertEqual(reserve(p,"claim",b,2),"BUSY")
            self.assertEqual(reserve(p,"release",b,3),"NOT_OWNER")
            self.assertEqual(reserve(p,"claim",a,500),"CLAIMED")
            self.assertEqual(reserve(p,"claim",b,601),"BUSY")
            self.assertEqual(reserve(p,"claim",b,1101),"CLAIMED")
            self.assertEqual(reserve(p,"release",a,1102),"NOT_OWNER")
            self.assertEqual(reserve(p,"release",b,1103),"RELEASED")
            self.assertEqual(reserve(p,"claim",a,1104),"CLAIMED")
