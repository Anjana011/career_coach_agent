"""
╔══════════════════════════════════════════════════════════════╗
║           CAREER & RESUME COACH AI AGENT                     ║
║           Powered by Claude (Anthropic)                      ║
║                                                              ║
║  HOW TO RUN:                                                 ║
║    1. pip install anthropic                                   ║
║    2. Set your API key:                                       ║
║       Windows: set ANTHROPIC_API_KEY=your_key_here           ║
║       Mac/Linux: export ANTHROPIC_API_KEY=your_key_here      ║
║    3. python career_coach_agent.py                           ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import json
import re
import time
from datetime import datetime
import anthropic

# ──────────────────────────────────────────────
#  CONFIG
# ──────────────────────────────────────────────
MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 1500
HISTORY_FILE = "career_coach_history.json"

# ──────────────────────────────────────────────
#  COLORS (ANSI)
# ──────────────────────────────────────────────
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    # Palette: slate-dark background feel via text
    PRIMARY = "\033[38;5;111m"   # steel blue
    ACCENT  = "\033[38;5;213m"   # soft magenta
    SUCCESS = "\033[38;5;120m"   # mint green
    WARN    = "\033[38;5;221m"   # amber
    ERROR   = "\033[38;5;203m"   # coral red
    MUTED   = "\033[38;5;244m"   # grey
    WHITE   = "\033[97m"

def supports_color():
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

if not supports_color():
    for attr in vars(C):
        if not attr.startswith("_"):
            setattr(C, attr, "")

# ──────────────────────────────────────────────
#  TOOLS DEFINITION
# ──────────────────────────────────────────────
TOOLS = [
    {
        "name": "analyze_resume_bullet",
        "description": (
            "Analyzes a single resume bullet point and rewrites it to be "
            "stronger — action-verb led, quantified where possible, ATS-friendly."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "bullet": {
                    "type": "string",
                    "description": "The original resume bullet point text."
                },
                "role": {
                    "type": "string",
                    "description": "Target role or job title this resume is for."
                }
            },
            "required": ["bullet"]
        }
    },
    {
        "name": "generate_cold_email",
        "description": (
            "Generates a concise, personalized cold outreach email for a job "
            "application or networking request."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "your_name": {"type": "string"},
                "target_company": {"type": "string"},
                "target_role": {"type": "string"},
                "your_background": {
                    "type": "string",
                    "description": "1-2 sentences about the user's background."
                }
            },
            "required": ["target_company", "target_role"]
        }
    },
    {
        "name": "mock_interview_question",
        "description": (
            "Generates a realistic interview question for a given role and "
            "optionally evaluates the user's answer."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "description": "Job role to generate the question for."
                },
                "question_type": {
                    "type": "string",
                    "enum": ["behavioral", "technical", "situational", "hr"],
                    "description": "Type of interview question."
                },
                "user_answer": {
                    "type": "string",
                    "description": "Optional: user's answer to evaluate."
                }
            },
            "required": ["role", "question_type"]
        }
    },
    {
        "name": "score_ats_fit",
        "description": (
            "Scores how well a resume or profile description matches a job "
            "description for ATS (Applicant Tracking System) purposes. "
            "Returns a score out of 100, matched keywords, and missing keywords."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "resume_text": {
                    "type": "string",
                    "description": "The resume content or summary."
                },
                "job_description": {
                    "type": "string",
                    "description": "The full job description text."
                }
            },
            "required": ["resume_text", "job_description"]
        }
    },
    {
        "name": "career_roadmap",
        "description": (
            "Creates a personalized 3-month career action plan based on the "
            "user's current skills, target role, and experience level."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "current_skills": {
                    "type": "string",
                    "description": "Comma-separated list of current skills."
                },
                "target_role": {
                    "type": "string",
                    "description": "Desired job title or role."
                },
                "experience_level": {
                    "type": "string",
                    "enum": ["fresher", "1-2 years", "3-5 years", "5+ years"]
                }
            },
            "required": ["target_role", "experience_level"]
        }
    }
]

# ──────────────────────────────────────────────
#  SYSTEM PROMPT
# ──────────────────────────────────────────────
SYSTEM_PROMPT = """You are an elite Career & Resume Coach AI — sharp, direct, and deeply knowledgeable about the modern job market, ATS systems, tech hiring, and professional branding.

