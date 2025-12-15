import json
import os
import time
from threading import Thread
from typing import Optional

import chess
import requests

from engine import AlphaBetaChessEngine


class LichessChessBot:
    """
    Lichess bot using the AlphaBetaChessEngine.

    This is a cleaned-up version of the notebook code:
    - No hard-coded tokens (uses LICHESS_TOKEN environment variable)
    - Runs in background and can auto-challenge other bots
    """

    def __init__(self, token: Optional[str], engine: AlphaBetaChessEngine):
        if not token:
            raise RuntimeError(
                "LICHESS_TOKEN is not set. Please set the LICHESS_TOKEN environment variable."
            )

        self.token = token
        self.engine = engine
        self.engine.init_zobrist_table()
        self.base_url = "https://lichess.org"
        self.headers = {"Authorization": f"Bearer {token}"}
        self.running = False

    # --- Account / setup ---

    def get_account(self) -> dict:
        """Get account info"""
        response = requests.get(f"{self.base_url}/api/account", headers=self.headers)
        response.raise_for_status()
        return response.json()

    # --- Main event loop ---

    def start_background(self) -> None:
        """Start bot in background thread"""
        if self.running:
            print("⚠️ Bot already running!")
            return

        self.running = True
        thread = Thread(target=self._run_bot, daemon=True)
        thread.start()
        print("✓ Bot started in background\n")

    def stop(self) -> None:
        """Stop the bot"""
        self.running = False
        print("🛑 Bot stopping...")

    def _run_bot(self) -> None:
        """Main bot loop (runs in background)"""
        while self.running:
            try:
                url = f"{self.base_url}/api/stream/event"

                with requests.get(url, headers=self.headers, stream=True, timeout=60) as response:
                    for line in response.iter_lines():
                        if not self.running:
                            break

                        if line:
                            try:
                                event = json.loads(line.decode("utf-8"))

                                if event.get("type") == "challenge":
                                    self.handle_challenge(event["challenge"])
                                elif event.get("type") == "gameStart":
                                    game_id = event["game"]["gameId"]
                                    game_thread = Thread(
                                        target=self.play_game,
                                        args=(game_id,),
                                        daemon=True,
                                    )
                                    game_thread.start()
                                elif event.get("type") == "gameFinish":
                                    game_id = event["game"]["gameId"]
                                    print(f"✓ Game {game_id[:8]}... finished\n")

                            except json.JSONDecodeError:
                                continue
                            except Exception as e:
                                print(f"⚠️ Error handling event: {e}")

            except requests.exceptions.Timeout:
                if self.running:
                    print("⚠️ Connection timeout, reconnecting...")
                    time.sleep(2)
            except Exception as e:
                if self.running:
                    print(f"⚠️ Error in event stream: {e}")
                    time.sleep(2)

    # --- Challenges / games ---

    def handle_challenge(self, challenge: dict) -> None:
        """Accept or decline challenges"""
        challenge_id = challenge["id"]
        challenger = challenge["challenger"]["name"]
        variant = challenge.get("variant", {}).get("key", "standard")

        print(f"📩 Challenge from: {challenger}")
        print(f"   Variant: {variant}")

        if variant == "standard":
            url = f"{self.base_url}/api/challenge/{challenge_id}/accept"
            response = requests.post(url, headers=self.headers)

            if response.status_code == 200:
                print(f"✓ Accepted challenge from {challenger}\n")
            else:
                print(f"✗ Error accepting: {response.status_code}\n")
        else:
            url = f"{self.base_url}/api/challenge/{challenge_id}/decline"
            requests.post(url, headers=self.headers)
            print(f"✗ Declined (unsupported variant)\n")

    def play_game(self, game_id: str) -> None:
        """Play a complete game"""
        print(f"🎮 Game started: {game_id[:8]}...")
        print(f"   View at: https://lichess.org/{game_id}\n")

        board = chess.Board()
        my_color: Optional[bool] = None

        url = f"{self.base_url}/api/bot/game/stream/{game_id}"

        try:
            with requests.get(url, headers=self.headers, stream=True, timeout=60) as response:
                for line in response.iter_lines():
                    if not self.running:
                        break

                    if line:
                        try:
                            event = json.loads(line.decode("utf-8"))

                            if event.get("type") == "gameFull":
                                white = event["white"]
                                black = event["black"]

                                account = self.get_account()
                                my_username = account["username"]

                                if white.get("name") == my_username or white.get("id") == my_username:
                                    my_color = chess.WHITE
                                    opponent = black.get("name", "Opponent")
                                else:
                                    my_color = chess.BLACK
                                    opponent = white.get("name", "Opponent")

                                print(f"   You: {'White' if my_color == chess.WHITE else 'Black'}")
                                print(f"   Opponent: {opponent}\n")

                                state = event["state"]
                                moves = state["moves"].split() if state["moves"] else []

                                board = chess.Board()
                                for move_uci in moves:
                                    board.push_uci(move_uci)

                                if board.turn == my_color and not board.is_game_over():
                                    self.make_move(game_id, board)

                            elif event.get("type") == "gameState":
                                moves = event["moves"].split() if event["moves"] else []

                                board = chess.Board()
                                for move_uci in moves:
                                    try:
                                        board.push_uci(move_uci)
                                    except Exception:
                                        break

                                if board.turn == my_color and not board.is_game_over():
                                    self.make_move(game_id, board)
                                elif board.is_game_over():
                                    result = board.result()
                                    print(f"   🏁 Game Over: {result}\n")

                            elif event.get("type") == "chatLine":
                                username = event.get("username", "Unknown")
                                text = event.get("text", "")
                                print(f"   💬 {username}: {text}")

                        except json.JSONDecodeError:
                            continue
                        except Exception as e:
                            print(f"   ⚠️ Error: {e}")

        except Exception as e:
            print(f"   ⚠️ Game stream error: {e}")

    def make_move(self, game_id: str, board: chess.Board) -> None:
        """Calculate and make a move"""
        print(f"   🤔 Your engine thinking...")

        try:
            start_time = time.time()
            move = self.engine.find_best_move(board)
            elapsed = time.time() - start_time

            if move is None:
                print("   ⚠️ No move found!")
                return

            url = f"{self.base_url}/api/bot/game/{game_id}/move/{move.uci()}"
            response = requests.post(url, headers=self.headers)

            if response.status_code == 200:
                print(f"   ✓ Played: {board.san(move)} ({elapsed:.1f}s)\n")
            else:
                print(f"   ✗ Error: {response.status_code}")

        except Exception as e:
            print(f"   ✗ Error: {e}")

    # --- Bot vs bot challenges ---

    def challenge_bot(self, opponent: str = "maia1", time_limit: int = 180, increment: int = 2) -> bool:
        """Challenge another bot"""
        url = f"{self.base_url}/api/challenge/{opponent}"

        data = {
            "rated": False,
            "clock.limit": time_limit,
            "clock.increment": increment,
            "color": "random",
            "variant": "standard",
        }

        response = requests.post(url, headers=self.headers, json=data)

        if response.status_code == 200:
            print(f"✓ Challenged {opponent}")
            print("   Game will start automatically!\n")
            return True
        else:
            print(f"✗ Error challenging {opponent}: {response.status_code}")
            print(f"   {response.text}\n")
            return False


def create_bot_from_env(max_depth: int = 5) -> LichessChessBot:
    """Helper to build a bot from env variables."""
    token = os.environ.get("LICHESS_TOKEN")
    engine = AlphaBetaChessEngine(max_depth=max_depth)
    return LichessChessBot(token, engine)



