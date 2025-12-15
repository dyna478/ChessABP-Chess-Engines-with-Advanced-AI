import random
import chess
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Tuple, Optional

from .evaluation import BerlinerEvaluator


MATE_VALUE = 20000
MATE_THRESHOLD = 19000


class NodeType(Enum):
    EXACT = 1
    LOWER_BOUND = 2
    UPPER_BOUND = 3


@dataclass
class TranspositionEntry:
    depth: int
    score: int
    node_type: NodeType
    best_move: Optional[chess.Move]
    age: int


class AlphaBetaChessEngine:
    def __init__(self, max_depth: int = 5):
        self.max_depth = max_depth
        self.transposition_table: Dict[int, TranspositionEntry] = {}
        self.killer_moves: Dict[int, List[chess.Move]] = {}
        self.history_table: Dict[Tuple[int, int], int] = {}
        self.nodes_searched = 0
        self.tt_hits = 0
        self.pruning_count = 0
        self.current_age = 0

        for depth in range(self.max_depth + 10):
            self.killer_moves[depth] = []

        self.piece_values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 330,
            chess.ROOK: 500,
            chess.QUEEN: 900,
            chess.KING: 20000,
        }

        self.evaluator = BerlinerEvaluator()

    # --- Evaluation helpers ---

    def evaluate_position(self, board: chess.Board) -> int:
        return self.evaluator.evaluate(board)

    # --- Quiescence search ---

    def is_quiescent(self, board: chess.Board) -> bool:
        """
        Check if position is quiet (no captures, checks, or promotions)
        """
        if board.is_check():
            return False

        for move in board.legal_moves:
            if board.is_capture(move) or move.promotion:
                return False

        return True

    def quiescence_search(
        self, board: chess.Board, alpha: int, beta: int, depth: int = 0
    ) -> int:
        """
        Quiescence search to avoid horizon effect
        """
        self.nodes_searched += 1

        # Prevent infinite quiescence
        if depth >= 6:
            return self.evaluator.evaluate(board)

        # Stand pat evaluation
        stand_pat = self.evaluator.evaluate(board)

        # Beta cutoff (fail-high)
        if stand_pat >= beta:
            return beta

        # Delta pruning - if we're too far behind, skip
        BIG_DELTA = 975  # Queen value + margin
        if stand_pat < alpha - BIG_DELTA:
            return alpha

        # Update alpha
        if stand_pat > alpha:
            alpha = stand_pat

        # Generate and order tactical moves
        tactical_moves = self._generate_ordered_tactical_moves(board)

        for move in tactical_moves:
            # SEE pruning - skip obviously bad captures
            if board.is_capture(move) or board.is_en_passant(move):
                if self._see(board, move) < 0:  # Losing capture
                    continue

            board.push(move)
            score = -self.quiescence_search(board, -beta, -alpha, depth + 1)
            board.pop()

            if score >= beta:
                return beta

            if score > alpha:
                alpha = score

        return alpha

    def _generate_ordered_tactical_moves(self, board: chess.Board) -> List[chess.Move]:
        """
        Generate and order tactical moves (captures, checks, promotions)
        """
        moves: List[chess.Move] = []

        for move in board.legal_moves:
            if (
                board.is_capture(move)
                or board.is_en_passant(move)
                or board.gives_check(move)
                or move.promotion
            ):
                moves.append(move)

        # Order by MVV-LVA (Most Valuable Victim - Least Valuable Attacker)
        def move_score(m: chess.Move) -> int:
            score = 0

            # Handle en passant
            if board.is_en_passant(m):
                score += self.evaluator.base_values.get(chess.PAWN, 0) * 10
            else:
                # Captured piece value (victim)
                captured = board.piece_at(m.to_square)
                if captured:
                    score += self.evaluator.base_values.get(captured.piece_type, 0) * 10

            # Attacker value (prefer using less valuable pieces)
            attacker = board.piece_at(m.from_square)
            if attacker:
                score -= self.evaluator.base_values.get(attacker.piece_type, 0)

            # Promotion bonus
            if m.promotion:
                score += 8000

            # Check bonus (but lower priority than good captures)
            if board.gives_check(m):
                score += 50

            return score

        moves.sort(key=move_score, reverse=True)
        return moves

    def _see(self, board: chess.Board, move: chess.Move) -> int:
        """
        Static Exchange Evaluation (SEE) using bitboard simulation.
        Safe and efficient - does NOT modify board state.
        Simulates the entire capture sequence on the target square.
        Returns positive if capture wins material, negative if loses.
        """
        values = self.evaluator.base_values

        # 1. Initial Setup
        to_square = move.to_square
        from_square = move.from_square
        side_to_move = board.turn

        # Get the initial attacker and victim
        attacker_piece = board.piece_at(from_square)
        if board.is_en_passant(move):
            victim_piece = chess.Piece(chess.PAWN, not side_to_move)
        else:
            victim_piece = board.piece_at(to_square)

        if attacker_piece is None or victim_piece is None:
            return 0

        # 2. Simulate the sequence using bitboards (no board.push/pop)
        gain = [values.get(victim_piece.piece_type, 0)]
        occupied = board.occupied  # This is an int bitboard
        occupied ^= 1 << from_square  # Remove the attacker (XOR to toggle bit)

        piece_on_square = attacker_piece

        while True:
            side_to_move = not side_to_move

            attackers_bb = board.attackers(side_to_move, to_square)
            attackers = attackers_bb & chess.SquareSet(occupied)

            if not attackers:
                break

            # Find the least valuable attacker
            least_valuable_sq: Optional[int] = None
            min_value = float("inf")

            for sq in attackers:
                piece = board.piece_at(sq)
                if piece:
                    val = values.get(piece.piece_type, 0)
                    if val < min_value:
                        min_value = val
                        least_valuable_sq = sq

            if least_valuable_sq is None:
                break

            # This attacker recaptures
            occupied ^= 1 << least_valuable_sq  # Remove this attacker
            gain.append(values.get(piece_on_square.piece_type, 0))
            piece_on_square = board.piece_at(least_valuable_sq)

        # 3. Calculate final score from the gain list
        while len(gain) > 1:
            gain[-2] = -max(-gain[-2], gain[-1])
            gain.pop()

        return gain[0]

    # --- Killer & history moves ---

    def store_killer_move(self, move: chess.Move, depth: int) -> None:
        """Store killer move for move ordering"""
        if depth not in self.killer_moves:
            self.killer_moves[depth] = []

        if move not in self.killer_moves[depth]:
            self.killer_moves[depth].insert(0, move)
            if len(self.killer_moves[depth]) > 2:
                self.killer_moves[depth].pop()

    def update_history(self, move: chess.Move, depth: int) -> None:
        """Update simple history heuristic table"""
        move_key = (move.from_square, move.to_square)
        bonus = min(depth * depth, 1000)  # Cap the bonus
        self.history_table[move_key] = self.history_table.get(move_key, 0) + bonus

    # --- Zobrist hashing & transposition table ---

    def init_zobrist_table(self) -> None:
        """Initialise Zobrist hash tables"""
        random.seed(42)  # Fixed seed for reproducibility
        self.zobrist_table: Dict[Tuple[int, int, bool], int] = {}

        # Piece positions
        for square in chess.SQUARES:
            for piece_type in range(1, 7):  # PAWN=1 to KING=6
                for color in [chess.WHITE, chess.BLACK]:
                    self.zobrist_table[(square, piece_type, color)] = random.getrandbits(64)

        # En passant files (8 files)
        self.zobrist_ep = [random.getrandbits(64) for _ in range(8)]

        # Castling rights (4 bits: white kingside, white queenside, black kingside, black queenside)
        self.zobrist_castling = [random.getrandbits(64) for _ in range(4)]

        # Side to move
        self.zobrist_side = random.getrandbits(64)

    def compute_zobrist_hash(self, board: chess.Board) -> int:
        """Compute Zobrist hash for the board"""
        h = 0

        # Hash pieces
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                h ^= self.zobrist_table[(square, piece.piece_type, piece.color)]

        # Hash en passant
        if board.ep_square is not None:
            h ^= self.zobrist_ep[chess.square_file(board.ep_square)]

        # Hash castling rights (iterate through each castling right)
        castling = board.castling_rights
        for i in range(4):
            if castling & (1 << i):
                h ^= self.zobrist_castling[i]

        # Hash side to move
        if board.turn == chess.BLACK:
            h ^= self.zobrist_side

        return h

    def store_transposition(
        self,
        board: chess.Board,
        depth: int,
        score: int,
        node_type: NodeType,
        best_move: Optional[chess.Move],
        ply_from_root: int,
    ) -> None:
        """Store an entry in the transposition table"""
        key = self.compute_zobrist_hash(board)

        # Adjust mate scores for distance independence
        adjusted_score = self._adjust_mate_score(score, ply_from_root, store=True)

        # Replace if new entry is deeper or table is not full
        if key not in self.transposition_table or depth >= self.transposition_table[key].depth:
            self.transposition_table[key] = TranspositionEntry(
                depth=depth,
                score=adjusted_score,
                node_type=node_type,
                best_move=best_move,
                age=self.current_age,
            )

    def probe_transposition(
        self, board: chess.Board, depth: int, alpha: int, beta: int, ply_from_root: int
    ) -> Tuple[Optional[int], Optional[chess.Move]]:
        """Probe transposition table"""
        key = self.compute_zobrist_hash(board)
        if key not in self.transposition_table:
            return None, None

        entry = self.transposition_table[key]
        self.tt_hits += 1

        # Adjust mate scores back
        score = self._adjust_mate_score(entry.score, ply_from_root, store=False)

        if entry.depth >= depth:
            if entry.node_type == NodeType.EXACT:
                return score, entry.best_move
            elif entry.node_type == NodeType.LOWER_BOUND and score >= beta:
                return score, entry.best_move
            elif entry.node_type == NodeType.UPPER_BOUND and score <= alpha:
                return score, entry.best_move

        return None, entry.best_move

    def _adjust_mate_score(self, score: int, ply_from_root: int, store: bool) -> int:
        """Adjust mate scores to be distance-independent"""
        if store:
            # When storing: convert depth-relative mate to absolute
            if score > MATE_THRESHOLD:
                return score + ply_from_root
            elif score < -MATE_THRESHOLD:
                return score - ply_from_root
        else:
            # When retrieving: convert absolute mate back to current depth
            if score > MATE_THRESHOLD:
                return score - ply_from_root
            elif score < -MATE_THRESHOLD:
                return score + ply_from_root
        return score

    # --- Alpha-beta search & move selection ---

    def find_best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """
        Find best move using iterative deepening with alpha-beta search.
        """
        best_move: Optional[chess.Move] = None

        # Iterative deepening
        for current_depth in range(1, self.max_depth + 1):
            self.nodes_searched = 0
            self.tt_hits = 0

            best_score = -float("inf")
            alpha = -float("inf")
            beta = float("inf")

            # Get legal moves
            moves = list(board.legal_moves)
            if not moves:
                return None

            # Move ordering: previous best move first
            if best_move and best_move in moves:
                moves.remove(best_move)
                moves.insert(0, best_move)

            # Search each root move
            for move in moves:
                board.push(move)
                # Start with ply_from_root=1 since we made a move
                score = -self.alpha_beta_search(
                    board, current_depth - 1, -beta, -alpha, ply_from_root=1
                )
                board.pop()

                if score > best_score:
                    best_score = score
                    best_move = move
                    alpha = score

            print(
                f"Depth {current_depth}: {best_move} | Score: {best_score} | "
                f"Nodes: {self.nodes_searched} | TT hits: {self.tt_hits}"
            )

        return best_move

    def alpha_beta_search(
        self,
        board: chess.Board,
        depth: int,
        alpha: int,
        beta: int,
        ply_from_root: int = 0,
    ) -> int:
        """Main alpha-beta search with negamax"""
        self.nodes_searched += 1

        # Terminal checks
        if board.is_checkmate():
            return -MATE_VALUE + ply_from_root

        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        # Probe TT
        tt_score, tt_move = self.probe_transposition(board, depth, alpha, beta, ply_from_root)
        if tt_score is not None:
            return tt_score

        # Quiescence at leaf
        if depth <= 0:
            return self.quiescence_search(board, alpha, beta, depth=0)

        # Order moves (could be improved with killer/history/TT move)
        moves = list(board.legal_moves)

        best_score = -float("inf")
        best_move: Optional[chess.Move] = None
        node_type = NodeType.UPPER_BOUND

        for move in moves:
            board.push(move)
            score = -self.alpha_beta_search(
                board, depth - 1, -beta, -alpha, ply_from_root + 1
            )
            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

                if score > alpha:
                    alpha = score
                    node_type = NodeType.EXACT

                    if score >= beta:
                        node_type = NodeType.LOWER_BOUND
                        if not board.is_capture(move):
                            self.store_killer_move(move, ply_from_root)
                        break

        # Store in TT
        self.store_transposition(board, depth, best_score, node_type, best_move, ply_from_root)

        return best_score



