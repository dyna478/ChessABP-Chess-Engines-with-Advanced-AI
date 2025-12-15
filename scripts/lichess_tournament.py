"""
Run a simple Lichess bot tournament vs other bots (e.g. Maia).

Adapted from your notebook tournament cells.
"""

import time

from bots.lichess_bot import create_bot_from_env


def main() -> None:
    bot = create_bot_from_env(max_depth=5)

    account = bot.get_account()
    username = account.get("username", "Unknown")
    print(f"🤖 Bot: {username}")
    print(f"   Profile: https://lichess.org/@/{username}\n")

    bot.start_background()

    print("🏆 Starting Tournament!\n")

    opponents = ["maia1", "maia5"]  # Add more as needed
    max_retries = 3

    for i, opponent in enumerate(opponents, 1):
        retry_count = 0
        while retry_count < max_retries:
            try:
                print(f"[Round {i}/{len(opponents)}] Challenging {opponent}...")
                bot.challenge_bot(opponent, time_limit=120, increment=1)
                # Wait for game to play out (depends on time control)
                time.sleep(180)
                break
            except Exception as e:
                retry_count += 1
                if retry_count < max_retries:
                    print(f"⚠️ Connection error, retrying in 10s... ({retry_count}/{max_retries})")
                    time.sleep(10)
                else:
                    print(f"❌ Failed to complete round with {opponent} after {max_retries} attempts: {e}")

    print("\n✅ Tournament complete!")
    print("Bot is still running in background; press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        bot.stop()


if __name__ == "__main__":
    main()


