import time
import random
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from database import get_pending_leads, mark_dm_sent, mark_whatsapp_sent, get_stats
from templates import TEMPLATE_MAP, get_whatsapp_message
from whatsapp_bot import wait_for_whatsapp_login, send_whatsapp_message
import config

DAILY_DM_LIMIT = getattr(config, "DAILY_DM_LIMIT", 8)
DAILY_WHATSAPP_LIMIT = getattr(config, "DAILY_WHATSAPP_LIMIT", 10)
DAILY_INSTA_LIMIT = getattr(config, "DAILY_INSTA_LIMIT", DAILY_DM_LIMIT)
DELAY_BETWEEN_DMS = getattr(config, "DELAY_BETWEEN_DMS", 45)
DELAY_BETWEEN_WHATSAPP = getattr(config, "DELAY_BETWEEN_WHATSAPP", 120)
WHATSAPP_DELAY_JITTER = getattr(config, "WHATSAPP_DELAY_JITTER", 30)


def is_whatsapp_eligible(phone):
    """Sirf Indian mobile numbers ko WhatsApp bucket me bhejo"""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10 and digits[0] in "6789":
        return True
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        return True
    return False


def send_instagram_dm(driver, username, message):
    """Instagram pe DM bhejo, True return karo if success"""
    driver.get("https://www.instagram.com/direct/new/")
    time.sleep(random.uniform(3, 5))

    search = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder='Search...']"))
    )
    search.send_keys(username)
    time.sleep(2)

    user_result = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.XPATH, f"//span[contains(text(), '{username}')]"))
    )
    user_result.click()
    time.sleep(1)

    next_btn = driver.find_element(By.XPATH, "//div[text()='Next' or text()='Chat']")
    next_btn.click()
    time.sleep(2)

    msg_box = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div[aria-label='Message']"))
    )

    for line in message.split('\n'):
        msg_box.send_keys(line)
        msg_box.send_keys(Keys.SHIFT + Keys.RETURN)
        time.sleep(0.1)

    time.sleep(1)
    msg_box.send_keys(Keys.RETURN)
    return True


def send_messages(driver):
    """Pending leads ko message bhejo — phone hai toh WhatsApp, nahi toh Instagram DM"""
    leads = get_pending_leads()  # (username, category, phone)
    sent = 0

    wa_leads = [(u, c, p) for u, c, p in leads if is_whatsapp_eligible(p)]
    insta_leads = [(u, c) for u, c, p in leads if not is_whatsapp_eligible(p)]

    print(f"\n📊 {len(leads)} pending leads:")
    print(f"   📞 WhatsApp (phone mila): {len(wa_leads)}")
    print(f"   📱 Instagram DM (phone nahi): {len(insta_leads)}")
    print(f"   Aaj {DAILY_DM_LIMIT} messages bhejenge\n")

    # ── WhatsApp messages ──
    if wa_leads:
        wait_for_whatsapp_login(driver)

        wa_sent = 0
        for username, category, phone in wa_leads:
            if sent >= DAILY_DM_LIMIT or wa_sent >= DAILY_WHATSAPP_LIMIT:
                print(f"✋ WhatsApp limit complete!")
                break

            try:
                message = get_whatsapp_message(username, category)
                success = send_whatsapp_message(driver, phone, message)

                if success:
                    mark_whatsapp_sent(username)
                    sent += 1
                    wa_sent += 1
                    print(f"   ✅ WhatsApp sent → {phone} (@{username}) [{wa_sent}/{DAILY_WHATSAPP_LIMIT}]")
                else:
                    print(f"   ❌ @{username} — WhatsApp send nahi hua")

                max_wait = DELAY_BETWEEN_WHATSAPP + max(0, WHATSAPP_DELAY_JITTER)
                wait = random.uniform(DELAY_BETWEEN_WHATSAPP, max_wait)
                print(f"   ⏳ {int(wait)}s wait...")
                time.sleep(wait)

            except Exception as e:
                print(f"   ❌ @{username} — error: {e}")
                time.sleep(5)

    # ── Instagram DMs ──
    if insta_leads and sent < DAILY_DM_LIMIT:
        print("\n📱 Ab Instagram DMs bhej raha hoon...\n")

        insta_sent = 0
        for username, category in insta_leads:
            if sent >= DAILY_DM_LIMIT or insta_sent >= DAILY_INSTA_LIMIT:
                print(f"✋ Instagram DM limit complete!")
                break

            try:
                template_func = TEMPLATE_MAP.get(category, TEMPLATE_MAP["webdev"])
                message = template_func(username)

                send_instagram_dm(driver, username, message)
                mark_dm_sent(username)
                sent += 1
                insta_sent += 1
                print(f"   ✅ Instagram DM → @{username} [{insta_sent}/{DAILY_INSTA_LIMIT}]")

                wait = random.uniform(DELAY_BETWEEN_DMS, DELAY_BETWEEN_DMS + 20)
                print(f"   ⏳ {int(wait)}s wait...")
                time.sleep(wait)

            except Exception as e:
                print(f"   ❌ @{username} — error: {e}")
                time.sleep(5)
                continue

    print(f"\n📊 Total {sent} messages bheje gaye!")
    return sent


# Backward compat
def send_dms(driver):
    return send_messages(driver)


def show_stats():
    stats = get_stats()
    print("\n" + "="*40)
    print("       📊 FREELANCE DASHBOARD")
    print("="*40)
    print(f"  🎯 Total Leads:      {stats['total']}")
    print(f"  📞 Phone Wale:       {stats.get('with_phone', 0)}")
    print(f"  💬 WhatsApp Bheje:   {stats.get('whatsapp', 0)}")
    print(f"  📨 Total Contacted:  {stats['contacted']}")
    print(f"  ✉️  Replies Aaye:     {stats['replied']}")
    print(f"  ⏳ Pending:          {stats['pending']}")
    if stats['contacted'] > 0:
        rate = round((stats['replied'] / stats['contacted']) * 100, 1)
        print(f"  📈 Reply Rate:       {rate}%")
    print("="*40)
