# سيرة رسول الله ﷺ

مستودع إعداد المادة العلمية المصاحبة لمجالس الشيخ أحمد السيد في سيرة ابن هشام. يبدأ الطالب بالسماع، ثم يرجع إلى النصوص والشروح والتدريبات حسب حاجته.

## نسخة العمل الأولى

[تنزيل حزمة المجالس الـ35](https://github.com/waseemsaher/Seerah/raw/refs/heads/main/reviews/phase1.zip) · [شواهد الصحيحين](reviews/hadith.md) · [المؤجل للمراجعة](reviews/deferred.md)

افتح README.md داخل الحزمة لاختيار المجلس والوصول إلى التسجيل والمراجعة والتفريغ ومقارنة الآيات. يضم manifest.json بيانات الربط وتاريخ التعديلات على مستوى السطر. تصلح النسخة لإعداد المادة التعليمية مع إبقاء الألفاظ التي تحتاج سماعًا معلّقة.

## التفريغات

[دليل أسماء الأنصار](reviews/ansar.md) · [قرارات مراجعة الاقتباسات](reviews/quotation-decisions.md) · [مقابلة الآيات بالمصحف](reviews/ayah-index.md) · [نتائج مراجعة المواضع الثمانية](reviews/pending.md)

[تنزيل مسودة المجالس الـ35](https://github.com/waseemsaher/Seerah/raw/refs/heads/main/reviews/transcripts-draft.zip) · [مقارنة التعديلات بالأصل](reviews/CHANGES.md)

الترقيم في المسودة من 01 إلى 35 حسب رقم المجلس. في الأرشيف الأصلي تسبق التشويقة المجلس الأول، فيبدأ عند الملف 02. تحفظ المسودة ترتيب السطور والتوقيتات. تُقرأ بوصفها تفريغًا آليًا مع تصحيحات محدودة، ولا يُعتمد عليها وحدها لنقل ألفاظ الشيخ.

## أين وصل العمل؟

ابدأ من [سجل التقدم](PROGRESS.md) ثم [قرارات المشروع](DECISIONS.md). يحدّد [فهرس المصادر](SOURCES.json) النسخ ببصماتها، ويعرض [الفحص](reviews/audit.json) مؤشرات تحتاج إلى مراجعة. نجاح الاختبارات التقنية لا يعني اعتماد رواية أو تصحيح نص.

تتوفر [مراجعات المجالس الخمسة والثلاثين](PROGRESS.md#فهرس-المراجعات) و[قائمة المواضع التي تحتاج إلى سماع](reviews/listening.md). تحفظ الملفات الأصلية ألفاظ التفريغ الآلي كما وردت.

## أدوات العمل

تحتاج إلى Python 3.10 أو أحدث. من جذر المشروع شغّل الأوامر التالية مباشرة. تُفك تلقائيًا نسخ تفسير الطبري وفتح الباري والبداية والنهاية من sources/packed عند أول استعمال بعد التحقق من بصماتها.

```sh
python3 scripts/audit.py
python3 scripts/matches.py
python3 scripts/parallels.py
python3 scripts/listening.py
python3 scripts/edition.py
python3 scripts/ayah_review.py
python3 scripts/phase1.py
python3 scripts/read.py lecture 02 05:43 06:39
python3 scripts/read.py page 23833 1 4
python3 scripts/read.py ayah 1 2
python3 -m unittest discover -s tests
```

يعرض المستخرج المقطع المطلوب. في ملفات OpenITI تُعرض مواضع علامة الصفحة مع سياقها للمقابلة، ولا تُعتمد حدود الصفحة تلقائيًا.
