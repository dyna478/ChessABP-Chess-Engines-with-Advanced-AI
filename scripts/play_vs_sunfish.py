"""
Play your engine against the Sunfish engine.

This script expects the `sunfish` module to be importable.
In the original notebook, sunfish.py was downloaded directly from:
https://github.com/thomasahle/sunfish

You can either:
- place `sunfish.py` next to this script and `pip install .`, or
- add it to PYTHONPATH manually.
"""

import chess

from engine import AlphaBetaChessEngine


def play_vs_sunfish(your_engine: AlphaBetaChessEngine, games: int = 5):
    try:
        import sunfish
    except ImportError:
        print(
            "Could not import sunfish.\n"
            "Please download sunfish.py from https://github.com/thomasahle/sunfish "
            "and ensure it is importable (e.g., in the same folder or installed)."
        )
        return

    results = {"wins": 0, "losses": 0, "draws": 0}

    for game_num in range(games):
        board = chess.Board()
        your_color = chess.WHITE if game_num % 2 == 0 else chess.BLACK

        sunfish_pos = sunfish.Position(
            sunfish.initial, 0, (True, True), (True, True), 0, 0
        )
        sunfish_searcher = sunfish.Searcher()

        print(f"\n{'=' * 50}")
        print(f"Game {game_num + 1}/{games} - You: {'White' if your_color == chess.WHITE else 'Black'}")

        move_count = 0
        while not board.is_game_over() and move_count < 100:
            if board.turn == your_color:
                # Your engine's turn
                move = your_engine.find_best_move(board)
                if move is None:
                    break

                # Update sunfish position (flip coordinates as in the notebook)
                sunfish_move = (119 - move.from_square, 119 - move.to_square)
                sunfish_pos = sunfish_pos.move(sunfish_move)
            else:
                # Sunfish's turn
                move_score, sunfish_move = sunfish_searcher.search(sunfish_pos, secs=1)

                from_sq = 119 - sunfish_move[0]
                to_sq = 119 - sunfish_move[1]

                move = None
                for legal_move in board.legal_moves:
                    if (
                        legal_move.from_square == from_sq
                        and legal_move.to_square == to_sq
                    ):
                        move = legal_move
                        break

                if move is None:
                    print("Sunfish made illegal move!")
                    break

                sunfish_pos = sunfish_pos.move(sunfish_move)

            board.push(move)
            move_count += 1

        result = board.result()
        print(f"Result: {result} after {move_count} moves")

        if result == "1-0":
            results["wins" if your_color == chess.WHITE else "losses"] += 1
        elif result == "0-1":
            results["wins" if your_color == chess.BLACK else "losses"] += 1
        else:
            results["draws"] += 1

    print(f"\n{'=' * 60}")
    print("FINAL RESULTS vs Sunfish")
    print(f"Wins: {results['wins']} | Draws: {results['draws']} | Losses: {results['losses']}")
    print(f"Score: {results['wins'] + 0.5 * results['draws']}/{games}")
    print(f"Win Rate: {100 * results['wins'] / games:.1f}%")

    return results


def main() -> None:
    engine = AlphaBetaChessEngine(max_depth=4)
    engine.init_zobrist_table()
    play_vs_sunfish(engine, games=5)


if __name__ == "__main__":
    main()


