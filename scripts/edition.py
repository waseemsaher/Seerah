"""Apply limited, auditable readings to copies of timestamped transcripts."""
import csv
import hashlib
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from read import verses, ROOT, lectures, seconds, path, sources
from listening import PRIORITY, mixed_script, repair

# Keys are lecture numbers, *not* the original archive numbers.
CHANGES = {
 (10,'02:02:30'):('لا يحزنك','لَيَحۡزُنُكَ','الأنعام 33، ضبط المقتبس بالمصحف المرفق.'),
 (18,'48:01'):('لا يحزنك','لَيَحۡزُنُكَ','الأنعام 33، ضبط المقتبس بالمصحف المرفق.'),
 (28,'01:26:46'):('ورقه الله يعلمها','وَرَقَةٍ إِلَّا يَعۡلَمُهَا','الأنعام 59، ضبط المقتبس بالمصحف المرفق.'),
 (19,'01:05:27'):('لنبو انهم','لَنُبَوِّئَنَّهُمۡ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (19,'01:05:44'):('لنبوئهم','لَنُبَوِّئَنَّهُمۡ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (19,'01:06:22'):('لنبوي انهم','لَنُبَوِّئَنَّهُمۡ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (20,'02:00'):('لنبؤنهم في الدنيا حسنة والأجر','لَنُبَوِّئَنَّهُمۡ فِي ٱلدُّنۡيَا حَسَنَةٗۖ وَلَأَجۡرُ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (21,'41:00'):('لنبوئهم في الدنيا حسنه والاجر','لَنُبَوِّئَنَّهُمۡ فِي ٱلدُّنۡيَا حَسَنَةٗۖ وَلَأَجۡرُ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (21,'01:29:24'):('لنبوئهم','لَنُبَوِّئَنَّهُمۡ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (23,'01:31:02'):('لنبوئهم','لَنُبَوِّئَنَّهُمۡ','النحل 41، ضبط المقتبس بالمصحف المرفق.'),
 (4,'53:06'):('كعب بني بن غالب','كعب بن لؤي بن غالب','السيرة 1/187 و189.'),
 (4,'53:09'):('ابي عمر المدني','أبي عمرو المدني','السيرة 1/187.'),
 (9,'45:34'):('عثمان المضعون مشهور ايش عثمان مضعون','عثمان بن مظعون مشهور ايش عثمان بن مظعون','تحرير الاسم في السياق، السيرة 1/253.'),
 (9,'01:17:24'):('عثمان مضعون','عثمان بن مظعون','السيرة 1/253.'),
 (9,'01:17:26'):('عثمان مضعون','عثمان بن مظعون','السيرة 1/253.'),

 (1,'09:24'):('تفسيده','تفسيره','السياق في 09:32.'),
 (1,'12:17'):('سيره الشام','سيرة ابن هشام','عنوان الكتاب، ثم السيرة 1/666.'),
 (1,'14:32'):('شكطان','شكّ الشيطان','السيرة 1/667، في الشرح لا في الآية.'),
 (1,'15:13'):('خالق فكم','خالفكم','السيرة 1/669.'),
 (1,'35:10'):('بني كناذ','بني كنانة','الطبقات 1/17.'),
 (2,'01:13:15'):('عامر بن عامر','عامر بن عمرو','السيرة 1/249 و682.'),
 (2,'01:07:09'):('ثنوا سعر','ثنوا صُعْرَ','السيرة 1/269، تتمة البيت في السطر التالي.'),
 (3,'44:07'):('يظن بمثلها','يُضَنّ بمثلها','المضنونة من الضن، مع تفسيرها بالبخل. السيرة 1/143.'),
 (3,'55:37'):('جابر بن عباس','جابر، وابن عباس','البداية والنهاية 3/374، ويؤيده لفظ «أنهما».'),
 (3,'01:13:52'):('المكفورين','المكفولين','السيرة 2/489، والبداية والنهاية في خبر وفد هوازن.'),
 (3,'01:21:33'):('بشر حيمه','بشر حيبة','البخاري 5101، في كلام عروة.'),
 (3,'01:30:53'):('عائد','عائذ','السيرة 1/179.'),
 (3,'01:31:15'):('عائد','عائذ','السيرة 1/179.'),
 (8,'28:11'):('قم فانزل','قُمۡ فَأَنذِرۡ','المدثر 2، من المصحف المرفق.'),
 (8,'01:23:15'):('العزه بن قصير','العزى بن قصي','السيرة 1/250 و680.'),
 (8,'01:23:18'):('العزه بن قصير','العزى بن قصي','السيرة 1/250 و680.'),
 (13,'55:10'):('سعر الخدود','صُعْرَ الخدود','السيرة 1/269.'),
 (19,'39:19'):('هشامحط','هشام حط','فصل كلمتين.'),
 (26,'19:59'):('هشامب','هشام','اسم ابن هشام، يسبقه «ابن» في السطر السابق.'),
 (26,'31:12'):('نقد الصحيفه','نقض الصحيفة','عنوان الخبر في السيرة 1/374.'),
 (32,'42:52'):('من القريه العظيم','من القريتين عظيم','الزخرف 31. هذا جزء من استشهاد يمتد على سطرين.'),
}

def reviewed_quotations(previous):
    """Only apply reviewed cues. Do not derive changes from search hits."""
    quran = dict(verses())
    names = [l.removeprefix('سورة ') for l in path('quran').read_text().splitlines()
             if l.startswith('سورة ')]
    changes = {}
    with (ROOT/'scripts/quotations.tsv').open(encoding='utf-8') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            cue = int(row['lecture']), row['time']
            a, b = int(row['sura']), int(row['ayah'])
            new = row['reading']
            if cue in changes or cue in previous:
                raise ValueError(('Duplicate quotation', cue))
            if not new or f' {new} ' not in f' {quran[a,b]} ':
                raise ValueError(('Unknown quotation', cue))
            why = f'{names[a-1]} {b}، مقابلة نصية بالمصحف المرفق.'
            if cue == (14,'01:05:23'):
                why = 'اللفظ مشترك بين التوبة 33 والفتح 28 والصف 9.'
            changes[cue] = row['original'], new, why
    return changes


QUOTATIONS = reviewed_quotations(CHANGES)
CHANGES.update(QUOTATIONS)

# Limit each substitution to the lectures whose occurrences were inspected.
NAMES = [
 ({1,4,5,8,9,10,13,14,18,19,22,23,24,26},'عبد العزه','عبد العزى','رسم اسم العلم، انظر مثلًا السيرة 1/187 و250 و683.'),

 ({8,9,19,22,24},'مضعون','مظعون','السيرة 1/253 و323 و327، والطبقات 3/200 لزينب.'),
 ({4,8,24,26},'خويدد?','خويلد','السيرة 1/189 لخديجة، و250 للزبير، و263 لأبي ذؤيب.'),
 ({3,8},'ذئيب','ذؤيب','السيرة 1/160–161 في نسب حليمة، و263 في اسم الشاعر.'),
 ({3},'حنيمه','حليمة','السيرة 1/160–161.'),
 ({3,14,18},'مخسوم|مخزون','مخزوم','السيرة 1/179 و261، والطبقات 4/52.'),
]
NOTES = {
 (15,'56:24'):'البداية والنهاية 7/346 والطبقات 6/114 يتفقان على «صاعًا من تمر».',
 (34,'01:14:04'):'السيرة 1/437 والروض الأنف 4/63 والبداية والنهاية 4/380.',
 (33,'42:59'):'إصلاح حرف دخيل فقط. ورد في البخاري 3816 «فيهدي» في سياق الخبر.',
 (35,'19:37'):'ضبط زريق في السيرة 1/431 دون اعتماد بقية سلسلة النسب.',
}
PENDING={(n,t):check for n,t,_,check in PRIORITY if (n,t) not in CHANGES and (n,t)!=(19,'44:47')}

def edit(n,t,text):
    key=n,t
    notes=[]
    out=text
    if mixed_script(out):
        out=repair(out)
        notes.append(NOTES.get(key,'استعادة الرسم العربي من سياق السطر، مقترح للسماع.'))
    if key in CHANGES:
        old,new,why=CHANGES[key]
        if out.count(old)!=1:raise ValueError((key,old))
        out=out.replace(old,new)
        notes.append(why)
    for group,pattern,replacement,reason in NAMES:
        if n in group:
            out,count=re.subn(pattern,replacement,out)
            if count:notes.append(reason)
    if mixed_script(out):raise ValueError((key,out))
    return out,' '.join(notes)

def compile_lecture(n,s):
    url=re.search(r'https?://\S+',s)[0]
    log=[]
    pending=[]
    number=0
    def apply(m):
        nonlocal number
        number+=1
        t,raw=m[2],m[3]
        draft,note=edit(n,t,raw)
        link=f'[{t}]({url}&t={max(0,seconds(t)-5)}s)'
        if draft!=raw:
            log.append((number,link,raw,draft,note))
        if (n,t) in PENDING:
            pending.append((number,link,raw,PENDING[n,t]))
        return m[1]+draft
    body=re.sub(r'^(\*\*\[([0-9:]+)\]\*\* *)([^\r\n]*)',apply,s,flags=re.M)
    title,body=body.split('\n',1)
    warning=f'> مسودة تحريرية للمجلس {n}. لم تُقابل بالصوت. عدد الأسطر المعدلة {len(log)}. التوقيت بداية السطر في التفريغ الآلي.'
    return title+'\n\n'+warning+'\n'+body,log,pending

def build():
    if hashlib.sha256(path('lectures').read_bytes()).hexdigest()!=sources['lectures']['sha256']:
        raise ValueError('Unexpected source archive')
    files={}
    changes=[]
    pending=[]
    seen=[]
    for i,s,rows in lectures():
        n=int(i)-1
        if n==0:continue
        seen.extend((n,t) for t,_ in rows if (n,t) in QUOTATIONS)
        draft,log,flags=compile_lecture(n,s)
        if re.findall(r'^\*\*\[([0-9:]+)\]',draft,re.M)!=[t for t,x in rows]:
            raise ValueError(n)
        files[f'{n:02}.md']=draft
        changes.extend((n,*x) for x in log)
        pending.extend((n,*x) for x in flags)
    if sorted(seen) != sorted(QUOTATIONS):
        raise ValueError('Missing or ambiguous quotation')
    if len(pending)!=len(PENDING):raise ValueError('Missing or ambiguous cue')
    def table(rows):
        return '\n'.join('| '+' | '.join(str(x).replace('|','&#124;') for x in row)+' |' for row in rows)
    report=f"""# سجل تحرير التفريغات

تضم النسخة {len(files)} مجلسًا دون التشويقة. تغيّر {len(changes)} سطرًا. لم نسمع التسجيلات، ولا تُعد الصياغة المعدلة نقلًا حرفيًا عن الشيخ. الأرقام في عمود السطر تعدّ الأسطر المؤقتة بدءًا من 1، لأن عدة أسطر قد تبدأ في الثانية نفسها. يسبق رابط السماع موضع النص بخمس ثوانٍ.

ضُبطت أجزاء من الاقتباسات على المصحف المرفق. قد يمتد المقتبس عبر سطرين. لا يدل إثبات كلمة من المصحف على أنها سُمعت في التسجيل، ولا يشمل الضبط بقية السطر بالضرورة.

## ما أبقيناه كما هو من قائمة الأولويات

| المجلس | السطر | السماع | الأصل | سبب التعليق |
|---|---|---|---|---|
{table(pending)}

## ما تغيّر في المسودة

| المجلس | السطر | السماع | الأصل | القراءة المقترحة | المستند |
|---|---|---|---|---|---|
{table(changes)}
"""
    files['CHANGES.md']=report
    return files

def write():
    files=build()
    (ROOT/'reviews/CHANGES.md').write_text(files['CHANGES.md'])
    with ZipFile(ROOT/'reviews/transcripts-draft.zip','w') as z:
        for name,text in files.items():
            z.writestr(ZipInfo(name),text.encode(),compress_type=ZIP_DEFLATED,compresslevel=6)

if __name__=='__main__':write()
