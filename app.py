# Ava's Glow-Up HQ
# Driving test prep, study planner + focus timer, and a weather-powered "what to wear today".
#
# Weather: Open-Meteo (free, no key). Optional: APP_PIN in Streamlit Secrets to lock the app.
# Everything she logs is saved in her phone's browser (plus a backup file she can download).

import datetime as dt
import hashlib
import json
import random
import uuid
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_js_eval import streamlit_js_eval

# ---------------------------------------------------------------------------
# Personalise here
# ---------------------------------------------------------------------------
NAME = "Ava"
APP_TITLE = f"{NAME}'s Glow-Up HQ"
GIFT_FROM = "Uncle Sam"
STORE_KEY = "ava_hq_v1"
TZ = ZoneInfo("Europe/London")

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

st.set_page_config(page_title=APP_TITLE, page_icon="✨", layout="wide")


def get_secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# ---------------------------------------------------------------------------
# Theme: blush, lilac and rose gold (light) / plum night (dark)
# ---------------------------------------------------------------------------
PALETTES = {
    "light": {"bg": "#fbf3f5", "text": "#3a2a35", "muted": "rgba(58,42,53,.62)", "heading": "#8a4f6e",
              "card": "rgba(255,255,255,.72)", "border": "rgba(185,120,150,.20)", "shadow": "rgba(138,79,110,.10)",
              "w1": ".45", "w2": ".40", "w3": ".30", "chip": "rgba(217,140,168,.14)", "track": "rgba(185,120,150,.16)"},
    "dark": {"bg": "#1b1220", "text": "#f5eaf0", "muted": "rgba(245,234,240,.64)", "heading": "#f2c4d6",
             "card": "rgba(44,28,50,.78)", "border": "rgba(242,196,214,.16)", "shadow": "rgba(0,0,0,.35)",
             "w1": ".22", "w2": ".20", "w3": ".16", "chip": "rgba(242,196,214,.12)", "track": "rgba(242,196,214,.14)"},
}


def theme_mode() -> str:
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:
        return "light"


def apply_theme():
    p = PALETTES[theme_mode()]
    css = """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=DM+Sans:wght@400;500;600;700&display=swap');
      :root {
        --pink: #d98ca8; --lilac: #b9a3e3; --rose: #c9a27e; --plum: #8a4f6e;
        --bg: __bg__; --text: __text__; --muted: __muted__; --heading: __heading__; --card: __card__;
        --border: __border__; --shadow: __shadow__; --chip: __chip__; --track: __track__;
      }
      .stApp {
        background:
          radial-gradient(ellipse 55% 40% at 0% 0%, rgba(217,140,168,__w1__), transparent 70%),
          radial-gradient(ellipse 50% 40% at 100% 10%, rgba(185,163,227,__w2__), transparent 70%),
          radial-gradient(ellipse 60% 40% at 50% 100%, rgba(201,162,126,__w3__), transparent 70%),
          var(--bg) !important;
        background-attachment: fixed !important; color: var(--text);
      }
      .stApp, .stApp p, .stApp li, .stApp label, .stCaption, .stMarkdown {font-family: 'DM Sans', sans-serif;}
      .stApp p, .stApp li, .stApp label, .stMarkdown {color: var(--text) !important;}
      .stCaption, .stCaption p, .muted {color: var(--muted) !important;}
      .stApp a {color: var(--heading) !important;}
      h1, h2, h3, .serif {font-family: 'Playfair Display', Georgia, serif !important; color: var(--heading) !important;}
      h1 {font-size: 2.5rem !important; font-weight: 700 !important;}
      h3 {font-size: 1.45rem !important;}
      .block-container {padding-top: 1.4rem; max-width: 1100px;}
      header[data-testid="stHeader"] {background: transparent !important;}

      .st-key-navbar {border-bottom: 1px solid var(--border); padding-bottom: 6px;}
      .st-key-navbar a {border-radius: 999px !important; padding: 4px 14px !important;
                        border: 1px solid var(--border); background: var(--card);}
      .st-key-navbar a p {font-weight: 700 !important;}
      [class*="st-key-navlink_on"] a {background: linear-gradient(135deg, var(--pink), var(--lilac)) !important;
                                      border-color: transparent !important;}
      [class*="st-key-navlink_on"] a p {color: #fff !important;}

      [class*="st-key-card"] {
        background: var(--card); border: 1px solid var(--border); border-radius: 22px;
        padding: 18px 20px 20px 20px; box-shadow: 0 8px 24px var(--shadow); backdrop-filter: blur(8px);
      }
      [class*="st-key-card"] h3 {margin-top: 0 !important; padding-top: 0 !important;}

      .hero {border-radius: 26px; padding: 24px 26px; color: #fff; margin-bottom: 12px; position: relative; overflow: hidden;
             background: linear-gradient(135deg, #d98ca8 0%, #c39bd8 55%, #9f8ee0 100%);
             box-shadow: 0 12px 30px var(--shadow);}
      .hero::after {content: "✨"; position: absolute; right: 18px; top: 10px; font-size: 3rem; opacity: .85;}
      .stApp .hero, .stApp .hero * {color: #fff !important;}
      .hero .big {font-family: 'Playfair Display', serif; font-size: 3.2rem; font-weight: 700; line-height: 1;}
      .hero .label {font-size: .95rem; opacity: .95; text-transform: uppercase; letter-spacing: .08em;}
      .hero .sub {font-size: 1.05rem; margin-top: 6px; max-width: 85%;}

      .stats {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 6px 0 14px 0;}
      .stat {background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 10px 14px;}
      [class*="st-key-card"] .stat {background: rgba(127,127,127,.05);}
      .stat .label {font-size: .82rem; color: var(--muted);}
      .stat .value {font-family: 'Playfair Display', serif; font-size: 1.75rem; font-weight: 700; color: var(--text); line-height: 1.2;}
      .stat .note {font-size: .76rem; color: var(--muted);}

      .bar {height: 10px; border-radius: 999px; background: var(--track); overflow: hidden; margin: 4px 0 12px 0;}
      .bar > div {height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--pink), var(--lilac));}
      .tip {border-radius: 16px; padding: 11px 14px; margin: 6px 0; background: var(--card);
            border: 1px solid var(--border); border-left: 5px solid var(--pink); color: var(--text);}
      .tip.lilac {border-left-color: var(--lilac);} .tip.gold {border-left-color: var(--rose);}
      .chip {display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: .78rem; font-weight: 700;
             background: var(--chip); color: var(--heading); margin: 2px 4px 2px 0;}
      .count {display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 2px;
              border-bottom: 1px solid var(--border); color: var(--text);}
      .count:last-child {border-bottom: none;}
      .count .n {font-family: 'Playfair Display', serif; font-size: 1.6rem; font-weight: 700; color: var(--heading);}
      .fit {border-radius: 22px; padding: 18px 20px; background: var(--card); border: 1px solid var(--border);}
      .fit .meme {font-family: 'Playfair Display', serif; font-style: italic; font-size: 1.35rem; color: var(--heading);}
      .fitrow {display: grid; grid-template-columns: 80px 36px 60px 1fr; gap: 8px; align-items: center;
               padding: 9px 2px; border-bottom: 1px solid var(--border); color: var(--text);}
      .fitrow:last-child {border-bottom: none;}
      .fitrow .d {font-weight: 700; color: var(--heading);} .fitrow .i {font-size: 1.5rem; text-align: center;}
      [class*="st-key-jsbridge"] {height: 0 !important; overflow: hidden; margin: 0 !important; padding: 0 !important;}
      .footer {text-align: center; font-size: .85rem; color: var(--muted); padding: 10px 0;}

      @media (max-width: 640px) {
        .block-container {padding: 2.6rem .7rem 2rem .7rem !important;}
        h1 {font-size: 2rem !important;}
        .hero {padding: 18px 18px;} .hero .big {font-size: 2.5rem;} .hero::after {font-size: 2.2rem;}
        .stats {grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;}
        .stat .value {font-size: 1.45rem;}
        [class*="st-key-card"] {padding: 14px 12px;}
        .fitrow {grid-template-columns: 70px 30px 46px 1fr; font-size: .92rem;}
      }
    </style>
    """
    for k, v in p.items():
        css = css.replace(f"__{k}__", v)
    st.markdown(css, unsafe_allow_html=True)


