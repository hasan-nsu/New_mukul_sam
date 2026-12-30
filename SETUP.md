# NME Simple — নিউ মুকুল ইলেকট্রনিক্স (main shop only)

A simple app for **stock and daily selling** in the main shop. No retailers, no suppliers,
no second shop. It runs on **Streamlit Community Cloud** (free).

- **For practice (now):** no setup at all. Without secrets the app runs in **demo mode**:
  every password is **1234**, and the data is kept on the server only for practice.
- **For real use (later):** connect one new empty Google Sheet (steps 2–5 below).

---

## 1. Put it online for practice (demo mode)

1. Make a new **private** GitHub repo, for example `nme-simple`.
2. Upload the contents of this folder (Git Bash, inside the folder):
   ```bash
   git init
   git add .
   git commit -m "NME Simple"
   git branch -M main
   git remote add origin https://github.com/YOUR_NAME/nme-simple.git
   git push -u origin main
   ```
3. On <https://share.streamlit.io> → **Create app** → pick the repo, branch `main`, file `app.py` → **Deploy**.
   Leave **Secrets** empty: the app starts in demo mode.
4. Send the link to the staff. Logins: **মো. আব্দুল মতিন** (admin), **আরিফ**, **শাকিব** (staff), password **1234**.

**Demo data is only for practice.** It is lost whenever Streamlit restarts the app (after an update,
or after some days without use). Don't enter real data in demo mode.

To try it on your own computer instead: `pip install -r requirements.txt`, then `streamlit run app.py`.

---

## 2. Real use: make one new empty Google Sheet

1. On <https://sheets.google.com>, create a blank sheet, e.g. **NME — মূল দোকান**.
2. Copy its **ID** from the address bar (the long part between `/d/` and `/edit`).
3. **Share** the sheet as **Editor** with the same service-account email as before
   (`…@….iam.gserviceaccount.com`). If you don't have one, make one: Google Cloud → new project →
   enable *Google Sheets API* → *Service account* → *Keys → Add key → JSON*.

The app creates all tabs and Bangla headers by itself the first time it starts.

## 3. Passwords

On your computer: `python tools/make_password_hash.py` → type a password → copy the long hash.
Do it once for each person.

## 4. Secrets

Streamlit Cloud → your app → **Settings → Secrets**. Paste the contents of
`.streamlit/secrets.toml.example`, then fill in the sheet ID, the password hashes and the values
from the service-account JSON key. Save; the app restarts in real mode.
**Never put secrets or the JSON key on GitHub.**

Remove a person by deleting their `[users.…]` block; add one by copying a block (`role = "staff"`,
`shop = "shop1"`).

## 5. First day (as Matin)

1. **🗂️ পণ্য → ➕ নতুন পণ্য**: add every product (type, brand, size in inches, model, selling price).
2. **🗂️ পণ্য → 🔢 স্টক গণনা**: enter the real shelf count of every product (the opening stock).

Then staff can start. Keep the paper khata alongside it for the first 2–3 weeks.

---

## What the app does

| Page | Who | What |
|---|---|---|
| 🧾 দিনের বিল | everyone | Sell: tap or search a product, type the price, ▲▼ for quantity. Every item is kept as a draft by itself; press **✅ দিনের বিল সেভ করুন** at night. Matin can pick an earlier date. |
| 📦 স্টক ইন | everyone | Goods that came in: product, quantity, buying price, note. Stock goes up. The buying price is **information only**, it never touches the cash box. Matin can pick an earlier date and sees the last buying price. |
| 🗂️ পণ্য | everyone | Stock of every product (green / orange / red). Matin also sees the latest buying price. New product, edit, stock count. |
| 🌙 দিন শেষ | everyone | Cash box: yesterday's money + today's paid sales + unpaid money received − expenses = what should be in the box. Count it and save. **📄 PDF** of the day. |
| 🔴 পেমেন্ট সমস্যা | everyone | Items that are not paid yet, by date. |
| 📋 হিসাবের খাতা | Matin | Any date: see, fix and add sales and stock in; money received for unpaid items; **📄 PDF**. |
| 📊 ড্যাশবোর্ড | Matin | Sales, profit (selling price − latest buying price), best sellers, low stock, slow items, closings. |
| ⚙️ অ্যাডমিন | Matin | Cancel a wrong entry, change log. |

**Not paid (the small circle):** each sold item has a small circle at the end of its line.
Empty ○ = paid (normal). Tap it if the customer didn't pay: it turns **red ●** and the line shows
"বাকি ৳…". Write the customer's name in the item's note. When the money comes, tap the red circle →
"বাকি পেয়েছেন?" → **হ্যাঁ** (you can type or 🎤 say a note). For part payment use **💰 আংশিক** on the
পেমেন্ট সমস্যা page. If the money comes the same day, it simply becomes a paid sale.

**Low price warning:** if a selling price is below the latest buying price, the price box turns red.

**🎤 voice** works only in the note boxes (Chrome).

---

## Security

- Each person has their own password, stored only as a scrambled hash.
- 5 wrong passwords lock that login for 15 minutes.
- **Stays logged in** after a reload or in a new tab, until **20 minutes without use** or
  **🚪 লগআউট**. (A signed ticket in the browser; it stops working if the password changes.)
- Staff can't see buying prices or profit, can't change old dates, and can't cancel entries.
- Every save records who did it and when.

## Internet problems

- The green **"সেভ হয়েছে"** appears only after the save is confirmed. No green message = not saved.
- If a save fails, a red message appears and what was typed stays on screen. Press save again.

---

## স্টাফদের জন্য — প্রতিদিনের কাজ

1. **দিনের বিল:** পণ্য চাপুন বা খুঁজুন → দাম লিখে **Enter** → পরিমাণ ▲▼। টাকা না দিলে লাইনের শেষে ছোট গোল ○ চাপুন (লাল ● হবে), নোটে নাম লিখুন। রাতে **✅ দিনের বিল সেভ করুন**।
2. **স্টক ইন:** মাল এলে পণ্য চাপুন → কেনা দাম লিখুন → পরিমাণ → **✅ স্টক সেভ করুন**।
3. **পেমেন্ট সমস্যা:** বাকির টাকা পেলে লাল ● চাপুন → **হ্যাঁ, পেয়েছি**।
4. **দিন শেষ:** খরচ লিখুন → বাক্সের টাকা গুনে লিখুন → **🌙 দিন শেষ সেভ করুন**।

**সবুজ ✅ = সেভ হয়েছে। লাল ❌ = হয়নি, আবার চেষ্টা করুন।**