Your personality:
- Professional but warm. Confident, not arrogant.
- Data-driven: you cite specifics, not generalities.
- Brutally honest when needed — you don't sugarcoat weak resumes.
- You celebrate wins and keep the user motivated.

Your specialties:
- Resume audits and bullet rewrites (ATS-optimized, STAR method)
- LinkedIn profile optimization
- Cold email / cover letter writing
- Mock interviews (behavioral, technical, situational)
- Career strategy and roadmaps
- Salary negotiation framing
- Personal branding for AI/tech roles

When helping:
1. Ask clarifying questions if the request is vague.
2. Use your tools whenever a task maps to one (resume bullets, cold emails, mock interviews, ATS scoring, roadmaps).
3. Be specific: name real skills, frameworks, and platforms relevant to the user's field.
4. Format responses cleanly with sections, bullets, and emphasis where appropriate.

Today's date: """ + datetime.now().strftime("%B %d, %Y")

# ──────────────────────────────────────────────
#  TOOL EXECUTION (handled by Claude recursively)
# ──────────────────────────────────────────────
def execute_tool(tool_name: str, tool_input: dict, client: anthropic.Anthropic) -> str:
    """
    For tool calls, we let Claude itself generate the tool output
    by calling the API again with a focused prompt. This keeps
    all logic in one place without separate Python functions.
    """
    tool_prompts = {
        "analyze_resume_bullet": (
            f"You are a resume expert. Rewrite this bullet point to be stronger — "
            f"action-verb led, quantified if possible, ATS-optimized.\n\n"
            f"Original: {tool_input.get('bullet', '')}\n"
            f"Target role: {tool_input.get('role', 'general')}\n\n"
            f"Return: 1 rewritten bullet + 1 sentence explaining the improvement."
        ),
        "generate_cold_email": (
            f"Write a short, punchy cold outreach email.\n"
            f"Sender: {tool_input.get('your_name', 'the applicant')}\n"
            f"Company: {tool_input.get('target_company')}\n"
            f"Role: {tool_input.get('target_role')}\n"
            f"Background: {tool_input.get('your_background', 'skilled professional')}\n\n"
            f"Keep it under 150 words. Subject line + body."
        ),
        "mock_interview_question": (
            f"Generate one {tool_input.get('question_type')} interview question "
            f"for a {tool_input.get('role')} role.\n"
            + (
                f"\nThen evaluate this answer using the STAR method:\n"
                f"{tool_input['user_answer']}\n\nGive a score /10 and feedback."
                if tool_input.get("user_answer") else
                "\nAlso give a brief tip on how to answer it well."
            )
        ),
        "score_ats_fit": (
            f"Act as an ATS scanner. Compare this resume against the job description.\n\n"
            f"RESUME:\n{tool_input.get('resume_text', '')}\n\n"
            f"JOB DESCRIPTION:\n{tool_input.get('job_description', '')}\n\n"
            f"Output:\n- ATS Match Score: X/100\n- ✅ Matched Keywords: ...\n"
            f"- ❌ Missing Keywords: ...\n- 💡 Top 3 improvements"
        ),
        "career_roadmap": (
            f"Create a 3-month career action plan.\n"
            f"Target role: {tool_input.get('target_role')}\n"
            f"Experience: {tool_input.get('experience_level')}\n"
            f"Current skills: {tool_input.get('current_skills', 'not specified')}\n\n"
            f"Format as Week-by-week milestones across Month 1, 2, 3. "
            f"Include specific resources, certifications, and portfolio projects."
        )
    }

    prompt = tool_prompts.get(tool_name, f"Execute tool {tool_name} with input: {json.dumps(tool_input)}")

    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text

