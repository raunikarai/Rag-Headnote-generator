# embedding/vector_store.py

import lancedb
import pyarrow as pa
import os
import shutil


class LanceVectorStore:
    def __init__(self, db_path="data/lancedb"):
        os.makedirs(db_path, exist_ok=True)
        
        try:
            self.db = lancedb.connect(db_path)

            # Create table if not exists
            if "headnotes" not in self.db.table_names():
                schema = pa.schema([
                    pa.field("vector", pa.list_(pa.float32(), 384)),
                    pa.field("text", pa.string()),
                    pa.field("page", pa.int32()),
                    pa.field("section", pa.string())
                ])
                self.table = self.db.create_table("headnotes", schema=schema)
            else:
                self.table = self.db.open_table("headnotes")
        
        except Exception as e:
            # Handle Lance version compatibility issues
            if "This dataset cannot be written by this version of Lance" in str(e):
                print(f"Lance version compatibility issue detected. Recreating database...")
                # Remove incompatible database and recreate
                if os.path.exists(os.path.join(db_path, "headnotes.lance")):
                    shutil.rmtree(os.path.join(db_path, "headnotes.lance"))
                
                # Reconnect and create fresh table
                self.db = lancedb.connect(db_path)
                schema = pa.schema([
                    pa.field("vector", pa.list_(pa.float32(), 384)),
                    pa.field("text", pa.string()),
                    pa.field("page", pa.int32()),
                    pa.field("section", pa.string())
                ])
                self.table = self.db.create_table("headnotes", schema=schema)
            else:
                raise e

    def add(self, records):
        """
        records = [
          {
            "vector": [...],
            "text": "...",
            "page": 12,
            "section": "Facts"
          }
        ]
        """
        self.table.add(records)

    def search(self, query_vector, top_k=5, section=None):
        query = self.table.search(query_vector)

        if section:
            query = query.where(f"section == '{section}'")

        return query.limit(top_k).to_list()
