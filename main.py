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

from dotenv import load_dotenv
from google import genai

load_dotenv()
llm = genai.Client()   # reads GEMINI_API_KEY from .env

# put the top 3 chunks together, with their file names and line numbers
context = ""
for i in range(3):
    info = results["metadatas"][0][i]
    text = results["documents"][0][i]
    context += "[" + info["file"] + ", lines " + str(info["start"]) + "-" + str(info["end"]) + "]\n"
    context += text + "\n\n"

prompt = (
    "You answer questions about a code repository.\n"
    "Use ONLY the code below. After each fact, cite the file and lines like [flood.py, lines 1-30].\n"
    "If the answer is not in the code, say: I could not find this in the repo.\n\n"
    "CODE:\n" + context +
    "QUESTION: " + question
)
answer = llm.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
print("\n" + answer.text)