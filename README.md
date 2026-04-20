# EvoPrompt 🧬

**Evolutionary & Adversarial Prompt Intelligence Engine**

EvoPrompt is an advanced AI tool designed to automatically evolve, attack, and score your system and user prompts. Powered by a robust FastAPI backend and the ultra-fast Groq API (using the `llama-3.3-70b-versatile` model), EvoPrompt transforms a basic seed prompt into highly specific, bulletproof variations.

## Features ✨

- **🧬 Autonomous Evolution**: Takes your initial baseline prompt and mutates it into 4 distinct, highly-specific variations.
- **⚔️ Adversarial Auditing**: Uses an adversarial AI agent to critique the generated output of each prompt, identifying logical flaws and weak assumptions.
- **📊 Intelligent Scoring**: Ranks each prompt out of 10 across four core metrics: *Clarity*, *Robustness*, *Resistance*, and *Practicality*.
- **🖥️ Beautiful UI**: A sleek, futuristic glassmorphic user interface featuring glowing neon accents and smooth animations.
- **📡 Live Streaming**: Real-time progress updates streamed directly from the FastAPI backend to the frontend using Server-Sent Events (SSE).

## Tech Stack 🛠️

- **Backend**: Python, FastAPI, Uvicorn, HTTPX (Asynchronous REST API)
- **Frontend**: Vanilla HTML, CSS (Glassmorphism & CSS Animations), JavaScript
- **AI Engine**: Groq API (`llama-3.3-70b-versatile`)

## Installation & Setup 🚀

1. **Clone the repository** (if applicable) or navigate to the project directory:
   ```bash
   cd EvoPrompt
   ```

2. **Install Dependencies**:
   It is recommended to use a virtual environment. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
   *(Dependencies include: `fastapi`, `uvicorn`, `httpx`, `pydantic`)*

3. **Configure the API Key**:
   In `main.py`, ensure that your Groq API key is set in the `GROQ_API_KEY` variable:
   ```python
   GROQ_API_KEY = "your_groq_api_key_here"
   ```

4. **Run the Application**:
   Start the FastAPI development server:
   ```bash
   python main.py
   ```
   *Alternatively, you can run it directly with uvicorn:*
   ```bash
   uvicorn main:app --reload
   ```

5. **Open the App**:
   Navigate to [http://127.0.0.1:8000](http://127.0.0.1:8000) in your web browser.

## How It Works 🧠

1. **Seed Input**: You enter a simple prompt (e.g., *"Write a story about a robot"*).
2. **Mutation**: The system expands this into multiple complex constraints and formats.
3. **Execution & Attack**: Each mutated prompt is executed. The AI then acts as an adversary to poke holes in the prompt's output.
4. **Evaluation**: A final evaluator scores the prompt based on how well it survived the adversarial attack.
5. **Survival of the Fittest**: The best prompts are highlighted in green ("Survived"), while weaker ones are marked in red ("Eliminated").

---
*Designed & Developed by [DenoCrispin X AntiGravity](https://github.com/xaevx)*
