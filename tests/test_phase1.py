import json
import posixpath
import re
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from phase1 import assemble, REV, witnesses, lectures
from read import extract
from parallels import tokens
from edition import CHANGES


class WorkingEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files=assemble()
        cls.data=json.loads(cls.files['manifest.json'])

    def test_complete(self):
        self.assertEqual([d['lesson'] for d in self.data],list(range(1,36)))
        self.assertEqual(sum(d['rows'] for d in self.data),65060)
        self.assertFalse(any(d['audio_checked'] for d in self.data))
        changes=[x for d in self.data for x in d['changes']]
        self.assertEqual(sum(x['status']=='proposed' for x in changes),302)
        self.assertEqual(sum(x['status']=='deferred' for x in changes),8)
        for d,(_,src,rows) in zip(self.data,list(lectures())[1:]):
            self.assertIn(d['video'],src)
            for k in ['draft','review','verses']:
                self.assertIn(d[k],self.files)
            for c in d['changes']:
                self.assertEqual(rows[c['row']-1],(c['time'],c['original']))
                self.assertTrue(c['note'])

    def test_archive(self):
        with ZipFile(REV/'phase1.zip') as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({n:z.read(n).decode() for n in z.namelist()},self.files)

    def test_local_links(self):
        for f,body in self.files.items():
            if not f.endswith('.md'):
                continue
            for url in re.findall(r'\]\((?!https?://)([^)\n]+)\)',body):
                name=url.split('#')[0]
                if name:
                    self.assertIn(posixpath.normpath(posixpath.join(posixpath.dirname(f),name)),self.files.keys(),(f,name))

    def test_report_boundaries(self):
        w=witnesses()
        self.assertEqual(len(w),60)
        self.assertEqual(len(set((b,n) for b,n,_,_ in w)),58)
        self.assertIn(('البخاري','3905','31','بجوار ابن الدغنة'),w)
        self.assertNotIn(('البخاري','2298','31','بجوار ابن الدغنة'),w)
        self.assertIn('أخرجه البخاري',extract('page','1673',6,433))
        self.assertIn('قال ابن هشام حدثني بعض اهل العلم',' '.join(tokens(extract('page','23833',1,291))))

    def test_source_words(self):
        names={'الطبقات':'1686','السيرة':'23833','الروض الأنف':'1514','مسلم':'1727','البخاري':'1681'}
        count=0
        for cue,(old,new,why) in CHANGES.items():
            if 'مفتاح البحث' in why:
                name,v,p,key=re.fullmatch(r'(.+) (\d+)/(\d+)، مفتاح البحث «(.+)».',why).groups()
                page=' '+' '.join(tokens(extract('page',names[name],v,p)))+' '
                self.assertIn(' '+' '.join(tokens(new))+' ',page, cue)
                self.assertIn(' '+' '.join(tokens(key))+' ',page, cue)
                count+=1
            elif why.startswith('المصحف المرفق، سورة رقم'):
                a,b=re.findall(r'\d+',why)
                self.assertIn(' '+new+' ',' '+extract('ayah',a,b)+' ')
                count+=1
        self.assertEqual(count,43)
