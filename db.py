import sqlite3
from typing import List, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer
import sqlite_vec
from constants import EMBED_DIM

def init_db(path: str = "emoji_vectors.db") -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)

    # Load sqlite-vec extension
    db.enable_load_extension(True)
    sqlite_vec.load(db)  # from the sqlite-vec Python package :contentReference[oaicite:4]{index=4}
    db.enable_load_extension(False)

    # Base table for metadata
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS emojis (
            id INTEGER PRIMARY KEY,
            emoji TEXT NOT NULL,
            description TEXT NOT NULL
        );
        """
    )

    # Vector table for embeddings
    db.execute(
        f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS emoji_index USING vec0(
            embedding float[{EMBED_DIM}],
            emoji_id INT
        );
        """
    )

    db.commit()
    return db


def index_emojis(db: sqlite3.Connection, model: SentenceTransformer, emojis: List[Tuple[str, str]]):
    """
    Inserts emojis and their embeddings into the database.
    """
    cursor = db.cursor()

    # Insert metadata
    cursor.executemany(
        "INSERT INTO emojis (emoji, description) VALUES (?, ?);",
        emojis,
    )

    # Get ids with descriptions for embedding
    rows = cursor.execute("SELECT id, description FROM emojis;").fetchall()

    # Encode descriptions
    descriptions = [row[1] for row in rows]
    embeddings = model.encode(
        descriptions,
        convert_to_numpy=True,
        normalize_embeddings=True,  # works well with cosine or dot similarity :contentReference[oaicite:5]{index=5}
    )

    # Ensure float32 for sqlite-vec
    embeddings = embeddings.astype(np.float32)

    # Insert into vector index
    for (emoji_id, _), emb in zip(rows, embeddings):
        cursor.execute(
            """
            INSERT INTO emoji_index(rowid, embedding, emoji_id)
            VALUES (?, ?, ?);
            """,
            (emoji_id, emb, emoji_id),
        )

    db.commit()
    print(f"Indexed {len(rows)} emojis")

def search_emojis(
    db: sqlite3.Connection,
    model: SentenceTransformer,
    query: str,
    k: int = 3,
):
    """
    Given a natural language query, return top-k similar emojis.
    """
    # Encode query text
    query_vec = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )[0].astype(np.float32)

    # KNN query in sqlite-vec
    rows = db.execute(
        """
        SELECT
            e.emoji,
            e.description,
            v.distance
        FROM emoji_index AS v
        JOIN emojis AS e ON e.id = v.emoji_id
        WHERE v.embedding MATCH ? AND k = ?
        ORDER BY v.distance;
        """,
        (query_vec, k),
    ).fetchall()

    return rows