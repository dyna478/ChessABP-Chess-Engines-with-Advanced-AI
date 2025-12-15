"""
Strength tester for an external UCI engine (e.g. Stockfish).

This is adapted from your notebook cell that tested a generic engine via python-chess.
It does NOT use your AlphaBetaChessEngine, but any UCI engine you point it to.
"""

import os
import sys
import time

import chess
import chess.engine


def create_uci_engine(path: str) -> chess.engine.SimpleEngine:
    return chess.engine.SimpleEngine.popen_uci(path)


def play_game_vs_random(engine: chess.engine.SimpleEngine, engine_is_white: bool = True, time_per_move: float = 0.5):
    """Engine plays against random moves"""
    import random

    board = chess.Board()
    engine_score = 0.0
    moves_count = 0

    while not board.is_game_over() and moves_count < 200:
        if (board.turn and engine_is_white) or (not board.turn and not engine_is_white):
            # Engine's turn
            result = engine.play(board, chess.engine.Limit(time=time_per_move))
            board.push(result.move)
        else:
            # Random move
            legal_moves = list(board.legal_moves)
            if not legal_moves:
                break
            random_move = random.choice(legal_moves)
            board.push(random_move)

        moves_count += 1

    result = board.result()
    if (result == "1-0" and engine_is_white) or (result == "0-1" and not engine_is_white):
        engine_score = 1.0
    elif result == "1/2-1/2":
        engine_score = 0.5

    return engine_score, moves_count, board.fen()


def main() -> None:
    if len(sys.argv) > 1:
        engine_path = sys.argv[1]
    else:
        engine_path = os.environ.get("UCI_ENGINE_PATH") or os.environ.get("STOCKFISH_PATH")

    if not engine_path:
        print(
            "Please provide a UCI engine path as first argument, or set UCI_ENGINE_PATH / STOCKFISH_PATH."
        )
        return

    engine = create_uci_engine(engine_path)
    print("♟️  CHESS ENGINE STRENGTH TESTER\n")

    try:
        print("=" * 50)
        print("TEST 1: Engine vs Random Moves")
        print("=" * 50)

        print("\nPlaying 2 games (1 as white, 1 as black)...\n")
        total_wins = 0.0
        for i in range(2):
            color = "White" if i == 0 else "Black"
            print(f"Game {i + 1}: Engine as {color}")
            start = time.time()
            wins, moves, _ = play_game_vs_random(engine, engine_is_white=(i == 0), time_per_move=0.5)
            elapsed = time.time() - start
            total_wins += wins
            status = "WIN" if wins == 1 else "DRAW" if wins == 0.5 else "LOSS"
            print(f"  Result: {status}")
            print(f"  Moves: {moves}, Time: {elapsed:.1f}s\n")

        print(f"Score vs Random: {total_wins}/2 ({total_wins * 50:.1f}%)\n")
    finally:
        engine.quit()


if __name__ == "__main__":
    main()


