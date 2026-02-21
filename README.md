# Cognify CLI

A local-LLM powered command-line planner that turns messy brain dumps into structured tasks and a prioritized plan.

## Requirements
- Python 3.10+
- Ollama
- Model: `phi3:latest`


## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install requests pydantic
ollama pull phi3
``` 

## Run
```bash
python cogify.py
```
Paste your tasks and enter again for a new line.

