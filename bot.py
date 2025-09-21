#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Telegram lug'at boti (ReplyKeyboard)
- Har bir foydalanuvchi uchun alohida fayl: dictionaries/<user_id>.json
- Main menu tugmalari (ReplyKeyboard). "🔙 Bosh menyu" - har doim bosh menyuga qaytaradi.
- So'z qo'shish: ketma-ket qo'shish mumkin; menyu tugmalari so'z sifatida qabul qilinmaydi.
- So'zlarni raqamlab chiqarish va raqam orqali o'chirish. O'chirgandan so'ng raqamlar yangilanadi.
- Mashq qilish: qisqacha yo'riqnoma ko'rsatiladi, bot faqat so'zni beradi (masalan: "apple"), siz tarjimani yozasiz.
  To'g'ri bo'lsa keyingi so'zga o'tadi; noto'g'ri bo'lsa, shu so'zni qayta so'raydi.
"""

import os
import json
import random
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ========== Sozlamalar ==========
TOKEN = "5571417652:AAFXljZibCHtCuXhWMCWb6kTqC0XhXoDy0Y"   # <-- bu yerga BotFather'dan olgan tokenni qo'ying
DATA_FOLDER = "dictionaries"
if not os.path.exists(DATA_FOLDER):
    os.makedirs(DATA_FOLDER)

# ====== ReplyKeyboard tugmalari ======
MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["➕ So‘z qo‘shish", "📝 Mashq qilish"],
        ["📖 Barcha so‘zlar", "❌ So‘z o‘chirish"]
    ],
    resize_keyboard=True
)

BACK_MENU = ReplyKeyboardMarkup(
    [["🔙 Bosh menyu"]],
    resize_keyboard=True
)


# ========== Foydalanuvchi fayllari bilan ishlash ==========
def user_file(user_id: int) -> str:
    return os.path.join(DATA_FOLDER, f"{user_id}.json")

def load_dict(user_id: int) -> dict:
    fname = user_file(user_id)
    if os.path.exists(fname):
        with open(fname, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except Exception:
                return {}
    return {}

def save_dict(user_id: int, data: dict):
    fname = user_file(user_id)
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ========== Yordamchi funksiyalar ==========
def format_words_list(data: dict) -> str:
    """So‘zlarni raqamlab formatlaydi."""
    if not data:
        return "❌ Lug‘at bo‘sh."
    lines = []
    for i, (eng, uzb) in enumerate(data.items(), start=1):
        lines.append(f"{i}. {eng} - {uzb}")
    return "\n".join(lines)


# ========== Handlerlar ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start - foydalanuvchini kutib olish va main menu ko'rsatish."""
    user_id = update.effective_user.id
    # Agar foydalanuvchi uchun fayl bo'lmasa, bo'sh lug'at hosil qilamiz
    data = load_dict(user_id)
    if data is None:
        save_dict(user_id, {})
    await update.message.reply_text(
        "📚 Lug‘at botiga xush kelibsiz!\n\n"
        "Kerakli bo‘limni tugmalardan tanlang.",
        reply_markup=MAIN_MENU
    )
    context.user_data.clear()