def stats_html(items) -> str:
    return "<div class='stats'>" + "".join(
        f"<div class='stat'><div class='label'>{l}</div><div class='value'>{v}</div>"
        + (f"<div class='note'>{n}</div>" if n else "") + "</div>" for l, v, n in items) + "</div>"


def bar_html(frac: float) -> str:
    return f"<div class='bar'><div style='width:{max(0, min(frac, 1)) * 100:.0f}%'></div></div>"


def esc(s) -> str:
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------------------
# Saving (browser local storage) + optional PIN
# ---------------------------------------------------------------------------
def load_store() -> dict:
    if "store" in st.session_state:
        return st.session_state.store
    with st.container(key="jsbridge_load"):
        raw = streamlit_js_eval(js_expressions=f"localStorage.getItem('{STORE_KEY}') || '{{}}'", key="store_load")
    if raw is None:
        st.markdown("<div class='footer'>✨ Doing your hair and make-up… one sec</div>", unsafe_allow_html=True)
        if st.button("Stuck? Carry on without saving"):
            st.session_state.store, st.session_state.no_save = {}, True
            st.rerun()
        st.stop()
    try:
        data = json.loads(raw)
    except Exception:
        data = {}
    st.session_state.store = data if isinstance(data, dict) else {}
    return st.session_state.store


def persist():
    if st.session_state.get("no_save"):
        return
    data = json.dumps(st.session_state.store, separators=(",", ":"))
    h = hashlib.md5(data.encode()).hexdigest()[:12]
    with st.container(key="jsbridge_save"):
        streamlit_js_eval(js_expressions=f"localStorage.setItem('{STORE_KEY}', {json.dumps(data)}); 1",
                          key=f"store_save_{h}")


def pin_gate():
    pin = get_secret("APP_PIN")
    if not pin or st.session_state.get("pin_ok"):
        return
    st.markdown(f"<div class='hero'><div class='label'>members only</div><div class='big'>{APP_TITLE}</div>"
                "<div class='sub'>Pop your PIN in, babe ✨</div></div>", unsafe_allow_html=True)
    with st.form("pin"):
        v = st.text_input("PIN", type="password")
        if st.form_submit_button("Let me in", type="primary"):
            if v.strip() == str(pin).strip():
                st.session_state.pin_ok = True
                st.rerun()
            st.error("Wrong PIN — the vibes are off 😭")
    st.stop()


def S() -> dict:
    return st.session_state.store


def days_until(iso: str | None):
    if not iso:
        return None
    return (dt.date.fromisoformat(iso) - dt.datetime.now(TZ).date()).days


def set_date(field: str, widget: str):
    v = st.session_state.get(widget)
    S()[field] = v.isoformat() if v else None


# ---------------------------------------------------------------------------
# DRIVE
# ---------------------------------------------------------------------------
SKILLS = [
    "Moving off & stopping", "Junctions", "Roundabouts", "Mini roundabouts", "Pedestrian crossings",
    "Dual carriageways", "Country lanes", "Meeting traffic", "Following a sat nav", "Following road signs",
    "Emergency stop", "Parallel park", "Bay park (forwards)", "Bay park (reverse)", "Pull up on the right & reverse",
    "Driving in the dark", "Driving in the rain",
]
LEVELS = ["Not yet", "Getting there", "Nailed it ✨"]

