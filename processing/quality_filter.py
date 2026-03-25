# processing/quality_filter.py

from config.settings import MIN_CHUNK_WORDS


def filter_chunks(chunks):
    return [
        c for c in chunks
        if len(c["text"].split()) >= MIN_CHUNK_WORDS
    ]
