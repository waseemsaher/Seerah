import csv
import re
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from read import ROOT, lectures, seconds, sources, verses
from listening import build, PRIORITY

class Catalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {int(i)-1:dict(r) for i,s,r in lectures() if int(i)>1}
        cls.reviews = ROOT/'reviews'

    def test_all_review_files(self):
        index=(ROOT/'PROGRESS.md').read_text()
        self.assertEqual(set(self.rows),set(range(1,36)))
        for n in self.rows:
            self.assertIn(f'(reviews/{n:02}.md)',index)
            self.assertTrue((self.reviews/f'{n:02}.md').is_file())

    def test_time_links(self):
        for n in self.rows:
            text=(self.reviews/f'{n:02}.md').read_text()
            for t,value in re.findall(r'\[([0-9:]+)\]\(https://[^)]+&t=(\d+)s\)',text):
                self.assertEqual(seconds(t),int(value),(n,t))

    def test_referenced_verses(self):
        v=dict(verses())
        for n in range(4,36):
            text=(self.reviews/f'{n:02}.md').read_text()
            refs=re.findall(r'السورة (\d+)، الآية (\d+)\n\n> ([^\n]+)',text)
            self.assertEqual(len(refs),0 if n in (31,35) else 1,n)
            for a,b,line in refs:
                self.assertEqual(v[int(a),int(b)],line)

    def test_listening_queue(self):
        text=(self.reviews/'listening.md').read_text()
        self.assertEqual(text,build())
        for n,t,*_ in PRIORITY:
            self.assertIn(t,self.rows[n])
        for line in text.split('## اختلاط الحروف')[1].splitlines():
            if line.startswith('| ['):
                self.assertNotRegex(line.split('|')[-2],r'[a-zA-Z\u0e00-\u0e7f]')

    def test_parallels(self):
        covered=set()
        with (self.reviews/'parallels.csv').open(encoding='utf-8-sig') as f:
            data=csv.reader(f)
            next(data)
            for n,k,v,p,start,end,size,key in data:
                covered.add(int(n))
                self.assertIn(k,sources)
                self.assertIn(start,self.rows[int(n)])
                self.assertIn(end,self.rows[int(n)])
                self.assertLessEqual(seconds(start),seconds(end))
                self.assertGreaterEqual(int(size),8)
        self.assertEqual(covered,set(self.rows))
