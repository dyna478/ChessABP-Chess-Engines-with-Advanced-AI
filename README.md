## Chess Engine + Lichess Bot (from notebook)

This project contains a Python chess engine (alpha-beta search with a Berliner-style evaluation)
and a Lichess bot, originally implemented in a Jupyter notebook and now organized as a
reusable Python package / script layout.

### Project structure

- `engine/`
  - `evaluation.py` – Berliner-style evaluator
  - `engine.py` – Alpha-beta engine with transposition table, quiescence search, etc.
- `bots/`
  - `lichess_bot.py` – Lichess bot that uses the engine
- `scripts/`
  - `test_engine.py` – simple tests of the engine (best move from start, mini matches)
  - `run_lichess_bot.py` – run the Lichess bot
  - `play_vs_stockfish.py` – play your engine vs Stockfish (UCI)
  - `play_vs_sunfish.py` – play your engine vs the Sunfish engine
  - `strength_tester_external.py` – quick strength test for any UCI engine vs random
  - `lichess_tournament.py` – simple tournament vs other Lichess bots (e.g. Maia)
  - `visualize_game_svg.py` – play a game and save the final position as SVG
  - `run_all.py` – menu to launch the main scripts from one place
- `Untitled29.ipynb` – original notebook (optionally move it into `notebooks/`)

### Installation

Create and activate a virtual environment (optional but recommended), then:

```bash
pip install -r requirements.txt
```

### Lichess token (IMPORTANT)

The bot needs a Lichess API token, but **you must NOT commit it to GitHub**.

1. Create a token on Lichess with bot permissions.
2. Set it as an environment variable, for example on Windows PowerShell:

```powershell
setx LICHESS_TOKEN "lip_your_token_here"
```

3. Open a new terminal so the variable is available.

The code will read it via the `LICHESS_TOKEN` environment variable.

### Running engine tests

```bash
python -m scripts.test_engine
```

### Running the Lichess bot

Make sure `LICHESS_TOKEN` is set, then:

```bash
python -m scripts.run_lichess_bot
```

### Running everything from a single menu

```bash
python -m scripts.run_all
```




