import ollama

res = ollama.chat(
    model="qwen2.5:3b",
    messages=[{"role": "user", "content": "LLMOpsとは何か、一文で説明して"}],
)
print(res["message"]["content"])

emb = ollama.embed(model="nomic-embed-text", input="こんにちは")
print("埋め込みベクトルの次元数:", len(emb["embeddings"][0]))