THEORY = [
    # (question, [options], correct_index, explanation)
    ("What's the typical overall stopping distance at 30mph on a dry road?", ["12 metres", "23 metres", "36 metres", "53 metres"], 1,
     "23 metres (75 feet): 9m thinking distance plus 14m braking distance."),
    ("What's the typical overall stopping distance at 70mph on a dry road?", ["53 metres", "73 metres", "96 metres", "120 metres"], 2,
     "96 metres (315 feet), about 24 car lengths."),
    ("In wet weather, stopping distances will be at least…", ["the same", "1.5 times longer", "twice as long", "ten times longer"], 2,
     "At least double. On ice they can be up to ten times longer."),
    ("On icy roads, braking distance can be up to…", ["twice as long", "five times longer", "ten times longer", "the same"], 2,
     "Up to ten times longer, so drive slowly, brake gently and leave a huge gap."),
    ("In good conditions, what's the minimum gap you should leave behind the car in front?", ["One second", "Two seconds", "Four seconds", "Ten seconds"], 1,
     "The two-second rule. Double it to four seconds in the wet."),
    ("What's the national speed limit for a car on a single carriageway road?", ["50mph", "60mph", "70mph", "40mph"], 1,
     "60mph on single carriageways, 70mph on dual carriageways and motorways."),
    ("What's the speed limit on a road with street lights, unless signs say otherwise?", ["20mph", "30mph", "40mph", "60mph"], 1,
     "30mph, unless signs show something different."),
    ("What does a white circle with a black diagonal stripe mean?", ["No entry", "National speed limit applies", "End of motorway", "No stopping"], 1,
     "National speed limit applies (60 on single carriageways, 70 on dual carriageways for cars)."),
    ("Signs in a red triangle usually…", ["give orders", "give warnings", "give information", "show directions"], 1,
     "Triangles warn, circles give orders, rectangles inform."),
    ("Signs in a red circle usually…", ["give warnings", "give orders", "give directions", "show tourist info"], 1,
     "Circles give orders. A red ring means something you must NOT do."),
    ("What shape is a STOP sign?", ["Circle", "Triangle", "Octagon", "Square"], 2,
     "An octagon, so you can recognise it even from behind or when it's covered in snow."),
    ("What does a blue circular sign usually mean?", ["A warning", "A positive instruction you must follow", "Motorway information", "Parking allowed"], 1,
     "Blue circles give a mandatory instruction, like 'turn left' or 'mini roundabout'."),
    ("When can you use a hand-held phone while driving?", ["When stopped at traffic lights", "In slow-moving traffic", "Never, unless safely parked (or calling 999 when it's unsafe to stop)", "On quiet roads"], 2,
     "It's illegal, even at lights or in queues. The penalty is 6 points and a £200 fine."),
    ("If you get 6 or more penalty points within 2 years of passing your test, what happens?", ["A warning letter", "A fine only", "Your licence is revoked", "A speed awareness course"], 2,
     "Your licence is revoked and you go back to being a learner. One phone offence alone is 6 points."),
    ("A steady amber traffic light on its own means…", ["Go if the way is clear", "Stop, unless you've crossed the line or stopping could cause a crash", "Speed up", "Prepare to go"], 1,
     "Amber means stop. Only carry on if you've already crossed the line or stopping might cause a collision."),
    ("At a pelican crossing, a flashing amber light means…", ["Stop and wait", "Give way to pedestrians on the crossing", "The lights are broken", "Speed up to clear it"], 1,
     "Give way to anyone still crossing. If it's clear, you can go."),
    ("Under the 2022 Highway Code, at a zebra crossing you should…", ["Only stop if someone is on it", "Give way to people waiting to cross, as well as those crossing", "Sound your horn", "Wave them across"], 1,
     "Since 2022 you should give way to pedestrians waiting to cross at a zebra, not just those already on it."),
    ("The 'hierarchy of road users' means…", ["Cars have priority", "Those who can cause the most harm have the most responsibility", "Lorries go first", "Cyclists must give way"], 1,
     "Drivers of bigger, faster vehicles have the greatest responsibility to look out for others."),
    ("You're turning left into a side road and a pedestrian is waiting to cross it. You should…", ["Go first, you're turning", "Give way to them", "Beep to warn them", "Speed up"], 1,
     "Under Rule H2 you should give way to pedestrians crossing or waiting to cross a road you're turning into."),
    ("When overtaking a cyclist at speeds up to 30mph, leave at least…", ["0.5 metres", "1 metre", "1.5 metres", "3 metres"], 2,
     "At least 1.5 metres, and more at higher speeds."),
    ("When passing a horse and rider, you should…", ["Pass quickly to get it over with", "Pass wide and slowly, at no more than 10mph, leaving at least 2 metres", "Sound your horn", "Rev the engine"], 1,
     "Max 10mph and at least 2 metres away. Horses spook easily."),
    ("What is the 'Dutch reach'?", ["A parking technique", "Opening your car door with the hand furthest from it", "Reaching for your seatbelt", "A motorway lane change"], 1,
     "Using your far hand makes you turn your body and look behind for cyclists before opening the door."),
    ("Can learner drivers drive on a motorway?", ["Never", "Yes, with an approved driving instructor in a dual-control car", "Yes, with any adult", "Only at night"], 1,
     "Since 2018, learners can drive on motorways with an ADI in a car with dual controls."),
    ("A red X above a motorway lane means…", ["Lane closed: don't drive in it", "Speed camera ahead", "Overtaking lane", "Lane opening soon"], 0,
     "A red X means the lane is closed. Move out of it safely and never drive in it."),
    ("What's the legal minimum tyre tread depth for a car?", ["1mm", "1.6mm", "2mm", "3mm"], 1,
     "1.6mm across the central three-quarters of the tread, around the whole tyre."),
    ("How does alcohol affect your driving?", ["Faster reactions", "Slower reactions and poorer judgement", "Better concentration", "No effect in small amounts"], 1,
     "Even a small amount slows reactions and makes you overconfident. The safest choice is none."),
    ("On a long journey, how often should you take a break?", ["Every 30 minutes", "At least 15 minutes every 2 hours", "Every 4 hours", "Only when you need fuel"], 1,
     "Take a break of at least 15 minutes every two hours. If you feel sleepy, stop somewhere safe."),
    ("What's the correct routine before changing direction?", ["Signal, mirror, manoeuvre", "Mirror, signal, manoeuvre", "Manoeuvre, mirror, signal", "Brake, signal, turn"], 1,
     "Mirrors, Signal, Manoeuvre (MSM). Your instructor might call it MSPSL."),
    ("What is a 'blind spot'?", ["An area your mirrors can't show you", "A dark stretch of road", "Sun glare", "A spot with no signal"], 0,
     "That's why you check over your shoulder before moving off or changing lanes."),
    ("When can you enter a yellow box junction?", ["Whenever the lights are green", "Only when your exit is clear (or you're turning right and only oncoming traffic stops you)", "Never", "When the car in front does"], 1,
     "Don't enter unless your exit is clear. The one exception is waiting to turn right."),
    ("At a roundabout, you normally give way to traffic coming from…", ["the left", "the right", "straight ahead", "nobody"], 1,
     "Give way to traffic from your right, unless signs or markings say otherwise."),
    ("When should you use hazard warning lights while moving?", ["When parking on a yellow line", "Briefly on a motorway or dual carriageway to warn of a hazard ahead", "When driving in fog", "To say thank you"], 1,
     "Only briefly, to warn drivers behind of a hazard or queue ahead on a motorway or unrestricted dual carriageway."),
    ("When should you use front or rear fog lights?", ["Whenever it rains", "When visibility is seriously reduced, generally under 100 metres", "At night", "On motorways"], 1,
     "Use them when you can't see more than about 100 metres, and switch them off when it clears."),
    ("According to the Highway Code, flashing your headlights should only mean…", ["Go ahead", "Thank you", "I'm here (letting others know you're there)", "Get out of my way"], 2,
     "It should only be used to let others know you're there, never as a signal to go."),
    ("Your steering suddenly feels very light in heavy rain. What's happening, and what should you do?", ["Puncture: brake hard", "Aquaplaning: ease off the accelerator and slow down gradually", "Power steering failure: steer harder", "Normal: keep going"], 1,
     "That's aquaplaning: the tyres are riding on water. Ease off gently and don't brake or steer sharply."),
    ("What does an anti-lock braking system (ABS) let you do?", ["Stop in a shorter distance on ice", "Keep steering while braking hard", "Brake without pressing the pedal", "Drive faster in the wet"], 1,
     "ABS stops the wheels locking, so you can still steer under heavy braking."),
    ("Who's responsible for making sure passengers under 14 wear a seatbelt?", ["The passenger", "Their parent", "The driver", "Nobody"], 2,
     "The driver. Over 14, passengers are responsible for themselves."),
    ("How far away must you be able to read a number plate in the eyesight check?", ["10 metres", "20 metres", "30 metres", "50 metres"], 1,
     "20 metres (about 5 car lengths), with glasses or contacts if you need them."),
    ("Who can supervise a learner driver on private practice?", ["Anyone over 18", "Anyone 21+ who has held a full licence for that type of car for at least 3 years", "Any passenger with a licence", "Only a driving instructor"], 1,
     "They must be 21 or over and have held a full licence for at least 3 years. You need learner insurance too."),
    ("An emergency vehicle with blue lights is behind you at a red light. You should…", ["Go through the red light", "Mount the pavement", "Stay put and only move when it's legal and safe", "Brake hard"], 2,
     "Don't break the law or put anyone in danger to let it through. Pull over when it's safe and legal."),
    ("When you're turning into a side road, a cyclist is going straight ahead past it. Who has priority?", ["You", "The cyclist", "Whoever is faster", "Nobody"], 1,
     "Under Rule H3, don't cut across cyclists going ahead when you're turning in or out."),
    ("How close to a junction should you avoid parking?", ["2 metres", "5 metres", "10 metres", "50 metres"], 2,
     "Don't park within 10 metres (32 feet) of a junction, except in an authorised parking space."),
]

