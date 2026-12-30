#!/usr/bin/env python3
"""Minimal terminal chat CLI for any OpenAI-compatible API (zero external dependencies)."""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
SCRIPT_DIR = (
    os.path.dirname(os.path.abspath(sys.executable))
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
ENV_PATH = os.path.join(SCRIPT_DIR, ".env")


def normalize_base_url(url: str) -> str:
    u = (url or "").strip().rstrip("/")
    if u.endswith("/chat/completions"):
        u = u[: -len("/chat/completions")].rstrip("/")
    return u


def is_local_base_url(url: str) -> bool:
    u = (url or "").lower()
    return "localhost" in u or "127.0.0.1" in u or "0.0.0.0" in u


def load_dotenv(path: str) -> None:
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


def save_env_values(updates: dict[str, str]) -> None:
    existing_lines: list[str] = []
    if os.path.isfile(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for ln in f:
                stripped = ln.strip()
                if any(stripped.startswith(f"{k}=") for k in updates):
                    continue
                existing_lines.append(ln)
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(existing_lines)
        if existing_lines and not existing_lines[-1].endswith("\n"):
            f.write("\n")
        for k, v in updates.items():
            f.write(f"{k}={v}\n")
    for k, v in updates.items():
        os.environ[k] = v


def prompt_and_save_config() -> tuple[str, str]:
    print("Chưa tìm thấy cấu hình AI_API_KEY / AI_BASE_URL.")
    try:
        base_url = input(f"Nhập Base URL [{DEFAULT_BASE_URL}]: ").strip() or DEFAULT_BASE_URL
        base_url = normalize_base_url(base_url)
        key = input("Dán API Key vào đây (Enter để bỏ qua nếu dùng local): ").strip()
    except (EOFError, KeyboardInterrupt):
        return "", ""

    if not key and not is_local_base_url(base_url):
        return "", ""

    try:
        save = input("Lưu vào file .env để lần sau mở luôn? (Y/n): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        save = "n"

    if save in {"", "y", "yes"}:
        save_env_values({"AI_BASE_URL": base_url, "AI_API_KEY": key})
        print(f"[Đã lưu vào {ENV_PATH}]")

    return base_url, key


def ensure_utf8_io() -> None:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def call_chat(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict],
    temperature: float | None = None,
) -> dict:
    payload: dict = {
        "model": model,
        "messages": messages,
    }
    if temperature is not None:
        payload["temperature"] = temperature

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url=f"{normalize_base_url(base_url)}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    ensure_utf8_io()
    load_dotenv(ENV_PATH)

    parser = argparse.ArgumentParser(description="AI with API trực tiếp trên terminal (OpenAI-compatible).")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("AI_BASE_URL", DEFAULT_BASE_URL),
        help=f"Base URL của API (mặc định: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("AI_MODEL", DEFAULT_MODEL),
        help=f"Model ID (mặc định: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--system",
        default="",
        help="System prompt tùy chọn.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Sampling temperature (0..2).",
    )
    parser.add_argument(
        "--show-reasoning",
        action="store_true",
        help="Hiện phần reasoning_content nếu model trả về.",
    )
    args = parser.parse_args()

    base_url = normalize_base_url(args.base_url)
    api_key = os.environ.get("AI_API_KEY", "").strip()
    if not api_key and not is_local_base_url(base_url):
        base_url, api_key = prompt_and_save_config()
    if not base_url or (not api_key and not is_local_base_url(base_url)):
        print("Đã thoát.")
        return 1

    model = args.model
    show_reasoning = args.show_reasoning
    messages: list[dict] = []
    if args.system:
        messages.append({"role": "system", "content": args.system})

    print(f"AI with API (Terminal) | endpoint={base_url} | model={model}")
    print("Lệnh nhanh: /clear (xóa lịch sử) | /model <id> | /reasoning | /exit")
    print("-" * 60)

    while True:
        try:
            user_text = input("\nBạn: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nTạm biệt!")
            break

        if not user_text:
            continue

        if user_text.lower() in {"/exit", "exit", "quit"}:
            print("Tạm biệt!")
            break

        if user_text == "/clear":
            messages = [{"role": "system", "content": args.system}] if args.system else []
            print("[Đã xóa lịch sử hội thoại]")
            continue

        if user_text == "/reasoning":
            show_reasoning = not show_reasoning
            print(f"[Hiển thị reasoning: {'BẬT' if show_reasoning else 'TẮT'}]")
            continue

        if user_text.startswith("/model "):
            new_model = user_text.split(" ", 1)[1].strip()
            if new_model:
                model = new_model
                print(f"[Đã chuyển model sang: {model}]")
            continue

        messages.append({"role": "user", "content": user_text})

        try:
            data = call_chat(base_url, api_key, model, messages, args.temperature)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            print(f"\n[HTTP {e.code}] {body}")
            messages.pop()
            continue
        except urllib.error.URLError as e:
            print(f"\n[Lỗi kết nối] {e.reason}")
            messages.pop()
            continue

        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        content = msg.get("content") or ""
        reasoning = msg.get("reasoning_content") or ""

        if show_reasoning and reasoning:
            print(f"\n[Reasoning]\n{reasoning}")

        print(f"\nAI ({data.get('model', model)}): {content}")

        usage = data.get("usage")
        if usage:
            print(
                f"[tokens: prompt={usage.get('prompt_tokens')}, "
                f"completion={usage.get('completion_tokens')}, "
                f"total={usage.get('total_tokens')}]"
            )

        # Chỉ lưu role + content vào lịch sử (không gửi lại reasoning_content)
        messages.append({"role": "assistant", "content": content})

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
