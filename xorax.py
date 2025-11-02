import asyncio
import json
import os
import time
from telethon import TelegramClient
from telethon.errors import (
    SessionPasswordNeededError,
    FloodWaitError,
    UserPrivacyRestrictedError,
    UserNotMutualContactError
)
from telethon.tl import functions

# ==== Telegram API credentials ====
api_id = 23877053
api_hash = '989c360358b981dae46a910693ab2f4c'

# ==== Banner ====
BANNER = r"""
██╗░░██╗░█████╗░██████╗░░█████╗░██╗░░██╗
╚██╗██╔╝██╔══██╗██╔══██╗██╔══██╗╚██╗██╔╝
░╚███╔╝░██║░░██║██████╔╝███████║░╚███╔╝░
░██╔██╗░██║░░██║██╔══██╗██╔══██║░██╔██╗░
██╔╝╚██╗╚█████╔╝██║░░██║██║░░██║██╔╝╚██╗
╚═╝░░╚═╝░╚════╝░╚═╝░░╚═╝╚═╝░░╚═╝╚═╝░░╚═╝

████████╗░█████╗░░█████╗░██╗░░░░░
╚══██╔══╝██╔══██╗██╔══██╗██║░░░░░
░░░██║░░░██║░░██║██║░░██║██║░░░░░
░░░██║░░░██║░░██║██║░░██║██║░░░░░
░░░██║░░░╚█████╔╝╚█████╔╝███████╗
░░░╚═╝░░░░╚════╝░░╚════╝░╚══════╝
t.me/xorax_community.         t.me/xoraxdev
This tool is made by spyx a member from the xorax team enjoy it  
"""

# ==== Helper for colored console text ====
def print_colored(text, color):
    colors = {
        'green': '\033[92m',
        'red': '\033[91m',
        'yellow': '\033[93m',
        'cyan': '\033[96m',
        'reset': '\033[0m'
    }
    print(f"{colors[color]}{text}{colors['reset']}")

# ==== Save and load progress ====
PROGRESS_FILE = "added_members.json"

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_progress(added_ids):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(list(added_ids), f)

# ==== Main logic ====
client = TelegramClient('session_name', api_id, api_hash)

async def main():
    print_colored(BANNER, "cyan")

    group_from = input("Enter the username of the group to scrape FROM (without @): ")
    group_to = input("Enter the username of the group to add TO (without @): ")

    # ==== Login section ====
    if not await client.is_user_authorized():
        phone = input("Enter your phone number (+countrycode): ")
        await client.send_code_request(phone)
        otp = input("Enter the OTP you received: ")

        try:
            await client.sign_in(phone, otp)
        except SessionPasswordNeededError:
            password = input("Enter your 2FA password: ")
            await client.sign_in(password=password)

        print_colored("✅ Login successful.", "green")
    else:
        print_colored("✅ Already logged in.", "green")

    # ==== Fetch groups ====
    group_from = await client.get_entity(group_from)
    group_to = await client.get_entity(group_to)

    members = await client.get_participants(group_from)
    print_colored(f"📦 Found {len(members)} members in {group_from.title}", "yellow")

    # ==== Load previous progress ====
    added_ids = load_progress()
    print_colored(f"Resuming... {len(added_ids)} members already added.", "yellow")

    added = 0
    for member in members:
        if member.bot or member.deleted:
            continue
        if member.id in added_ids:
            print_colored(f"⏩ Skipping {member.first_name} (already added)", "yellow")
            continue

        try:
            await client(functions.channels.InviteToChannelRequest(group_to, [member]))
            print_colored(f"✅ Added {member.first_name} (@{member.username})", "green")
            added_ids.add(member.id)
            save_progress(added_ids)
            added += 1
            await asyncio.sleep(10)  # Adjust delay to 10–20s to stay safe

        except FloodWaitError as e:
            print_colored(f"⏳ Flood wait: {e.seconds} seconds. Sleeping...", "yellow")
            await asyncio.sleep(e.seconds + 5)

        except (UserPrivacyRestrictedError, UserNotMutualContactError):
            print_colored(f"⚠️ Skipped {member.first_name} - privacy restricted.", "red")
            await asyncio.sleep(3)

        except Exception as ex:
            print_colored(f"❌ Failed to add {member.first_name}: {ex}", "red")
            await asyncio.sleep(5)

    print_colored(f"✅ Done. Added {added} new members this run.", "green")
    print_colored(f"📁 Progress saved in {PROGRESS_FILE}.", "yellow")

with client:
    client.loop.run_until_complete(main())