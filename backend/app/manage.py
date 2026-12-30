"""Account administration. Sign-up and password reset are closed, so the account is managed here.

Create the account, or set a new password for it:
    uv run python -m app.manage set-password <username>

Change the username of the account:
    uv run python -m app.manage rename <current username> <new username>

Runs against the database in DATABASE_URL (backend/.env).
"""

import argparse
import asyncio
import getpass

from sqlalchemy import select

from app.auth import get_password_hash, normalize_username
from app.database import AsyncSessionLocal
from app.models import User

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 72  # bcrypt ignores anything longer


def ask_password() -> str:
    password = getpass.getpass("New password: ")
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise SystemExit(f"Password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters.")
    if getpass.getpass("Repeat it: ") != password:
        raise SystemExit("Passwords do not match.")
    return password


async def find_user(session, username: str) -> User | None:
    return (await session.execute(select(User).where(User.username == username))).scalar_one_or_none()


async def set_password(username: str, full_name: str | None) -> None:
    password = ask_password()
    async with AsyncSessionLocal() as session:
        user = await find_user(session, username)
        if user is None:
            session.add(User(username=username, full_name=full_name, hashed_password=get_password_hash(password)))
            action = "Created account"
        else:
            user.hashed_password = get_password_hash(password)
            action = "Password updated"
        await session.commit()
    print(f"{action} for {username}.")


async def rename(current: str, new: str) -> None:
    async with AsyncSessionLocal() as session:
        user = await find_user(session, current)
        if user is None:
            raise SystemExit(f"No account with username {current}.")
        if await find_user(session, new) is not None:
            raise SystemExit(f"The username {new} is already taken.")
        user.username = new
        await session.commit()
    print(f"Username changed from {current} to {new}.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.manage", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    set_pw = commands.add_parser("set-password", help="Create the account, or set a new password for it")
    set_pw.add_argument("username", type=normalize_username)
    set_pw.add_argument("--name", help="Full name, used only when creating the account")
    rename_cmd = commands.add_parser("rename", help="Change the username of the account")
    rename_cmd.add_argument("current", type=normalize_username)
    rename_cmd.add_argument("new", type=normalize_username)
    args = parser.parse_args()

    if args.command == "set-password":
        asyncio.run(set_password(args.username, args.name))
    elif args.command == "rename":
        asyncio.run(rename(args.current, args.new))


if __name__ == "__main__":
    main()