TELL_ME = [
    ("How would you check the brakes are working before starting a journey?",
     "They shouldn't feel spongy or slack. Test them as you set off: the car shouldn't pull to one side."),
    ("Where would you find the recommended tyre pressures, and how would you check them?",
     "In the manufacturer's guide (often also inside the driver's door or fuel flap). Use a reliable gauge when the tyres are cold, and refit the valve caps."),
    ("How would you adjust your head restraint?",
     "The rigid part should be at least as high as your eyes or the top of your ears, and as close to the back of your head as is comfortable."),
    ("How would you check the tyres are safe to use?",
     "No cuts or bulges, and at least 1.6mm of tread across the central three-quarters of the tyre, all the way round."),
    ("How would you check the headlights and tail lights are working?",
     "Switch them on (ignition on if needed) and walk round the car."),
    ("How would you know if there was a problem with the anti-lock braking system?",
     "The ABS warning light on the dashboard would come on."),
    ("How would you check the direction indicators are working?",
     "Switch on the hazard lights (ignition on if needed) and walk round the car."),
    ("How would you check the brake lights are working?",
     "Press the brake pedal and look for the reflection in windows or garage doors, or ask someone to check."),
    ("How would you check the power-assisted steering is working before a journey?",
     "If the steering feels heavy, it might not be working. Holding the wheel gently while starting the engine, you should feel it move slightly."),
    ("How would you switch on the rear fog light(s), and when would you use them?",
     "Dipped headlights on, then the fog light switch, and check the warning light. Use them when visibility drops below about 100 metres."),
    ("How would you switch your headlights from dipped to main beam, and how would you know it's on?",
     "Use the headlight stalk or switch. The blue main-beam warning light shows on the dashboard."),
    ("Open the bonnet: how would you check the engine has enough oil?",
     "Find the dipstick or oil level indicator and check the level is between the minimum and maximum marks."),
    ("Open the bonnet: how would you check the engine has enough coolant?",
     "Find the coolant header tank and check the level is between the high and low marks."),
    ("Open the bonnet: how would you check you have a safe level of brake fluid?",
     "Find the brake fluid reservoir and check the level against the high and low marks."),
]
SHOW_ME = [
    ("When it's safe, show me how you'd wash and clean the rear windscreen.", "Use the rear wiper and washer control. It's often on the end of the wiper stalk."),
    ("When it's safe, show me how you'd wash and clean the front windscreen.", "Pull or push the wiper stalk to use the washers and wipers."),
    ("When it's safe, show me how you'd switch on your dipped headlights.", "Use the light switch or stalk, and check the green dipped-beam symbol shows."),
    ("When it's safe, show me how you'd set the rear demister.", "Press the rear demister button (the rectangle with wavy arrows)."),
    ("When it's safe, show me how you'd operate the horn.", "Press the centre of the steering wheel, but only when it's safe. Never sound it while stationary or in a built-up area between 11:30pm and 7am."),
    ("When it's safe, show me how you'd demist the front windscreen.", "Fan to the windscreen setting, heat up, and air con on if the car has it. Keep your eyes on the road."),
    ("When it's safe, show me how you'd open and close the side window.", "Use the window switch or handle, briefly. Keep scanning the road."),
]
STOPPING = [(20, 6, 6), (30, 9, 14), (40, 12, 24), (50, 15, 38), (60, 18, 55), (70, 21, 75)]


def add_lesson():
    s = st.session_state
    S().setdefault("lessons", []).append({
        "id": uuid.uuid4().hex[:8], "date": s.l_date.isoformat(), "hours": float(s.l_hours),
        "type": s.l_type, "skills": list(s.l_skills), "notes": (s.l_notes or "").strip(),
    })
    s.flash = "Lesson logged — you're doing amazing sweetie 💅"


def del_item(listname: str, iid: str):
    S()[listname] = [x for x in S().get(listname, []) if x.get("id") != iid]


def set_skill(skill: str):
    S().setdefault("skills", {})[skill] = st.session_state[f"sk_{skill}"]


def new_quiz():
    st.session_state.quiz = {"qs": random.sample(range(len(THEORY)), 10), "i": 0, "score": 0, "answered": None}


def answer_quiz():
    q = st.session_state.quiz
    pick = st.session_state.get(f"qa_{q['i']}")
    if pick is None:
        return
    idx = THEORY[q["qs"][q["i"]]][1].index(pick)
    q["answered"] = idx
    if idx == THEORY[q["qs"][q["i"]]][2]:
        q["score"] += 1


def next_q():
    q = st.session_state.quiz
    q["i"] += 1
    q["answered"] = None
    if q["i"] >= len(q["qs"]):
        S()["best_quiz"] = max(S().get("best_quiz", 0), q["score"])
        S().setdefault("quiz_history", []).append({"date": dt.date.today().isoformat(), "score": q["score"]})


