import re
import time
import random
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from database import add_lead, update_lead_phone
from config import HASHTAGS

PHONE_RE = re.compile(r'(?:\+?91[\s\-]?)?[6-9]\d{9}')
# Valid Instagram username: letters, numbers, dots, underscores only
VALID_USERNAME_RE = re.compile(r'^[a-zA-Z0-9._]{1,30}$')


def is_session_dead(e):
    """Browser crash / session close hua hai kya?"""
    msg = str(e).lower()
    return "invalid session id" in msg or "unable to receive message" in msg or "disconnected" in msg


def is_valid_username(username):
    """Sirf valid Instagram usernames allow karo"""
    return bool(username and VALID_USERNAME_RE.match(username))


def extract_phone(driver):
    """Instagram profile se phone number nikaalo (bio + contact button)"""
    try:
        # tel: link check karo (Contact button)
        tel_links = driver.find_elements(By.XPATH, "//*[@href[starts-with(., 'tel:')]]")
        for el in tel_links:
            href = el.get_attribute("href") or ""
            if "tel:" in href:
                digits = re.sub(r'\D', '', href.replace("tel:", ""))
                if len(digits) >= 10:
                    return digits[-10:]

        # Bio text se number nikalo
        bio_text = ""
        for sel in ["div._aa_c4", "div[class*='_aa_c4']", "section main header ~ div", "span._ap3a"]:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            for el in els:
                bio_text += " " + (el.text or "")

        matches = PHONE_RE.findall(bio_text)
        if matches:
            digits = re.sub(r'\D', '', matches[0])
            return digits[-10:]

    except Exception:
        pass
    return None


def has_website(driver, username):
    """Profile mein actual website link hai ya nahi"""
    try:
        driver.get(f"https://www.instagram.com/{username}/")
        time.sleep(random.uniform(2, 3))

        link_selectors = [
            "a[href*='l.instagram.com']",
            "a[href*='linktr.ee']",
            "a[href*='linktree']",
            "div[class*='_aa_s'] a",
            "span[class*='x1lliihq'] a[href^='http']",
        ]

        for sel in link_selectors:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            if els:
                return True

        return False

    except Exception as e:
        if is_session_dead(e):
            raise  # Upar propagate karo — loop band karo
        return False


def get_username_from_post(driver):
    """Post page se username nikalo"""
    selectors = [
        "header a[href]",
        "article header a",
        "a[href^='/'][tabindex='0']",
        "div[class*='header'] a[href^='/']",
    ]
    for sel in selectors:
        try:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            for el in els:
                href = el.get_attribute("href") or ""
                text = el.text.strip()
                if (href and "instagram.com/" in href
                        and "/p/" not in href
                        and "/explore/" not in href
                        and "/reel/" not in href
                        and is_valid_username(text)):
                    return text
        except Exception:
            continue
    return None


def scrape_leads(driver, leads_per_hashtag=15):
    """Jaipur businesses dhundo jo website nahi hai"""
    print("\n🔍 Jaipur local businesses dhund raha hoon...\n")
    total = 0
    seen = set()

    for tag in HASHTAGS:
        try:
            print(f"📌 #{tag} check kar raha hoon...")
            driver.get(f"https://www.instagram.com/explore/tags/{tag}/")
            time.sleep(random.uniform(4, 6))

            post_links = []
            anchors = driver.find_elements(By.CSS_SELECTOR, "a[href*='/p/']")
            for a in anchors:
                href = a.get_attribute("href")
                if href and "/p/" in href and href not in post_links:
                    post_links.append(href)

            print(f"   {len(post_links)} posts mile")

            if not post_links:
                print(f"   ⚠️  Koi post nahi mila\n")
                continue

            found_in_tag = 0
            for link in post_links[:leads_per_hashtag]:
                try:
                    driver.get(link)
                    time.sleep(random.uniform(2, 3))

                    username = get_username_from_post(driver)

                    if not username or username in seen:
                        continue

                    seen.add(username)

                    if has_website(driver, username):
                        print(f"   ⏭️  @{username} — website hai, skip")
                        continue

                    add_lead(username, "webdev")

                    phone = extract_phone(driver)
                    if phone:
                        update_lead_phone(username, phone)
                        print(f"   ✅ @{username} — Lead! | 📞 Phone: {phone}")
                    else:
                        print(f"   ✅ @{username} — Lead! | 📱 Insta DM karenge")

                    total += 1
                    found_in_tag += 1
                    time.sleep(random.uniform(2, 3))

                except Exception as e:
                    if is_session_dead(e):
                        print(f"\n💀 Browser crash ho gaya! Jo {total} leads mile wo save hain.")
                        return total
                    print(f"   ❌ Error: {e}")
                    time.sleep(2)
                    continue

            print(f"   #{tag} se {found_in_tag} leads mile\n")
            time.sleep(random.uniform(3, 5))

        except Exception as e:
            if is_session_dead(e):
                print(f"\n💀 Browser crash ho gaya! Jo {total} leads mile wo save hain.")
                return total
            print(f"   ⚠️  #{tag} error: {e}\n")
            continue

    print(f"✅ Total {total} leads mile jinka website nahi hai!")
    return total
