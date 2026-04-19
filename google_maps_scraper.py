import re
import time
import random
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from database import (
    add_lead,
    update_lead_phone,
    mark_whatsapp_sent,
    is_place_checked,
    mark_place_checked,
)
from templates import get_whatsapp_message
from whatsapp_bot import wait_for_whatsapp_login, send_whatsapp_message
import config

GOOGLE_MAPS_SEARCHES = getattr(config, "GOOGLE_MAPS_SEARCHES", [
    "restaurants in jaipur",
    "cafes in jaipur",
])
GOOGLE_MAPS_MAX_PER_SEARCH = getattr(config, "GOOGLE_MAPS_MAX_PER_SEARCH", 60)
DAILY_DM_LIMIT = getattr(config, "DAILY_DM_LIMIT", 8)
DAILY_WHATSAPP_LIMIT = getattr(config, "DAILY_WHATSAPP_LIMIT", 10)
DELAY_BETWEEN_WHATSAPP = getattr(config, "DELAY_BETWEEN_WHATSAPP", 120)
WHATSAPP_DELAY_JITTER = getattr(config, "WHATSAPP_DELAY_JITTER", 30)
REALTIME_WHATSAPP_WHILE_SCRAPING = getattr(config, "REALTIME_WHATSAPP_WHILE_SCRAPING", False)

PHONE_RE = re.compile(r'(?:\+?91[\s\-]?)?[6-9]\d{9}')
GENERIC_PHONE_RE = re.compile(r'(?:\+?\d[\d\s\-()]{7,}\d)')


def extract_phone_from_text(text):
    txt = text or ""

    # Prefer WhatsApp-friendly Indian mobile numbers
    matches = PHONE_RE.findall(txt)
    if matches:
        digits = re.sub(r'\D', '', matches[0])
        if len(digits) >= 10:
            return digits[-10:]

    # Fallback: generic phone formats (landline/mobile with country/area code)
    generic = GENERIC_PHONE_RE.findall(txt)
    for candidate in generic:
        digits = re.sub(r'\D', '', candidate)
        if len(digits) >= 10:
            if digits.startswith("91") and len(digits) >= 12:
                return digits[-10:]
            return digits

    return None


def normalize_whatsapp_mobile(phone):
    """Valid Indian mobile nikalo jo WhatsApp pe kaam kare"""
    digits = re.sub(r'\D', '', phone or "")

    if len(digits) >= 12 and digits.startswith("91"):
        digits = digits[-10:]

    if len(digits) == 10 and digits[0] in "6789":
        return digits

    return None


def scroll_results_panel(driver):
    """Results sidebar scroll karo"""
    try:
        panel = driver.find_element(By.CSS_SELECTOR,
            "div[role='feed'], div.m6QErb[aria-label], div.m6QErb")
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", panel)
        time.sleep(random.uniform(1.2, 2.0))
    except Exception:
        driver.execute_script("window.scrollBy(0, 1000)")
        time.sleep(random.uniform(1.2, 2.0))


def collect_place_links(driver, target=30):
    """Results page se saare place links collect karo (bina click kiye)"""
    links = set()
    stuck_rounds = 0
    max_scrolls = 60
    scrolls = 0

    selectors = [
        "a.hfpxzc[href*='/maps/place/']",
        "div[role='feed'] a[href*='/maps/place/']",
        "a[href*='/maps/place/']",
    ]

    while len(links) < target and scrolls < max_scrolls and stuck_rounds < 8:
        before = len(links)

        for sel in selectors:
            anchors = driver.find_elements(By.CSS_SELECTOR, sel)
            for a in anchors:
                href = a.get_attribute("href")
                if href and "/maps/place/" in href:
                    links.add(href.split("?")[0] + "?hl=en")

        if len(links) == before:
            stuck_rounds += 1
        else:
            stuck_rounds = 0

        if len(links) >= target:
            break

        scroll_results_panel(driver)
        scrolls += 1

    return list(links)[:target]


def process_place(driver, url, seen_names):
    """Ek business ka page visit karo, info nikalo"""
    try:
        driver.get(url)
        time.sleep(random.uniform(3, 5))

        # Business name
        try:
            name = WebDriverWait(driver, 8).until(
                EC.presence_of_element_located((By.CSS_SELECTOR,
                    "h1.DUwDvf, h1[class*='fontHeadlineLarge'], h1"))
            ).text.strip()
        except Exception:
            return None

        if not name or name in seen_names:
            return None
        seen_names.add(name)

        # Website check — agar hai toh skip
        try:
            website_links = driver.find_elements(By.CSS_SELECTOR,
                "a[data-item-id='authority'], "
                "a[aria-label*='website' i], "
                "a[aria-label*='Website' i]"
            )
            if website_links:
                return {"name": name, "skip": True}
        except Exception:
            pass

        # Phone number dhundo
        phone = None
        try:
            # Direct phone element
            phone_els = driver.find_elements(By.CSS_SELECTOR,
                "button[data-item-id*='phone'], "
                "button[data-item-id^='phone:tel:'], "
                "button[aria-label*='Copy phone number' i], "
                "button[aria-label*='phone' i], "
                "a[href^='tel:'], "
                "span[aria-label*='+91'], "
                "div[data-tooltip*='phone' i]"
            )
            for el in phone_els:
                text = " ".join([
                    el.get_attribute("aria-label") or "",
                    el.get_attribute("data-item-id") or "",
                    el.get_attribute("href") or "",
                    el.text or "",
                ])
                phone = extract_phone_from_text(text)
                if phone:
                    break
        except Exception:
            pass

        if not phone:
            try:
                body = driver.find_element(By.TAG_NAME, "body").text
                phone = extract_phone_from_text(body)
            except Exception:
                pass

        if not phone:
            try:
                phone = extract_phone_from_text(driver.page_source)
            except Exception:
                pass

        return {"name": name, "phone": phone, "skip": False}

    except Exception:
        return None


