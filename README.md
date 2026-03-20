# DiagramTool

LucidChart同等機能を持つWebベースのダイアグラム作成ツール。

## 機能

- **5種類のダイアグラム対応** - フローチャート、ER図、UML図、ネットワーク図、汎用ダイアグラム
- **21種類のカスタムノード** - 各ダイアグラムタイプに特化したシェイプ
- **6種類のエッジ** - 直線、ベジェ曲線、ステップ、ER関連、UML関連、アニメーション
- **ドラッグ&ドロップ** - サイドバーのシェイプライブラリからキャンバスにD&D
- **プロパティパネル** - ノードのラベル、位置、サイズ、色、フォントを編集
- **リアルタイム自動保存** - 300msデバウンスで変更を自動保存
- **バージョン管理** - スナップショット、差分表示、バージョン復元
- **Undo/Redo** - Ctrl+Z / Ctrl+Y
- **エクスポート** - PNG, SVG, JPEG, PDF, JSON, Mermaid, PlantUML
- **インポート** - JSON, Mermaid, PlantUML, CSV
- **テンプレート** - 8種類のプリセット + ユーザー作成テンプレート
- **認証** - メール/パスワード + OAuth (Google, GitHub) 対応設計
- **オーナー認可** - ダイアグラムは作成者のみアクセス可能

## 技術スタック

| レイヤー | 技術 |
|---------|------|
| フロントエンド | Next.js 16 (App Router), TypeScript |
| UI | shadcn/ui, Tailwind CSS |
| キャンバス | React Flow (@xyflow/react) |
| 状態管理 | Zustand |
| バリデーション | Zod |
| ビルドツール | Bun |
| バックエンド | FastAPI, Pydantic v2 |
| ORM | SQLAlchemy 2.0 (async), Alembic |
| DB | PostgreSQL 16 |
| 認証 | JWT (httpOnly cookie) |
| コンテナ | Docker, Docker Compose |

## セットアップ

### 前提条件

- Docker & Docker Compose
- Git

### 起動手順

```bash
# リポジトリをクローン
git clone https://github.com/katzedaze/diagram.git
cd diagram

# 環境変数を設定
cp .env.example .env

# 全サービスを起動
docker compose up -d --build

# マイグレーション実行
docker compose exec backend alembic upgrade head

# フロントエンド依存関係をインストール (初回のみ)
docker compose exec frontend bun add html-to-image
```

### アクセス

| サービス | URL |
|---------|-----|
| フロントエンド | http://localhost:3000 |
| バックエンドAPI | http://localhost:8000 |
| API ドキュメント | http://localhost:8000/docs |
| ヘルスチェック | http://localhost:8000/api/health |

## プロジェクト構成

```
diagram/
├── docker-compose.yml
├── frontend/                  # Next.js 16 フロントエンド
│   ├── src/
│   │   ├── app/               # App Router ページ
│   │   │   ├── (auth)/        # ログイン・新規登録
│   │   │   ├── (dashboard)/   # ダッシュボード
│   │   │   └── (editor)/      # ダイアグラムエディタ
│   │   ├── components/
│   │   │   ├── nodes/         # 21種類のカスタムノード
│   │   │   ├── edges/         # 6種類のカスタムエッジ
│   │   │   ├── canvas/        # React Flowキャンバス
│   │   │   ├── panels/        # シェイプライブラリ・プロパティパネル
│   │   │   ├── toolbar/       # ツールバー
│   │   │   ├── editor/        # エディタレイアウト
│   │   │   ├── dashboard/     # ダッシュボードコンポーネント
│   │   │   └── dialogs/       # Export/Importダイアログ
│   │   ├── stores/            # Zustand状態管理
│   │   ├── hooks/             # カスタムフック
│   │   ├── lib/               # ユーティリティ・APIクライアント
│   │   └── types/             # 型定義・Zodスキーマ
│   └── Dockerfile
├── backend/                   # FastAPI バックエンド
│   ├── app/
│   │   ├── api/               # APIエンドポイント
│   │   ├── models/            # SQLAlchemyモデル
│   │   ├── schemas/           # Pydanticスキーマ
│   │   ├── services/          # ビジネスロジック
│   │   ├── repositories/      # データアクセス
│   │   ├── core/              # 設定・認証・DB接続
│   │   └── seeds/             # シードデータ
│   ├── migrations/            # Alembicマイグレーション
│   ├── tests/                 # テスト (322件)
│   └── Dockerfile
└── docs/                      # 設計ドキュメント・実装計画
```

## API エンドポイント

### 認証
| Method | Endpoint | 説明 |
|--------|----------|------|
| POST | /api/auth/register | ユーザー登録 |
| POST | /api/auth/login | ログイン |
| POST | /api/auth/logout | ログアウト |
| GET | /api/auth/me | 現在のユーザー情報 |
| POST | /api/auth/refresh | トークンリフレッシュ |

### ダイアグラム
| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | /api/diagrams | 一覧取得 (ページネーション・検索・フィルタ) |
| POST | /api/diagrams | 新規作成 |
| GET | /api/diagrams/{id} | 取得 |
| PUT | /api/diagrams/{id} | 更新 |
| DELETE | /api/diagrams/{id} | 削除 (ソフトデリート) |
| POST | /api/diagrams/{id}/duplicate | 複製 |

### キャンバス
| Method | Endpoint | 説明 |
|--------|----------|------|
| PUT | /api/diagrams/{id}/canvas | 全体更新 |
| PATCH | /api/diagrams/{id}/canvas | 差分更新 (自動保存) |

### バージョン管理
| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | /api/diagrams/{id}/versions | バージョン一覧 |
| POST | /api/diagrams/{id}/versions | スナップショット作成 |
| GET | /api/diagrams/{id}/versions/{v1}/diff/{v2} | 差分取得 |
| POST | /api/diagrams/{id}/versions/{v}/restore | バージョン復元 |

### テンプレート
| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | /api/templates | テンプレート一覧 |
| POST | /api/templates | テンプレート保存 |
| POST | /api/templates/{id}/use | テンプレートから作成 |
| DELETE | /api/templates/{id} | テンプレート削除 |

### エクスポート / インポート
| Method | Endpoint | 説明 |
|--------|----------|------|
| POST | /api/diagrams/{id}/export?format= | エクスポート (json, mermaid, plantuml, pdf) |
| POST | /api/diagrams/import | インポート (JSON, Mermaid, PlantUML, CSV) |

## テスト

```bash
# バックエンドテスト (322件)
docker compose exec backend python -m pytest -v

# フロントエンドテスト (20件)
cd frontend && bunx vitest run
```

## ライセンス

MIT
