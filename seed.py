"""Load demo data: 15 users, 40 posts, a few session requests.

Usage:  python seed.py          (skips if users already exist)
        python seed.py --reset  (drops all data first)
Every demo user's password is "password123"; e-mails are <username>@example.org.
"""
import sys
from decimal import Decimal

from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Post, SessionRequest, User

DEMO_PASSWORD = "password123"

# username: (full name, city, bio, skills offered, skills wanted)
USERS = {
    "carlos_r": ("Carlos Romero", "Bloomington, IN", "Grew up in Madrid, now teaching Spanish and dancing salsa in Indiana.",
                 "Spanish, salsa", "Guitar"),
    "james_k": ("James Keller", "Bloomington, IN", "Folk guitarist and weekend hiker.", "Guitar", "Spanish"),
    "priya_s": ("Priya Sharma", "Indianapolis, IN", "Backend developer who loves teaching beginners.", "Python",
                "Sourdough baking, Spanish"),
    "tom_baker": ("Tom Baker", "Indianapolis, IN", "Runs a small neighbourhood bakery.", "Sourdough, knife skills",
                  "Python"),
    "aiko_t": ("Aiko Tanaka", "Chicago, IL", "Translator from Osaka living in Chicago.", "Japanese", "Watercolour"),
    "lena_m": ("Lena Meyer", "Chicago, IL", "Illustrator and urban sketcher.", "Watercolour, sketching", "Japanese"),
    "david_o": ("David Okafor", "Bloomington, IN", "Certified strength coach.", "Strength training",
                "Piano, meal prep"),
    "sofia_r": ("Sofia Rossi", "Bloomington, IN", "Classically trained pianist and songwriter.", "Piano, music theory",
                "Strength training"),
    "omar_h": ("Omar Haddad", "Detroit, MI", "Calligrapher and Arabic teacher.", "Arabic, calligraphy",
               "Web development"),
    "chloe_w": ("Chloe Walker", "Chicago, IL", "Front-end developer and new runner.", "JavaScript",
                "French, running"),
    "lucas_b": ("Lucas Bernard", "Columbus, OH", "From Lyon, working in Ohio.", "French", "Yoga"),
    "nina_p": ("Nina Patel", "Columbus, OH", "Yoga teacher and crafts beginner.", "Yoga", "Knitting"),
    "ben_c": ("Ben Carter", "Bloomington, IN", "Accountant and startup mentor.", "Excel, pitching", "Thai cooking"),
    "fatima_a": ("Fatima Alaoui", "Detroit, MI", "Home cook sharing family recipes.", "Moroccan cooking",
                 "Photography"),
    "ravi_n": ("Ravi Nair", "Detroit, MI", "Portrait photographer.", "Photography, Lightroom", "Public speaking"),
}

