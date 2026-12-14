import re
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from ayah_review import ROOT, build, verses, seconds, lectures
from edition import CHANGES


class AyahTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build()

    def test_archive(self):
        with ZipFile(ROOT/'reviews/ayah-companion.zip') as z:
            self.assertEqual(len(z.namelist()), 37)
            self.assertEqual({p:z.read(p).decode() for p in z.namelist()}, self.files)
        for name in ['ayah-index.md','ayah-differences.md']:
            self.assertEqual(self.files[name], (ROOT/'reviews'/name).read_text())

    def test_sources(self):
        exact = set(dict(verses()).values())
        for i,s,rows in lectures():
            if int(i)==1:
                continue
            body = self.files[f'{int(i)-1:02}.md']
            citations = re.findall(r'^> (.+)$',body,re.M)
            links = re.findall(r'\[(\d[\d:]+)\]\((https?://\S+)&t=(\d+)s\) · الأسطر (\d+)–(\d+)',body)
            self.assertEqual(len(citations),len(links))
            self.assertTrue(set(citations)<=exact)
            for t,url,offset,start,end in links:
                self.assertIn(url,s)
                self.assertEqual(int(offset),max(0,seconds(t)-5))
                self.assertEqual(rows[int(start)-1][0],t)
                self.assertTrue(1<=int(start)<=int(end)<=len(rows))

    def test_similar_verses(self):
        body = self.files['01.md']
        for ref in ['يوسف 22','القصص 14']:
            self.assertIn('سورة '+ref+' · [10:10]',body)
        self.assertNotIn((1,'10:10'),CHANGES)

    def test_edited_fragments(self):
        refs = dict(verses())
        edits = [(n,t,new) for (n,t),(_,new,why) in CHANGES.items() if 'ضبط المقتبس' in why]
        self.assertEqual(len(edits),10)
        for n,t,new in edits:
            key = (6,33) if n in (10,18) else (6,59) if n==28 else (16,41)
            self.assertIn(new,refs[key])
