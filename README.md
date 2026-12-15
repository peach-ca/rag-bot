# rag-bot｜社内文書QAの品質と応答時間を評価する

架空の会社の社内規定を検索し、日本語で質問に答えるRAGアプリです。モデルを大きくしたとき、回答の改善に対して待ち時間がどれだけ増えるかを調べました。

**今回の基準では Qwen2.5 3B を選びました。** 7Bは3Bが誤ったコアタイムの質問にも正しく答えましたが、平均応答時間が1.44秒から3.65秒に延び、目標の3秒を超えました。

## モデル比較

[評価用の20問](eval.jsonl)を各モデルで3回ずつ実行しました。各回の前に「こんにちは」でウォームアップし、その結果は集計から除外しました。

| モデル | 各回のキーワード合格率 | 各回の平均応答時間（秒） | 3回平均 | 判定 |
|---|---|---|---:|---|
| Qwen2.5 3B | 95% / 95% / 95% | 2.225 / 1.058 / 1.026 | 1.436秒 | PASS |
| Qwen2.5 7B | 100% / 100% / 100% | 4.983 / 2.647 / 3.321 | 3.650秒 | FAIL |

[quality_gate.py](quality_gate.py) は、実験用に設定した「平均合格率95%以上、平均応答時間3秒以内」を両方満たすと終了コード0を返します。応答時間は質問のベクトル化から回答生成までの実測値で、ブラウザとの通信時間は含みません。

### 合格率95%でも残った誤答

「コアタイムは何時から何時？」に対して、3Bは3回ともフレキシブルタイムの時間帯を回答しました。[勤務規定](docs/02_working_hours.md)で定められたコアタイムは11:00〜15:00です。全6回で各質問の検索結果が一致していたため、回答生成の段階で差が出たと分かります。

当初の採点では、誤答にも「11:00」と「15:00」が含まれていたため合格していました。そこで「7:00」「22:00」を禁止語に加えました。ただし、正しく補足説明した回答まで不合格になる可能性があります。未知の質問への正答率は未検証です。

## 処理の流れ

```mermaid
flowchart LR
    U[質問] --> A[FastAPI]
    A --> B[Ollama / bge-m3]
    B --> C[ChromaDBで上位3件を検索]
    C --> D[プロンプト作成]
    D --> E[Ollama / Qwen2.5]
    E --> R[回答]
    A --> S[(SQLite)]
    S --> V[Streamlit]
    A -. 処理ごとの時間 .-> L[Langfuse Cloud]
```

- **Streamlit** でリクエスト数、平均応答時間、エラー率、個別ログを確認できます。
- **Langfuse** で `rag-pipeline` を開くと、ベクトル化・検索・プロンプト作成・回答生成の時間を比較できます。
- [eval.py](eval.py) は [rag.py](rag.py) を直接呼び出し、評価結果をJSONに保存します。APIの利用ログとは別に集計します。

### 遅い回答を調べた例

同じ質問で全体の処理時間が6.32秒から0.84秒に短縮しました。Langfuseで内訳を見ると、モデル読み込みは1.82秒から0.003秒、入力処理は2.19秒から0.054秒に短縮し、文章生成は0.58秒と0.54秒でした。モデルのメモリ保持や入力の計算結果の再利用が影響した可能性があります。

## ローカルでの起動

macOS上でDocker DesktopとOllamaを起動します。APIとダッシュボードはDockerで、OllamaはMac上で動かします。以下はリポジトリのルートで実行します。

```bash
ollama pull bge-m3
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b  # 比較実験用
```

### 1. 環境変数を設定する

ルートに `.env` を作成します。Langfuse Cloudの日本リージョンを使う場合の例です。

```dotenv
LANGFUSE_PUBLIC_KEY=プロジェクトの公開キー
LANGFUSE_SECRET_KEY=プロジェクトの秘密キー
LANGFUSE_BASE_URL=https://jp.cloud.langfuse.com
```

Langfuseには処理時間やトークン数などを送信します。質問・回答・検索文書はローカルのログや評価結果に含まれます。実験には架空のデータを使い、秘密鍵やログを公開しないでください。

### 2. 初回のみ検索用DBを作成する

**注意**　[ingest.py](ingest.py) は既存の `minamo` コレクションを削除して作り直します。構築済みの環境ではこの手順を飛ばしてください。

```bash
mkdir -p chroma_db results
touch logs.db
docker compose build api
docker compose run --rm -v "$PWD/docs:/app/docs:ro" -v "$PWD/ingest.py:/app/ingest.py:ro" api python ingest.py
```

### 3. 起動して質問する

```bash
docker compose up -d --build
docker compose ps
```

[Swagger UI](http://localhost:8002/docs) の `POST /ask` で次のJSONを送信し、[ダッシュボード](http://localhost:8502) を再読み込みします。

```json
{"question": "在宅勤務手当はいくらですか？"}
```

停止は `docker compose stop`、再開は `docker compose up -d` です。

## 評価を再現する

プロンプトを固定し、検索件数3件、temperature 0、seed 42で実行します。次のコマンドは各モデルを3回評価し、合計6件のJSONを `results/` に保存します。

```bash
for model in qwen2.5:3b qwen2.5:7b; do
  for i in 1 2 3; do
    docker compose exec -T -e CHAT_MODEL="$model" api python eval.py || break 2
  done
done
```

MacのPython 3で、同一モデルの今回の3ファイルを指定します。ファイル名は実行時に表示されたものに置き換えてください。判定のために再度LLMを呼び出す必要はありません。

```bash
python3 quality_gate.py results/run1.json results/run2.json results/run3.json
```

モデルごとに実行し、合格率と速度の両方を確認します。計測値は端末や実行時の負荷によって変わります。

## 今後の課題

- コアタイムのような重要項目を個別に判定し、全体の合格率が高くても同じ誤答が続く場合に検出する。
- 評価結果にプロンプトの版と評価データの識別情報を保存し、条件の違う実験が混ざるのを防ぐ。
