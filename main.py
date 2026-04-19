from browser import create_browser, wait_for_login
from database import init_db
from scraper import scrape_leads
from google_maps_scraper import scrape_google_maps
from dm_bot import send_messages, show_stats


def main():
    print("="*50)
    print("   🚀 JAIPUR FOOD BUSINESS OUTREACH SYSTEM")
    print("="*50)
    print()

    init_db()

    print("Kya karna hai?")
    print("  1. Instagram se Leads Scrape Karo")
    print("  2. Google Maps se Leads Scrape Karo")
    print("  3. Messages Bhejo (WhatsApp + Instagram DM)")
    print("  4. Stats Dekho")
    print("  5. Sab Ek Saath — Maps + Insta + Messages (Recommended)")
    print()

    choice = input("Option choose karo (1-5): ").strip()

    if choice == "4":
        show_stats()
        return

    driver = create_browser()
    wait_for_login(driver)

    try:
        if choice == "1":
            scrape_leads(driver)

        elif choice == "2":
            scrape_google_maps(driver)

        elif choice == "3":
            send_messages(driver)

        elif choice in ["5", ""]:
            print("\n📍 Pehle Google Maps se leads dhundenge...")
            scrape_google_maps(driver)
            print("\n📸 Ab Instagram se leads dhundenge...")
            scrape_leads(driver)
            print("\n📨 Ab messages bhejenge...")
            send_messages(driver)

        show_stats()
        print("\n✨ Done! Kal phir chalana.")

    finally:
        input("\nENTER dabao browser band karne ke liye...")
        driver.quit()


if __name__ == "__main__":
    main()
