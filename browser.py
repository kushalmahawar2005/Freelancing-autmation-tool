import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def create_browser():
    """Chrome browser kholo"""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    driver.set_page_load_timeout(60)
    return driver


def wait_for_login(driver):
    """Browser mein manually login karo"""
    driver.get("https://www.instagram.com/")
    time.sleep(3)

    print("\n" + "="*50)
    print("  INSTAGRAM BROWSER KHUL GAYA!")
    print("="*50)
    print("  1. Browser mein Instagram pe LOGIN karo")
    print("  2. Login hone ke baad yahan ENTER dabao")
    print("="*50)
    input("\n  Login ho gaya? ENTER dabao: ")

    print("✅ Browser ready hai!")
    return driver
