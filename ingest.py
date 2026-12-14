import glob, os
import chromadb, ollama

EMBED_MODEL = "bge-m3"
CHUNK_SIZE = 300   # 1チャンクの文字数
OVERLAP = 50       # チャンク同士を少し重ねて、文の途中で切れても意味が残るようにする

def split_text(text):
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + CHUNK_SIZE])
        start += CHUNK_SIZE - OVERLAP
    return chunks

client = chromadb.PersistentClient(path="chroma_db")
try:
    client.delete_collection("minamo")   # 実行するたびに作り直す
except Exception:
    pass
col = client.create_collection("minamo")

ids, docs, metas = [], [], []
for path in sorted(glob.glob("docs/*.md")):
    name = os.path.basename(path)
    text = open(path, encoding="utf-8").read()
    for i, chunk in enumerate(split_text(text)):
        ids.append(f"{name}#{i}")
        docs.append(chunk)
        metas.append({"source": name})

embs = ollama.embed(model=EMBED_MODEL, input=docs)["embeddings"]
col.add(ids=ids, documents=docs, embeddings=embs, metadatas=metas)
print(f"{len(docs)}個のチャンクを保存しました")
