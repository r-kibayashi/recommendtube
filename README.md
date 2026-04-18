# RecommendTube

YouTube URL を登録してランダムに取得・投票できる FastAPI アプリ。

---

## ローカル起動

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

- アプリ: http://localhost:8000/
- Swagger UI: http://localhost:8000/docs

デフォルトでは `recommendtube.db`（SQLite）をカレントディレクトリに作成します。

---

## API 一覧

| Method | Path | 説明 | 主なステータスコード |
|--------|------|------|---------------------|
| GET | /health | 死活確認 | 200 |
| POST | /videos | YouTube URL を登録 | 201 / 409 / 422 |
| GET | /videos/random | ランダムで 1 件取得（good/bad 数付き） | 200 / 404 |
| POST | /videos/{id}/vote | good/bad 投票（1人1回） | 200 / 404 / 409 |

### 動作確認 curl

```bash
# ヘルスチェック
curl http://localhost:8000/health

# URL を登録
curl -X POST http://localhost:8000/videos \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'

# ランダム取得
curl http://localhost:8000/videos/random

# 投票
curl -X POST http://localhost:8000/videos/1/vote \
  -H "Content-Type: application/json" \
  -d '{"visitor_id": "any-unique-string", "vote_type": "good"}'
```

---

## Render へのデプロイ手順

### 1. コードを GitHub に push する

```bash
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/<your-user>/recommendtube.git
git push -u origin main
```

### 2. Render ダッシュボードで PostgreSQL を作成する

1. https://dashboard.render.com/ にログイン
2. **New → PostgreSQL** を選択
3. Name: `recommendtube-db`（任意）
4. **Create Database** をクリック
5. 作成後の画面で **Internal Database URL** をコピーしておく

### 3. Web Service を作成する

1. **New → Web Service** を選択
2. GitHub リポジトリを連携して選択
3. 以下を設定する

| 項目 | 値 |
|------|----|
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |

### 4. 環境変数を設定する

Web Service の **Environment** タブで追加：

| 変数名 | 値 |
|-------|----|
| `DATABASE_URL` | 手順 2 でコピーした Internal Database URL |

> Render の Postgres URL は `postgres://` で始まりますが、アプリ側で自動的に `postgresql://` に変換します。

### 5. デプロイを確認する

デプロイ完了後、以下で動作確認：

```bash
curl https://<your-app>.onrender.com/health
```

---

## 環境変数

| 変数名 | 必須 | 説明 | デフォルト |
|--------|------|------|-----------|
| `DATABASE_URL` | 本番のみ | Postgres 接続 URL | `sqlite:///./recommendtube.db` |
| `PORT` | Render 自動設定 | リッスンポート | — |

---

## ファイル構成

```
recommendtube/
├── main.py          # FastAPI アプリ・エンドポイント定義
├── database.py      # DB 接続・セッション管理（SQLite / Postgres 切り替え）
├── models.py        # テーブル定義（SQLAlchemy）
├── schemas.py       # リクエスト/レスポンスの型定義（Pydantic）
├── requirements.txt # 依存パッケージ（バージョン固定）
└── static/
    └── index.html   # フロントエンド（HTML + JavaScript）
```

---

## 注意事項

- **SQLite はローカル開発専用**です。Render のディスクは再起動で消えるため、本番では必ず Postgres を使用してください。
- `visitor_id` はブラウザの `localStorage` に保存した簡易識別子です。ログイン機能は実装していません。
- CORS は現在 `allow_origins=["*"]` です。本番公開後に必要であれば、`ALLOWED_ORIGINS` 環境変数などで絞り込んでください。
