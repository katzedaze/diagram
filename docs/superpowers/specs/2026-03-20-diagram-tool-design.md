# Diagram Tool Design Spec

LucidChart同等機能を持つWebベースダイアグラム作成ツール。

## 1. 技術スタック

| レイヤー | 技術 | バージョン |
|---------|------|----------|
| フロントエンド | Next.js (App Router) | 16.x |
| UI | shadcn/ui + Tailwind CSS | latest |
| キャンバス | React Flow (@xyflow/react) | 12.x |
| バリデーション | Zod | latest |
| 状態管理 | Zustand | latest |
| ビルドツール | Bun | latest |
| バックエンド | FastAPI + Pydantic v2 | 0.128+ |
| ORM | SQLAlchemy 2.0 + Alembic | latest |
| DB | PostgreSQL | 16 |
| 認証 | Auth.js v5 (NextAuth) + FastAPI JWT | latest |
| コンテナ | Docker + Docker Compose | latest |

## 2. アーキテクチャ

**モノリシック SPA + REST API** 方式を採用。

- フロントエンド: Next.js App Routerによる SPA
- バックエンド: FastAPI REST API
- 通信: REST API + デバウンス自動保存（300ms）
- 認証: NextAuth.jsでOAuth/メールパスワード認証 → FastAPIでJWT検証

将来のリアルタイムコラボレーション追加時にWebSocketを後付け可能な設計。

### CORS設定

- フロントエンド（Next.js）とバックエンド（FastAPI）は別ポートで動作
- FastAPIの `CORSMiddleware` でフロントエンドのオリジンを許可
- `allow_credentials=True` でcookieの送受信を許可
- 本番環境では明示的なオリジン指定（ワイルドカード禁止）

## 3. プロジェクト構成

```
diagram/
├── docker-compose.yml
├── frontend/
│   ├── package.json
│   ├── next.config.ts
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/           # 認証関連ページ（login, register）
│   │   │   ├── (dashboard)/      # ダッシュボード
│   │   │   └── (editor)/         # ダイアグラムエディタ
│   │   ├── components/
│   │   │   ├── ui/               # shadcn/ui
│   │   │   ├── canvas/           # React Flowキャンバス
│   │   │   ├── nodes/            # カスタムノード定義
│   │   │   ├── edges/            # カスタムエッジ定義
│   │   │   ├── panels/           # プロパティパネル等
│   │   │   └── toolbar/          # ツールバー
│   │   ├── lib/                  # ユーティリティ
│   │   ├── stores/               # Zustand状態管理
│   │   └── types/                # 型定義 + Zodスキーマ
│   └── Dockerfile
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── api/                  # APIルーター
│   │   ├── models/               # SQLAlchemyモデル
│   │   ├── schemas/              # Pydanticスキーマ
│   │   ├── services/             # ビジネスロジック
│   │   ├── repositories/         # データアクセス
│   │   └── core/                 # 設定・認証・DB接続
│   ├── migrations/               # Alembic
│   └── Dockerfile
└── docs/
```

## 4. データモデル

### users

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| email | VARCHAR | ユニーク |
| name | VARCHAR | 表示名 |
| avatar_url | VARCHAR | アバター画像URL |
| password_hash | VARCHAR | nullable（OAuth時はnull） |
| provider | VARCHAR | 認証プロバイダ（email, google, github） |
| provider_id | VARCHAR | プロバイダ側のID |
| created_at | TIMESTAMP | 作成日時 |
| updated_at | TIMESTAMP | 更新日時 |

**インデックス:** `email` (UNIQUE), `(provider, provider_id)` (UNIQUE)

### diagrams

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| user_id | UUID | FK → users |
| title | VARCHAR | ダイアグラム名 |
| description | TEXT | 説明 |
| diagram_type | VARCHAR | flowchart, erd, uml, network, generic |
| thumbnail_url | VARCHAR | サムネイル画像URL |
| is_template | BOOLEAN | テンプレートフラグ |
| template_id | UUID | FK → diagrams（元テンプレート） |
| is_deleted | BOOLEAN | ソフトデリート（default: false） |
| created_at | TIMESTAMP | 作成日時 |
| updated_at | TIMESTAMP | 更新日時 |

