import sys
import chromadb, ollama

EMBED_MODEL = "bge-m3"
CHAT_MODEL = "qwen2.5:3b"
TOP_K = 3   # 何個のチャンクを取り出すか

col = chromadb.PersistentClient(path="chroma_db").get_collection("minamo")
question = sys.argv[1] if len(sys.argv) > 1 else input("質問: ")

# 質問をベクトルにして、意味が近いチャンクを探す
q_emb = ollama.embed(model=EMBED_MODEL, input=question)["embeddings"][0]
res = col.query(query_embeddings=[q_emb], n_results=TOP_K)
contexts = res["documents"][0]
sources = [m["source"] for m in res["metadatas"][0]]

print("--- 検索で見つかった資料 ---")
for s, c in zip(sources, contexts):
    print(f"[{s}] {c[:40].replace(chr(10), ' ')}...")

# 見つけた資料をプロンプトに入れてLLMに渡す
context_text = "\n\n".join(f"[{s}]\n{c}" for s, c in zip(sources, contexts))
prompt = f"""あなたは株式会社ミナモラボの社内ヘルプデスクです。
以下の社内資料だけを根拠に、質問に日本語で簡潔に答えてください。
資料に答えがない場合は「資料には記載がありません」と答えてください。

# 社内資料
{context_text}

# 質問
{question}"""

ans = ollama.chat(model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}])
print("\n--- 回答 ---")
print(ans["message"]["content"])
