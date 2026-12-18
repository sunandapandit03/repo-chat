try:
    __import__("pysqlite3")
    import sys
    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass
import os
import shutil
import subprocess
import streamlit as st
import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

# look for the key in .env (your laptop) first, then in Streamlit Secrets (the server)
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = None

if not api_key:
    st.error("Gemini API key not found. Add GEMINI_API_KEY in the app's Secrets.")
    st.stop()

llm = genai.Client(api_key=api_key)

EXTENSIONS = (".py", ".js", ".ts", ".html", ".css", ".java", ".cpp")
SKIP = [".git", "node_modules", "venv", "__pycache__"]


def clone_repo(url):
    if os.path.exists("cloned_repo"):
        shutil.rmtree("cloned_repo")
    subprocess.run(["git", "clone", "--depth", "1", url, "cloned_repo"], check=True)


def make_chunks(repo):
    chunks = []
    for folder, subfolders, files in os.walk(repo):
        subfolders[:] = [d for d in subfolders if d not in SKIP]
        for file in files:
            if file.endswith(EXTENSIONS):
                path = os.path.join(folder, file)
                f = open(path, "r", errors="ignore")
                lines = f.readlines()
                f.close()
                for start in range(0, len(lines), 30):
                    piece = lines[start : start + 30]
                    chunks.append({
                        "file": path,
                        "start": start + 1,
                        "end": start + len(piece),
                        "text": "".join(piece),
                    })
    return chunks


def build_database(chunks):
    client = chromadb.Client()
    try:
        client.delete_collection("repo")
    except Exception:
        pass
    collection = client.create_collection("repo")
    collection.add(
        ids=[str(i) for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[{"file": c["file"], "start": c["start"], "end": c["end"]} for c in chunks],
    )
    return collection


st.title("Repo Chat")

url = st.text_input("GitHub repo link")

if st.button("Load repo"):
    with st.spinner("Reading the repo..."):
        clone_repo(url)
        chunks = make_chunks("cloned_repo")
        st.session_state["collection"] = build_database(chunks)
    st.success("Loaded " + str(len(chunks)) + " chunks")

if "collection" in st.session_state:
    question = st.text_input("Ask a question about this repo")
    if question:
        results = st.session_state["collection"].query(query_texts=[question], n_results=3)

        context = ""
        for i in range(len(results["documents"][0])):
            info = results["metadatas"][0][i]
            context += "[" + info["file"] + ", lines " + str(info["start"]) + "-" + str(info["end"]) + "]\n"
            context += results["documents"][0][i] + "\n\n"

        prompt = (
            "You answer questions about a code repository.\n"
            "Use ONLY the code below. After each fact, cite the file and lines like [flood.py, lines 1-30].\n"
            "If the answer is not in the code, say: I could not find this in the repo.\n\n"
            "CODE:\n" + context + "QUESTION: " + question
        )

        answer = llm.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        st.write(answer.text)

        with st.expander("Sources"):
            for i in range(len(results["documents"][0])):
                info = results["metadatas"][0][i]
                st.write(info["file"] + ", lines " + str(info["start"]) + "-" + str(info["end"]))
                st.code(results["documents"][0][i])