# Bosh menyu bilan bog'liq tezkor buyruqlarni tekshirish
def is_main_command(text: str) -> bool:
    return text in {"➕ So‘z qo‘shish", "📝 Mashq qilish", "📖 Barcha so‘zlar", "❌ So‘z o‘chirish", "🔙 Bosh menyu"}


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Asosiy message handler:
    - Agar foydalanuvchi menyu tugmasini bosgan bo'lsa, shu buyruq bajariladi.
    - Aks holda, hozirgi state bo'yicha (adding_eng, adding_uzb, deleting, practicing) harakat qilinadi.
    """
    user_id = update.message.from_user.id
    text = update.message.text.strip()

    # Agar foydalanuvchi "🔙 Bosh menyu" bosgan bo'lsa -> bosh menyuga qaytish
    if text == "🔙 Bosh menyu":
        context.user_data.clear()
        await update.message.reply_text("🏠 Bosh menyuga qaytdingiz.", reply_markup=MAIN_MENU)
        return

    # Agar foydalanuvchi menyu tugmasini bosgan bo'lsa (har qanday holatda), avvalo shu buyruq bajarilsin.
    # Bu talabga muvofiq: meni tugmalari yozilganda ular so'z sifatida qabul qilinmaydi.
    if text == "➕ So‘z qo‘shish":
        # Boshlang: inglizcha so'zni qabul qilish rejimi
        context.user_data["state"] = "adding_eng"
        await update.message.reply_text("✍️ Inglizcha so‘zni kiriting (yoki '🔙 Bosh menyu'):", reply_markup=BACK_MENU)
        return

    if text == "📖 Barcha so‘zlar":
        data = load_dict(user_id)
        msg = format_words_list(data)
        await update.message.reply_text("📖 Sizning lug‘atingiz:\n\n" + msg, reply_markup=MAIN_MENU)
        # Do not clear state here automatically; but safer to clear intermediate states
        context.user_data.pop("state", None)
        return

    if text == "❌ So‘z o‘chirish":
        data = load_dict(user_id)
        if not data:
            await update.message.reply_text("❌ Lug‘atda so‘z yo‘q.", reply_markup=MAIN_MENU)
            context.user_data.pop("state", None)
            return
        # Ko'rsatamiz va deleting state-ga o'tamiz
        msg = format_words_list(data)
        context.user_data["state"] = "deleting"
        await update.message.reply_text("🗑 O‘chirmoqchi bo‘lgan so‘z raqamini kiriting (yoki '🔙 Bosh menyu'):\n\n" + msg, reply_markup=BACK_MENU)
        return

    if text == "📝 Mashq qilish":
        # Mashqni ishga tushiramiz
        data = load_dict(user_id)
        if not data:
            await update.message.reply_text("❌ Lug‘atda so‘zlar yo‘q.", reply_markup=MAIN_MENU)
            context.user_data.pop("state", None)
            return

        # Tayyorlab qo'yamiz
        words = list(data.items())
        random.shuffle(words)
        context.user_data["practice_words"] = words
        context.user_data["state"] = "practicing"

        # Qisqacha ko'rsatma
        await update.message.reply_text(
            "📝 Mashq rejimi boshlandi!\n\n"
            "Bot sizga lug‘atdan so‘z ko‘rsatadi.\n"
            "- Agar inglizcha so‘z ko‘rsatilsa — o‘zbekchasini yozing.\n"
            "- Agar o‘zbekcha so‘z ko‘rsatilsa — inglizchasini yozing.\n"
            "✅ To‘g‘ri topsangiz keyingi so‘zga o‘tiladi.\n"
            "❌ Xato bo‘lsa, to‘g‘ri javobni yozmaguningizcha bir xil so‘z so‘raladi.\n\n"
            "Mashqni to‘xtatish uchun '🔙 Bosh menyu' tugmasini bosing.",
            reply_markup=BACK_MENU
        )

        # Birinchi so'zni yodda saqlaymiz va uni yuboramiz
        eng, uzb = context.user_data["practice_words"][0]
        # Tasodifiy yo'nalish tanlaymiz: 0 -> en ko'rsatib uzb so'rash, 1 -> uzb ko'rsatib eng so'rash
        if random.choice([0, 1]) == 0:
            context.user_data["expect"] = "uzb"   # foydalanuvchidan uzb kutiladi
            await update.message.reply_text(eng, reply_markup=BACK_MENU)
        else:
            context.user_data["expect"] = "eng"
            await update.message.reply_text(uzb, reply_markup=BACK_MENU)
        return

    # ---------- Agar bu yerga keldik: text menyu tugmasi emas ----------
    state = context.user_data.get("state")

    # --- So'z qo'shish: inglizcha kiritilmoqda ---
    if state == "adding_eng":
        # Agar foydalanuvchi tasodifan menyu labelini yozsa, yangi so'z sifatida qabul qilmaslik
        if is_main_command(text):
            # Avvalgi "menus"ni qayta ishlash (misol: agar foydalanuvchi "📖 Barcha so‘zlar" yozsa)
            # Bunday holatda biz shu buyruqni bajarib, adding rejimini bekor qilamiz.
            context.user_data.pop("state", None)
            # Qayta chaqirish orqali menyu buyrug'ini bajarish:
            # (boshqa branchlar yuqorida allaqachon tekshirilgan, shuning uchun faqat /start ko'rsatamiz)
            if text == "📖 Barcha so‘zlar":
                data = load_dict(user_id)
                await update.message.reply_text("📖 Sizning lug‘atingiz:\n\n" + format_words_list(data), reply_markup=MAIN_MENU)
            elif text == "📝 Mashq qilish":
                # chaqirishni sodda qilib, foydalanuvchi yana /Mashq bosishiga undaymiz
                await update.message.reply_text("📝 Mashq qilish uchun '📝 Mashq qilish' tugmasini yana bosing.", reply_markup=MAIN_MENU)
            elif text == "❌ So‘z o‘chirish":
                await update.message.reply_text("❌ So‘z o‘chirish uchun '❌ So‘z o‘chirish' tugmasini yana bosing.", reply_markup=MAIN_MENU)
            elif text == "➕ So‘z qo‘shish":
                # Agar yana qo'shishni bosgan bo'lsa, qaytadan adding_eng holatini set qilamiz
                context.user_data["state"] = "adding_eng"
                await update.message.reply_text("✍️ Inglizcha so‘zni kiriting (yoki '🔙 Bosh menyu'):", reply_markup=BACK_MENU)
            return

        # Oddiy inglizcha so'z qabul qilindi
        context.user_data["new_eng"] = text
        context.user_data["state"] = "adding_uzb"
        await update.message.reply_text("🇺🇿 O‘zbekcha tarjimasini kiriting (yoki '🔙 Bosh menyu'):", reply_markup=BACK_MENU)
        return

    # --- So'z qo'shish: o'zbekcha kiritilmoqda ---
    if state == "adding_uzb":
        # Agar foydalanuvchi menyu labelini yozsa, uni tarjima sifatida qabul qilmaymiz
        if is_main_command(text):
            # bekor qilamiz va menyuni bajarish bo'yicha xabar beramiz
            context.user_data.pop("state", None)
            await update.message.reply_text("❗ So‘z qo‘shish bekor qilindi. Bosh menyuga qayting.", reply_markup=MAIN_MENU)
            return

        # Oddiy tarjima qabul qilindi -> saqlab yana yangi inglizcha so'z so'raymiz
        eng = context.user_data.get("new_eng")
        uzb = text
        data = load_dict(user_id)
        data[eng] = uzb
        save_dict(user_id, data)

        # Davom ettiramiz: yana inglizcha so'z so'ramiz
        context.user_data["state"] = "adding_eng"
        await update.message.reply_text(f"✅ '{eng} - {uzb}' qo‘shildi.\n\nYana Inglizcha so‘zni kiriting (yoki '🔙 Bosh menyu'):", reply_markup=BACK_MENU)
        return

    # --- So'z o'chirish rejimi ---
    if state == "deleting":
        # Agar menyu yozilsa, bekor qilamiz
        if is_main_command(text):
            context.user_data.pop("state", None)
            await update.message.reply_text("❗ O'chirish jarayoni bekor qilindi.", reply_markup=MAIN_MENU)
            return

        if not text.isdigit():
            await update.message.reply_text("❌ Iltimos, faqat raqam kiriting (yoki '🔙 Bosh menyu').", reply_markup=BACK_MENU)
            return
        idx = int(text) - 1
        data = load_dict(user_id)
        keys = list(data.keys())
        if 0 <= idx < len(keys):
            eng = keys[idx]
            uzb = data.pop(eng)
            save_dict(user_id, data)
            context.user_data.pop("state", None)
            # O'chirilgandan so'ng so'zlar qayta raqamlansin: yangi ro'yxatni ko'rsatamiz
            updated = format_words_list(data)
            await update.message.reply_text(f"🗑 '{eng} - {uzb}' o‘chirildi.\n\nYangilangan lug‘at:\n\n{updated}", reply_markup=MAIN_MENU)
        else:
            await update.message.reply_text("❌ Noto‘g‘ri raqam. Iltimos qayta kiriting (yoki '🔙 Bosh menyu').", reply_markup=BACK_MENU)
        return

    # --- Mashq jarayoni (foydalanuvchi javob yozganda) ---
    if state == "practicing":
        # Agar menyu tugmasi yozilsa -> mashqni to'xtatib bosh menyuga qaytadi
        if is_main_command(text):
            context.user_data.pop("state", None)
            context.user_data.pop("practice_words", None)
            context.user_data.pop("current_word", None)
            context.user_data.pop("expect", None)
            await update.message.reply_text("🔙 Mashq bekor qilindi. Bosh menyuga qaytdingiz.", reply_markup=MAIN_MENU)
            return

        # Kutilayotgan so'zni tekshiramiz
        words = context.user_data.get("practice_words", [])
        if not words:
            context.user_data.pop("state", None)
            await update.message.reply_text("🎉 Mashq tugadi! Bosh menyuga qayting.", reply_markup=MAIN_MENU)
            return

        # Hozirgi so'z (birinchi element)
        eng, uzb = words[0]
        expect = context.user_data.get("expect")  # 'uzb' yoki 'eng'
        # To'g'ri qiymat:
        correct = uzb if expect == "uzb" else eng

        if text.lower() == correct.lower():
            # To'g'ri javob
            await update.message.reply_text(f"✅ To‘g‘ri! ({eng} = {uzb})")
            # bu so'zni ro'yxatdan olib tashlab, keyingisini ko'rsatamiz
            words.pop(0)
            if not words:
                # Tugadi
                context.user_data.clear()
                await update.message.reply_text("🎉 Mashq tugadi! Bosh menyuga qaytdingiz.", reply_markup=MAIN_MENU)
                return
            # Aksi holda keyingi so'zni yuboramiz
            context.user_data["practice_words"] = words
            # Tasodifiy yo'nalish
            if random.choice([0, 1]) == 0:
                context.user_data["expect"] = "uzb"
                await update.message.reply_text(words[0][0], reply_markup=BACK_MENU)
            else:
                context.user_data["expect"] = "eng"
                await update.message.reply_text(words[0][1], reply_markup=BACK_MENU)
        else:
            # Noto'g'ri javob: qayta urinib ko'rsatish (shuffle yoki o'zgartirmaymiz)
            await update.message.reply_text("❌ Noto‘g‘ri. Qayta urinib ko‘ring.", reply_markup=BACK_MENU)
        return

    # Agar bu yerga kelib, foydalanuvchi menyuda bo'lmagan oddiy matn yozsa:
    # Foydalanuvchi ehtimol bosh menyudagi buyruqlardan foydalanishi kerak
    await update.message.reply_text("❗ Iltimos, pastdagi tugmalardan birini tanlang yoki '🔙 Bosh menyu' tugmasi bilan qayting.", reply_markup=MAIN_MENU)
    return


# ========== Bot ishga tushirish ==========
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
