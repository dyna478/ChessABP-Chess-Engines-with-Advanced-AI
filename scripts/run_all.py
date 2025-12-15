"""
Simple text menu to run the main parts of the project from one place.

Run with:
    python -m scripts.run_all
"""

import sys


def main() -> None:
    while True:
        print("\n=== Chess Project Launcher ===")
        print("1) Engine demo + games vs random")
        print("2) Run Lichess bot (requires LICHESS_TOKEN)")
        print("3) Lichess tournament vs other bots (Maia, etc.)")
        print("4) Play your engine vs Stockfish (UCI)")
        print("5) Play your engine vs Sunfish")
        print("6) Visualize a game and save final position as SVG")
        print("q) Quit")

        choice = input("\nSelect an option: ").strip().lower()

        if choice == "1":
            from scripts import test_engine

            test_engine.simple_best_move_demo()
            test_engine.play_vs_random()

        elif choice == "2":
            from scripts import run_lichess_bot

            run_lichess_bot.main()

        elif choice == "3":
            from scripts import lichess_tournament

            lichess_tournament.main()

        elif choice == "4":
            from scripts import play_vs_stockfish

            path = input(
                "Path to Stockfish executable "
                "(or leave empty to use STOCKFISH_PATH env var): "
            ).strip()
            if path:
                sys.argv = ["play_vs_stockfish", path]
            else:
                sys.argv = ["play_vs_stockfish"]
            play_vs_stockfish.main()

        elif choice == "5":
            from scripts import play_vs_sunfish

            play_vs_sunfish.main()

        elif choice == "6":
            from scripts import visualize_game_svg

            out = input(
                "Output SVG filename (default: final_position.svg): "
            ).strip() or "final_position.svg"
            visualize_game_svg.visualize_single_game(output_svg=out)

        elif choice == "q":
            print("Bye.")
            break
        else:
            print("Invalid choice, try again.")


if __name__ == "__main__":
    main()