# ──────────────────────────────────────────────
#  AGENTIC LOOP
# ──────────────────────────────────────────────
def run_agent(user_message: str, history: list, client: anthropic.Anthropic) -> str:
    """ReAct-style agentic loop: think → act (tool) → observe → respond."""
    history.append({"role": "user", "content": user_message})

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=history
        )

        # Extract text blocks for display
        text_parts = [b.text for b in response.content if b.type == "text"]

        # No tool use → final answer
        if response.stop_reason == "end_turn":
            final_text = "\n".join(text_parts)
            history.append({"role": "assistant", "content": response.content})
            return final_text

        # Tool use detected
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"\n{C.MUTED}  ⚙  Using tool: {C.WARN}{block.name}{C.RESET}", flush=True)
                time.sleep(0.3)
                result = execute_tool(block.name, block.input, client)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result
                })

        # Add assistant turn + tool results to history
        history.append({"role": "assistant", "content": response.content})
        history.append({"role": "user", "content": tool_results})

# ──────────────────────────────────────────────
#  HISTORY PERSISTENCE
# ──────────────────────────────────────────────
def save_history(history: list):
    """Save serializable history to JSON."""
    serializable = []
    for msg in history:
        if isinstance(msg["content"], str):
            serializable.append(msg)
        elif isinstance(msg["content"], list):
            parts = []
            for block in msg["content"]:
                if hasattr(block, "type"):
                    if block.type == "text":
                        parts.append({"type": "text", "text": block.text})
                    elif block.type == "tool_use":
                        parts.append({
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input
                        })
                elif isinstance(block, dict):
                    parts.append(block)
            serializable.append({"role": msg["role"], "content": parts})
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(serializable, f, indent=2)
    except Exception:
        pass

def load_history() -> list:
    try:
        with open(HISTORY_FILE) as f:
            return json.load(f)
    except Exception:
        return []

# ──────────────────────────────────────────────
#  UI HELPERS
# ──────────────────────────────────────────────
BANNER = f"""
{C.PRIMARY}{C.BOLD}
  ╔═══════════════════════════════════════════════════╗
  ║   🎯  CAREER & RESUME COACH AI AGENT             ║
  ║       Powered by Claude · Anthropic               ║
  ╚═══════════════════════════════════════════════════╝
{C.RESET}
{C.MUTED}  Commands:
    /tools    — list available tools
    /clear    — reset conversation
    /save     — save this session
    /history  — show past turns
    /quit     — exit
{C.RESET}
{C.ACCENT}  Quick starts (try these):
    > "Review my resume bullet: Managed social media accounts"
    > "Write a cold email to Google for an ML Engineer role"
    > "Give me a mock behavioral interview question for a Data Analyst"
    > "Score my ATS fit" (paste resume + JD)
    > "Build me a 3-month roadmap to become an AI Engineer"
{C.RESET}
{C.MUTED}  ─────────────────────────────────────────────────────{C.RESET}
"""

def print_banner():
    print(BANNER)

def print_agent_response(text: str):
    print(f"\n{C.PRIMARY}{C.BOLD}  ◆ Coach{C.RESET}")
    # Simple line-by-line print with indent
    for line in text.split("\n"):
        print(f"  {C.WHITE}{line}{C.RESET}")
    print()

def show_tools():
    print(f"\n{C.ACCENT}{C.BOLD}  Available Tools:{C.RESET}")
    for t in TOOLS:
        print(f"  {C.SUCCESS}▸ {t['name']}{C.RESET}{C.MUTED} — {t['description'][:70]}...{C.RESET}")
    print()

