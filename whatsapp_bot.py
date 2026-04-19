import time
import random
from urllib.parse import quote
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


INVALID_NUMBER_HINTS = [
    "phone number shared via url is invalid",
    "phone number shared via url is invalid.",
    "this phone number isn't on whatsapp",
    "this phone number is not on whatsapp",
    "couldn't find this phone number",
    "cannot find this phone number",
]


def is_invalid_whatsapp_target(driver):
    """Check karo current WhatsApp page invalid-number state me hai ya nahi."""
    candidates = []

    try:
        body = driver.find_element(By.TAG_NAME, "body").text
        candidates.append(body.lower())
    except Exception:
        pass

    try:
        candidates.append((driver.page_source or "").lower())
    except Exception:
        pass

    merged = "\n".join(candidates)
    return any(hint in merged for hint in INVALID_NUMBER_HINTS)


def wait_for_whatsapp_login(driver):
    driver.set_page_load_timeout(90)
    try:
        driver.get("https://web.whatsapp.com/")
    except Exception:
        pass

    print("\n" + "="*50)
    print("  WHATSAPP WEB KHUL GAYA!")
    print("="*50)
    print("  1. QR code scan karo (pehli baar)")
    print("  2. Chat list dikh jaye tab ENTER dabao")
    print("="*50)
    input("\n  Ready? ENTER dabao: ")
    print("✅ WhatsApp ready!\n")


def send_whatsapp_message(driver, phone, message):
    """WhatsApp Web pe message bhejo — True if sent"""
    phone = phone.replace(" ", "").replace("-", "").replace("+", "")
    if not phone.startswith("91") and len(phone) == 10:
        phone = "91" + phone

    encoded_msg = quote(message)
    driver.set_page_load_timeout(90)
    try:
        driver.get(f"https://web.whatsapp.com/send?phone={phone}&text={encoded_msg}")
    except Exception:
        pass  # Partial load bhi theek hai

    # Chat + text box load hone ka wait
    time.sleep(random.uniform(8, 12))

    if is_invalid_whatsapp_target(driver):
        return False

    # Send button — multiple selectors try karo
    send_selectors = [
        "button[data-testid='compose-btn-send']",
        "button[aria-label='Send']",
        "button[aria-label='Send Message']",
        "span[data-icon='send']",
        "[data-testid='send']",
    ]

    for sel in send_selectors:
        try:
            if is_invalid_whatsapp_target(driver):
                return False

            btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
            )
            btn.click()
            time.sleep(2)

            if is_invalid_whatsapp_target(driver):
                return False

            return True
        except Exception:
            continue

    # Last fallback — Enter key press on input box
    try:
        box = driver.find_element(By.CSS_SELECTOR,
            "div[contenteditable='true'][data-tab='10'], "
            "div[contenteditable='true'][title='Type a message'], "
            "div[data-testid='compose-box-input']"
        )

        if is_invalid_whatsapp_target(driver):
            return False

        box.send_keys(Keys.RETURN)
        time.sleep(2)

        if is_invalid_whatsapp_target(driver):
            return False

        return True
    except Exception:
        pass

    # Last fallback — keyboard shortcut
    try:
        from selenium.webdriver.common.action_chains import ActionChains

        if is_invalid_whatsapp_target(driver):
            return False

        ActionChains(driver).key_down(Keys.RETURN).key_up(Keys.RETURN).perform()
        time.sleep(2)

        if is_invalid_whatsapp_target(driver):
            return False

        return True
    except Exception:
        pass

    return False
