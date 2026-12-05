# راهنمای انتشار در GitHub

این پوشه پروژه کامل است، نه فایل نصب. فایل ZIP را استخراج کنید. پوشه مخفی `.github` باید در GitHub قرار گیرد. ابتدا در https://github.com/new یک مخزن Public با نام `euro-expense-tracker` بسازید و README یا License اولیه اضافه نکنید.

در ترمینال داخل پوشه‌ای که README.md دارد اجرا کنید:

```bash
git init -b main
git add .
git status --short
git commit -m "Initial release of Euro Expense Tracker"
git remote add origin https://github.com/alizangeneh/euro-expense-tracker.git
git push -u origin main
```

پس از موفقیت چهار مرحله در تب Actions، برای انتشار نسخه اول اجرا کنید:

```bash
git tag -a v1.0.0 -m "Euro Expense Tracker v1.0.0"
git push origin v1.0.0
```

به تب Actions و سپس Releases بروید. فقط اگر ساخت و تست هر چهار سیستم موفق شود، انتشار خودکار انجام می‌شود. هیچ فایل واقعی expenses.csv را در GitHub منتشر نکنید. اگر مخزن از قبل وجود دارد، قبل از push محتویات آن را بررسی کنید و تاریخچه را بازنویسی نکنید. راهنمای کامل انگلیسی: docs/PUBLISHING.md.