# (username, kind, title, category, level, mode, location, availability, description)
POSTS = [
    ("carlos_r", "offer", "Spanish conversation for travellers", "Languages", "beginner", "both", "Madrid / online",
     "Weekday evenings", "Native speaker from Madrid. We'll practise ordering food, asking directions and small talk so you feel confident on your next trip."),
    ("carlos_r", "request", "Guitar for complete beginners", "Music", "beginner", "in-person", "Bloomington, IN",
     "Saturday mornings", "I own an acoustic guitar that has been gathering dust. I'd love to learn a few chords and strumming patterns."),
    ("carlos_r", "offer", "Salsa dancing fundamentals", "Fitness", "beginner", "in-person", "Bloomington, IN",
     "Friday evenings", "Learn the basic step, turns and how to lead or follow. No partner needed, just comfortable shoes."),
    ("james_k", "offer", "Acoustic guitar lessons", "Music", "intermediate", "both", "Bloomington, IN",
     "Weekends", "Fifteen years of playing folk and pop. I teach chords, rhythm and your first full songs in a relaxed way."),
    ("james_k", "request", "Spanish conversation practice", "Languages", "beginner", "online", None,
     "Tuesday or Thursday evenings", "I did two years of Spanish at school and forgot most of it. Looking for patient conversation practice."),
    ("priya_s", "offer", "Python programming fundamentals", "Programming", "beginner", "online", None,
     "Sunday afternoons", "Software engineer happy to teach variables, loops, functions and small projects like a budget tracker."),
    ("priya_s", "request", "Sourdough bread baking", "Cooking", "beginner", "in-person", "Indianapolis, IN",
     "Flexible on weekends", "I've killed three starters already. I want to understand feeding schedules and get a decent open crumb."),
    ("priya_s", "request", "Spanish for everyday situations", "Languages", "beginner", "online", None,
     "Weekday lunchtimes", "Planning a trip to Mexico next year and want enough Spanish to get around."),
    ("tom_baker", "offer", "Sourdough bread from scratch", "Cooking", "intermediate", "in-person", "Indianapolis, IN",
     "Saturday mornings", "Home baker for eight years. I'll give you some of my starter and walk you through a full bake."),
    ("tom_baker", "request", "Python for data analysis", "Programming", "beginner", "online", None,
     "Weeknights after 7pm", "I run a small bakery and want to analyse sales spreadsheets with Python and pandas."),
    ("tom_baker", "offer", "Knife skills for home cooks", "Cooking", "beginner", "in-person", "Indianapolis, IN",
     "Sunday afternoons", "Chopping, dicing and julienne without losing a finger, plus how to keep your knives sharp."),
    ("aiko_t", "offer", "Japanese for beginners", "Languages", "beginner", "online", None,
     "Weekday mornings (EST)", "Hiragana, katakana and polite everyday phrases. Lessons are structured but fun."),
    ("aiko_t", "request", "Watercolour painting", "Art", "beginner", "both", "Chicago, IL",
     "Weekends", "I'd like to paint simple landscapes and understand how to layer washes."),
    ("lena_m", "offer", "Watercolour landscapes", "Art", "intermediate", "both", "Chicago, IL",
     "Sunday mornings", "I paint every week and love teaching wet-on-wet skies, trees and water reflections."),
    ("lena_m", "request", "Japanese reading and kanji", "Languages", "intermediate", "online", None,
     "Evenings", "I know basic hiragana and want help reading simple manga and signs."),
    ("lena_m", "offer", "Urban sketching in ink", "Art", "beginner", "in-person", "Chicago, IL",
     "Saturday afternoons", "Grab a sketchbook and pen, and we'll draw street scenes together around the Loop."),
    ("david_o", "offer", "Strength training form check", "Fitness", "advanced", "in-person", "Bloomington, IN",
     "Early mornings", "Certified coach. I'll check your squat, deadlift and bench form and build you a simple programme."),
    ("david_o", "request", "Piano for adults", "Music", "beginner", "both", "Bloomington, IN",
     "Evenings", "Always wanted to play piano. I have a keyboard at home and can practise daily."),
    ("david_o", "request", "Meal prep and nutrition", "Cooking", "beginner", "online", None,
     "Sunday afternoons", "Looking for tips on cooking healthy, high-protein meals for the week in one session."),
    ("sofia_r", "offer", "Piano lessons for adult learners", "Music", "intermediate", "both", "Bloomington, IN",
     "Weekday evenings", "Classically trained pianist. We'll start with reading music and simple pieces you actually enjoy."),
    ("sofia_r", "request", "Strength training plan", "Fitness", "beginner", "in-person", "Bloomington, IN",
     "Mornings", "I want to start lifting safely and need someone to show me the basics."),
    ("sofia_r", "offer", "Music theory for songwriters", "Music", "intermediate", "online", None,
     "Weekends", "Chord progressions, keys and melody writing explained without the jargon."),
    ("omar_h", "offer", "Arabic calligraphy", "Art", "intermediate", "in-person", "Detroit, MI",
     "Saturday afternoons", "Learn the Naskh script with a reed pen. All materials provided for the first session."),
    ("omar_h", "request", "Web development with JavaScript", "Programming", "beginner", "online", None,
     "Evenings", "I want to build a simple portfolio site for my calligraphy and understand how it works."),
    ("omar_h", "offer", "Arabic for beginners", "Languages", "beginner", "online", None,
     "Weekday evenings", "Alphabet, pronunciation and greetings in Modern Standard Arabic."),
    ("chloe_w", "offer", "JavaScript and web development", "Programming", "intermediate", "online", None,
     "Weekends", "Front-end developer. HTML, CSS and JavaScript from zero to a deployed website."),
    ("chloe_w", "request", "French pronunciation", "Languages", "beginner", "online", None,
     "Weekday evenings", "I can read some French but my accent is terrible. Want help sounding natural."),
    ("chloe_w", "request", "Running your first 10K", "Fitness", "beginner", "in-person", "Chicago, IL",
     "Early mornings", "Looking for a running buddy or coach to help me train for a 10K in spring."),
    ("lucas_b", "offer", "French conversation and pronunciation", "Languages", "intermediate", "online", None,
     "Flexible", "Native speaker from Lyon. Relaxed conversation with gentle corrections on pronunciation."),
    ("lucas_b", "request", "Yoga for flexibility", "Fitness", "beginner", "both", "Columbus, OH",
     "Mornings", "Desk job has made me very stiff. I want a short routine I can do at home."),
    ("nina_p", "offer", "Vinyasa yoga flow", "Fitness", "intermediate", "both", "Columbus, OH",
     "Weekday mornings", "Registered yoga teacher. Gentle flows that build strength and flexibility for any body."),
    ("nina_p", "request", "Knitting a simple scarf", "Crafts", "beginner", "in-person", "Columbus, OH",
     "Weekend afternoons", "I bought yarn and needles and need someone to teach me casting on and the basic stitches."),
    ("ben_c", "offer", "Excel and personal budgeting", "Business", "intermediate", "online", None,
     "Evenings", "Accountant by day. Build a budget spreadsheet with formulas, charts and pivot tables."),
    ("ben_c", "request", "Thai cooking at home", "Cooking", "beginner", "in-person", "Bloomington, IN",
     "Weekends", "I love green curry and pad thai and want to stop ordering takeaway every week."),
    ("ben_c", "offer", "Pitching to investors", "Business", "advanced", "online", None,
     "By arrangement", "I've helped five startups raise seed funding. Let's sharpen your pitch deck and story."),
    ("fatima_a", "offer", "Moroccan cooking", "Cooking", "intermediate", "in-person", "Detroit, MI",
     "Sunday afternoons", "Tagines, couscous and mint tea the way my grandmother made them."),
    ("fatima_a", "request", "Portrait photography", "Art", "beginner", "both", "Detroit, MI",
     "Weekends", "I have a DSLR and want to take better portraits of my family in natural light."),
    ("ravi_n", "offer", "Portrait photography with natural light", "Art", "advanced", "both", "Detroit, MI",
     "Weekend mornings", "Professional photographer. Composition, lighting and posing for flattering portraits."),
    ("ravi_n", "request", "Public speaking confidence", "Business", "beginner", "online", None,
     "Evenings", "I freeze up in client presentations and want practical techniques to stay calm."),
    ("ravi_n", "offer", "Lightroom photo editing", "Art", "intermediate", "online", None,
     "Weekday evenings", "Organise, edit and export your photos with a simple, repeatable workflow."),
]

