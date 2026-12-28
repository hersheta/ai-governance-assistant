"""Turn text into numbers (embeddings) with a model that runs on this computer."""

from functools import cache

MODEL = "BAAI/bge-small-en-v1.5"
SIZE = 384  # how many numbers the model gives for each text


@cache
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL)


def embed(texts: list[str]):
    return model().encode(texts, normalize_embeddings=True)


def too_long(texts: list[str]) -> int:
    """How many texts the model would cut off at the end."""
    m = model()
    return sum(len(m.tokenizer(t)["input_ids"]) > m.max_seq_length for t in texts)


def embed_query(question: str):
    # this model searches better when a question starts with this line
    return embed(["Represent this sentence for searching relevant passages: " + question])[0]
