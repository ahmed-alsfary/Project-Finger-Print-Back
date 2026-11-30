# تشغيل تطبيق الموبايل (Flutter)

## 1) شغّل الـ API أولاً

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 2) شغّل التطبيق

```bash
cd mobile
flutter pub get
```

### iPhone Simulator (عندك جاهز)
```bash
flutter run -d "iPhone 17 Pro" --dart-define=API_BASE=http://127.0.0.1:8000/api/v1
```

### Android Emulator
```bash
flutter run -d android --dart-define=API_BASE=http://10.0.2.2:8000/api/v1
```

### جهاز حقيقي على نفس الشبكة
استبدل IP بجهازك:
```bash
flutter run --dart-define=API_BASE=http://192.168.x.x:8000/api/v1
```

## ملاحظات
- التطبيق حالياً skeleton: OTP + Check In/Out.
- OTP يظهر في **لوج السيرفر** (ليس SMS حقيقي).
- أنشئ موظفاً من لوحة الأدمن أو API ثم سجّل دخوله برقم هاتفه.
