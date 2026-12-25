import os
import json
import asyncio

from pathlib import Path
from datetime import timezone
from dotenv import load_dotenv

from telethon import TelegramClient
from telethon.sessions import StringSession, SQLiteSession
from telethon.tl.types import (
    MessageService,
    MessageActionContactSignUp
)

load_dotenv()

API_ID = int(os.getenv("TELEGRAM_API_ID") or 0)
API_HASH = os.getenv("TELEGRAM_API_HASH")
SESSION = (os.getenv("TELEGRAM_SESSION") or "").strip()
SESSION_NAME = os.getenv("TELEGRAM_SESSION_NAME", "session")
DATASET_PATH = Path(os.getenv("DATASET_PATH", "dataset.json"))
SCAN_HISTORY = os.getenv("SCAN_HISTORY", "true").lower() == "true"

if not API_ID or not API_HASH:
    raise SystemExit("missing TELEGRAM_API_ID, TELEGRAM_API_HASH")


def load_dataset():
    if not DATASET_PATH.exists():
        print("dataset not found. using new")
        return []

    with DATASET_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("invalid dataset format!")

    return data


def save_dataset(data):
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = DATASET_PATH.with_suffix(
        DATASET_PATH.suffix + ".tmp"
    )
    with temp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    temp_path.replace(DATASET_PATH)

    print(f"dataset saved: {DATASET_PATH}")


def build_session():
    if SESSION:
        try:
            return StringSession(SESSION)
        except ValueError:
            print(
                "TELEGRAM_SESSION is not a valid stringsession "
                f"falling back to sqlite session '{SESSION_NAME}.session'."
            )

    return SQLiteSession(SESSION_NAME)


def to_string_session(session):
    string = StringSession()
    string.set_dc(
        session.dc_id,
        session.server_address,
        session.port
    )
    string.auth_key = session.auth_key
    return string.save()


def is_signup(message):
    return (
        isinstance(message, MessageService)
        and isinstance(
            message.action,
            MessageActionContactSignUp
        )
    )


async def main():
    existing = load_dataset()

    dataset = {
        str(entry["id"]): entry["date"]
        for entry in existing
    }

    print(f"existing entries: {len(dataset)}")

    session = build_session()
    uses_string_session = isinstance(session, StringSession)

    client = TelegramClient(
        session,
        API_ID,
        API_HASH,
        connection_retries=5
    )

    await client.start()

    try:
        print("connected success!")

        if not uses_string_session:
            print("\nusing sqlite session.")

        added_count = 0
        checked_count = 0

        print("checking dialogs...")

        async for dialog in client.iter_dialogs():

            if not dialog.is_user:
                continue

            if getattr(dialog.entity, "bot", False):
                continue

            user_id = str(dialog.id)

            if user_id in dataset:
                continue

            checked_count += 1

            print(
                f"[{checked_count}] "
                f"checking {user_id}"
            )

            signup_message = None

            if SCAN_HISTORY:
                async for message in client.iter_messages(
                    dialog.entity,
                    reverse=True
                ):
                    if is_signup(message):
                        signup_message = message
                        break
            else:
                if is_signup(dialog.message):
                    signup_message = dialog.message

            if signup_message is None:
                continue

            date = signup_message.date.astimezone(
                timezone.utc
            ).strftime("%Y-%m-%d")

            dataset[user_id] = date
            added_count += 1

            print(
                f"found signup: "
                f"{user_id} = {date}"
            )

        print(f"\nchecked dialogs: {checked_count}")
        print(f"new entries: {added_count}")

        if added_count > 0:
            merged = [
                {"id": user_id, "date": date}
                for user_id, date in dataset.items()
            ]

            merged.sort(key=lambda entry: entry["date"])

            save_dataset(merged)

            print(f"total entries: {len(merged)}")
        else:
            print("no new entries.")

    finally:
        await client.disconnect()

    print("done.")


if __name__ == "__main__":
    asyncio.run(main())
