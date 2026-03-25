# scripts/inspect_lancedb.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from embedding.vector_store import LanceVectorStore

store = LanceVectorStore()
table = store.table

# Convert table to pandas DataFrame
df = table.to_pandas()

print(f"\nTotal rows in vector DB: {len(df)}\n")

# Create a display-friendly table (truncate text for readability)
display_df = df[["section", "page", "text"]].copy()
display_df["text"] = display_df["text"].str[:100] + "..."
display_df["vector_dim"] = df["vector"].apply(len)

# Configure pandas display options for better table output
pd.set_option("display.max_colwidth", 80)
pd.set_option("display.width", 200)

print(display_df.to_string(index=True))

