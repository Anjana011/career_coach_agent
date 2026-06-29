# 🤖 CAREER-COACH: Self-Sustaining Career & Resume AI Agent

CAREER-COACH is an autonomous, terminal-based career coaching and resume optimization framework powered by Claude (`claude-sonnet-4-6`). Designed around an interactive agentic loop, it features specialized functional schemas that collaborate to evaluate professional profiles, calculate ATS tracking indices, generate high-conversion cold outreach, and conduct dynamic mock interviews with automated JSON history serialization.

---

## 🏗️ System Architecture

The CAREER-COACH agent operates with a ReAct-style (Reasoning and Acting) engineering loop. It takes raw user text prompts, processes thoughts internally, executes isolated tooling operations concurrently, observes the feedback loop, and yields data-driven career advice.

### 🤖 Meet the System Tools

#### 🔍 `analyze_resume_bullet` (Static Bullet Optimization)
* **Role:** Locates structural and stylistic anomalies within resume text fields.
* **Capabilities:** Transforms passive points into action-verb-led, quantified achievements using the professional STAR strategy.

#### 📊 `score_ats_fit` (Recruiter Matching Engine)
* **Role:** Cross-references user profile scripts against raw target job descriptions.
* **Capabilities:** Outputs a match rating out of 100, maps successfully identified keywords, isolates missing terms, and flags top architectural improvements.

#### 📬 `generate_cold_email` (Outreach Automation Engine)
* **Role:** Generates punchy, personalized cold networking or job application assets under 150 words.
* **Capabilities:** Automatically matches target company metadata to user background layers for maximal response rates.

#### 💬 `mock_interview_question` (Dynamic Diagnostic Simulator)
* **Role:** Generates technical, behavioral, situational, or HR interview queries tailored to specific tech positions.
* **Capabilities:** Dynamically grades raw terminal user responses out of 10 based on strict STAR methodology feedback matrices.

#### 🗺️ `career_roadmap` (Progressive Development Feed)
* **Role:** Generates a personalized 3-month career action plan based on standard user experience tiers.
* **Capabilities:** Maps week-by-week upskilling milestones alongside real-world portfolio project ideas and certifications.

---

## 🚀 Key Use Cases

* **Automated Resume Auditing:** Input single or multi-line job experience bullet points directly into the terminal to receive optimized, ATS-ready replacements instantly.
* **Interactive Interview Mocking:** Launch full interactive loops to dynamically test response quality, receive analytical breakdowns, and polish verbal engineering delivery.
* **Upskilling Roadmap Generation:** Input your technical stack alongside a target industry title to synthesize structured monthly learning tracks.

---

## 🛠️ Installation & Setup

### Prerequisites
* Python 3.11 or higher installed on your local host environment.
* A valid credential key from the Anthropic Developer Console.

### 1. Clone & Install
```bash
git clone [https://github.com/Anjana011/career-coach-agent.git](https://github.com/Anjana011/career-coach-agent.git)
cd career-coach-agent
pip install anthropic