**インデックス:** `user_id`, `(user_id, is_deleted)`, `(is_template, is_deleted)`

**削除戦略:** ソフトデリート。`DELETE /api/diagrams/{id}` は `is_deleted=true` に更新。関連する `diagram_nodes`, `diagram_edges`, `diagram_versions` はカスケードで物理削除不要（diagram_id経由でフィルタ）。

**サムネイル生成:** 自動保存時にフロント側で `html-to-image` を使いキャンバスの縮小画像を生成し、Base64でバックエンドに送信。バックエンドはローカルストレージ（`/uploads/thumbnails/`）に保存。

### diagram_nodes

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| diagram_id | UUID | FK → diagrams |
| type | VARCHAR | ノードタイプ（process, decision, entity等） |
| position_x | FLOAT | X座標 |
| position_y | FLOAT | Y座標 |
| width | FLOAT | 幅 |
| height | FLOAT | 高さ |
| data | JSONB | ノード固有データ（ラベル、カラム定義等） |
| style | JSONB | スタイル（色、フォント、ボーダー等） |
| z_index | INTEGER | 重なり順 |
| created_at | TIMESTAMP | 作成日時 |
| updated_at | TIMESTAMP | 更新日時 |

**インデックス:** `diagram_id`

### diagram_edges

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| diagram_id | UUID | FK → diagrams |
| source_node_id | UUID | FK → diagram_nodes |
| target_node_id | UUID | FK → diagram_nodes |
| source_handle | VARCHAR | ソース接続ポイント |
| target_handle | VARCHAR | ターゲット接続ポイント |
| type | VARCHAR | エッジタイプ（straight, bezier, step等） |
| data | JSONB | エッジ固有データ（ラベル、カーディナリティ等） |
| style | JSONB | スタイル（色、太さ、点線等） |
| animated | BOOLEAN | アニメーション有無 |
| created_at | TIMESTAMP | 作成日時 |
| updated_at | TIMESTAMP | 更新日時 |

**インデックス:** `diagram_id`, `source_node_id`, `target_node_id`

### diagram_versions

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| diagram_id | UUID | FK → diagrams |
| version_number | INTEGER | バージョン番号（連番） |
| snapshot | JSONB | 全ノード・エッジの完全な状態 |
| diff | JSONB | 前バージョンとの差分 |
| created_by | UUID | FK → users（スナップショット作成者） |
| created_at | TIMESTAMP | 作成日時 |

**インデックス:** `diagram_id`, `(diagram_id, version_number)` (UNIQUE)

**保持ポリシー:** 最新100バージョンを保持。100を超えた古いバージョンはスナップショットをnullにし、diffのみ保持（必要時に再構築可能）。

### shape_libraries

| カラム | 型 | 説明 |
|-------|---|------|
| id | UUID | PK |
| diagram_type | VARCHAR | 図の種類 |
| name | VARCHAR | シェイプ名 |
| icon | VARCHAR | アイコン（SVGパスまたはコンポーネント名） |
| default_data | JSONB | デフォルトデータ |
| default_style | JSONB | デフォルトスタイル |
| category | VARCHAR | カテゴリ（グルーピング用） |

## 5. キャンバスエンジン設計

### カスタムノード体系

React Flowのカスタムノード機能を使い、図の種類ごとにノードタイプを定義。