def drive_page():
    store = S()
    theory_d, prac_d = days_until(store.get("theory_date")), days_until(store.get("practical_date"))
    passed = store.get("theory_passed")

    if prac_d is not None and prac_d >= 0:
        big, label = f"{prac_d} days", "until your practical test 🚗"
        sub = "Main character arc: loading…" if prac_d > 14 else "Nearly there. Stay calm, check those mirrors, and slay 💅"
    elif theory_d is not None and theory_d >= 0 and not passed:
        big, label = f"{theory_d} days", "until your theory test 📖"
        sub = "You need 43/50 on the questions and 44/75 on hazard perception. You've got this."
    else:
        big, label, sub = "L plates ON", "learner era 🚗", "Add your test dates below and the countdown starts."
    st.markdown(f"<div class='hero'><div class='label'>{label}</div><div class='big'>{big}</div>"
                f"<div class='sub'>{sub}</div></div>", unsafe_allow_html=True)
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))

    with st.container(key="card_dates"):
        st.subheader("🗓️ Test dates")
        c1, c2 = st.columns(2)
        c1.date_input("Theory test", value=dt.date.fromisoformat(store["theory_date"]) if store.get("theory_date") else None,
                      key="w_theory", format="DD/MM/YYYY", on_change=set_date, args=("theory_date", "w_theory"))
        c2.date_input("Practical test", value=dt.date.fromisoformat(store["practical_date"]) if store.get("practical_date") else None,
                      key="w_prac", format="DD/MM/YYYY", on_change=set_date, args=("practical_date", "w_prac"))
        st.toggle("I've passed my theory test 🎉", value=bool(passed), key="w_passed",
                  on_change=lambda: S().update(theory_passed=st.session_state.w_passed,
                                               theory_passed_on=dt.date.today().isoformat() if st.session_state.w_passed else None))
        if passed and store.get("theory_passed_on"):
            exp = dt.date.fromisoformat(store["theory_passed_on"]) + dt.timedelta(days=730)
            st.caption(f"Your theory pass certificate lasts 2 years, so pass your practical by about {exp.strftime('%d %B %Y')}.")

    lessons = store.get("lessons", [])
    instr = sum(l["hours"] for l in lessons if l["type"] == "Instructor")
    priv = sum(l["hours"] for l in lessons if l["type"] != "Instructor")
    with st.container(key="card_hours"):
        st.subheader("⏱️ Driving hours")
        st.markdown(stats_html([
            ("With instructor", f"{instr:g} h", "average to pass: 45"),
            ("Private practice", f"{priv:g} h", "average to pass: 22"),
            ("Lessons logged", len(lessons), ""),
            ("Skills nailed", sum(1 for v in store.get("skills", {}).values() if v == LEVELS[2]), f"of {len(SKILLS)}"),
        ]), unsafe_allow_html=True)
        st.markdown(f"<span class='muted'>Instructor hours</span>{bar_html(instr / 45)}"
                    f"<span class='muted'>Private practice</span>{bar_html(priv / 22)}", unsafe_allow_html=True)
        st.caption("DVSA research: on average learners have about 45 hours of lessons plus 22 hours of private practice. "
                   "Mixing the two makes you more likely to pass.")
        with st.form("lesson", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.2, 1, 1.3])
            c1.date_input("Date", value=dt.date.today(), key="l_date", format="DD/MM/YYYY")
            c2.number_input("Hours", 0.5, 8.0, 1.0, step=0.5, key="l_hours")
            c3.selectbox("Who with", ["Instructor", "Practice with family"], key="l_type")
            st.multiselect("What we worked on", SKILLS, key="l_skills")
            st.text_input("Notes", key="l_notes", placeholder="e.g. roundabouts finally clicked 🙌")
            st.form_submit_button("Log lesson", type="primary", on_click=add_lesson, width="stretch")
        if lessons:
            with st.expander(f"Lesson history ({len(lessons)})"):
                for l in sorted(lessons, key=lambda x: x["date"], reverse=True):
                    c1, c2 = st.columns([5, 1], vertical_alignment="center")
                    c1.markdown(f"**{dt.date.fromisoformat(l['date']).strftime('%a %d %b')}** · {l['hours']:g}h · {l['type']}"
                                + (f"<br><span class='muted'>{esc(', '.join(l['skills']))}</span>" if l["skills"] else "")
                                + (f"<br><span class='muted'>{esc(l['notes'])}</span>" if l["notes"] else ""),
                                unsafe_allow_html=True)
                    c2.button("🗑️", key=f"dl_{l['id']}", on_click=del_item, args=("lessons", l["id"]))

    with st.container(key="card_skills"):
        st.subheader("✅ Skills checklist")
        st.caption("Tap to update as you go. Your practical test includes one reversing manoeuvre and maybe an emergency stop.")
        sk = store.get("skills", {})
        nailed = [x for x in SKILLS if sk.get(x) == LEVELS[2]]
        going = [x for x in SKILLS if sk.get(x) == LEVELS[1]]
        st.markdown(bar_html(len(nailed) / len(SKILLS)) +
                    "".join(f"<span class='chip'>✨ {esc(x)}</span>" for x in nailed) +
                    "".join(f"<span class='chip' style='opacity:.7'>🔄 {esc(x)}</span>" for x in going),
                    unsafe_allow_html=True)
        with st.expander("Update my skills"):
            for skill in SKILLS:
                st.segmented_control(skill, LEVELS, default=sk.get(skill, LEVELS[0]), key=f"sk_{skill}",
                                     on_change=set_skill, args=(skill,))

    with st.container(key="card_quiz"):
        st.subheader("🧠 Theory quiz")
        st.caption(f"10 random questions from {len(THEORY)}. The real test needs 43/50 (86%). "
                   f"Your best: {store.get('best_quiz', 0)}/10")
        q = st.session_state.get("quiz")
        if not q:
            st.button("Start a quiz ✨", type="primary", on_click=new_quiz)
        elif q["i"] >= len(q["qs"]):
            pct = q["score"] * 10
            msg = ("SLAY. Theory test who? 👑" if pct >= 90 else "So close to the pass mark — go again! 💪" if pct >= 70
                   else "Not your day, bestie. Practice makes perfect 📚")
            st.markdown(f"<div class='tip'><b>You scored {q['score']}/10 ({pct}%)</b><br>{msg}</div>", unsafe_allow_html=True)
            st.button("Go again 🔁", type="primary", on_click=new_quiz)
        else:
            qi = q["qs"][q["i"]]
            text, opts, correct, why = THEORY[qi]
            st.markdown(f"**Question {q['i'] + 1} of 10**  ·  score {q['score']}")
            st.markdown(f"#### {text}")
            st.radio("Answer", opts, index=None, key=f"qa_{q['i']}", label_visibility="collapsed",
                     disabled=q["answered"] is not None)
            if q["answered"] is None:
                st.button("Check answer", on_click=answer_quiz, type="primary")
            else:
                if q["answered"] == correct:
                    st.markdown(f"<div class='tip'>✅ <b>Correct!</b> {why}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='tip gold'>❌ <b>The answer is: {opts[correct]}</b><br>{why}</div>",
                                unsafe_allow_html=True)
                st.button("Next question →", on_click=next_q, type="primary")

    with st.container(key="card_showme"):
        st.subheader("🔧 'Show me, tell me'")
        st.caption("On the day you get one 'tell me' question before driving and one 'show me' question on the move. "
                   "A wrong answer is just one minor fault.")
        which = st.segmented_control("Type", ["Tell me", "Show me"], default="Tell me", key="smtm_type",
                                     label_visibility="collapsed") or "Tell me"
        deck = TELL_ME if which == "Tell me" else SHOW_ME
        if "smtm_i" not in st.session_state or st.session_state.get("smtm_deck") != which:
            st.session_state.smtm_i, st.session_state.smtm_deck = random.randrange(len(deck)), which
        qtext, ans = deck[st.session_state.smtm_i % len(deck)]
        st.markdown(f"<div class='tip lilac'><b>{esc(qtext)}</b></div>", unsafe_allow_html=True)
        with st.expander("Reveal the answer 👀"):
            st.markdown(ans)
        st.button("Another one 🔀", on_click=lambda: st.session_state.update(smtm_i=random.randrange(len(deck))))
        st.caption("Questions based on DVSA guidance on GOV.UK (Open Government Licence).")

    with st.container(key="card_stopping"):
        st.subheader("🛑 Stopping distances (dry road)")
        df = pd.DataFrame([{"Speed": f"{s} mph", "Thinking": t, "Braking": b, "Total (m)": t + b} for s, t, b in STOPPING])
        st.dataframe(df, hide_index=True, width="stretch")
        st.caption("Double them in the wet, and allow up to ten times on ice. From the Highway Code.")


