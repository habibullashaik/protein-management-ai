import streamlit as st
import os
import re
from dotenv import load_dotenv
from google import genai

# ----------------------------
# Load Environment
# ----------------------------
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    st.error("Gemini API key not found.")
    st.stop()

client = genai.Client(api_key=API_KEY)

# ----------------------------
# Streamlit UI
# ----------------------------
st.set_page_config(page_title="Protein Management AI", page_icon="🥩")
st.title("🥩 Protein Management AI")
st.caption("Domain-Specific Fitness Assistant (Hackathon Edition)")

# ----------------------------
# Session State
# ----------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# ----------------------------
# Helpers
# ----------------------------
def extract_weight(text):
    m = re.search(r"(\d+)\s*kg", text.lower())
    return float(m.group(1)) if m else None

def detect_diet(text):
    t = text.lower()
    if "non" in t and "veg" in t:
        return "nonveg"
    if "vegetarian" in t or "veg" in t:
        return "veg"
    return "unknown"

def detect_budget(text):
    t = text.lower()
    if "poor" in t or "low budget" in t:
        return "low"
    if "middle class" in t:
        return "middle"
    if "rich" in t or "premium" in t:
        return "high"
    return "general"

def is_protein_intake_question(text):
    keywords = ["protein intake", "how much protein", "protein per day"]
    return any(k in text.lower() for k in keywords)

def is_domain_related(text):
    keywords = ["protein", "gym", "fitness", "muscle", "diet", "workout"]
    return any(k in text.lower() for k in keywords)

# ----------------------------
# Fixed Templates (NO FORMAT DRIFT)
# ----------------------------
VEG_TEMPLATE = """Good vegetarian protein sources for gym users include:

Dairy products like milk, curd, paneer, and Greek yogurt
Eggs (for those who consume them)
Plant sources such as lentils, chickpeas, tofu, and soy products
"""

NON_VEG_TEMPLATE = """Good non-vegetarian protein sources for gym users include:

Chicken breast and lean meat
Eggs and fish
Seafood such as tuna and salmon
"""

LOW_BUDGET = """Budget-friendly protein options for gym users include:

Eggs and boiled egg whites
Lentils, chickpeas, and beans
Milk and curd
"""

MIDDLE_CLASS = """Balanced protein options for gym users include:

Eggs, milk, curd, and paneer
Lentils and soy products
Occasional whey protein if affordable
"""

HIGH_BUDGET = """Premium protein options for gym users include:

Chicken breast and fish
Whey protein and Greek yogurt
High-quality dairy and soy products
"""

GENERAL_INTAKE = """Recommended daily protein intake for gym users:

1.6–2.0 grams of protein per kg of body weight
Supports muscle growth and recovery
Best taken from natural food sources
"""

def protein_by_weight(weight):
    grams = round(weight * 1.8)
    return f"""Your recommended daily protein intake:

Approximately {grams} grams per day
Based on 1.8 g of protein per kg body weight
Suitable for regular gym training
"""

# ----------------------------
# Show Chat History
# ----------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# ----------------------------
# User Input
# ----------------------------
user_input = st.chat_input("Ask about protein, gym, or fitness")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    answer = ""

    # ❌ Out of domain
    if not is_domain_related(user_input):
        answer = (
            "I'm sorry, I don’t have information related to that topic.\n"
            "I am designed to assist only with protein management for gym and fitness."
        )

    else:
        # 🔢 Protein intake
        if is_protein_intake_question(user_input):
            w = extract_weight(user_input)
            answer = protein_by_weight(w) if w else GENERAL_INTAKE

        # 🥗 Veg / Non-veg
        elif "protein sources" in user_input.lower():
            diet = detect_diet(user_input)
            if diet == "veg":
                answer = VEG_TEMPLATE
            elif diet == "nonveg":
                answer = NON_VEG_TEMPLATE

        # 💰 Budget logic
        if not answer:
            budget = detect_budget(user_input)
            if budget == "low":
                answer = LOW_BUDGET
            elif budget == "middle":
                answer = MIDDLE_CLASS
            elif budget == "high":
                answer = HIGH_BUDGET

        # 🤖 Gemini fallback (still domain-locked)
        if not answer:
            prompt = f"""
You are a domain-restricted AI for protein management and gym fitness.
Answer briefly and clearly (max 3 lines).

Question:
{user_input}
"""
            try:
                res = client.models.generate_content(
                    model = "gemini-3-flash-preview",
                    contents=prompt,
                    config={"max_output_tokens": 700, "temperature": 0.2}
                )
                answer = res.text
            except Exception as e:
                answer = f"Error: {e}"

    with st.chat_message("assistant"):
        st.write(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
