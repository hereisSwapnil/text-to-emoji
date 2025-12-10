from typing import List, Tuple
from sentence_transformers import SentenceTransformer
from emojis import get_all_emojis

def load_model():
    # This will download and cache the model the first time
    model = SentenceTransformer("all-MiniLM-L6-v2")
    return model

def build_emoji_dataset() -> List[Tuple[str, str]]:
    """
    Return list of (emoji_char, description_text).
    Description is what we embed.
    """
    emojis = get_all_emojis("15.1")
    return emojis