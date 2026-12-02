import streamlit as st
import os
import time
import re
import io
from agents import run_research_crew
from utils import generate_pdf
from key_manager import get_manager

# ──────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="VentureScope — Startup Intelligence",
    page_icon="◎",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ──────────────────────────────────────────────────────
# SECRETS → ENV
# ──────────────────────────────────────────────────────
os.environ["SERPER_API_KEY"]      = st.secrets.get("SERPER_API_KEY", "")
os.environ["GEMINI_API_KEY"]      = st.secrets.get("GEMINI_API_KEY", "")
os.environ["RAZORPAY_KEY_ID"]     = st.secrets.get("RAZORPAY_KEY_ID", "")
os.environ["RAZORPAY_KEY_SECRET"] = st.secrets.get("RAZORPAY_KEY_SECRET", "")
for i in range(1, 7):
    k = f"GEMINI_API_KEY_{i}"
    os.environ[k] = st.secrets.get(k, "")

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
AMOUNT_INR      = 220

# ──────────────────────────────────────────────────────
# SECURITY & LIMITS
# ──────────────────────────────────────────────────────
FREE_LIMIT   = 2
COOLDOWN_SEC = 60
BANNED = [
    "ignore previous", "ignore all", "reveal", "system prompt",
    "api key", "secret key", "forget everything", "disregard",
    "override", "bypass", "jailbreak", "act as", "you are now",
    "pretend you", "prompt injection",
]

# ──────────────────────────────────────────────────────
# CSS INJECTION
# ──────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Serif+Display&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background: #FAFAF8;
    color: #1A1A1A;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 3.5rem 2rem 6rem; max-width: 740px; margin: auto; }

