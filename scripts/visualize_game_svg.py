"""
Visualize a game between your engine and a simple opponent,
printing moves in SAN and saving the final position as an SVG file.
"""

from pathlib import Path

import chess
import chess.svg

from engine import AlphaBetaChessEngine


class SimpleOpponent:
    """Very simple minimax opponent, adapted from your notebook."""

    def __init__(self, depth: int = 2):
        self.depth = depth
        self.piece_values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 330,
            chess.ROOK: 500,
            chess.QUEEN: 900,
            chess.KING: 20000,
        }

    def evaluate(self, board: chess.Board) -> int:
        if board.is_checkmate():
            return -20000 if board.turn else 20000
        if board.is_stalemate():
            return 0

        score = 0
        for piece_type in self.piece_values:
            score += len(board.pieces(piece_type, chess.WHITE)) * self.piece_values[piece_type]
            score -= len(board.pieces(piece_type, chess.BLACK)) * self.piece_values[piece_type]

        return score if board.turn == chess.WHITE else -score

    def minimax(self, board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool) -> int:
        if depth == 0 or board.is_game_over():
            return self.evaluate(board)

        if maximizing:
            max_eval = -float("inf")
            for move in board.legal_moves:
                board.push(move)
                eval_ = self.minimax(board, depth - 1, alpha, beta, False)
                board.pop()
                max_eval = max(max_eval, eval_)
                alpha = max(alpha, eval_)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float("inf")
            for move in board.legal_moves:
                board.push(move)
                eval_ = self.minimax(board, depth - 1, alpha, beta, True)
                board.pop()
                min_eval = min(min_eval, eval_)
                beta = min(beta, eval_)
                if beta <= alpha:
                    break
            return min_eval

    def find_best_move(self, board: chess.Board) -> chess.Move | None:
        best_move = None
        best_value = -float("inf") if board.turn == chess.WHITE else float("inf")

        for move in board.legal_moves:
            board.push(move)
            value = self.minimax(
                board, self.depth - 1, -float("inf"), float("inf"), board.turn == chess.WHITE
            )
            board.pop()

            if board.turn == chess.WHITE:
                if value > best_value:
                    best_value = value
                    best_move = move
            else:
                if value < best_value:
                    best_value = value
                    best_move = move

        return best_move


def visualize_single_game(output_svg: str = "final_position.svg") -> None:
    board = chess.Board()
    your_engine = AlphaBetaChessEngine(max_depth=4)
    your_engine.init_zobrist_table()
    opponent = SimpleOpponent(depth=2)

    print("🎮 Visualizing Game: Your Engine (White) vs Simple Opponent (Black)\n")

    move_num = 0
    while not board.is_game_over() and move_num < 50:
        if board.turn == chess.WHITE:
            move = your_engine.find_best_move(board)
        else:
            move = opponent.find_best_move(board)

        if move is None:
            break

        print(f"Move {move_num // 2 + 1}: {board.san(move)}")
        board.push(move)
        move_num += 1

    svg_data = chess.svg.board(board=board, size=400)
    Path(output_svg).write_text(svg_data, encoding="utf-8")

    print(f"\nResult: {board.result()}")
    print(f"Total moves: {move_num}")
    print(f"Final position SVG saved to: {output_svg}")


if __name__ == "__main__":
    visualize_single_game()


