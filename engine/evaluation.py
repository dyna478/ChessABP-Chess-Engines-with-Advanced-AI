import chess
from typing import Dict, Tuple, Set


class BerlinerEvaluator:
    """
    Hans Berliner's chess evaluation system implementation.
    Includes dynamic piece values, pawn structure analysis, and phase-based evaluation.
    """

    def __init__(self):
        # Base piece values (in centipawns, pawn = 100)
        self.base_values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 333,
            chess.ROOK: 510,
            chess.QUEEN: 880,
            chess.KING: 20000,
        }

        # Pawn advance bonus by rank (for white, flip for black)
        self.pawn_advance_bonus = {
            # Isolated pawns
            "isolated": {4: 5, 5: 30, 6: 110},
            # Connected pawns
            "connected": {4: 15, 5: 35, 6: 135},
            # Passed pawns
            "passed": {4: 30, 5: 55, 6: 110},
            # Passed & connected
            "passed_connected": {4: 55, 5: 155, 6: 255},
        }

        # Non-passed pawn values by rank and file (opening)
        self.pawn_value_opening = {
            # rank: {a/h file, b/g file, c/f file, d/e file}
            2: {"ah": -10, "bg": -15, "cf": -5, "de": -10},
            3: {"ah": -10, "bg": 5, "cf": 5, "de": 10},
            4: {"ah": -10, "bg": -5, "cf": 10, "de": 20},
            5: {"ah": -3, "bg": 3, "cf": 17, "de": 27},
            6: {"ah": 6, "bg": 12, "cf": 25, "de": 40},
        }

        # Non-passed pawn values (endgame)
        self.pawn_value_endgame = {
            2: {"ah": 20, "bg": 20, "cf": 20, "de": 20},
            3: {"ah": 20, "bg": 5, "cf": 5, "de": 15},
            4: {"ah": 25, "bg": 10, "cf": 0, "de": -5},
            5: {"ah": 33, "bg": 17, "cf": 7, "de": 0},
            6: {"ah": 45, "bg": 28, "cf": 18, "de": 5},
        }

    def evaluate(self, board: chess.Board) -> int:
        """
        Main evaluation function. Returns score in centipawns from white's perspective.
        Positive = white advantage, Negative = black advantage
        """
        if board.is_checkmate():
            return -20000 if board.turn else 20000

        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        score = 0

        # Determine game phase (0 = endgame, 1 = opening/middlegame)
        phase = self._calculate_phase(board)

        # Determine position type (open vs closed)
        position_type = self._analyze_position_type(board)

        # Evaluate material with position-dependent adjustments
        score += self._evaluate_material(board, position_type)

        # Evaluate pawn structure
        score += self._evaluate_pawns(board, phase)

        # Evaluate piece positioning
        score += self._evaluate_piece_positions(board, position_type)

        return score

    def _calculate_phase(self, board: chess.Board) -> float:
        """
        Calculate game phase: 1.0 = opening/middlegame, 0.0 = endgame
        Based on remaining material
        """
        total_material = 0

        for piece_type in [chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN]:
            total_material += len(board.pieces(piece_type, chess.WHITE))
            total_material += len(board.pieces(piece_type, chess.BLACK))

        # Maximum material: 4 knights, 4 bishops, 4 rooks, 2 queens = 14 pieces
        max_material = 14
        phase = min(1.0, total_material / max_material)

        return phase

    def _analyze_position_type(self, board: chess.Board) -> str:
        """
        Determine if position is 'open', 'closed', or 'neutral'
        Based on pawn structure and mobility
        """
        center_pawns = 0
        center_squares = [chess.D4, chess.E4, chess.D5, chess.E5]

        for square in center_squares:
            piece = board.piece_at(square)
            if piece and piece.piece_type == chess.PAWN:
                center_pawns += 1

        # Count pawn moves made (simplified: just count pawns not on starting rank)
        pawn_moves = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece and piece.piece_type == chess.PAWN:
                rank = chess.square_rank(square)
                if piece.color == chess.WHITE and rank > 1:
                    pawn_moves += 1
                elif piece.color == chess.BLACK and rank < 6:
                    pawn_moves += 1

        # Simple heuristic
        if center_pawns >= 3 and pawn_moves < 6:
            return "closed"
        elif center_pawns <= 1 and pawn_moves >= 8:
            return "open"
        else:
            return "neutral"

    def _evaluate_material(self, board: chess.Board, position_type: str) -> int:
        """
        Evaluate material with Berliner adjustments for position type
        """
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            multiplier = 1 if color == chess.WHITE else -1

            for piece_type in self.base_values:
                if piece_type == chess.KING:
                    continue

                pieces = board.pieces(piece_type, color)
                base_value = self.base_values[piece_type]

                for square in pieces:
                    value = base_value

                    # Apply Berliner position-type adjustments
                    if piece_type == chess.KNIGHT:
                        if position_type == "closed":
                            value = int(value * 1.5)  # +50% in closed
                        # Check if on rim
                        file = chess.square_file(square)
                        rank = chess.square_rank(square)
                        if file in [0, 7] or rank in [0, 7]:
                            value = int(value * 0.7)  # -30% on rim

                    elif piece_type == chess.BISHOP:
                        if position_type == "open":
                            value = int(value * 1.1)  # +10% in open
                        # Check for bad bishop (simplified)
                        if self._is_bad_bishop(board, square, color):
                            value = int(value * 0.85)  # -15% if bad

                    elif piece_type in [chess.ROOK, chess.QUEEN]:
                        if position_type == "open":
                            value = int(value * 1.1)  # +10% in open
                        elif position_type == "closed":
                            value = int(value * 0.9)  # -10% in closed

                    score += value * multiplier

        # Bishop pair bonus
        if len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2:
            score += 50
        if len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2:
            score -= 50

        return score

    def _is_bad_bishop(self, board: chess.Board, square: int, color: chess.Color) -> bool:
        """
        Check if bishop is 'bad' (blocked by own pawns on same color squares)
        """
        # Light square = rank + file is even, Dark square = rank + file is odd
        bishop_square_color = (chess.square_rank(square) + chess.square_file(square)) % 2
        blocked_count = 0

        for pawn_square in board.pieces(chess.PAWN, color):
            pawn_square_color = (chess.square_rank(pawn_square) + chess.square_file(pawn_square)) % 2
            if pawn_square_color == bishop_square_color:
                # Check if pawn is blocking bishop's mobility
                rank = chess.square_rank(pawn_square)
                if color == chess.WHITE and rank >= 3:
                    blocked_count += 1
                elif color == chess.BLACK and rank <= 4:
                    blocked_count += 1

        return blocked_count >= 3

    def _evaluate_pawns(self, board: chess.Board, phase: float) -> int:
        """
        Evaluate pawn structure with Berliner's detailed pawn analysis
        """
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            multiplier = 1 if color == chess.WHITE else -1
            pawns = board.pieces(chess.PAWN, color)

            for square in pawns:
                file = chess.square_file(square)
                rank = chess.square_rank(square)

                # Adjust rank for black (flip board)
                if color == chess.BLACK:
                    rank = 7 - rank

                # Determine pawn characteristics
                is_doubled = self._is_doubled_pawn(board, square, color)
                is_isolated = self._is_isolated_pawn(board, square, color)
                is_passed = self._is_passed_pawn(board, square, color)
                is_connected = self._is_connected_pawn(board, square, color)

                pawn_score = 0

                if is_passed:
                    # Passed pawn bonuses
                    if is_connected:
                        if rank in self.pawn_advance_bonus["passed_connected"]:
                            pawn_score += self.pawn_advance_bonus["passed_connected"][rank]
                    else:
                        if rank in self.pawn_advance_bonus["passed"]:
                            pawn_score += self.pawn_advance_bonus["passed"][rank]
                else:
                    # Non-passed pawn positional values
                    if 2 <= rank <= 6:
                        file_group = self._get_file_group(file)

                        # Blend opening and endgame values based on phase
                        opening_val = self.pawn_value_opening.get(rank, {}).get(file_group, 0)
                        endgame_val = self.pawn_value_endgame.get(rank, {}).get(file_group, 0)
                        pawn_score += int(opening_val * phase + endgame_val * (1 - phase))

                    # Additional bonuses/penalties
                    if is_isolated:
                        pawn_score -= 20
                    if is_connected and rank >= 4:
                        if rank in self.pawn_advance_bonus["connected"]:
                            pawn_score += self.pawn_advance_bonus["connected"][rank] // 2

                if is_doubled:
                    pawn_score -= 30  # Doubled pawn penalty

                score += pawn_score * multiplier

        return score

    def _get_file_group(self, file: int) -> str:
        """Get file group for pawn evaluation (a/h, b/g, c/f, d/e)"""
        if file in [0, 7]:  # a, h
            return "ah"
        elif file in [1, 6]:  # b, g
            return "bg"
        elif file in [2, 5]:  # c, f
            return "cf"
        else:  # d, e
            return "de"

    def _is_doubled_pawn(self, board: chess.Board, square: int, color: chess.Color) -> bool:
        """Check if pawn is doubled (another friendly pawn on same file)"""
        file = chess.square_file(square)

        for other_square in board.pieces(chess.PAWN, color):
            if other_square != square and chess.square_file(other_square) == file:
                return True
        return False

    def _is_isolated_pawn(self, board: chess.Board, square: int, color: chess.Color) -> bool:
        """Check if pawn is isolated (no friendly pawns on adjacent files)"""
        file = chess.square_file(square)
        adjacent_files = [f for f in [file - 1, file + 1] if 0 <= f <= 7]

        for other_square in board.pieces(chess.PAWN, color):
            if chess.square_file(other_square) in adjacent_files:
                return False
        return True

    def _is_passed_pawn(self, board: chess.Board, square: int, color: chess.Color) -> bool:
        """Check if pawn is passed (no enemy pawns blocking or on adjacent files ahead)"""
        file = chess.square_file(square)
        rank = chess.square_rank(square)

        enemy_color = not color
        check_files = [file - 1, file, file + 1]
        check_files = [f for f in check_files if 0 <= f <= 7]

        for enemy_square in board.pieces(chess.PAWN, enemy_color):
            enemy_file = chess.square_file(enemy_square)
            enemy_rank = chess.square_rank(enemy_square)

            if enemy_file in check_files:
                if color == chess.WHITE and enemy_rank > rank:
                    return False
                elif color == chess.BLACK and enemy_rank < rank:
                    return False

        return True

    def _is_connected_pawn(self, board: chess.Board, square: int, color: chess.Color) -> bool:
        """Check if pawn is connected (friendly pawn on adjacent file and rank ±1)"""
        file = chess.square_file(square)
        rank = chess.square_rank(square)

        adjacent_files = [f for f in [file - 1, file + 1] if 0 <= f <= 7]
        adjacent_ranks = [r for r in [rank - 1, rank, rank + 1] if 0 <= r <= 7]

        for other_square in board.pieces(chess.PAWN, color):
            if other_square == square:
                continue
            other_file = chess.square_file(other_square)
            other_rank = chess.square_rank(other_square)

            if other_file in adjacent_files and other_rank in adjacent_ranks:
                return True
        return False

    def _evaluate_piece_positions(self, board: chess.Board, position_type: str) -> int:
        """
        Additional piece positioning bonuses (rooks on 7th, open files, etc.)
        """
        score = 0

        # Rook on 7th rank bonus
        for square in board.pieces(chess.ROOK, chess.WHITE):
            if chess.square_rank(square) == 6:  # 7th rank for white
                score += 50

        for square in board.pieces(chess.ROOK, chess.BLACK):
            if chess.square_rank(square) == 1:  # 7th rank for black (2nd rank)
                score -= 50

        return score


