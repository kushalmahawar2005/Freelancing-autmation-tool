"""
TEST MODE — Ek lead manually add karo aur pura workflow test karo
"""
from database import init_db, add_lead, update_lead_phone, get_pending_leads
from browser import create_browser, wait_for_login
from dm_bot import send_messages, show_stats


def main():
    print("="*45)
    print("   🧪 WORKFLOW TEST — 1 Lead")
    print("="*45)

    init_db()

    print("\nTest lead ka details bharo:\n")
    username = input("  Instagram username (@ ke bina): ").strip()
    phone = input("  WhatsApp number (10 digit, khali chhodo agar nahi): ").strip()

    if not username:
        print("❌ Username zaroori hai!")
        return

    # Lead add karo
    add_lead(username, "webdev")
    if phone and len(phone) == 10 and phone.isdigit():
        update_lead_phone(username, phone)
        print(f"\n✅ Lead add kiya: @{username} | 📞 WhatsApp: {phone}")
    else:
        print(f"\n✅ Lead add kiya: @{username} | 📱 Instagram DM jayega")

    leads = get_pending_leads()
    print(f"   DB mein pending: {len(leads)} lead(s)")

    confirm = input("\nBrowser kholun aur message bhejun? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Cancel kar diya.")
        return

    driver = create_browser()
    wait_for_login(driver)

    try:
        send_messages(driver)
        show_stats()
    finally:
        input("\nENTER dabao browser band karne ke liye...")
        driver.quit()


if __name__ == "__main__":
    main()
