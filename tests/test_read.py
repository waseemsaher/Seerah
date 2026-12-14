import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from read import extract,verses,lectures,seconds

class TestSources(unittest.TestCase):
    def test_time(self):
        self.assertEqual(seconds('01:20:43'),4843)
        self.assertEqual(seconds('80:43'),4843)
    def test_files(self):
        self.assertEqual([i for i,_,_ in lectures()],[f'{j:02}' for j in range(1,37)])
    def test_interval(self):
        self.assertEqual(extract('lecture','02','10:10','10:13').count('['),1)
    def test_volumes(self):
        self.assertIn('نَهْجُ',extract('page','23833','1','4'))
        self.assertNotIn('نَهْجُ',extract('page','23833','0','4'))
    def test_ayah(self):
        self.assertEqual(len(dict(verses())),6236)
        self.assertIn(extract('ayah','12','22'),(Path(__file__).resolve().parents[1]/'reviews/01.md').read_text())
    def test_duplicate(self):
        s=extract('page','43','15','23')
        self.assertIn('18963',s)
        self.assertIn('---',s)
