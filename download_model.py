from sentence_transformers import SentenceTransformer

print("--- Starting model download ---")
print("This may take several minutes depending on your internet connection.")
print("The script will appear to hang, but it is downloading in the background.")

try:
    # This line triggers the download and caches the model on your computer
    model = SentenceTransformer('all-MiniLM-L6-v2')
    print("\n✅ Model downloaded and cached successfully!")
except Exception as e:
    print(f"\n❌ An error occurred during the download: {e}")
    print("Please check your internet connection and try running this script again.")