```
nodes/
├── base/
│   └── BaseNode.tsx            # 全ノード共通ラッパー（選択、リサイズ、ハンドル管理）
├── flowchart/
│   ├── ProcessNode.tsx         # 処理（長方形）
│   ├── DecisionNode.tsx        # 分岐（ひし形）
│   ├── StartEndNode.tsx        # 開始/終了（角丸長方形）
│   ├── IONode.tsx              # 入出力（平行四辺形）
│   └── SubprocessNode.tsx      # サブプロセス
├── erd/
│   ├── EntityNode.tsx          # エンティティ（テーブル名 + カラム一覧）
│   └── RelationshipNode.tsx    # リレーション
├── uml/
│   ├── ClassNode.tsx           # クラス（名前 + 属性 + メソッド区画）
│   ├── ActorNode.tsx           # アクター
│   ├── LifelineNode.tsx        # ライフライン（シーケンス図）
│   └── UseCaseNode.tsx         # ユースケース（楕円）
├── network/
│   ├── ServerNode.tsx          # サーバー
│   ├── DatabaseNode.tsx        # データベース
│   ├── CloudNode.tsx           # クラウド
│   ├── RouterNode.tsx          # ルーター
│   └── FirewallNode.tsx        # ファイアウォール
└── generic/
    ├── RectangleNode.tsx       # 汎用矩形
    ├── CircleNode.tsx          # 円
    ├── DiamondNode.tsx         # ひし形
    ├── TextNode.tsx            # テキストブロック
    └── ImageNode.tsx           # 画像
```

### カスタムエッジ体系

```
edges/
├── StraightEdge.tsx            # 直線
├── BezierEdge.tsx              # ベジェ曲線
├── StepEdge.tsx                # 直角折れ線
├── ERRelationEdge.tsx          # ER図用（カーディナリティ表示）
├── UMLAssociationEdge.tsx      # UML関連線（実線、破線、矢印種別）
└── AnimatedEdge.tsx            # アニメーション付きエッジ
```

### 状態管理（Zustand）

```typescript
interface CanvasStore {
  // React Flow 状態
  nodes: Node[]
  edges: Edge[]
  onNodesChange: OnNodesChange
  onEdgesChange: OnEdgesChange
  onConnect: OnConnect

  // 操作
  addNode: (type: string, position: XYPosition) => void
  updateNodeData: (id: string, data: Partial<NodeData>) => void
  deleteSelected: () => void

  // Undo/Redo（コマンドパターン）
  undoStack: Command[]
  redoStack: Command[]
  undo: () => void
  redo: () => void

  // 自動保存
  isDirty: boolean
  lastSavedAt: Date | null
  saveToServer: () => Promise<void>
}
```

### キャンバス操作

- **ドラッグ&ドロップ**: サイドバーのシェイプライブラリからキャンバスにD&Dしてノード追加
- **インライン編集**: ノードダブルクリックでテキスト編集モード
- **マルチ選択**: Shift+クリックまたは範囲選択で複数ノード選択
- **コピー&ペースト**: Ctrl+C/V で選択ノード・エッジを複製
- **スナップ**: グリッドスナップ（トグル可能）
- **ズーム&パン**: マウスホイールでズーム、ドラッグでパン

## 6. UIレイアウト

### エディタ画面

- **トップバー**: ロゴ、メニュー（File/Edit/View/Insert）、自動保存ステータス、Share、ユーザーアバター
- **ツールバー**: 選択/パン/シェイプ/テキスト/ライン、Undo/Redo、塗りつぶし/ボーダー/フォントサイズ
- **左サイドバー（200px）**: シェイプライブラリ（検索 + カテゴリ別グリッド）、ドラッグ&ドロップ対応
- **キャンバス（中央）**: React Flowメイン領域、グリッド背景、ミニマップ（右下）、ズームコントロール（左下）
- **右パネル（220px）**: 選択中ノードのプロパティ編集（型、ラベル、位置、サイズ、色、フォント）、Version Historyトグル

### ダッシュボード画面

- **最近のダイアグラム**: サムネイル付きカードグリッド
- **テンプレート**: システム・ユーザーテンプレートのギャラリー
- **全ダイアグラム**: グリッド/リスト切り替え、種類・作成日フィルタ、検索

## 7. REST API設計

### 認証

| Method | Endpoint | 説明 |
|--------|----------|------|
| POST | `/api/auth/register` | メール/パスワード登録 |
| POST | `/api/auth/login` | ログイン（JWT発行） |
| POST | `/api/auth/refresh` | トークンリフレッシュ |
| GET | `/api/auth/me` | 現在のユーザー情報 |
| GET/POST | `/api/auth/{provider}` | OAuth (Google/GitHub) |
| POST | `/api/auth/logout` | ログアウト（cookie無効化） |

### エラーレスポンス形式