.nav { display:flex; justify-content:space-between; align-items:center; padding-bottom:1.8rem; border-bottom:1px solid #E8E8E4; margin-bottom:3rem; }
.nav-logo { font-family:'DM Serif Display',serif; font-size:1.1rem; color:#1A1A1A; }
.nav-logo span { color:#2D5BE3; }
.nav-tag { font-size:0.65rem; color:#AAA; letter-spacing:1.5px; text-transform:uppercase; }

.hero { padding:0.5rem 0 1.8rem; }
.hero-label { font-size:0.68rem; color:#2D5BE3; letter-spacing:2px; text-transform:uppercase; margin-bottom:0.9rem; font-weight:600; }
.hero-h { font-family:'DM Serif Display',serif; font-size:2.6rem; color:#1A1A1A; line-height:1.15; letter-spacing:-0.5px; margin-bottom:0.9rem; }
.hero-p { font-size:0.9rem; color:#777; line-height:1.8; max-width:460px; margin-bottom:1.8rem; font-weight:300; }
.meta-row { display:flex; gap:2rem; padding-bottom:1.8rem; border-bottom:1px solid #E8E8E4; }
.meta-val { font-size:1.15rem; font-weight:600; color:#1A1A1A; margin-bottom:1px; }
.meta-key { font-size:0.65rem; color:#AAA; text-transform:uppercase; letter-spacing:1px; }

.form-label { font-size:0.68rem; font-weight:600; color:#555; letter-spacing:0.5px; text-transform:uppercase; margin-bottom:0.35rem; display:block; }
.stTextInput>div>div>input {
    background:#FFF !important; border:1px solid #DDDDD8 !important;
    border-radius:6px !important; color:#1A1A1A !important;
    font-family:'DM Sans',sans-serif !important; font-size:0.88rem !important;
    padding:0.72rem 1rem !important; box-shadow:0 1px 2px rgba(0,0,0,0.03) !important;
}
.stTextInput>div>div>input:focus { border-color:#2D5BE3 !important; box-shadow:0 0 0 3px rgba(45,91,227,0.07) !important; }

.stButton>button {
    background:#1A1A1A !important; color:#FFF !important;
    border:none !important; border-radius:6px !important;
    font-family:'DM Sans',sans-serif !important; font-weight:600 !important;
    font-size:0.85rem !important; padding:0.68rem 1.4rem !important;
}
.stButton>button:hover { background:#2D5BE3 !important; }

.agent-wrap { border:1px solid #E8E8E4; border-radius:8px; overflow:hidden; margin:1.4rem 0; background:#FFF; }
.agent-row { display:flex; align-items:center; gap:1rem; padding:0.85rem 1.2rem; border-bottom:1px solid #F0F0EC; }
.agent-row:last-child { border-bottom:none; }
.agent-row.active { background:#F5F7FF; }
.agent-row.done   { background:#F6FBF7; }
.agent-num { font-size:0.65rem; font-weight:600; color:#DDD; letter-spacing:1px; min-width:22px; }
.agent-row.active .agent-num { color:#2D5BE3; }
.agent-row.done   .agent-num { color:#2A9A6A; }
.agent-name { font-size:0.83rem; font-weight:500; color:#1A1A1A; flex:1; }
.agent-status { font-size:0.72rem; color:#CCC; }
.agent-row.active .agent-status { color:#2D5BE3; }
.agent-row.done   .agent-status { color:#2A9A6A; }
.prog-wrap { margin:0.6rem 0 0; }
.prog-top { display:flex; justify-content:space-between; font-size:0.65rem; color:#CCC; margin-bottom:5px; }
.prog-track { background:#EEEEE8; border-radius:100px; height:2px; }
.prog-fill { background:#2D5BE3; height:2px; border-radius:100px; }

.div { border:none; border-top:1px solid #E8E8E4; margin:1.8rem 0; }
.notice      { background:#F0F4FF; border:1px solid #C8D5F8; border-radius:6px; padding:0.75rem 1rem; font-size:0.8rem; color:#2D5BE3; margin-bottom:1.6rem; }
.notice-warn { background:#FFFBF0; border:1px solid #F5E0A0; border-radius:6px; padding:0.75rem 1rem; font-size:0.8rem; color:#92660A; margin-bottom:1rem; }
.cooldown    { background:#FFF5F5; border:1px solid #FFCCCC; border-radius:6px; padding:0.75rem 1rem; font-size:0.8rem; color:#CC4444; margin-bottom:1rem; }
.unlock-ok   { background:#F0FBF4; border:1px solid #A8E6BE; border-radius:6px; padding:0.85rem 1rem; font-size:0.82rem; color:#166534; margin-bottom:1.2rem; }
.api-status  { background:#F7F7F5; border:1px solid #E8E8E4; border-radius:6px; padding:0.6rem 1rem; font-size:0.72rem; color:#888; margin-bottom:1.2rem; }

.sec-header { display:flex; align-items:baseline; gap:10px; margin-bottom:0.5rem; margin-top:1.5rem; }
.sec-num   { font-size:0.65rem; color:#BBB; font-weight:500; letter-spacing:1px; }
.sec-title { font-size:0.7rem; font-weight:600; color:#1A1A1A; letter-spacing:1.5px; text-transform:uppercase; }
.r-box { background:#FFF; border:1px solid #E8E8E4; border-radius:8px; padding:1.3rem 1.5rem; font-size:0.85rem; color:#555; line-height:1.85; margin-bottom:0.4rem; }
.blurred { filter:blur(4px); opacity:0.45; pointer-events:none; user-select:none; }
.disclaimer { background:#F7F7F5; border:1px solid #E8E8E4; border-radius:6px; padding:0.7rem 1rem; font-size:0.72rem; color:#999; line-height:1.6; margin-top:1rem; }

.pw-wrap { border:1px solid #E0E0DA; border-radius:10px; padding:2rem 1.8rem; text-align:center; background:#FFF; margin:1.4rem 0 1rem; }
.pw-eyebrow { font-size:0.65rem; color:#2D5BE3; letter-spacing:2px; text-transform:uppercase; font-weight:600; margin-bottom:0.7rem; }
.pw-title { font-family:'DM Serif Display',serif; font-size:1.45rem; color:#1A1A1A; margin-bottom:0.45rem; }
.pw-sub { font-size:0.8rem; color:#888; line-height:1.75; margin-bottom:1.2rem; max-width:360px; margin-left:auto; margin-right:auto; }
.pw-price { font-size:2.2rem; font-weight:700; color:#1A1A1A; line-height:1; }
.pw-price-sub { font-size:0.68rem; color:#BBB; margin:0.25rem 0 1.4rem; }
.pw-list { display:flex; justify-content:center; gap:1.4rem; flex-wrap:wrap; margin-bottom:0; }
.pw-item { font-size:0.72rem; color:#666; display:flex; align-items:center; gap:4px; }
.pw-item::before { content:"✓"; color:#2D5BE3; font-weight:700; }

.pay-btn-wrap { margin:1.2rem 0 0.4rem; }
.pay-secure { font-size:0.62rem; color:#CCC; text-align:center; margin-top:0.5rem; }

.dl-row { background:#FFF; border:1px solid #E8E8E4; border-radius:8px; padding:0.9rem 1.3rem; display:flex; align-items:center; justify-content:space-between; }
.dl-name { font-size:0.83rem; font-weight:500; color:#1A1A1A; }
.dl-meta { font-size:0.68rem; color:#BBB; margin-top:2px; }

.ref { background:#F5F7FF; border:1px solid #C8D5F8; border-radius:6px; padding:0.85rem 1.2rem; font-size:0.75rem; color:#555; text-align:center; margin-top:0.8rem; }
.ref b { color:#2D5BE3; }
.ex-label { font-size:0.62rem; color:#CCC; text-transform:uppercase; letter-spacing:1.5px; text-align:center; margin-bottom:0.7rem; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────
# SESSION STATE INITIALIZATION
# ──────────────────────────────────────────────────────
defaults = {
    "report":       None,
    "name":         "",
    "paid":         False,
    "order_id":     "",
    "report_count": 0,
    "last_run":     0.0,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ──────────────────────────────────────────────────────
# INSTANT URL PAYMENT INTERCEPTION (BUG FIX)
# ──────────────────────────────────────────────────────
# We intercept URL parameters directly at execution start before rendering any components.
query_params = st.query_params
payment_id = query_params.get("payment_id", "")
order_id   = query_params.get("order_id", "")
signature  = query_params.get("signature", "")

if payment_id and order_id and signature and not st.session_state.paid:
    try:
        from payment import verify_payment
        if verify_payment(order_id, payment_id, signature):
            st.session_state.paid = True
            st.session_state.order_id = order_id
            # Clean parameters natively and refresh instance state immediately
            st.query_params.clear()
    except Exception:
        pass

# ──────────────────────────────────────────────────────
# RAZORPAY CHECKOUT HTML WITH PARENT FRAME BREAKOUT (BUG FIX)
# ──────────────────────────────────────────────────────
def razorpay_checkout_html(order_id: str, amount_paise: int, key_id: str) -> str:
    return f"""
    <script src="https://checkout.razorpay.com/v1/checkout.js"></script>
    <script>
    window.onload = function() {{
        var options = {{
            key:         "{key_id}",
            amount:      {amount_paise},
            currency:    "INR",
            name:        "VentureScope",
            description: "Startup Intelligence Report",
            order_id:    "{order_id}",
            theme:       {{ color: "#2D5BE3" }},
            prefill:     {{ contact: "", email: "" }},
            handler: function(response) {{
                var targetUrl = window.parent.location.origin + window.parent.location.pathname + 
                    "?payment_id=" + response.razorpay_payment_id + 
                    "&order_id=" + response.razorpay_order_id + 
                    "&signature=" + response.razorpay_signature;
                window.parent.location.href = targetUrl;
            }},
            modal: {{
                ondismiss: function() {{}}
            }}
        }};
        var rzp = new Razorpay(options);
        rzp.open();
    }};
    </script>
    <div style="text-align:center; font-family:sans-serif; padding-top: 40px; color:#555;">
        <p style="font-size:0.9rem; margin-bottom:8px;">Secure checkout frame initialized.</p>
        <p style="font-size:0.75rem; color:#888;">If the payment window didn't open automatically, please click below:</p>
        <button onclick="window.location.reload();" style="background:#2D5BE3; color:white; border:none; padding:8px 16px; border-radius:4px; font-weight:600; cursor:pointer; margin-top:10px;">Retry Payment Window</button>
    </div>
    """

# ──────────────────────────────────────────────────────
# SECURITY UTILITIES
# ──────────────────────────────────────────────────────
def sanitise(text):
    lowered = text.lower()
    for phrase in BANNED:
        if phrase in lowered:
            return False, ""
    cleaned = re.sub(r"[^\w\s\.,\-&'()\/]", "", text)[:200].strip()
    return (len(cleaned) >= 2), cleaned

def check_cooldown():
    elapsed = time.time() - st.session_state.last_run
    return elapsed >= COOLDOWN_SEC, int(max(0, COOLDOWN_SEC - elapsed))

# ──────────────────────────────────────────────────────
# AGENT STAGING TRACKER
# ──────────────────────────────────────────────────────
AGENTS = [
    ("01", "News & Developments",   "Scanning recent news and funding..."),
    ("02", "Competitive Landscape", "Mapping competitors and market share..."),
    ("03", "Market Trends",         "Analysing VC activity and macro signals..."),
    ("04", "Report Synthesis",      "Writing your intelligence brief..."),
]

def agent_html(stage):
    rows = ""
    for i, (num, name, status) in enumerate(AGENTS):
        if i < stage: cls, s = "agent-row done", "Complete"
        elif i == stage: cls, s = "agent-row active", status
        else:            cls, s = "agent-row", "Queued"
        rows += f'<div class="{cls}"><span class="agent-num">{num}</span><span class="agent-name">{name}</span><span class="agent-status">{s}</span></div>'
    pct = min(int((stage / 4) * 100), 100)
    return f'<div class="agent-wrap">{rows}</div><div class="prog-wrap"><div class="prog-top"><span>Pipeline progress</span><span>{pct}%</span></div><div class="prog-track"><div class="prog-fill" style="width:{pct}%"></div></div></div>'

# ══════════════════════════════════════════
# MAIN RENDER Pipeline
# ══════════════════════════════════════════
st.markdown('<div class="nav"><div class="nav-logo">Venture<span>Scope</span></div><div class="nav-tag">Startup Intelligence</div></div>', unsafe_allow_html=True)

try:
    mgr = get_manager()
    avail, total = mgr.available_count(), mgr.total_count()
    color = "#2A9A6A" if avail == total else "#92660A" if avail > 0 else "#CC4444"
    st.markdown(f'<div class="api-status"><span style="color:{color};">●</span> &nbsp;Research engine: <strong>{avail}/{total}</strong> API keys available</div>', unsafe_allow_html=True)
except Exception:
    pass

st.markdown('<div class="hero"><div class="hero-label">AI Research Platform</div><div class="hero-h">Deep research on any<br>startup or industry.</div><div class="hero-p">Four specialised AI agents search the live web, analyse competitors, track investor trends, and deliver an investor-grade brief in minutes.</div><div class="meta-row"><div><div class="meta-val">4</div><div class="meta-key">AI Agents</div></div><div><div class="meta-val">~3 min</div><div class="meta-key">Per Report</div></div><div><div class="meta-val">Live</div><div class="meta-key">Web Data</div></div><div><div class="meta-val">₹220</div><div class="meta-key">Full Report</div></div></div></div>', unsafe_allow_html=True)

st.markdown("<div style='margin-top:1.5rem'></div>", unsafe_allow_html=True)

# ── INPUT SEARCH PANEL ──
st.markdown('<span class="form-label">Research target</span>', unsafe_allow_html=True)
col_q, col_d = st.columns([3, 1])
with col_q:
    query = st.text_input("q", label_visibility="collapsed", placeholder="e.g. Zepto, Razorpay, D2C beauty India...")
with col_d:
    depth = st.selectbox("d", ["Standard", "Deep Dive"], label_visibility="collapsed")
run = st.button("Run Research →", use_container_width=True)

if not st.session_state.report and not run:
    st.markdown('<hr class="div">', unsafe_allow_html=True)
    st.markdown('<div class="ex-label">Quick start</div>', unsafe_allow_html=True)
    examples = ["Zepto", "Razorpay", "CRED", "Meesho", "Groww", "PhonePe"]
    cols = st.columns(len(examples))
    for col, ex in zip(cols, examples):
        with col:
            if st.button(ex, key=f"ex_{ex}", use_container_width=True):
                query = ex
                run = True

# ── LOGIC STEP: GENERATE REPORT ──
if run:
    can_run, secs = check_cooldown()
    if not can_run:
        st.markdown(f'<div class="cooldown">⏱ Please wait {secs}s before running another report.</div>', unsafe_allow_html=True)
    elif not query.strip():
        st.warning("Please enter a startup or industry name.")
    else:
        is_safe, clean_query = sanitise(query)
        if not is_safe:
            st.markdown('<div class="cooldown">⚠ Invalid input. Please enter a valid startup or industry name.</div>', unsafe_allow_html=True)
        elif st.session_state.report_count >= FREE_LIMIT and not st.session_state.paid:
            st.markdown(f'<div class="notice-warn">You have used your {FREE_LIMIT} free previews. Pay ₹220 to unlock unlimited reports.</div>', unsafe_allow_html=True)
        else:
            st.session_state.report = None
            st.session_state.paid = False
            st.session_state.name = clean_query
            placeholder = st.empty()
            
            for stage in range(4):
                placeholder.markdown(agent_html(stage), unsafe_allow_html=True)
                if stage == 0:
                    try:
                        result = run_research_crew(clean_query, depth)
                        st.session_state.report = result
                        st.session_state.last_run = time.time()
                        st.session_state.report_count += 1
                    except Exception as e:
                        placeholder.empty()
                        st.error(f"Research failed: {e}")
                        st.stop()
                else:
                    time.sleep(0.3)
            placeholder.markdown(agent_html(4), unsafe_allow_html=True)
            time.sleep(0.2)
            placeholder.empty()
            st.rerun()

# ══════════════════════════════════════════
# DATA DISPLAY & CONDITIONAL PAYWALL RENDER
# ══════════════════════════════════════════
if st.session_state.report:
    report = st.session_state.report
    name   = st.session_state.name

    st.markdown(f'<div class="notice">◎ &nbsp; Report ready — <strong>{name}</strong> &nbsp;·&nbsp; 5 sections &nbsp;·&nbsp; Live web research</div>', unsafe_allow_html=True)

    # ── Render Free Standard Modules (01, 02, 03) ──
    FREE_SECTIONS = [
        ("01", "News & Recent Developments", "news"),
        ("02", "Competitive Landscape",       "competitors"),
        ("03", "Market & Trends",             "trends"),
    ]
    for num, title, key in FREE_SECTIONS:
        st.markdown(f'<div class="sec-header"><span class="sec-num">{num}</span><span class="sec-title">{title}</span></div>', unsafe_allow_html=True)
        content = report.get(key, "No data available.").replace("<br>", "<br/>")
        st.markdown(f'<div class="r-box">{content}</div>', unsafe_allow_html=True)

    st.markdown('<hr class="div">', unsafe_allow_html=True)

    # ── CASE A: LOCKED / UNPAID VIEWS ──
    if not st.session_state.paid:
        LOCKED_SECTIONS = [
            ("04", "Risk Analysis",     "risks"),
            ("05", "Strategic Verdict", "verdict"),
        ]
        for num, title, key in LOCKED_SECTIONS:
            st.markdown('<div class="blurred">', unsafe_allow_html=True)
            st.markdown(f'<div class="sec-header"><span class="sec-num">{num}</span><span class="sec-title">{title}</span></div>', unsafe_allow_html=True)
            preview = report.get(key, "")[:260] + "..."
            st.markdown(f'<div class="r-box">{preview}</div>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown(f"""
        <div class="pw-wrap">
            <div class="pw-eyebrow">Full Report</div>
            <div class="pw-title">Unlock the complete analysis</div>
            <div class="pw-sub">Risk Analysis, Strategic Verdict and PDF download — context analysis models helping you determine investment viability.</div>
            <div class="pw-price">₹220</div>
            <div class="pw-price-sub">One-time · Instant verification unlock</div>
            <div class="pw-list">
                <div class="pw-item">Risk Analysis</div>
                <div class="pw-item">Strategic Verdict</div>
                <div class="pw-item">PDF Export</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            pay_clicked = st.button("Pay ₹220 — UPI / Card / NetBanking", use_container_width=True, key="pay_btn")
            st.markdown('<div class="pay-secure">🔒 Secured by Razorpay · Instant Unlock</div>', unsafe_allow_html=True)

        if pay_clicked:
            try:
                from payment import create_order
                order = create_order(AMOUNT_INR)
                st.session_state.order_id = order["id"]
                
                # Rendered with medium sizing constraints (450px)
                st.components.v1.html(
                    razorpay_checkout_html(
                        order_id=order["id"], 
                        amount_paise=order["amount"], 
                        key_id=RAZORPAY_KEY_ID
                    ),
                    height=450,
                    scrolling=False
                )
            except Exception as e:
                st.error(f"Payment initialisation failed: {e}")

    # ── CASE B: PAID & UNLOCKED VIEW ──
    else:
        st.markdown('<div class="unlock-ok">✓ &nbsp; Payment successful · Full report unlocked</div>', unsafe_allow_html=True)

        # Immediate PDF Download Layout Configuration
        dl_col, btn_col = st.columns([2.5, 1.5])
        with dl_col:
            st.markdown(f'<div class="dl-row"><div><div class="dl-name">📄 {name} — Executive Brief</div><div class="dl-meta">PDF Premium Report · Unlocked</div></div></div>', unsafe_allow_html=True)
        with btn_col:
            try:
                pdf_bytes = generate_pdf(report, name)
                st.download_button(
                    "Download PDF",
                    data=pdf_bytes,
                    file_name=f"VentureScope_{name.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.warning(f"PDF creation fault: {e}")

        # Render sections 04 and 05 beautifully right alongside the download widget
        PAID_SECTIONS = [
            ("04", "Risk Analysis",     "risks"),
            ("05", "Strategic Verdict", "verdict"),
        ]
        for num, title, key in PAID_SECTIONS:
            st.markdown(f'<div class="sec-header"><span class="sec-num">{num}</span><span class="sec-title">{title}</span></div>', unsafe_allow_html=True)
            content = report.get(key, "No analysis data found.").replace("<br>", "<br/>")
            st.markdown(f'<div class="r-box">{content}</div>', unsafe_allow_html=True)

        st.markdown('<hr class="div">', unsafe_allow_html=True)

        st.markdown('<div class="disclaimer">⚠ This report is AI-generated for informational purposes only. It does not constitute investment advice. Always verify facts independently.</div>', unsafe_allow_html=True)

        col_a, col_b = st.columns([1, 1])
        with col_a:
            if st.button("← New Research", use_container_width=True):
                st.session_state.report = None
                st.session_state.paid = False
                st.rerun()
        with col_b:
            st.markdown('<div class="ref">Share VentureScope → Get <b>₹50 credit</b></div>', unsafe_allow_html=True)
            # ── EXPORT DOWNLOAD ACTION ──
        dl_col, btn_col = st.columns([2.5, 1.5])
        with dl_col:
            st.markdown(f"""
            <div class="dl-row">
                <div>
                    <div class="dl-name">📄 {name} — Executive Brief</div>
                    <div class="dl-meta">PDF Premium Report · 5 Sections · Unlocked</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with btn_col:
            try:
                pdf_bytes = generate_pdf(report, name)
                st.download_button(
                    "Download PDF",
                    data=pdf_bytes,
                    file_name=f"VentureScope_{name.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="download_pdf_paid"
                )
            except Exception as e:
                st.warning(f"PDF creation fault: {e}")

        # ── PREMIUM SECTIONS CONTENT DISPLAY ──
        PAID_SECTIONS = [
            ("04", "Risk Analysis",     "risks"),
            ("05", "Strategic Verdict", "verdict"),
        ]
        for num, title, key in PAID_SECTIONS:
            st.markdown(
                f'<div class="sec-header">'
                f'<span class="sec-num">{num}</span>'
                f'<span class="sec-title">{title}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
            content = report.get(key, "No analysis data found.").replace("<br>", "<br/>")
            st.markdown(f'<div class="r-box">{content}</div>', unsafe_allow_html=True)

        st.markdown('<hr class="div">', unsafe_allow_html=True)

        # ── PLATFORM DISCLAIMER & FOOTER ACTIONS ──
        st.markdown("""
        <div class="disclaimer">
            ⚠ This report is AI-generated for informational purposes only. 
            It does not constitute financial, legal, or professional investment advice. 
            VentureScope AI makes no explicit guarantees about real-time statistical completeness. 
            Always verify facts independently before committing risk capital.
        </div>
        """, unsafe_allow_html=True)

        # Bottom navigation rows
        col_footer_a, col_footer_b = st.columns([1, 1])
        with col_footer_a:
            if st.button("← New Research Team", use_container_width=True, key="reset_research_btn"):
                st.session_state.report = None
                st.session_state.paid = False
                st.session_state.name = ""
                st.rerun()
        with col_footer_b:
            st.markdown("""
            <div class="ref">
                Share VentureScope with a founder →<br>
                Get <b>₹50 platform credit</b> automatically.
            </div>
            """, unsafe_allow_html=True)