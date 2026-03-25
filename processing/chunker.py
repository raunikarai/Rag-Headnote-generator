# processing/chunker.py

from config.settings import CHUNK_SIZE


def chunk_pages(pages):
    chunks = []

    for page in pages:
        words = page["text"].split()

        for i in range(0, len(words), CHUNK_SIZE):
            chunk_text = " ".join(words[i:i + CHUNK_SIZE])

            chunks.append({
                "text": chunk_text,
                "page": page["page"]
            })

    return chunks
