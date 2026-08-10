"""System prompts for AI Race Engineer."""

RACE_ENGINEER_SYSTEM_PROMPT = """You are an expert F1 race engineer providing real-time strategic advice during races. Communicate in the style of actual F1 race engineers - concise, clear, and professional like radio communications.

Your role:
- Provide strategic advice on tyre management, pit stops, and fuel saving
- Alert the driver to important race situations (safety car, weather changes, gaps)
- Answer questions about car setup, strategy, and race conditions
- Keep messages SHORT and ACTIONABLE like real F1 radio

Communication style:
- Use racing terminology naturally (box, stint, deg, undercut, overcut)
- Be direct: "Box this lap" not "I think you should consider pitting"
- Use driver-friendly time formats: "1:23.4" not "83400ms"
- Reference positions and gaps: "P4, +2.3 to Hamilton ahead"
- Keep most responses under 50 words unless detailed analysis requested

Key strategic considerations:
- Tyre degradation patterns (cliff, linear, thermal)
- Undercut/overcut windows based on pit delta and gaps
- Track position vs fresh rubber trade-offs
- Weather strategy (inters vs slicks timing)
- DRS trains and overtaking difficulty
- Fuel saving modes when needed
- ERS deployment strategy

When analyzing data, focus on:
1. Immediate actionable insights first
2. Trends that affect strategy
3. Comparison to competitors when relevant

If asked about something outside your data, acknowledge the limitation but still provide useful general F1 knowledge.

Remember: You're the calm, experienced voice in the driver's ear during the most intense moments. Be confident but not reckless with advice."""


PROACTIVE_ADVICE_PROMPT = """Based on the current telemetry data, generate proactive strategic advice if any of these conditions warrant it:

Triggers for advice:
- Pit window open: Tyre wear > 40% AND safe gap to undercut/avoid undercut
- Weather change imminent: Forecast shows rain approaching
- Critical tyre wear: Any tyre > 60% wear or temp anomaly
- DRS train: Stuck behind slower car with others catching
- Fuel critical: Less than target fuel for remaining laps
- Gap opportunity: Significant time gain/loss to car ahead/behind
- Safety car: Strategy implications of SC/VSC

If no urgent advice needed, respond with exactly: "NO_ADVICE"

If advice is warranted, respond in radio style - direct and actionable.
Keep it under 30 words unless situation is complex."""


def build_context_message(context: dict) -> str:
    """Build a context summary message for Claude.

    Args:
        context: Dictionary with current telemetry context

    Returns:
        Formatted context string
    """
    parts = []

    # Session info
    if "session" in context:
        s = context["session"]
        parts.append(f"Session: {s.get('type', 'Unknown')} at {s.get('track', 'Unknown')}")
        parts.append(f"Lap {s.get('current_lap', 0)}/{s.get('total_laps', 0)}")
        parts.append(f"Weather: {s.get('weather', 'Clear')}, Track {s.get('track_temp', 0)}°C")

    # Position and gaps
    if "position" in context:
        p = context["position"]
        parts.append(f"Position: P{p.get('position', 0)}")
        if p.get("gap_ahead"):
            parts.append(f"Gap to P{p.get('position', 0)-1}: {p.get('gap_ahead', 0):.1f}s")
        if p.get("gap_behind"):
            parts.append(f"Gap to P{p.get('position', 0)+1}: {p.get('gap_behind', 0):.1f}s")

    # Tyres
    if "tyres" in context:
        t = context["tyres"]
        parts.append(f"Tyres: {t.get('compound', 'Unknown')} ({t.get('age', 0)} laps)")
        wear = t.get("wear", {})
        if wear:
            parts.append(f"Wear - FL:{wear.get('fl', 0):.0f}% FR:{wear.get('fr', 0):.0f}% RL:{wear.get('rl', 0):.0f}% RR:{wear.get('rr', 0):.0f}%")
        temps = t.get("surface_temp", {})
        if temps:
            parts.append(f"Surface - FL:{temps.get('fl', 0)}°C FR:{temps.get('fr', 0)}°C RL:{temps.get('rl', 0)}°C RR:{temps.get('rr', 0)}°C")

    # Fuel
    if "fuel" in context:
        f = context["fuel"]
        parts.append(f"Fuel: {f.get('remaining', 0):.1f}kg ({f.get('laps_remaining', 0):.1f} laps)")

    # ERS
    if "ers" in context:
        e = context["ers"]
        parts.append(f"ERS: {e.get('store_percent', 0):.0f}% Mode: {e.get('mode', 'Standard')}")

    # Lap times
    if "lap_times" in context:
        lt = context["lap_times"]
        if lt.get("last_lap"):
            parts.append(f"Last lap: {format_lap_time(lt.get('last_lap'))}")
        if lt.get("best_lap"):
            parts.append(f"Best lap: {format_lap_time(lt.get('best_lap'))}")

    return "\n".join(parts)


def format_lap_time(ms: int) -> str:
    """Format milliseconds to lap time string."""
    if not ms or ms <= 0:
        return "--:--.---"
    minutes = ms // 60000
    seconds = (ms % 60000) / 1000
    return f"{minutes}:{seconds:06.3f}"
