"""Set reminders that run a search again.

    python reminder.py add "assam tea" "daily 09:00"
    python reminder.py list
    python reminder.py remove <id>
    python reminder.py run          # waits and runs them (the dashboard does this too)
"""
import argparse
import sys

from dotenv import load_dotenv

load_dotenv()

from ai import reminder_agent


def main():
    parser = argparse.ArgumentParser(description="Search reminders")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("query")
    add.add_argument("when")
    sub.add_parser("list")
    sub.add_parser("remove").add_argument("id")
    sub.add_parser("run")
    args = parser.parse_args()

    if args.command == "add":
        try:
            item = reminder_agent.add(args.query, args.when)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Saved {item['id']}: {item['query']}, {item['when']}. Next: {item['next_run']}")
    elif args.command == "list":
        for i in reminder_agent.load():
            print(f"{i['id']}  {i['query']}  ({i['when']}, next {i['next_run']})")
    elif args.command == "remove":
        print("Removed." if reminder_agent.remove(args.id) else "No such reminder.")
    else:
        print("Watching reminders. Press Ctrl+C to stop.")
        try:
            reminder_agent.watch()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
