import os

repo = "test_repo"
chunks = []   # we will store all pieces here

for folder, subfolders, files in os.walk(repo):
    if ".git" in folder:
        continue
    for file in files:
        if file.endswith(".py") or file.endswith(".js") or file.endswith(".html"):
            path = os.path.join(folder, file)

            f = open(path, "r", errors="ignore")
            lines = f.readlines()
            f.close()

            # cut the file into pieces of 30 lines each
            for start in range(0, len(lines), 30):
                piece = lines[start : start + 30]
                chunk = {
                    "file": path,
                    "start_line": start + 1,
                    "end_line": start + len(piece),
                    "text": "".join(piece),
                }
                chunks.append(chunk)

print("Total chunks:", len(chunks))
print()
print("First chunk is from", chunks[0]["file"],
      "lines", chunks[0]["start_line"], "to", chunks[0]["end_line"])
import chromadb

client = chromadb.Client()
collection = client.create_collection("repo")

# store every chunk (Chroma makes the embeddings for us)
collection.add(
    ids=[str(i) for i in range(len(chunks))],
    documents=[c["text"] for c in chunks],
    metadatas=[{"file": c["file"],
                "start": c["start_line"],
                "end": c["end_line"]} for c in chunks],
)

# ask a question
question = input("\nAsk a question about the repo: ")
results = collection.query(query_texts=[question], n_results=3)

for i in range(3):
    info = results["metadatas"][0][i]
    print("\n--- Match", i + 1, ":", info["file"],
          "lines", info["start"], "to", info["end"])
    print(results["documents"][0][i][:300])