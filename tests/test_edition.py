from pathlib import Path
from zipfile import ZipFile
import re
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from edition import ROOT, lectures, build, edit, PENDING, CHANGES, QUOTATIONS, ANSAR
from listening import mixed_script, PRIORITY

class EditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build()
        cls.data = {int(i)-1:r for i,s,r in lectures() if int(i)>1}

    def test_reproducible_archive(self):
        with ZipFile(ROOT/'reviews/transcripts-draft.zip') as z:
            self.assertEqual(len(z.namelist()),36)
            self.assertEqual(set(z.namelist()),set(self.files))
            for name in z.namelist():
                self.assertEqual(z.read(name).decode(),self.files[name])
        self.assertEqual(self.files['CHANGES.md'],(ROOT/'reviews/CHANGES.md').read_text())

    def test_rows_and_audit_trail(self):
        total=duplicates=changed=mixed=0
        log=self.files['CHANGES.md']
        for n,rows in self.data.items():
            draft=re.findall(r'^\*\*\[([0-9:]+)\]\*\* *(.*)$',self.files[f'{n:02}.md'],re.M)
            self.assertEqual([t for t,_ in draft],[t for t,_ in rows])
            total+=len(rows)
            duplicates+=len(rows)-len(set(t for t,x in rows))
            for j,((t,before),(_,after)) in enumerate(zip(rows,draft),1):
                self.assertFalse(mixed_script(after))
                mixed+=mixed_script(before)
                if (n,t) in PENDING:self.assertEqual(before,after)
                if before==after:continue
                changed+=1
                self.assertIn(f'| {n} | {j} | [{t}]',log)
                self.assertIn(f'| {before} | {after} |',log)
        self.assertEqual((total,duplicates,changed,mixed),(65060,92,302,52))

    def test_priority_disposition(self):
        for n,t,*_ in PRIORITY:
            raw=[x for a,x in self.data[n] if a==t]
            self.assertEqual(len(raw),1)
            self.assertEqual(edit(n,t,raw[0])[0]==raw[0],(n,t) in PENDING)
        for n,t in CHANGES:
            self.assertEqual(sum(a==t for a,x in self.data[n]),1)

    def test_cross_script(self):
        self.assertIn('رجالكم ونسائكم',self.files['34.md'])
        self.assertIn('صاعا من تمر',self.files['15.md'])

    def test_reviewed_quotations(self):
        self.assertEqual(len(QUOTATIONS),63)
        for (n,t),(old,new,_) in QUOTATIONS.items():
            original = next(line for time,line in self.data[n] if time==t)
            expected = original.replace(old,new)
            self.assertIn(f'**[{t}]** {expected}\n',self.files[f'{n:02}.md'])

    def test_parallel_verses_unchanged(self):
        for n,t,word in [(16,'58:23','قادرٌ'),(23,'36:57','تؤمن'),
                         (23,'01:46:04','لهم اجر'),(23,'01:50:11','قبلهم')]:
            line = next(line for time,line in self.data[n] if time==t)
            self.assertIn(word,line)
            self.assertEqual(edit(n,t,line)[0],line)

    def test_ansar_in_context(self):
        self.assertEqual(len(ANSAR),31)
        for (n,t),(old,new,why) in ANSAR.items():
            line = next(line for time,line in self.data[n] if time==t)
            self.assertEqual(line.count(old),1)
            self.assertEqual(edit(n,t,line),(line.replace(old,new),why))
        for t in ('07:57','21:11','41:40','41:49','42:01','42:26','01:09:30'):
            line = next(line for time,line in self.data[35] if time==t)
            self.assertEqual(edit(35,t,line)[0],line)

    def test_two_kharijas(self):
        self.assertIn('3/395',ANSAR[35,'38:09'][2])
        self.assertIn('5/200',ANSAR[35,'38:19'][2])
        self.assertIn('لخارجة من الولد زيد بن خارجة',self.files['35.md'])