def scrape_google_maps(driver, max_per_search=GOOGLE_MAPS_MAX_PER_SEARCH):
    """Google Maps se Jaipur food businesses dhundo"""
    print("\n🗺️  Google Maps se leads dhund raha hoon...\n")
    total = 0
    seen_names = set()
    realtime_wa_sent = 0
    realtime_wa_ready = False
    realtime_limit = min(DAILY_DM_LIMIT, DAILY_WHATSAPP_LIMIT)

    if REALTIME_WHATSAPP_WHILE_SCRAPING:
        print(f"⚡ Real-time mode ON: lead milte hi WhatsApp bhejenge (max {realtime_limit})\n")

    for query in GOOGLE_MAPS_SEARCHES:
        try:
            print(f"🔍 '{query}'...")
            search_url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}/@26.9124,75.7873,13z?hl=en"
            driver.get(search_url)
            time.sleep(random.uniform(5, 7))

            # Pehle saare links collect karo
            print(f"   Links collect kar raha hoon...")
            links = collect_place_links(driver, target=max_per_search)
            print(f"   {len(links)} businesses mile, check kar raha hoon...")

            found_in_search = 0
            already_checked = 0
            for i, link in enumerate(links):
                if is_place_checked(link):
                    already_checked += 1
                    print(f"   ♻️  [{i+1}/{len(links)}] Already checked, skip")
                    continue

                result = process_place(driver, link, seen_names)

                if result is None:
                    continue

                if result.get("skip"):
                    print(f"   ⏭️  {result['name'][:40]} — website hai")
                    mark_place_checked(link, name=result["name"], query=query, has_website=1)
                    continue

                name = result["name"]
                phone = result.get("phone")

                slug = re.sub(r'[^a-z0-9_]', '_', name.lower())[:28]
                inserted = add_lead(slug, "food")

                if phone:
                    update_lead_phone(slug, phone)
                    if inserted:
                        print(f"   ✅ [{i+1}/{len(links)}] {name[:35]} | 📞 {phone}")
                    else:
                        print(f"   ♻️  [{i+1}/{len(links)}] {name[:35]} | 📞 {phone} (existing)")
                else:
                    if inserted:
                        print(f"   ✅ [{i+1}/{len(links)}] {name[:35]} | 📱 No phone")
                    else:
                        print(f"   ♻️  [{i+1}/{len(links)}] {name[:35]} | 📱 No phone (existing)")

                if inserted and REALTIME_WHATSAPP_WHILE_SCRAPING and phone:
                    mobile = normalize_whatsapp_mobile(phone)
                    if not mobile:
                        print("      ⏭️  Real-time WA skip: non-mobile number")
                    elif realtime_wa_sent >= realtime_limit:
                        print(f"      ✋ Real-time WA limit ({realtime_limit}) complete")
                    else:
                        try:
                            if not realtime_wa_ready:
                                print("\n🔐 Real-time WhatsApp login required")
                                wait_for_whatsapp_login(driver)
                                realtime_wa_ready = True

                            wa_message = get_whatsapp_message(name, "food")
                            wa_ok = send_whatsapp_message(driver, mobile, wa_message)

                            if wa_ok:
                                mark_whatsapp_sent(slug)
                                realtime_wa_sent += 1
                                print(
                                    f"      💬 Real-time WhatsApp sent → {mobile} "
                                    f"[{realtime_wa_sent}/{realtime_limit}]"
                                )

                                wa_max_wait = DELAY_BETWEEN_WHATSAPP + max(0, WHATSAPP_DELAY_JITTER)
                                wa_wait = random.uniform(DELAY_BETWEEN_WHATSAPP, wa_max_wait)
                                print(f"      ⏳ WA gap {int(wa_wait)}s...")
                                time.sleep(wa_wait)
                            else:
                                print("      ❌ Real-time WhatsApp send failed")
                        except Exception as e:
                            print(f"      ❌ Real-time WhatsApp error: {e}")

                mark_place_checked(link, name=name, query=query, has_website=0, phone=phone or "")

                if inserted:
                    total += 1
                    found_in_search += 1
                time.sleep(random.uniform(1, 2))

            print(f"   '{query}' → {found_in_search} leads | {already_checked} already checked\n")
            time.sleep(random.uniform(3, 5))

        except Exception as e:
            print(f"   ⚠️  '{query}' error: {e}\n")
            continue

    print(f"✅ Google Maps se total {total} food leads mile!")
    return total