# ---------------------------------------------------------------------------
# STUDY
# ---------------------------------------------------------------------------
TIMER_HTML = """
<div id="wrap">
  <div id="mode">FOCUS</div>
  <svg viewBox="0 0 200 200" width="190" height="190">
    <circle cx="100" cy="100" r="86" stroke="__track__" stroke-width="14" fill="none"/>
    <circle id="ring" cx="100" cy="100" r="86" stroke="url(#g)" stroke-width="14" fill="none"
            stroke-linecap="round" transform="rotate(-90 100 100)" stroke-dasharray="540.35" stroke-dashoffset="0"/>
    <defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#d98ca8"/><stop offset="1" stop-color="#b9a3e3"/></linearGradient></defs>
    <text id="time" x="100" y="112" text-anchor="middle">25:00</text>
  </svg>
  <div class="row">
    <button data-m="25">25 / 5</button><button data-m="45">45 / 10</button><button data-m="15">15 / 3</button>
  </div>
  <div class="row"><button id="go" class="main">Start ✨</button><button id="reset">Reset</button></div>
  <div id="done">Sessions done: <b id="count">0</b></div>
</div>
<style>
  body {margin:0; font-family: 'DM Sans', system-ui, sans-serif; color: __text__; background: transparent;}
  #wrap {display:flex; flex-direction:column; align-items:center; gap:8px;}
  #mode {letter-spacing:.2em; font-weight:700; font-size:.8rem; color:__heading__;}
  #time {font: 700 42px Georgia, serif; fill: __text__;}
  .row {display:flex; gap:8px; flex-wrap:wrap; justify-content:center;}
  button {border:1px solid __border__; background:__card__; color:__text__; border-radius:999px; padding:7px 14px;
          font: 600 14px system-ui, sans-serif; cursor:pointer;}
  button.main {background: linear-gradient(135deg,#d98ca8,#b9a3e3); color:#fff; border:none; padding:9px 22px;}
  #done {font-size:.85rem; opacity:.75;}
</style>
<script>
  const C = 540.35; let focusMin = 25, breakMin = 5, isFocus = true, total = 25*60, left = total, timer = null, count = 0;
  const $ = id => document.getElementById(id);
  function draw(){ const m = Math.floor(left/60), s = left%60; $('time').textContent = `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
    $('ring').setAttribute('stroke-dashoffset', C*(1-left/total)); $('mode').textContent = isFocus ? 'FOCUS' : 'BREAK ☕'; }
  function chime(){ try { const a = new (window.AudioContext||window.webkitAudioContext)();
    [660,880,990].forEach((f,i)=>{ const o=a.createOscillator(), g=a.createGain(); o.frequency.value=f; o.connect(g); g.connect(a.destination);
      g.gain.setValueAtTime(.0001,a.currentTime+i*.25); g.gain.exponentialRampToValueAtTime(.3,a.currentTime+i*.25+.02);
      g.gain.exponentialRampToValueAtTime(.0001,a.currentTime+i*.25+.4); o.start(a.currentTime+i*.25); o.stop(a.currentTime+i*.25+.45); }); } catch(e){} }
  function tick(){ left--; if (left <= 0){ chime(); if (isFocus){ count++; $('count').textContent = count; }
      isFocus = !isFocus; total = (isFocus ? focusMin : breakMin)*60; left = total; } draw(); }
  $('go').onclick = () => { if (timer){ clearInterval(timer); timer=null; $('go').textContent='Start ✨'; }
                            else { timer = setInterval(tick, 1000); $('go').textContent='Pause'; } };
  $('reset').onclick = () => { clearInterval(timer); timer=null; isFocus=true; total=focusMin*60; left=total; $('go').textContent='Start ✨'; draw(); };
  document.querySelectorAll('button[data-m]').forEach(b => b.onclick = () => {
    focusMin = +b.dataset.m; breakMin = focusMin===45 ? 10 : (focusMin===15 ? 3 : 5); $('reset').onclick(); });
  draw();
</script>
"""

DEFAULT_SUBJECTS = ["Maths", "English", "Biology", "Psychology"]


def add_exam():
    s = st.session_state
    if s.e_subject.strip() and s.e_date:
        S().setdefault("exams", []).append({"id": uuid.uuid4().hex[:8], "subject": s.e_subject.strip(),
                                            "paper": (s.e_paper or "").strip(), "date": s.e_date.isoformat()})


def log_session():
    s = st.session_state
    S().setdefault("sessions", []).append({"id": uuid.uuid4().hex[:8], "date": dt.datetime.now(TZ).date().isoformat(),
                                           "subject": s.s_subject, "mins": int(s.s_mins)})
    s.flash = f"+{int(s.s_mins)} mins of {s.s_subject}. Big brain energy 🧠✨"


def add_todo():
    t = (st.session_state.t_text or "").strip()
    if t:
        S().setdefault("todos", []).append({"id": uuid.uuid4().hex[:8], "text": t, "done": False})
    st.session_state.t_text = ""


def toggle_todo(iid: str):
    for t in S().get("todos", []):
        if t["id"] == iid:
            t["done"] = st.session_state[f"td_{iid}"]


def save_subjects():
    raw = st.session_state.subj_input
    S()["subjects"] = [x.strip() for x in raw.split(",") if x.strip()] or DEFAULT_SUBJECTS


def study_page():
    store = S()
    subjects = store.get("subjects") or DEFAULT_SUBJECTS
    exams = sorted([e for e in store.get("exams", []) if days_until(e["date"]) >= 0], key=lambda e: e["date"])
    sessions = store.get("sessions", [])
    today = dt.datetime.now(TZ).date()
    week_start = today - dt.timedelta(days=today.weekday())
    week_mins = sum(x["mins"] for x in sessions if dt.date.fromisoformat(x["date"]) >= week_start)

    if exams:
        e = exams[0]
        d = days_until(e["date"])
        st.markdown(f"<div class='hero'><div class='label'>next exam · {esc(e['subject'])} {esc(e['paper'])}</div>"
                    f"<div class='big'>{d} day{'s' if d != 1 else ''}</div>"
                    f"<div class='sub'>{week_mins // 60}h {week_mins % 60}m studied this week. Locked in 🔒</div></div>",
                    unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='hero'><div class='label'>study era</div><div class='big'>{week_mins // 60}h {week_mins % 60}m</div>"
                    "<div class='sub'>studied this week. Add your exams below for countdowns ✨</div></div>",
                    unsafe_allow_html=True)
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))

    with st.container(key="card_timer"):
        st.subheader("⏳ Focus timer")
        p = PALETTES[theme_mode()]
        html = TIMER_HTML
        for k in ("track", "text", "heading", "border", "card"):
            html = html.replace(f"__{k}__", p[k])
        if hasattr(st, "iframe"):
            st.iframe(html, height=340)
        else:
            components.html(html, height=340)
        st.caption("Phone face down, timer on. When a session ends, log it below 👇")
        with st.form("session", clear_on_submit=False):
            c1, c2 = st.columns([2, 1])
            c1.selectbox("Subject", subjects, key="s_subject")
            c2.number_input("Minutes", 5, 240, 25, step=5, key="s_mins")
            st.form_submit_button("Log study session", type="primary", on_click=log_session, width="stretch")

    if sessions:
        with st.container(key="card_tracker"):
            st.subheader("📊 This week")
            df = pd.DataFrame(sessions)
            df["date"] = pd.to_datetime(df["date"])
            wk = df[df["date"].dt.date >= week_start].groupby("subject", as_index=False)["mins"].sum()
            days_studied = sorted({dt.date.fromisoformat(x["date"]) for x in sessions}, reverse=True)
            streak, d = 0, today
            while d in days_studied:
                streak += 1
                d -= dt.timedelta(days=1)
            st.markdown(stats_html([
                ("This week", f"{week_mins // 60}h {week_mins % 60}m", ""),
                ("Streak", f"{streak} 🔥", "days in a row"),
                ("Sessions", len(sessions), "all time"),
                ("Top subject", esc(wk.sort_values("mins").iloc[-1]["subject"]) if not wk.empty else "–", "this week"),
            ]), unsafe_allow_html=True)
            if not wk.empty:
                st.altair_chart(
                    alt.Chart(wk).mark_bar(cornerRadiusEnd=8, height=22).encode(
                        alt.Y("subject:N", title=None, sort="-x"),
                        alt.X("mins:Q", title="Minutes"),
                        alt.Color("subject:N", legend=None,
                                  scale=alt.Scale(range=["#d98ca8", "#b9a3e3", "#c9a27e", "#e8b4c8", "#9f8ee0", "#e3c6a8"])),
                        tooltip=["subject:N", "mins:Q"],
                    ).properties(height=max(120, 40 * len(wk))), width="stretch")

    with st.container(key="card_exams"):
        st.subheader("📅 Exam countdown")
        if exams:
            st.markdown("".join(
                f"<div class='count'><div><b>{esc(e['subject'])}</b> <span class='muted'>{esc(e['paper'])}</span><br>"
                f"<span class='muted'>{dt.date.fromisoformat(e['date']).strftime('%a %d %b %Y')}</span></div>"
                f"<div class='n'>{days_until(e['date'])}d</div></div>" for e in exams), unsafe_allow_html=True)
        with st.form("exam", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.3, 1, 1.2])
            c1.text_input("Subject", key="e_subject", placeholder="e.g. Biology")
            c2.text_input("Paper", key="e_paper", placeholder="Paper 1")
            c3.date_input("Date", value=None, key="e_date", format="DD/MM/YYYY")
            st.form_submit_button("Add exam", on_click=add_exam, width="stretch")
        if exams:
            with st.expander("Remove an exam"):
                for e in exams:
                    st.button(f"🗑️ {e['subject']} {e['paper']} · {e['date']}", key=f"de_{e['id']}",
                              on_click=del_item, args=("exams", e["id"]))

    with st.container(key="card_todo"):
        st.subheader("📝 To-do")
        todos = store.get("todos", [])
        for t in todos:
            st.checkbox(t["text"], value=t["done"], key=f"td_{t['id']}", on_change=toggle_todo, args=(t["id"],))
        c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
        c1.text_input("New task", key="t_text", placeholder="e.g. flashcards for bio ch.4", label_visibility="collapsed")
        c2.button("Add", on_click=add_todo, width="stretch")
        if any(t["done"] for t in todos):
            st.button("Clear done ✔️", on_click=lambda: S().update(todos=[t for t in S().get("todos", []) if not t["done"]]))

    with st.expander("⚙️ My subjects"):
        st.text_input("Subjects (comma separated)", value=", ".join(subjects), key="subj_input", on_change=save_subjects)


