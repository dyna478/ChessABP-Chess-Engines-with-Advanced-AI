import chess

from engine import AlphaBetaChessEngine


def simple_best_move_demo() -> None:
    print("=== Best move from starting position ===")
    board = chess.Board()
    engine = AlphaBetaChessEngine(max_depth=5)
    engine.init_zobrist_table()

    print(board)
    best_move = engine.find_best_move(board)
    print(f"Best move: {best_move}")
    if best_move:
        board.push(best_move)
        print("\nAfter best move:")
        print(board)


def play_vs_random(num_games: int = 2, max_depth: int = 4) -> None:
    """Play a few games vs random moves as a quick smoke test."""
    import random

    engine = AlphaBetaChessEngine(max_depth=max_depth)
    engine.init_zobrist_table()

    for game_idx in range(num_games):
        print(f"\n=== Game {game_idx + 1} vs random ===")
        board = chess.Board()
        moves = 0
        while not board.is_game_over() and moves < 100:
            if board.turn:  # White = our engine
                move = engine.find_best_move(board)
                if move is None:
                    break
            else:
                legal_moves = list(board.legal_moves)
                move = random.choice(legal_moves) if legal_moves else None
                if move is None:
                    break

            board.push(move)
            moves += 1

        print(board)
        print(f"Result: {board.result()} after {moves} moves")


if __name__ == "__main__":
    simple_best_move_demo()
    play_vs_random()


