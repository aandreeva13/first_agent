from __future__ import annotations

import json

from support_bot.factory import build_support_bot


def main() -> None:
    bot = build_support_bot()

    print("SupportBot (refactored) — type 'exit' to quit")
    while True:
        user_message = input("> ").strip()
        if not user_message:
            continue
        if user_message.lower() in {"exit", "quit"}:
            break

        state = bot.run(user_message)
        print(state.final_answer or "")

        # Optional debug output for the lab
        debug = {
            "plan": state.plan.__dict__ if state.plan else None,
            "tool": state.tool_result.to_dict() if state.tool_result else None,
            "context": state.context,
        }
        print("\n[debug]\n" + json.dumps(debug, indent=2) + "\n")


if __name__ == "__main__":
    main()