# ---------------------------------------------------------------------------
# STYLE: weather-powered outfit advice
# ---------------------------------------------------------------------------
WMO = {0: ("☀️", "Clear"), 1: ("🌤️", "Mostly sunny"), 2: ("⛅", "Partly cloudy"), 3: ("☁️", "Grey"),
       45: ("🌫️", "Foggy"), 48: ("🌫️", "Freezing fog"), 51: ("🌦️", "Drizzle"), 53: ("🌦️", "Drizzle"),
       55: ("🌧️", "Heavy drizzle"), 56: ("🌧️", "Freezing drizzle"), 57: ("🌧️", "Freezing drizzle"),
       61: ("🌦️", "Light rain"), 63: ("🌧️", "Rain"), 65: ("🌧️", "Heavy rain"), 66: ("🌧️", "Freezing rain"),
       67: ("🌧️", "Freezing rain"), 71: ("🌨️", "Light snow"), 73: ("🌨️", "Snow"), 75: ("❄️", "Heavy snow"),
       77: ("🌨️", "Snow"), 80: ("🌦️", "Showers"), 81: ("🌧️", "Showers"), 82: ("⛈️", "Heavy showers"),
       85: ("🌨️", "Snow showers"), 86: ("❄️", "Snow showers"), 95: ("⛈️", "Thunder"), 96: ("⛈️", "Thunder"), 99: ("⛈️", "Thunder")}

AFFIRMATIONS = [
    "You're doing better than you think ✨", "Main character energy only today 💅", "Small steps still count 🌸",
    "Your future self is so proud of you 🫶", "Hydrate, revise, slay. In that order 💧", "Be the energy you want to attract ✨",
    "Progress, not perfection 🌷", "Plot twist: you've got this 💖", "Soft life, strong mind 🕊️",
    "Confidence is the best accessory 👑", "Rest is productive too 🛌", "You're literally that girl ✨",
]


@st.cache_data(ttl=86400, show_spinner=False)
def geocode(q: str) -> list[dict]:
    r = requests.get(GEOCODE_URL, params={"name": q, "count": 6, "language": "en", "format": "json"}, timeout=15)
    r.raise_for_status()
    return r.json().get("results") or []


@st.cache_data(ttl=900, show_spinner=False)
def forecast(lat: float, lon: float) -> dict:
    r = requests.get(FORECAST_URL, params={
        "latitude": lat, "longitude": lon, "timezone": "Europe/London", "wind_speed_unit": "mph", "forecast_days": 6,
        "current": "temperature_2m,apparent_temperature,weather_code,relative_humidity_2m,wind_speed_10m,is_day",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,"
                 "precipitation_probability_max,precipitation_sum,wind_speed_10m_max,uv_index_max",
        "hourly": "relative_humidity_2m",
    }, timeout=20)
    r.raise_for_status()
    return r.json()


def outfit(feels_hi: float, feels_lo: float, rain_pct: float, rain_mm: float, wind: float, humidity: float, uv: float, code: int):
    """Return (outfit, extras, hair, skin, meme)."""
    t = (feels_hi + feels_lo) / 2 if feels_hi is not None else 10
    wet = rain_pct >= 50 or rain_mm >= 1
    snow = code in (71, 73, 75, 77, 85, 86)
    if t <= 2:
        fit, meme = "Puffer coat, chunky knit, thermals under jeans, scarf, gloves and a beanie", "It's giving arctic explorer 🥶"
    elif t <= 7:
        fit, meme = "Long wool coat or puffer, jumper, jeans or cargos, ankle boots", "Cosy girl era, activated 🧣"
    elif t <= 12:
        fit, meme = "Trench or leather jacket, knit or hoodie, straight-leg jeans, trainers or boots", "Layering queen behaviour 🧥"
    elif t <= 17:
        fit, meme = "Denim or bomber jacket over a tee or baby tee, jeans or a midi skirt, trainers", "Transitional weather, iconic fits 💁‍♀️"
    elif t <= 22:
        fit, meme = "Tee or cami, jeans or a midi skirt, light cardi for later", "Main character weather ☀️"
    else:
        fit, meme = "Sundress, shorts or linen trousers, sandals, sunnies", "Hot girl summer, literally 🔥"
    extras = []
    if snow:
        extras.append("❄️ Snow! Grippy boots, not your cute ones")
        meme = "Snow day = no plans, just vibes ☃️"
    elif wet:
        extras.append("☔ Umbrella and waterproof shoes. Suede stays home")
        meme = "The weather said 'cancel your plans' 🙃" if rain_pct >= 80 else meme
    if wind >= 22:
        extras.append(f"💨 Windy ({wind:.0f} mph): skip the mini skirt and the umbrella might flip")
    if uv >= 5:
        extras.append("🕶️ High UV: sunnies and SPF")
    if humidity >= 85 and (wet or t >= 15):
        hair = "Frizz alert 🚨 Sleek bun, claw clip or a braid. Anti-frizz serum is your bestie"
    elif wind >= 20:
        hair = "Wind will wreck a blow-out. Half-up, low bun or a cute scarf"
    elif wet:
        hair = "Rain = curls drop. Go for a slick back or a claw clip"
    else:
        hair = "Hair is safe to be OUT today ✨ Curls will hold"
    if t <= 7:
        skin = "Cold air dries skin, so go rich moisturiser and lip balm. Dewy base > matte"
    elif t >= 22 or uv >= 5:
        skin = "SPF 30+ (non-negotiable), light base and setting spray so nothing melts"
    else:
        skin = "Light moisturiser plus SPF. Easy glow day 🌸"
    return fit, extras, hair, skin, meme