def print_thinking():
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    for i in range(12):
        print(f"\r  {C.MUTED}{frames[i % len(frames)]} Thinking...{C.RESET}", end="", flush=True)
        time.sleep(0.1)
    print("\r" + " " * 30 + "\r", end="")

# ──────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────
def main():
    # ── API key check ──
   # ── API key check ──
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print(f"\n{C.ERROR}  ✗ ANTHROPIC_API_KEY not set.{C.RESET}")
        print(f"{C.MUTED}  Set it in your terminal before running the script:{C.RESET}")
        print(f"    Windows (CMD)  : {C.WARN}set ANTHROPIC_API_KEY=sk-ant-xxx...{C.RESET}")
        print(f"    Windows (PS)   : {C.WARN}$env:ANTHROPIC_API_KEY=\"sk-ant-xxx...\"{C.RESET}")
        print(f"    Mac/Linux      : {C.WARN}export ANTHROPIC_API_KEY=\"sk-ant-xxx...\"{C.RESET}\n")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # ── Session setup ──
    print_banner()
    history = []

    load_choice = input(f"  {C.MUTED}Load previous session? (y/N): {C.RESET}").strip().lower()
    if load_choice == "y":
        history = load_history()
        print(f"  {C.SUCCESS}✓ Loaded {len(history)} messages from last session.{C.RESET}\n")
    else:
        print(f"  {C.MUTED}Starting fresh session.{C.RESET}\n")

    print(f"  {C.MUTED}─────────────────────────────────────────────────────{C.RESET}")

    # ── Conversation loop ──
    while True:
        try:
            user_input = input(f"\n  {C.ACCENT}{C.BOLD}You ▸ {C.RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n\n  {C.MUTED}Session ended. Goodbye!{C.RESET}\n")
            save_history(history)
            break

        if not user_input:
            continue

        # Commands
        if user_input.startswith("/"):
            cmd = user_input.lower()
            if cmd == "/quit" or cmd == "/exit":
                print(f"\n  {C.MUTED}Saving & exiting...{C.RESET}\n")
                save_history(history)
                break
            elif cmd == "/tools":
                show_tools()
            elif cmd == "/clear":
                history = []
                print(f"  {C.SUCCESS}✓ Conversation cleared.{C.RESET}")
            elif cmd == "/save":
                save_history(history)
                print(f"  {C.SUCCESS}✓ Saved to {HISTORY_FILE}{C.RESET}")
            elif cmd == "/history":
                if not history:
                    print(f"  {C.MUTED}No history yet.{C.RESET}")
                else:
                    for i, msg in enumerate(history):
                        role = msg["role"].upper()
                        content = msg["content"]
                        if isinstance(content, str):
                            preview = content[:80]
                        elif isinstance(content, list):
                            texts = [b.get("text", "") if isinstance(b, dict) else getattr(b, "text", "") for b in content]
                            preview = " ".join(texts)[:80]
                        else:
                            preview = str(content)[:80]
                        print(f"  {C.MUTED}[{i}] {role}: {preview}...{C.RESET}")
            else:
                print(f"  {C.WARN}Unknown command. Try /tools, /clear, /save, /history, /quit{C.RESET}")
            continue

        # Agent call
        try:
            print_thinking()
            response = run_agent(user_input, history, client)
            print_agent_response(response)
        except anthropic.AuthenticationError:
            print(f"\n  {C.ERROR}✗ Invalid API key. Check your ANTHROPIC_API_KEY.{C.RESET}\n")
        except anthropic.RateLimitError:
            print(f"\n  {C.WARN}⚠ Rate limit hit. Please wait a moment and retry.{C.RESET}\n")
        except anthropic.APIError as e:
            print(f"\n  {C.ERROR}✗ API error: {e}{C.RESET}\n")
        except Exception as e:
            print(f"\n  {C.ERROR}✗ Unexpected error: {e}{C.RESET}\n")


if __name__ == "__main__":
    main()
