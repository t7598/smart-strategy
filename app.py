import io, streamlit as st
import questionnaire as Qn
from engine import score, recommend, DIMS, LV, POS
from make_report import report

st.set_page_config(page_title="Smart-Strategy", page_icon=None, layout="centered")
DIMS_Q = Qn.load()
NAMES = {"RT": "Risk Tolerance", "IH": "Investment Horizon", "ID": "Investment Discipline", "PCT": "Portfolio Concentration",
         "IDB": "Investment Decision Basis", "CAB": "Capital Allocation", "MDB": "Market Downturn Behavior"}
ss = st.session_state
ss.setdefault("step", 0); ss.setdefault("ans", {}); ss.setdefault("err", False)

def go(n): ss.step = n; ss.err = False
st.markdown("<style>.block-container{max-width:760px;padding-top:4rem}</style>", unsafe_allow_html=True)
st.caption("Smart-Strategy | educational decision support, not investment advice")

if ss.step == 0:
    st.title("Understand how you invest")
    st.write("Answer 21 short questions about how you invest. You get a personal report with a risk framework, practical guidance, and behavioral warnings. It takes about 5 minutes.")
    st.info("Your answers are used only to build this report in your browser session. Nothing is stored. The report does not assess your income, wealth, or debts, and it does not recommend specific securities.")
    st.button("Start", type="primary", on_click=go, args=(1,))

elif 1 <= ss.step <= 7:
    d = DIMS_Q[ss.step - 1]
    st.progress(ss.step / 7, text=f"Step {ss.step} of 7")
    st.subheader(d["name"]); st.caption(d["desc"])
    for q in d["questions"]:
        key = f"Q{q['n']}"; opts = q["options"]; labels = [t for _, t in opts]
        prev = ss.ans.get(key); idx = [l for l, _ in opts].index(prev) if prev else None
        choice = st.radio(f"Q{q['n']}. {q['text']}", labels, index=idx, key=f"w{key}")
        if choice is not None: ss.ans[key] = opts[labels.index(choice)][0]
    missing = [f"Q{q['n']}" for q in d["questions"] if f"Q{q['n']}" not in ss.ans]
    if ss.err and missing: st.error("Answer every question to continue: " + ", ".join(missing))
    c1, c2, _ = st.columns([1, 1, 4])
    c1.button("Back", on_click=go, args=(ss.step - 1,))
    if c2.button("Next" if ss.step < 7 else "See my report", type="primary"):
        if missing: ss.err = True; st.rerun()
        else: go(ss.step + 1); st.rerun()

else:
    s, lv, fl = score(ss.ans); o = recommend(lv, fl)
    st.title("Your investment behavior report")
    st.subheader("1. Your behavioral profile")
    for dm in DIMS:
        a, b = st.columns([2, 3]); a.write(f"**{NAMES[dm]}** ({LV[lv[dm]]})"); b.progress(int(round(s[dm] / 3)) / 100, text=f"{s[dm] / 3:.0f} / 100")
    st.caption("Each dimension is scored separately. Higher means a stronger tendency, not better behavior.")
    st.subheader("2. Your strategy framework")
    c = st.columns(3); c[0].metric("Total risky asset exposure", o["exposure"]); c[1].metric("Lower-risk asset allocation", o["lower_risk"]); c[2].metric("Maximum single position size", o["position"])
    why = {"A1": "low investment discipline", "A2": "low discipline combined with a low decision basis", "A3": "a need for the money within three years",
           "P1": "low investment discipline", "P2": "a low decision basis", "P3": "low discipline combined with a low decision basis"}
    reasons = list(dict.fromkeys(why[r] for r, _, _ in o["trace"]))
    st.write(f"Your risk tolerance sets a starting level of **{o['baseline']}**. " + (("It was lowered because of: " + "; ".join(reasons) + ". The same reason is counted once.") if reasons else "No rule lowered it."))
    st.caption("Levels describe relative guidance, not portfolio percentages.")
    st.subheader("3. Guidance for your situation")
    for area in ["Diversification", "Cash Reserve", "Capital Deployment", "Exit Strategy", "Market Downturn"]:
        items = [t for _, a_, t in o["qualitative"] if a_ == area]
        st.markdown(f"**{area}**"); st.markdown("\n".join(f"- {t}" for t in items) if items else "- No specific guidance triggered; keep your current approach.")
    st.subheader("4. Behavioral warnings")
    if o["warnings"]:
        for i, t in o["warnings"]: st.warning(t)
    else: st.write("No warnings were triggered.")
    with st.expander("How was this calculated?"):
        st.write("Rules that shaped your result:")
        st.table([{"Rule": r, "Area": a_, "Effect": t} for r, a_, t in o["qualitative"]] + [{"Rule": r, "Area": k, "Effect": f"limits {k} to {v}"} for r, k, v in o["trace"]])
    buf = io.BytesIO(); report(ss.ans, buf, "Your report"); 
    c1, c2, _ = st.columns([1.3, 1, 3])
    c1.download_button("Download PDF", buf.getvalue(), "Smart-Strategy_Report.pdf", "application/pdf", type="primary")
    c2.button("Start over", on_click=lambda: (ss.ans.clear(), go(0)))
