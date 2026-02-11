# Zoom Opener (Alfred Workflow)

Google カレンダーから直近の Zoom 会議 URL を取得し、Alfred から素早く参加できるスクリプト。

## セットアップ

### 1. Google Cloud Console の準備

- Google Cloud Console で OAuth 2.0 クライアント ID を作成
- `credentials.json` をこのディレクトリに配置

### 2. 依存パッケージのインストール

```bash
uv sync
```

### 3. 初回認証

```bash
uv run python main.py
```

ブラウザが開くので Google アカウントで認証してください。認証後 `token.json` が生成されます。

## Alfred 連携

Script Filter に以下を設定:

```bash
cd ${HOME}/workspace/alfred/zoom_opener && /opt/homebrew/bin/uv run python main.py
```

## 仕組み

- 現在時刻の前後 12 時間のカレンダーイベントを取得
- イベントの説明・場所・タイトルから Zoom URL を抽出
- 開始から 1 時間以上経過したイベントは除外
- 開始時刻が近い順にソートして Alfred に表示
