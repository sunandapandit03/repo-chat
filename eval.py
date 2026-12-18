import os
import chromadb

CHUNK_SIZE = 30

repos = {
    "FloodFlow": {
        "folder": "test_repo",
        "tests": [
            ("where are the shelter bed capacities defined?", "flood.py"),
            ("where are the rain forecast presets defined?", "flood.py"),
            ("where are the road elevations defined?", "flood.py"),
            ("where are the graph edges with capacity and length listed?", "flood.py"),
            ("where are the zone and shelter names listed?", "flood.py"),
            ("where are the time step and number of layers defined?", "flood.py"),
            ("what is the page title?", "index.html"),
            ("where is the dark mode styling?", "index.html"),
            ("where is the button styling?", "index.html"),
            ("where is the mobile layout for narrow screens?", "index.html"),
        ],
    },
    "requests": {
        "folder": "repo2",
        "tests": [
            ("where are cookies handled?", "cookies.py"),
            ("where is the Session class that keeps settings between requests?", "sessions.py"),
            ("where are HTTP connections and retries set up?", "adapters.py"),
            ("where is basic authentication implemented?", "auth.py"),
            ("where are the custom exception classes defined?", "exceptions.py"),
            ("where is the Response object defined?", "models.py"),
            ("where are the status code names like 404 mapped?", "status_codes.py"),
            ("where is the case-insensitive dictionary defined?", "structures.py"),
            ("where are the get and post helper functions defined?", "api.py"),
            ("where are hooks for responses defined?", "hooks.py"),
        ],
    },
    "flask": {
        "folder": "repo3",
        "tests": [
            ("where is the request context defined?", "ctx.py"),
            ("where is the Flask application class defined?", "flask/app.py"),
            ("where are blueprints defined?", ("flask/blueprints.py", "sansio/blueprints.py")),
            ("where is the test client defined?", ("testing.py", "flask/app.py")),
            ("where is the session handling implemented?", "sessions.py"),
            ("where is the configuration object defined?", "config.py"),
            ("where is the command line interface implemented?", "cli.py"),
            ("where are template rendering functions defined?", "templating.py"),
            ("where are the global proxies like current_app and request defined?", "globals.py"),
            ("where is the logging setup?", "logging.py"),
        ],
    },
}

SKIP = [".git", "node_modules", "venv", "__pycache__", "tests", "docs"]


def make_chunks(folder):
    chunks = []
    for root, subfolders, files in os.walk(folder):
        subfolders[:] = [d for d in subfolders if d not in SKIP]
        for file in files:
            if file.endswith((".py", ".js", ".html")):
                path = os.path.join(root, file)
                f = open(path, "r", errors="ignore")
                lines = f.readlines()
                f.close()
                for start in range(0, len(lines), CHUNK_SIZE):
                    piece = lines[start : start + CHUNK_SIZE]
                    chunks.append({"file": path, "text": "".join(piece)})
    return chunks


client = chromadb.Client()
all_scores = []

for name, info in repos.items():
    chunks = make_chunks(info["folder"])
    collection = client.create_collection(name.lower())
    collection.add(
        ids=[str(i) for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[{"file": c["file"]} for c in chunks],
    )

    correct = 0
    for question, expected_file in info["tests"]:
        results = collection.query(query_texts=[question], n_results=3)
        found = False
        for meta in results["metadatas"][0]:
            if meta["file"].endswith(expected_file):
                found = True
        if found:
            correct += 1
        else:
            print("FAIL (" + name + "):", question)
            print("   wanted:", expected_file)
            for meta in results["metadatas"][0]:
                print("   got:   ", meta["file"])

    percent = round(100 * correct / len(info["tests"]))
    print(name + ":", len(chunks), "chunks,", correct, "/", len(info["tests"]), "=", str(percent) + "%")
    all_scores.append(percent)

print("\nAverage:", round(sum(all_scores) / len(all_scores)), "%")