全APIエンドポイント共通:

```json
{
  "detail": "Human-readable error message",
  "code": "MACHINE_READABLE_CODE",
  "errors": [{"field": "email", "message": "Already exists"}]  // バリデーションエラー時のみ
}
```

主要ステータスコード: `400` バリデーション, `401` 未認証, `403` 認可エラー, `404` 未発見, `409` 競合, `422` 入力不正, `429` レート制限超過

### ダイアグラム CRUD

| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | `/api/diagrams?page=1&limit=20&q=&type=&sort=updated_at` | 一覧取得 |
| POST | `/api/diagrams` | 新規作成 |
| GET | `/api/diagrams/{id}` | 取得（ノード・エッジ含む） |
| PUT | `/api/diagrams/{id}` | 更新 |
| DELETE | `/api/diagrams/{id}` | 削除 |
| POST | `/api/diagrams/{id}/duplicate` | 複製 |

### キャンバス操作

| Method | Endpoint | 説明 |
|--------|----------|------|
| PUT | `/api/diagrams/{id}/canvas` | キャンバス全体の一括更新 |
| PATCH | `/api/diagrams/{id}/canvas` | 差分更新（自動保存用、下記参照） |

#### PATCH差分ペイロード形式

```json
{
  "nodes": {
    "added": [{ "id": "uuid", "type": "process", "position": {...}, "data": {...}, "style": {...} }],
    "updated": [{ "id": "uuid", "position": {...}, "data": {...} }],
    "removed": ["uuid1", "uuid2"]
  },
  "edges": {
    "added": [{ "id": "uuid", "source": "...", "target": "...", "type": "..." }],
    "updated": [{ "id": "uuid", "data": {...} }],
    "removed": ["uuid1"]
  }
}
```

#### ページネーションレスポンス形式

```json
{
  "items": [...],
  "total": 42,
  "page": 1,
  "limit": 20,
  "pages": 3
}
```

### バージョン管理

| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | `/api/diagrams/{id}/versions` | バージョン一覧 |
| GET | `/api/diagrams/{id}/versions/{version}` | 特定バージョン取得 |
| POST | `/api/diagrams/{id}/versions` | 手動スナップショット作成 |
| GET | `/api/diagrams/{id}/versions/{v1}/diff/{v2}` | 2バージョン間の差分 |
| POST | `/api/diagrams/{id}/versions/{version}/restore` | バージョン復元 |

### テンプレート

| Method | Endpoint | 説明 |
|--------|----------|------|
| GET | `/api/templates` | テンプレート一覧 |
| POST | `/api/templates` | テンプレート保存 |
| POST | `/api/templates/{id}/use` | テンプレートから新規作成 |
| DELETE | `/api/templates/{id}` | テンプレート削除 |

### エクスポート / インポート

| Method | Endpoint | 説明 |
|--------|----------|------|
| POST | `/api/diagrams/{id}/export` | エクスポート（format: png, svg, pdf, json, mermaid, plantuml） |
| POST | `/api/diagrams/import` | インポート（multipart upload、最大10MB） |

## 8. エクスポート/インポート詳細

### エクスポート

| フォーマット | 実装方法 |
|-------------|---------|
| PNG/JPEG | フロント側 `html-to-image` でキャンバスキャプチャ |
| SVG | React FlowのSVGノードを直接エクスポート |
| PDF | バックエンド `weasyprint` でSVGからPDF変換 |
| JSON | ダイアグラムデータ（ノード・エッジ・メタデータ）をJSON出力 |
| Mermaid | ノード・エッジ構造からMermaid構文を生成（バックエンド） |
| PlantUML | ノード・エッジ構造からPlantUML構文を生成（バックエンド） |

### インポート

| フォーマット | 実装方法 |
|-------------|---------|
| JSON | 独自フォーマットJSON → ノード・エッジ復元 |
| Mermaid | Mermaid構文パース → ノード・エッジ変換（バックエンド） |
| PlantUML | PlantUML構文パース → ノード・エッジ変換（バックエンド） |
| CSV | ER図用：テーブル定義CSV → Entityノード生成 |