def set_place(p: dict):
    S()["place"] = p


def style_page():
    store = S()
    place = store.get("place")
    today = dt.datetime.now(TZ).date()
    st.markdown(f"<div class='tip lilac'><b>Today's affirmation:</b> {AFFIRMATIONS[today.toordinal() % len(AFFIRMATIONS)]}</div>",
                unsafe_allow_html=True)

    with st.expander("📍 Choose your town" if not place else f"📍 {place['name']} · change", expanded=not place):
        q = st.text_input("Town", key="place_q", placeholder="e.g. Stafford")
        if q.strip():
            try:
                res = geocode(q.strip())
            except Exception:
                res = []
                st.error("Couldn't search right now, try again in a sec.")
            for i, r in enumerate(res):
                label = ", ".join(x for x in [r.get("name"), r.get("admin2") or r.get("admin1"), r.get("country_code")] if x)
                st.button(f"Use {label}", key=f"pl_{i}", on_click=set_place,
                          args=({"name": label, "lat": r["latitude"], "lon": r["longitude"]},))
    if not place:
        st.info("Pick your town and I'll tell you what to wear every day 💅")
        return

    try:
        data = forecast(place["lat"], place["lon"])
    except Exception as e:
        st.error("The weather service is having a moment. Try again shortly.")
        st.caption(str(e))
        return
    cur, daily = data["current"], pd.DataFrame(data["daily"])
    daily["time"] = pd.to_datetime(daily["time"])
    hum = pd.DataFrame(data["hourly"])
    hum["time"] = pd.to_datetime(hum["time"])
    hum_day = hum.groupby(hum["time"].dt.date)["relative_humidity_2m"].mean()
    d0 = daily.iloc[0]
    icon, desc = WMO.get(int(cur["weather_code"]), ("🌡️", ""))
    fit, extras, hair, skin, meme = outfit(d0["apparent_temperature_max"], d0["apparent_temperature_min"],
                                           d0["precipitation_probability_max"] or 0, d0["precipitation_sum"] or 0,
                                           d0["wind_speed_10m_max"], hum_day.get(today, cur["relative_humidity_2m"]),
                                           d0["uv_index_max"] or 0, int(d0["weather_code"]))

    st.markdown(
        f"<div class='hero'><div class='label'>{esc(place['name'].split(',')[0])} · {desc.lower()}</div>"
        f"<div class='big'>{icon} {round(cur['temperature_2m']) + 0}°</div>"
        f"<div class='sub'>Feels like {round(cur['apparent_temperature']) + 0}° · high {round(d0['temperature_2m_max']) + 0}° "
        f"· low {round(d0['temperature_2m_min']) + 0}° · rain {(d0['precipitation_probability_max'] or 0):.0f}%</div></div>",
        unsafe_allow_html=True)

    with st.container(key="card_fit"):
        st.subheader("👗 Today's fit check")
        st.markdown(f"<div class='fit'><div class='meme'>“{meme}”</div><p style='margin:.5rem 0 0 0'><b>Wear:</b> {fit}</p></div>",
                    unsafe_allow_html=True)
        for e in extras:
            st.markdown(f"<div class='tip gold'>{e}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='tip'>💇‍♀️ <b>Hair forecast:</b> {hair}</div>"
                    f"<div class='tip lilac'>💄 <b>Skin & make-up:</b> {skin}</div>", unsafe_allow_html=True)

    with st.container(key="card_week"):
        st.subheader("🗓️ Fit forecast")
        rows = []
        for _, r in daily.iloc[1:].iterrows():
            f2, ex2, _, _, m2 = outfit(r["apparent_temperature_max"], r["apparent_temperature_min"],
                                       r["precipitation_probability_max"] or 0, r["precipitation_sum"] or 0,
                                       r["wind_speed_10m_max"], hum_day.get(r["time"].date(), 70), r["uv_index_max"] or 0,
                                       int(r["weather_code"]))
            short = f2.split(",")[0]
            umbrella = " ☔" if (r["precipitation_probability_max"] or 0) >= 50 else ""
            rows.append(f"<div class='fitrow'><div class='d'>{r['time'].strftime('%a %d')}</div>"
                        f"<div class='i'>{WMO.get(int(r['weather_code']), ('🌡️', ''))[0]}</div>"
                        f"<div><b>{round(r['temperature_2m_max']) + 0}°</b></div><div>{short}{umbrella}</div></div>")
        st.markdown("".join(rows), unsafe_allow_html=True)
        st.caption("Weather by Open-Meteo. Advice is 100% vibes-based 💅")


def restore_backup():
    f = st.session_state.get("restore_file")
    if not f:
        return
    try:
        data = json.loads(f.getvalue().decode("utf-8"))
        if isinstance(data, dict):
            st.session_state.store = data
            st.session_state.flash = "Backup restored ✅"
    except Exception:
        st.session_state.flash = "Hmm, that file doesn't look like a backup from this app."


def backup_box():
    with st.expander("💾 Backup"):
        st.caption("Everything is saved on this phone. Download a backup now and then, just in case.")
        st.download_button("⬇️ Download backup", json.dumps(S(), indent=2), file_name=f"{NAME.lower()}-hq-backup.json",
                           mime="application/json")
        st.file_uploader("Restore from a backup file", type=["json"], key="restore_file", on_change=restore_backup)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
apply_theme()
DRIVE = st.Page(drive_page, title="Drive", icon="🚗", url_path="drive", default=True)
STUDY = st.Page(study_page, title="Study", icon="📚", url_path="study")
STYLE = st.Page(style_page, title="Style", icon="👗", url_path="style")
nav = st.navigation([DRIVE, STUDY, STYLE], position="hidden")
pin_gate()
load_store()

st.markdown(f"<div class='serif' style='font-size:1.2rem;font-weight:700;margin-bottom:4px'>✨ {APP_TITLE}</div>",
            unsafe_allow_html=True)
with st.container(horizontal=True, gap="small", key="navbar"):
    for page in (DRIVE, STUDY, STYLE):
        state = "on" if page.url_path == nav.url_path else "off"
        with st.container(key=f"navlink_{state}_{page.url_path or 'home'}", width="content"):
            st.page_link(page, label=page.title, icon=page.icon, width="content")

nav.run()
backup_box()
st.markdown(f"<div class='footer'>Made with 💖 for {NAME} by {GIFT_FROM} · Happy Christmas 🎄</div>", unsafe_allow_html=True)
persist()
