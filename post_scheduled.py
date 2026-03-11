"""
Instagram 定期自動投稿スクリプト（CLIモード）
GitHub Actions など CI/CD 環境向けのヘッドレス実行スクリプト

使用例:
  python post_scheduled.py --url "https://example.com/image.jpg" --caption "Hello World 🌍"
  python post_scheduled.py --file posts.json

posts.json の形式:
  {"image_url": "https://...", "caption": "..."}
"""

import argparse
import json
import sys
from pathlib import Path

import instagram_api as api


def log_info(msg: str):
    print(f"[INFO]  {msg}", flush=True)


def log_ok(msg: str):
    print(f"[OK]    {msg}", flush=True)


def log_err(msg: str):
    print(f"[ERROR] {msg}", file=sys.stderr, flush=True)


def post_from_args(image_url: str, caption: str) -> bool:
    log_info(f"画像URL: {image_url}")
    log_info(f"キャプション: {caption[:80]}{'...' if len(caption) > 80 else ''}")
    log_info("Instagramに投稿中…")

    result = api.post_to_instagram(image_url, caption)
    if result["success"]:
        log_ok(result["message"])
        return True
    else:
        log_err(result["message"])
        return False


def post_from_file(filepath: str) -> bool:
    path = Path(filepath)
    if not path.exists():
        log_err(f"ファイルが見つかりません: {filepath}")
        return False

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    image_url = data.get("image_url", "").strip()
    caption = data.get("caption", "").strip()

    if not image_url:
        log_err("posts.json に image_url が設定されていません。")
        return False

    return post_from_args(image_url, caption)


def main():
    parser = argparse.ArgumentParser(
        description="Instagram Graph API を使って画像を自動投稿します",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  # 直接指定
  python post_scheduled.py --url "https://example.com/img.jpg" --caption "こんにちは！ #日常"

  # JSONファイルから読み込み
  python post_scheduled.py --file posts.json

  # 認証テストのみ
  python post_scheduled.py --auth-check
        """,
    )
    parser.add_argument("--url", help="投稿する画像のURL")
    parser.add_argument("--caption", default="", help="投稿キャプション")
    parser.add_argument("--file", help="投稿内容を記述したJSONファイルのパス")
    parser.add_argument(
        "--auth-check",
        action="store_true",
        help="認証情報の確認のみ行う（投稿しない）",
    )
    args = parser.parse_args()

    # 認証確認モード
    if args.auth_check:
        log_info("認証情報を確認しています…")
        result = api.validate_credentials()
        if result["success"]:
            log_ok(result["message"])
            sys.exit(0)
        else:
            log_err(result["message"])
            sys.exit(1)

    # JSONファイルから投稿
    if args.file:
        success = post_from_file(args.file)
        sys.exit(0 if success else 1)

    # 引数から直接投稿
    if args.url:
        success = post_from_args(args.url, args.caption)
        sys.exit(0 if success else 1)

    parser.print_help()
    sys.exit(1)


if __name__ == "__main__":
    main()