## 9. 自動保存フロー

```
ユーザー操作（ノード移動、テキスト編集等）
  ↓
Zustand store更新 → isDirty = true
  ↓
デバウンス 300ms（最後の操作から300ms後に発火）
  ↓
PATCH /api/diagrams/{id}/canvas（変更差分のみ送信）
  ↓
バックエンド: 差分適用 → DB更新
  ↓
自動バージョン作成ルール:
  - 5分ごとに自動スナップショット
  - 手動保存（Ctrl+S）時にスナップショット
  - 前回スナップショットとの差分(diff)を計算して保存
  ↓
フロント: isDirty = false, lastSavedAt更新
  ↓
UI表示: "Auto-saved Xs ago"
```

## 10. バージョン差分表示

- **スナップショット**: 全ノード・エッジの完全な状態をJSONBで保存
- **差分(diff)**: 前バージョンとの変更点（追加・削除・変更されたノード/エッジ）
- **差分表示UI**: 右パネルに「Version History」パネルを切り替え表示
  - バージョン一覧（タイムスタンプ + 変更概要）
  - 2バージョン選択 → 差分ハイライト表示
  - 追加ノード: 緑枠、削除ノード: 赤枠、変更ノード: 黄枠
  - ワンクリックで任意のバージョンに復元

## 11. 認証フロー

### トークン戦略

**httpOnly cookie方式を採用。** Authorizationヘッダー方式は使わない。

- JWTはhttpOnly, Secure, SameSite=Lax のcookieに格納
- XSS攻撃でトークンを窃取されるリスクを排除
- CSRF対策: SameSite=Lax + カスタムヘッダー（`X-Requested-With`）で二重チェック
- リフレッシュトークンは別のhttpOnly cookieに格納（長寿命）

### メール/パスワード

1. フロント: 登録フォーム → `POST /api/auth/register`
2. バックエンド: パスワードハッシュ化（bcrypt）→ DB保存 → JWT発行
3. バックエンド: JWTをhttpOnly cookieにセット（Set-Cookie）
4. 以降のAPIリクエスト: ブラウザが自動的にcookieを送信

### OAuth (Google/GitHub)

1. フロント: NextAuth.jsのsignIn() → プロバイダのOAuth画面にリダイレクト
2. コールバック: NextAuth.jsがトークン取得 → ユーザー情報取得
3. バックエンド: ユーザーが未登録なら自動作成、既存ならログイン
4. JWT発行 → httpOnly cookieにセット

### 認可（Authorization）

- **ダイアグラム**: 作成者のみがCRUD可能（`diagram.user_id == current_user.id`）
- **テンプレート**: システムテンプレートは全ユーザー読み取り可。ユーザーテンプレートは作成者のみCRUD可
- **バージョン**: ダイアグラムのオーナーのみアクセス可
- **実装**: FastAPIのDependencyとして `get_current_user` + `verify_diagram_owner` を全エンドポイントに適用

## 12. 非機能要件

- **パフォーマンス**: キャンバスは500ノードまでスムーズに動作
- **自動保存遅延**: 操作から保存完了まで2秒以内
- **ページロード**: ダッシュボード初回ロード3秒以内
- **エクスポート**: PNG/SVG は5秒以内、PDF は10秒以内
- **ブラウザ対応**: Chrome, Firefox, Safari, Edge（最新2バージョン）
- **レート制限**: 自動保存 PATCH: 60req/min、その他API: 120req/min、認証系: 10req/min

## 13. 決定事項まとめ

- 全種類のダイアグラム対応（フローチャート、ER図、ネットワーク図、UML図、汎用）
- 単一ユーザー（リアルタイムコラボレーションは後から追加）
- フルインポート/エクスポート（画像、PDF、Mermaid、PlantUML、JSON、CSV）
- OAuth認証（Google, GitHub）+ メール/パスワード
- プリセット + ユーザー作成テンプレート
- React Flow（SVGベース）
- リアルタイム自動保存（デバウンス300ms）
- バージョン履歴 + 差分表示
- Docker / Next.js 16 / shadcn/ui / Bun / Zod / FastAPI / PostgreSQL 16
