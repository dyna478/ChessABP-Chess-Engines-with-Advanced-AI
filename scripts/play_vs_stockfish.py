import os
import sys
import time

import chess
import chess.engine

from engine import AlphaBetaChessEngine


def play_vs_stockfish(your_engine: AlphaBetaChessEngine, stockfish_path: str, depth: int = 5) -> str:
    """
    Play your engine (White) against Stockfish (Black).

    stockfish_path can be provided via argument or the STOCKFISH_PATH env var.
    """
    stockfish = chess.engine.SimpleEngine.popen_uci(stockfish_path)
    stockfish.configure({"Skill Level": depth})  # 0-20, lower = weaker

    board = chess.Board()
    moves = 0

    print("Playing: Your engine (White) vs Stockfish (Black)\n")

    try:
        while not board.is_game_over() and moves < 100:
            print(f"\nMove {moves + 1}")
            print(board, "\n")

            if board.turn == chess.WHITE:
                # Your engine
                print("Your engine thinking...")
                move = your_engine.find_best_move(board)
                if move is None:
                    print("No move found, aborting.")
                    break
                print(f"Your move: {move}")
            else:
                # Stockfish
                print("Stockfish thinking...")
                result = stockfish.play(board, chess.engine.Limit(depth=depth))
                move = result.move
                print(f"Stockfish move: {move}")

            board.push(move)
            moves += 1
    finally:
        stockfish.quit()

    print("\n" + "=" * 50)
    print(f"Game Over: {board.result()}")
    print(f"Moves: {moves}")

    if board.is_checkmate():
        winner = "Your engine" if not board.turn else "Stockfish"
        print(f"{winner} won by checkmate!")
    elif board.is_stalemate():
        print("Draw by stalemate")

    return board.result()


def main() -> None:
    # Resolve Stockfish path from CLI or env var
    stockfish_path = None
    if len(sys.argv) > 1:
        stockfish_path = sys.argv[1]
    else:
        stockfish_path = os.environ.get("STOCKFISH_PATH")

    if not stockfish_path:
        print(
            "Please provide the path to the Stockfish executable as an argument, "
            "or set the STOCKFISH_PATH environment variable."
        )
        return

    engine = AlphaBetaChessEngine(max_depth=5)
    engine.init_zobrist_table()

    start = time.time()
    result = play_vs_stockfish(engine, stockfish_path, depth=5)
    elapsed = time.time() - start

    print(f"\nResult: {result} (elapsed {elapsed:.1f}s)")


if __name__ == "__main__":
    main()


