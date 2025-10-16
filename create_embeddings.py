import chromadb
from sentence_transformers import SentenceTransformer
import os
import shutil

# --- THIS IS THE CRUCIAL CHANGE ---
# 1. Define the path for the database first.
DB_PATH = "./chroma_db"

# 2. If the folder exists, delete it completely BEFORE doing anything else.
if os.path.exists(DB_PATH):
    print(f"Removing old database folder: '{DB_PATH}' for a fresh start...")
    shutil.rmtree(DB_PATH)
    print("Cleanup complete.")

# 3. NOW, create the new client, which will create a new, clean folder.
client = chromadb.PersistentClient(path=DB_PATH)
# ------------------------------------

# This list of documents stays the same
documents = [
    # (Your list of documents here)
    "A classic white silk blouse for work or formal events.",
    "A modern graphic t-shirt for casual streetwear looks.",
    # ... all your other clothing items ...
]

# This will now load the model from your computer's cache, which is fast
print("Loading sentence transformer model...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("Encoding documents...")
embeddings = model.encode(documents)

print("Creating collection and adding items...")
collection = client.get_or_create_collection("fashion_items")

collection.add(
    embeddings=embeddings,
    documents=documents,
    metadatas=[{"source": "my_closet"} for _ in documents],
    ids=[f"item_{i}" for i in range(len(documents))]
)

print(f"\n✅ Fashion knowledge base created successfully in the '{DB_PATH}' folder!")