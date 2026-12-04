# JobWatch — نموذج أولي

جمع فرص العمل من RSS ومواقع HTML وقنوات تلغرام العامة، ثم مطابقتها مع ملف كل مستخدم وإرسال تنبيه عبر بوت تلغرام.

## الأسرع: واجهة محلية (روابط فقط)
```bash
pip install -r requirements.txt
python app.py        # يفتح http://localhost:8000
```
الصق روابط المواقع أو قنوات تلغرام (سطر لكل رابط)، واكتب اهتماماتك، واضغط «ابحث الآن». يتعرّف التطبيق تلقائياً على نوع كل رابط: قناة تلغرام عامة، أو RSS، أو صفحة فيها رابط RSS، أو صفحة عادية (يستخرج روابط الإعلانات منها). زر «احفظ للمراقبة المستمرة» يكتب الإعدادات ثم يعمل `run.py` كل فترة ويرسل تنبيهات تلغرام.

## التشغيل المباشر (بدون واجهة)
```bash
pip install -r requirements.txt
python tests/test_offline.py      # فحص بدون إنترنت

# 1) عدّل sources.json: ضع مصادرك الحقيقية واجعل enabled = true
# 2) عدّل profiles/demo-user.json (أو أنشئ ملفاً لكل مستخدم)
python run.py --seed               # أول مرة: حفظ المنشورات الحالية دون إرسال
python run.py                      # دورة واحدة
python run.py --loop 30            # تكرار كل 30 دقيقة
```
دون إعداد البوت تُطبع التنبيهات في الشاشة (dry-run).

## إعداد بوت تلغرام
1. من BotFather أنشئ بوتاً وخذ التوكن، ثم: `set TELEGRAM_BOT_TOKEN=...` (ويندوز) أو `export TELEGRAM_BOT_TOKEN=...`
2. أرسل `/start` للبوت من حسابك، ثم افتح `https://api.telegram.org/bot<TOKEN>/getUpdates` وانسخ `chat.id`
3. ضعه في `telegram_chat_id` داخل ملف المستخدم.

## هيكل الملفات
- `collectors.py` جمع المصادر · `matcher.py` المطابقة (عربي/إنجليزي) · `store.py` SQLite ومنع التكرار
- `notifier.py` الإرسال · `run.py` التشغيل · `profiles/` ملف لكل مستخدم · `sources.json` المصادر

## ما ينقص (الخطوات التالية)
- استخراج الملف الشخصي من السيرة الذاتية (PDF/Word) بـ Claude API بدل كتابة profile يدوياً
- مطابقة ذكية (embeddings / نموذج لغوي) فوق الكلمات المفتاحية
- واجهة ويب + تسجيل Google + قاعدة Postgres (Supabase) بدل ملفات JSON وSQLite
- جامع تلغرام للقنوات الخاصة (Telethon) وحدود الإرسال للمستخدمين الكثر

## التشغيل على GitHub (بدون جهاز يعمل دائماً)
1. أنشئ مستودعاً **Private** (لأن ملفاتك تحوي اهتماماتك) وارفع محتويات هذا المجلد إليه، ومنها `.github/workflows/jobwatch.yml`.
2. ضع الروابط في `sources.json` واهتماماتك في `profiles/` (يمكنك إنشاؤها من `python app.py` ثم زر الحفظ).
3. من **Settings ← Secrets and variables ← Actions ← New repository secret** أضف: `TELEGRAM_BOT_TOKEN` و`TELEGRAM_CHAT_ID`.
4. من تبويب **Actions** فعّل الـ workflows ثم شغّل **JobWatch** يدوياً (Run workflow). أول تشغيل يحفظ المنشورات الحالية دون إرسال، وبعده يعمل كل 30 دقيقة.