# Paid offers (USD per session); every other offer is a free swap. Payments are simulated.
PRICES = {
    "Python programming fundamentals": "20.00",
    "Portrait photography with natural light": "35.00",
    "Pitching to investors": "60.00",
    "Strength training form check": "25.00",
    "Piano lessons for adult learners": "30.00",
    "Lightroom photo editing": "15.00",
}

CLOSED_LISTING = "Knife skills for home cooks"  # shows a closed listing (FR-07)

# (requester, post owner, post title, message, proposed time, status)
SESSION_REQUESTS = [
    ("james_k", "carlos_r", "Spanish conversation for travellers", "Hola! I'd love to practise before my trip to Seville in March.", "Saturday afternoon", "pending"),
    ("tom_baker", "priya_s", "Python programming fundamentals", "I'd love to learn enough Python to analyse my bakery sales.", "Sunday 2pm", "accepted"),
    ("lena_m", "aiko_t", "Japanese for beginners", "Could we start with reading practice?", "Weekday evening", "declined"),
    ("chloe_w", "lucas_b", "French conversation and pronunciation", "Bonjour! Are Tuesday evenings okay for you?", "Tuesday 7pm", "pending"),
    ("fatima_a", "ravi_n", "Portrait photography with natural light", "I'd like to photograph my kids outdoors. Can you help?", "Saturday morning", "accepted"),
    ("david_o", "sofia_r", "Piano lessons for adult learners", "Total beginner here, happy to swap for strength coaching.", "Thursday 6pm", "pending"),
    ("nina_p", "lucas_b", "French conversation and pronunciation", "Bonjour! Could we try a short online session?", "Friday 5pm", "cancelled"),
]


def seed(reset=False):
    if reset:
        db.drop_all()
        db.create_all()
    elif db.session.scalar(select(User.id).limit(1)):
        print("Database already has users; skipping seed (use --reset to start over).")
        return

    users = {}
    for username, (name, city, bio, offered, wanted) in USERS.items():
        user = User(username=username, email=f"{username}@example.org", name=name, city=city, bio=bio,
                    skills_offered=offered, skills_wanted=wanted)
        user.set_password(DEMO_PASSWORD)
        users[username] = user
    db.session.add_all(users.values())

    posts = {}
    for owner, kind, title, category, level, mode, location, availability, description in POSTS:
        posts[title] = Post(owner=users[owner], kind=kind, title=title, category=category, level=level, mode=mode,
                            location=location, availability=availability, description=description)
    for title, price in PRICES.items():
        posts[title].price = Decimal(price)
    posts[CLOSED_LISTING].is_open = False
    db.session.add_all(posts.values())

    for requester, owner, title, message, proposed_time, status in SESSION_REQUESTS:
        assert posts[title].owner is users[owner], title
        db.session.add(SessionRequest(post=posts[title], requester=users[requester], message=message,
                                      proposed_time=proposed_time, status=status))

    db.session.commit()
    print(f"Seeded {len(users)} users, {len(posts)} posts, {len(SESSION_REQUESTS)} session requests.")


if __name__ == "__main__":
    with create_app().app_context():
        seed(reset="--reset" in sys.argv)
