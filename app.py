import streamlit as st
from phi.agent import Agent
from phi.model.groq import Groq
import yfinance as yf
from fpdf import FPDF
from dotenv import load_dotenv
import os

# ================= ENV =================
load_dotenv()

# ================= CONFIG =================
st.set_page_config(
    page_title="AI Advisor Pro",
    layout="wide",
    page_icon="🤖"
)

# ================= DARK MODE =================
st.markdown("""
<style>
body {
    background-color: #0e1117;
    color: white;
}
.chat-bubble-user {
    background-color: #1f77b4;
    padding: 12px;
    border-radius: 12px;
    margin-bottom: 10px;
    color: white;
}
.chat-bubble-ai {
    background-color: #2c2f36;
    padding: 12px;
    border-radius: 12px;
    margin-bottom: 10px;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ================= HEADER =================
st.title("🤖 AI Advisor Pro")
st.caption("💰 Finance + ⚖️ Legal AI Assistant")

# ================= MODE SELECT =================
domain = st.selectbox(
    "🎯 Select Mode",
    ["Auto", "Finance", "Legal", "General"]
)

# ================= MODEL =================
model = Groq(
    id="llama-3.1-8b-instant",
    api_key=os.getenv("GROQ_API_KEY")
)

# ================= AGENTS =================
planner = Agent(model=model)

finance_agent = Agent(
    model=model,
    tools=[],
    instructions=[
        "Act as a financial advisor",
        "Use headings: Summary, Pros, Cons, Risks, Outlook",
        "Be concise and professional"
    ],
    markdown=True
)

legal_agent = Agent(
    model=model,
    tools=[],
    instructions=[
        "Act as legal assistant",
        "Explain simply",
        "Add disclaimer: Not legal advice",
        "Use structured format"
    ],
    markdown=True
)

# ================= MEMORY =================
if "messages" not in st.session_state:
    st.session_state.messages = []

# ================= STOCK DETECTION =================
def detect_stock(query):
    stocks = {
        "tesla": "TSLA",
        "apple": "AAPL",
        "amazon": "AMZN",
        "google": "GOOGL",
        "microsoft": "MSFT"
    }
    for k in stocks:
        if k in query.lower():
            return stocks[k]
    return None

# ================= PDF =================
def generate_pdf(content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    for line in content.split("\n"):
        pdf.multi_cell(0, 8, line)

    file = "full_chat_report.pdf"
    pdf.output(file)
    return file

# ================= FORMAT CHAT =================
def format_chat_history(messages):
    chat_text = ""

    for role, msg in messages:
        if role == "user":
            chat_text += f"User: {msg}\n\n"
        else:
            chat_text += f"AI: {msg}\n\n"

    return chat_text

# ================= CHAT =================
st.subheader("💬 Chat")

user_input = st.chat_input("Ask anything...")

if user_input:

    st.session_state.messages.append(("user", user_input))

    # ================= DOMAIN LOGIC =================
    if domain == "Auto":
        if "law" in user_input.lower():
            domain_selected = "Legal"
        elif any(word in user_input.lower() for word in ["stock", "price", "tesla", "apple", "amazon"]):
            domain_selected = "Finance"
        else:
            domain_selected = "General"
    else:
        domain_selected = domain

    # ================= FINANCE =================
    if domain_selected == "Finance":

        symbol = detect_stock(user_input)

        if symbol:
            stock = yf.Ticker(symbol)
            data = stock.history(period="1mo")

            st.subheader(f"📊 {symbol} Stock Chart")
            st.line_chart(data["Close"])

            price = data["Close"].iloc[-1]

            query = f"""
            Current price of {symbol} is ${price:.2f}

            Provide:
            - Summary
            - Pros & Cons
            - Risks
            - Future outlook
            """
        else:
            query = user_input

        result = finance_agent.run(query)

    # ================= LEGAL =================
    elif domain_selected == "Legal":
        result = legal_agent.run(user_input)

    # ================= GENERAL =================
    else:
        result = planner.run(user_input)

    # ================= CLEAN OUTPUT =================
    clean = result.content if hasattr(result, "content") else str(result)

    st.session_state.messages.append(("ai", clean))

# ================= DISPLAY CHAT =================
for role, msg in st.session_state.messages:

    if role == "user":
        st.markdown(f'<div class="chat-bubble-user">👤 {msg}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="chat-bubble-ai">🤖 {msg}</div>', unsafe_allow_html=True)

# ================= DOWNLOAD FULL CHAT =================
if st.session_state.messages:
    st.markdown("### 📥 Export Chat")

    if st.button("📄 Download Full Chat"):
        full_chat = format_chat_history(st.session_state.messages)
        file = generate_pdf(full_chat)

        with open(file, "rb") as f:
            st.download_button(
                "⬇️ Download PDF",
                f,
                file_name="full_chat_report.pdf"
            )