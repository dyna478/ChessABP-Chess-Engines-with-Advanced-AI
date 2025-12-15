import time

from bots.lichess_bot import create_bot_from_env


def main() -> None:
    bot = create_bot_from_env(max_depth=5)

    account = bot.get_account()
    username = account.get("username", "Unknown")
    print(f"🤖 Bot: {username}")
    print(f"   Profile: https://lichess.org/@/{username}\n")

    bot.start_background()

    print("Bot is now running. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        bot.stop()


if __name__ == "__main__":
    main()


