import os
import re
import json
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import SerperDevTool
from key_manager import get_manager

# ──────────────────────────────────────────────────────
# Keys loaded into os.environ by app.py via st.secrets
# Round robin key selection via KeyManager
# ──────────────────────────────────────────────────────

def build_crew(startup_query: str, depth: str = "Standard"):
    manager = get_manager()
    key     = manager.get_key()

    llm = LLM(
        model="gemini/gemini-2.5-flash",
        api_key=key
    )

    search_tool = SerperDevTool(
        api_key=os.environ.get("SERPER_API_KEY", "")
    )

    depth_note = (
        "Go extra deep — find niche sources, data points, and lesser-known facts."
        if depth == "Deep Dive"
        else "Focus on the most recent and impactful information only."
    )

    # ── AGENT 1 — NEWS HUNTER ──
    news_hunter = Agent(
        role="Startup News & Intelligence Analyst",
        goal=f"Find the most recent news, funding rounds, product launches, controversies, and leadership changes about: {startup_query}",
        backstory=(
            "You are a sharp startup journalist with live internet access. "
            "You find what is actually happening right now — facts, dates, and numbers only. "
            "No opinions, no fluff."
        ),
        tools=[search_tool],
        llm=llm,
        verbose=True,
        max_iter=3
    )

    # ── AGENT 2 — COMPETITOR MAPPER ──
    competitor_mapper = Agent(
        role="Competitive Intelligence Strategist",
        goal=f"Identify and compare the top 3-5 competitors of {startup_query} — strengths, weaknesses, and market position.",
        backstory=(
            "You are a competitive intelligence expert. "
            "You identify who is really competing with whom, what makes each player unique, "
            "and where the real competitive moats are."
        ),
        tools=[search_tool],
        llm=llm,
        verbose=True,
        max_iter=3
    )

    # ── AGENT 3 — TREND ANALYST ──
    trend_analyst = Agent(
        role="Market Trends & VC Intelligence Analyst",
        goal=f"Analyse macro trends, VC activity, global comparables, and growth trajectory for {startup_query} and its industry.",
        backstory=(
            "You are a macro analyst tracking venture capital flows and emerging market trends. "
            "You think like an investor writing a sector thesis for a top-tier fund."
        ),
        tools=[search_tool],
        llm=llm,
        verbose=True,
        max_iter=3
    )

    # ── AGENT 4 — REPORT WRITER ──
    report_writer = Agent(
        role="Executive Intelligence Report Writer",
        goal=f"Synthesise all research into a clean, structured, investor-grade report about {startup_query}.",
        backstory=(
            "You are a senior analyst at a top consulting firm. "
            "You write precise, actionable executive briefs. "
            "Sharp, jargon-free, direct. Never vague."
        ),
        llm=llm,
        verbose=True,
        max_iter=2
    )

    # ── TASKS ──
    news_task = Task(
        description=f"""Research recent news about: {startup_query}

Cover:
- Latest funding rounds (amount, investors, valuation)
- Recent product launches or major updates
- Leadership changes or key hires
- Controversies, regulatory issues, or challenges
- Partnerships or acquisitions
- Overall media sentiment

{depth_note}
Write in clean paragraphs. No bullet points. Keep it concise.""",
        expected_output="3 concise paragraphs covering recent developments.",
        agent=news_hunter
    )

    competitor_task = Task(
        description=f"""Map the competitive landscape for: {startup_query}

Cover:
- Top 3-5 direct competitors (same product, same market)
- Key differentiators of each player
- Estimated market share or user numbers where available
- Who is winning and why

{depth_note}
Be specific — names, numbers, facts only. Keep it concise.""",
        expected_output="Concise competitive analysis with specific names and data.",
        agent=competitor_mapper
    )

    trends_task = Task(
        description=f"""Analyse market trends for: {startup_query}

Cover:
- Market size and growth rate
- Key macro trends driving this space
- Recent VC activity in this sector
- 3-5 year outlook

{depth_note}
Think like an investor. Keep it concise.""",
        expected_output="Concise market analysis covering trends, VC activity, and outlook.",
        agent=trend_analyst
    )

    report_task = Task(
        description=f"""Using ALL research above, write a complete intelligence report for: {startup_query}

Return ONLY a valid JSON object with EXACTLY these 5 keys:
{{
    "news": "3 paragraphs of news and recent developments",
    "competitors": "Competitive landscape with specific names and data",
    "trends": "Market trends, VC activity, and sector outlook",
    "risks": "Top 5 risks numbered 1-5. Format: 1. Risk Title: explanation of risk",
    "verdict": "Direct 2-3 paragraph strategic verdict. Be specific and direct."
}}

CRITICAL RULES:
- Return ONLY the raw JSON. No markdown fences. No preamble. No extra text.
- Use <br> for line breaks inside values.
- Be specific and data-driven in every section.
- Risks MUST follow format: 1. Title: explanation""",
        expected_output="Raw JSON with exactly 5 keys: news, competitors, trends, risks, verdict",
        agent=report_writer,
        context=[news_task, competitor_task, trends_task]
    )

    crew = Crew(
        agents=[news_hunter, competitor_mapper, trend_analyst, report_writer],
        tasks=[news_task, competitor_task, trends_task, report_task],
        process=Process.sequential,
        verbose=True
    )

    return crew, key


def run_research_crew(startup_query: str, depth: str = "Standard") -> dict:
    """
    Runs the 4-agent pipeline with round robin key rotation.
    If a key is exhausted, automatically tries the next one.
    """
    manager     = get_manager()
    last_error  = None
    total_keys  = manager.total_count()

    # Try each available key
    for attempt in range(total_keys):
        try:
            crew, used_key = build_crew(startup_query, depth)
            result         = crew.kickoff()

            raw = result.raw.strip()
            raw = re.sub(r"```json\s*", "", raw)
            raw = re.sub(r"```\s*",     "", raw)

            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                # JSON parse failed — return graceful fallback
                return {
                    "news":        raw[:600] + "..." if len(raw) > 600 else raw,
                    "competitors": "Could not parse. Please run again.",
                    "trends":      "Could not parse. Please run again.",
                    "risks":       "1. Parse Error: Response could not be parsed. Please run again.",
                    "verdict":     "Please run the research again to get the strategic verdict.",
                }

        except Exception as e:
            err = str(e).lower()
            # Quota or server error — mark this key as exhausted and try next
            if any(x in err for x in ["429", "503", "quota", "resource_exhausted", "unavailable"]):
                manager.mark_exhausted(used_key)
                last_error = e
                continue
            else:
                # Non-quota error — raise immediately
                raise

    # All keys exhausted
    avail = manager.available_count()
    if avail == 0:
        raise RuntimeError(
            f"All {total_keys} API keys are temporarily exhausted. "
            f"Please try again in ~1 hour."
        )
    raise last_error