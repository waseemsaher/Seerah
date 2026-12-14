import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from read import ROOT, path, extract, lectures, seconds


class ReviewChecks(unittest.TestCase):
    def test_timestamps(self):
        for num, text, rows in lectures():
            review = ROOT / 'reviews' / f'{int(num)-1:02}.md'
            if not review.exists():
                continue
            body = review.read_text()
            self.assertIn(re.search(r'https?://\S+', text)[0], body)
            for t in re.findall(r'(?<![\d:])(?:\d\d:)?\d\d:\d\d(?![\d:])', body):
                self.assertLessEqual(seconds(t), seconds(next(line.split()[-1] for line in text.splitlines() if 'Duration' in line)), t)

    def test_bukhari_variants(self):
        book = path('1681').read_text()
        for n, phrase in [(4770,'ما جربنا عليك إلا صدقا'), (4971,'ما جربنا عليك كذبا'),
                          (3531,'كيف بنسبي'), (4905,'دعوها فإنها منتنة')]:
            section = book.split(f'◆ {n} -',1)[1].split(f'◆ {n+1} -',1)[0]
            self.assertIn(phrase,section[:1800])

    def test_salman(self):
        page = extract('page','23833','1','214')
        self.assertIn('وأنا أسمع من فيه',re.sub('[ً-ٟ]','',page))

    def test_ancestry(self):
        text=(ROOT/'reviews/02.md').read_text()
        self.assertEqual(len(re.findall(r'^\| [^|]+ \| [^|]+ \| [^|]+ \| \d',text,re.M)),10)
