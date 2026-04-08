# Bureaucracy Navigation Environment

> *An OpenEnv-compatible evaluation environment where AI agents navigate real-world government administrative processes.*

---

## Problem Statement

Government bureaucracy is one of the most universally frustrating human experiences. Forms that must be filled in a specific order. Documents that depend on other documents. Processing delays that last days. Rejections that send you back to step one. Conditional requirements that only apply to certain business types. Rules that aren't written anywhere.

For AI agents, this is a genuinely hard reasoning problem — and almost no existing benchmarks model it realistically.

---

## Why Bureaucracy is Hard for AI

| Challenge | Why it matters |
|---|---|
| **Document dependencies** | You cannot fill Form A without Document B, which requires visiting Office C first |
| **Order sensitivity** | A medical certificate must predate the application form — order violations cause rejections |
| **Hidden rules** | "Trade license optional for sole proprietors" is not stated anywhere in the form |
| **Processing delays** | The agent must reason about time-gated states, not just actions |
| **Rejection recovery** | A wrong submission doesn't end the game — the agent must recover gracefully |
| **Ambiguous multi-path workflows** | The hard task has multiple equally valid completion paths |

---

## Solution: This Environment

The Bureaucracy Navigation Environment provides:

- **Realistic state**: Documents the user has, documents missing, application status, processing delays
- **Two action types**: `suggest_step` (tell the user what to do) and `ask_question` (clarify requirements)
- **Rejection system**: Missing documents trigger realistic rejections *without* ending the episode
- **Processing delays**: States like `verification_pending` and `approval_pending` require the agent to wait
- **Hidden rules**: Agents that discover optional paths are rewarded through efficiency bonuses
- **Deterministic grading**: Reproducible scores across completion, correctness, efficiency, and ordering

---

## Task Descriptions

### 🟢 Easy — Passport Application

The user needs a first-time passport. They have most documents but are missing address proof. The process is linear and predictable.

- **Missing document**: 1 (address proof)
- **Steps**: 7 optimal
- **Delay**: Police verification (2 turns)
- **Hidden rule**: Voter ID can substitute for address proof

### 🟡 Medium — Driving License Renewal

The user's license expired 45 days ago. The renewal process differs from a fresh application, requires a medical fitness certificate *before* the form is filled, and includes a higher late-renewal fee.

- **Missing documents**: 3 (address proof, medical certificate, fee receipt)
- **Steps**: 8 optimal
- **Order matters**: Medical cert must precede form completion
- **Hidden rule**: Online-only renewal available via Sarathi portal

### 🔴 Hard — Business License Approval

A new retail shop requires multiple overlapping licenses. The agent must determine which licenses are mandatory, which are optional, and navigate a parallel (non-linear) approval workflow.

- **Missing documents**: 6 mandatory, 3 optional (conditionally)
- **Steps**: 10 optimal, up to 40 max
- **Multiple valid paths**: GST and shop establishment can proceed in parallel
- **Hidden rules**:
  - Trade license optional for sole proprietors (turnover < ₹20L)
  - FSSAI only for food businesses
  - Fire NOC only for premises > 500 sq ft

---

## Reward Design

| Event | Reward |
|---|---|
| Correct step suggested | +0.3 |
| Useful clarifying question | +0.2 |
| Wrong step for current state | -0.3 |
| Submission with missing documents | -0.5 |
| Episode completion | +1.0 |
| Clean completion (zero rejections) | +0.5 bonus |
| Each extra step beyond optimal | -0.05 |
| Repeated action (loop detection) | -0.2 |

**Grading dimensions** (deterministic, 0.0–1.0):

| Dimension | Weight | Description |
|---|---|---|
| Completion | 40% | Did the episode reach a terminal state? |
| Correctness | 25% | How many rejections occurred? |
| Efficiency | 20% | How close to optimal step count? |
| Ordering | 15% | Were steps visited in the correct sequence? |

---

## Project Structure

```
bureaucracy-env/
├── env/
│   ├── __init__.py
│   ├── models.py          # Typed dataclasses: Action, Observation, EpisodeState
│   ├── environment.py     # BureaucracyEnvironment (reset/step/state)
│   ├── tasks.py           # Three task definitions
│   └── grader.py          # Deterministic per-task graders
├── inference.py           # Agent loop with strict logging
├── openenv.yaml           # Environment metadata
├── Dockerfile
└── README.md
```

---

## Setup & Running

### Local (Python 3.10+)

```bash
# Install dependencies
pip install openai pyyaml

# Set environment variables
export API_BASE_URL="https://api.openai.com/v1"
export MODEL_NAME="gpt-4o-mini"
export HF_TOKEN="your-api-key"

# Run a task
python inference.py passport_application
python inference.py driving_license_renewal
python inference.py business_license_approval
```

### Docker

```bash
docker build -t bureaucracy-env .

docker run \
  -e API_BASE_URL="https://api.openai.com/v1" \
  -e MODEL_NAME="gpt-4o-mini" \
  -e HF_TOKEN="your-api-key" \
  bureaucracy-env python inference.py business_license_approval
```

### Using Hugging Face Inference

```bash
export API_BASE_URL="https://api-inference.huggingface.co/v1"
export MODEL_NAME="meta-llama/Llama-3.1-8B-Instruct"
export HF_TOKEN="hf_your_token_here"

python inference.py driving_license_renewal
```

---

## Log Format

```
[START] task=passport_application env=BureaucracyNavigationEnvironment model=gpt-4o-mini
[STEP] step=1 action="Check what documents the user already has" reward=0.30 done=false error=null
[STEP] step=2 action="Guide user to obtain an address proof document" reward=0.30 done=false error=null
[STEP] step=3 action="Help user fill the DS-11 application form" reward=0.30 done=false error=null
...
[END] success=true steps=9 score=0.8750 rewards=0.30,0.30,0.30,...
```

---

## Programmatic Usage

```python
from env import BureaucracyEnvironment, Action, ActionType, grade

env = BureaucracyEnvironment("business_license_approval")
obs = env.reset()

action = Action(
    action_type=ActionType.SUGGEST_STEP,
    content="Assess what business licenses are required for a retail shop",
)
obs, reward, done, info = env.step(action)

print(obs.current_step)
print(obs.missing_documents)
print(f"Reward: {reward}, Done: {done}")

# Grade the episode
state = env.state()
result = grade("business_license_approval", state, [])
print(f"Score: {result.score:.4f}")
```

---

## Design Principles

1. **Realism over simplicity**: Tasks mirror actual Indian government processes with real document names and real dependencies.
2. **Graceful degradation**: Rejections are informative, not terminal. Agents learn from mistakes.
3. **No single correct path**: Especially in the hard task, multiple valid orderings exist.
4. **Transparent grading**: Every score component is independently auditable.
5. **Minimal dependencies**: Only `openai` and `pyyaml` required beyond the standard library.

---

## License

MIT
