# Neuro-Symbolic Alignment of Business Processes

This repository contains the prototype for a neuro-symbolic architecture that aligns natural language business rules with formal BPMN 2.0 models. 

Unlike traditional NLP approaches (e.g., SBERT, Cosine Similarity) that ignore graph topology, this approach combines the semantic reasoning of Large Language Models (LLMs) with the mathematical rigor of Petri Nets.

## Architecture
The pipeline consists of three main components:
1. **Semantic Mapper:** LangGraph-based agent that grounds text phrases to specific BPMN `node_id`s.
2. **Logic Translator:** Agent that formalizes natural language rules into DECLARE constraints.
3. **Symbolic Verifier:** Deterministic engine using `pm4py` to simulate Petri Net state spaces and verify traces against the extracted constraints.

## Getting Started

### Prerequisites
- Python 3.9+
- [uv](https://github.com/astral-sh/uv) (Package manager)
- Graphviz (System dependency for Petri Net visualization)

### Installation
1. Clone the repository:
```bash
git clone [https://github.com/yourusername/neuro-symbolic-process-alignment.git](https://github.com/yourusername/neuro-symbolic-process-alignment.git)
cd neuro-symbolic-process-alignment
```

2. Install dependencies:

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

3. Set up environment variables:
Copy .env.example to .env and add your Google Gemini API key.

Usage
Run the end-to-end verification pipeline:

```bash
python src/verifier.py
```

### Limitations & Future Work
- Currently testing with strictly sound BPMN models.
- Handling of complex inclusive OR-joins requires further model normalization.
- Future updates will include an Agentic Reflection Loop for self-correcting constraints.