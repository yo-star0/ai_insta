"""
Instagram Graph API クライアント
画像URLとキャプションを受け取り、Instagramビジネスアカウントに投稿する
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


def get_credentials() -> tuple[str, str]:
    """環境変数から認証情報を取得する"""
    account_id = os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip()
    access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not account_id or not access_token:
        raise ValueError(
            "環境変数 INSTAGRAM_ACCOUNT_ID と INSTAGRAM_ACCESS_TOKEN を設定してください。"
        )
    return account_id, access_token


def create_media_container(
    account_id: str,
    access_token: str,
    image_url: str,
    caption: str,
) -> str:
    """
    ステップ1: メディアコンテナを作成し creation_id を返す
    """
    url = f"{GRAPH_API_BASE}/{account_id}/media"
    payload = {
        "image_url": image_url,
        "caption": caption,
        "access_token": access_token,
    }
    resp = requests.post(url, data=payload, timeout=30)
    data = resp.json()
    if "id" not in data:
        error_msg = data.get("error", {}).get("message", str(data))
        raise RuntimeError(f"メディアコンテナ作成失敗: {error_msg}")
    return data["id"]


def publish_media(
    account_id: str,
    access_token: str,
    creation_id: str,
) -> str:
    """
    ステップ2: コンテナを公開し、投稿IDを返す
    """
    url = f"{GRAPH_API_BASE}/{account_id}/media_publish"
    payload = {
        "creation_id": creation_id,
        "access_token": access_token,
    }
    resp = requests.post(url, data=payload, timeout=30)
    data = resp.json()
    if "id" not in data:
        error_msg = data.get("error", {}).get("message", str(data))
        raise RuntimeError(f"投稿公開失敗: {error_msg}")
    return data["id"]


def post_to_instagram(image_url: str, caption: str) -> dict:
    """
    画像URLとキャプションを受け取りInstagramに投稿するメイン関数。
    成功時: {"success": True, "post_id": "...", "message": "..."}
    失敗時: {"success": False, "message": "エラー内容"}
    """
    try:
        account_id, access_token = get_credentials()
        creation_id = create_media_container(account_id, access_token, image_url, caption)
        post_id = publish_media(account_id, access_token, creation_id)
        return {
            "success": True,
            "post_id": post_id,
            "message": f"投稿に成功しました！ (Post ID: {post_id})",
        }
    except (ValueError, RuntimeError) as exc:
        return {"success": False, "message": str(exc)}
    except requests.RequestException as exc:
        return {"success": False, "message": f"通信エラー: {exc}"}


def validate_credentials() -> dict:
    """認証情報の検証（API疎通確認）"""
    try:
        account_id, access_token = get_credentials()
        url = f"{GRAPH_API_BASE}/{account_id}"
        resp = requests.get(
            url,
            params={"fields": "id,username", "access_token": access_token},
            timeout=10,
        )
        data = resp.json()
        if "error" in data:
            msg = data["error"].get("message", "不明なエラー")
            return {"success": False, "message": msg}
        return {
            "success": True,
            "message": f"認証OK (@{data.get('username', data.get('id'))})",
        }
    except ValueError as exc:
        return {"success": False, "message": str(exc)}
    except requests.RequestException as exc:
        return {"success": False, "message": f"通信エラー: {exc}"}
