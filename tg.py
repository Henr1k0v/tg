import requests
import time
import csv
from datetime import datetime

API_KEY = "mReJbMTWd4fY9TSRfMuvYijVEQp9d3T9kHDk"
BOT_TOKEN = "6474837212:AAEhd-Jd0dul-A5K6fTjkTXHgUxfEBvjDH4"
CHAT_ID = "646569774"

CHECK_INTERVAL = 15
PRICE_LIMIT = None

last_lowest_price = None
last_update_id = None


# =====================================
# Отримати 2 найнижчих SELL ордери
# =====================================
def get_top_two_ads():
    url = "https://p2p.walletbot.me/p2p/integration-api/v1/item/online"

    headers = {
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "cryptoCurrency": "USDT",
        "fiatCurrency": "UAH",
        "side": "SELL",
        "page": 1,
        "pageSize": 20
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        data = response.json()
    except:
        return None, None

    if data.get("status") != "SUCCESS":
        return None, None

    ads = data.get("data", [])

    if len(ads) < 2:
        return None, None

    sorted_ads = sorted(ads, key=lambda x: float(x["price"]))

    return sorted_ads[0], sorted_ads[1]


# =====================================
# Telegram повідомлення (HIGH PRIORITY)
# =====================================
def send_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_notification": False  # звук
    })


# =====================================
# Логування в CSV
# =====================================
def log_to_csv(price1, price2, real_uah, profit, percent):
    with open("history.csv", "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            round(price1, 2),
            round(price2, 2),
            round(real_uah, 2),
            round(profit, 2),
            round(percent, 2)
        ])


# =====================================
# Команди Telegram
# =====================================
def check_commands():
    global last_update_id, PRICE_LIMIT

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"

    try:
        response = requests.get(url)
        data = response.json()
    except:
        return

    for update in data.get("result", []):
        update_id = update["update_id"]

        if last_update_id and update_id <= last_update_id:
            continue

        last_update_id = update_id

        message = update.get("message", {})
        text = message.get("text", "")

        if text.startswith("/set"):
            try:
                PRICE_LIMIT = float(text.split()[1])
                send_message(f"✅ Ліміт встановлено: {PRICE_LIMIT:.2f}")
            except:
                send_message("❌ Формат: /set 42.50")


# =====================================
# Основний цикл
# =====================================
def main():
    global last_lowest_price

    send_message("🤖 <b>Арбітраж-бот запущений</b>")

    while True:
        try:
            check_commands()

            if PRICE_LIMIT is None:
                time.sleep(CHECK_INTERVAL)
                continue

            ad1, ad2 = get_top_two_ads()

            if ad1 and ad2:

                price1 = float(ad1["price"])
                price2 = float(ad2["price"])

                if price1 < PRICE_LIMIT:

                    if last_lowest_price is None or price1 != last_lowest_price:

                        # 🔥 Рахуємо тільки по першому ордеру
                        real_uah = float(ad1["maxAmount"])

                        usdt = real_uah / price1
                        final_uah = usdt * price2
                        profit = final_uah - real_uah
                        percent = (profit / real_uah) * 100 if real_uah > 0 else 0

                        message = (
                            f"🚨 <b>НОВИЙ МІНІМУМ</b>\n\n"
                            f"🟢 Купити: {price1:.2f}\n"
                            f"🔴 Продати: {price2:.2f}\n\n"
                            f"💰 Ліміт ордера: {real_uah:.2f} UAH\n"
                            f"🪙 Отримаєш: {usdt:.2f} USDT\n"
                            f"💵 Після продажу: {final_uah:.2f} UAH\n\n"
                            f"📈 <b>Профіт: {profit:.2f} UAH ({percent:.2f}%)</b>"
                        )

                        send_message(message)

                        log_to_csv(price1, price2, real_uah, profit, percent)

                        last_lowest_price = price1

            time.sleep(CHECK_INTERVAL)

        except Exception as e:
            print("Error:", e)
            time.sleep(10)


if __name__ == "__main__":
    main()