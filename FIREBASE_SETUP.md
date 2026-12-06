# ربط JobWatch بـ Firebase (مرة واحدة)

1. **Authentication**: Firebase Console ← Build ← Authentication ← Get started ← Sign-in method ← فعّل **Google** واحفظ.
2. **النطاق المسموح**: Authentication ← Settings ← Authorized domains ← Add domain: `اسم_حسابك.github.io`.
3. **Firestore**: Build ← Firestore Database ← Create database (Production mode).
4. **القواعد**: Firestore ← Rules ← الصق محتوى `firestore.rules` ← Publish.
5. **مفتاح العامل**: Project settings ← Service accounts ← Generate new private key (ينزل ملف JSON).
   في GitHub: Settings ← Secrets ← Actions ← سر باسم `FIREBASE_SERVICE_ACCOUNT` والصق **كامل محتوى** ملف JSON. لا ترفع هذا الملف إلى المستودع أبداً.
   وأضف أيضاً السر `TELEGRAM_BOT_TOKEN`.
6. **الموقع**: GitHub ← Settings ← Pages ← Deploy from a branch ← `main` و`/docs` ← Save.
   الرابط: `https://اسم_حسابك.github.io/اسم_المستودع/`
7. **الأمان**: في Google Cloud Console ← APIs & Services ← Credentials ← مفتاح Browser، قيّده بـ HTTP referrers على نطاق موقعك.
8. شغّل **JobWatch worker** يدوياً من تبويب Actions للتجربة.
