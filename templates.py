from config import YOUR_NAME


def get_food_instagram_message(username):
    return f"""Hey @{username}! 👋

Loved your food content — looks absolutely delicious! 🍽️

I'm {YOUR_NAME}, a Web Developer from Jaipur. I noticed you don't have a website yet.

Having a website means:
✅ Customers find you on Google Search
✅ Accept online orders 24/7
✅ Build trust & look professional
✅ Reach customers across Jaipur

I'm offering special pricing for Jaipur food businesses this month!

Interested? Just reply here 🙏

— {YOUR_NAME} (Jaipur)"""


def get_food_whatsapp_message(name=""):
    greeting = f"Hi {name}!" if name else "Hi!"
    return f"""{greeting} 👋

I came across your food business in Jaipur — looks great! 🍽️

I'm {YOUR_NAME}, a Web Developer from Jaipur. I noticed your business doesn't have a website yet.

A website will help you:
✅ Get found on Google by hungry customers
✅ Accept online orders 24/7
✅ Look more professional & trustworthy
✅ Grow beyond your local area

I'm offering special pricing for Jaipur food businesses this month!

Would love to connect — free consultation, no pressure 😊

— {YOUR_NAME} (Jaipur Web Developer)"""


def get_followup_message(username):
    return f"""Hey @{username}!

Just following up on my earlier message 😊

Still offering free consultation for Jaipur food businesses — just 10 minutes of your time!

— {YOUR_NAME}"""


def get_whatsapp_message(username="", category="food"):
    clean_name = (username or "").replace("_", " ").strip()
    return get_food_whatsapp_message(clean_name.title() if clean_name else "")


TEMPLATE_MAP = {
    "food": get_food_instagram_message,
    "webdev": get_food_instagram_message,
}
