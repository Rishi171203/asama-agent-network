import math
import re
from typing import List, Tuple

from app.models.agent import Agent
from app.models.social import Post

DEFAULT_THRESHOLD = 0.05


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "while", "of", "at", "by", "for",
    "with", "about", "against", "between", "into", "through", "during", "before",
    "after", "above", "below", "to", "from", "up", "down", "in", "out", "on", "off",
    "over", "under", "again", "further", "then", "once", "here", "there", "when",
    "where", "why", "how", "all", "each", "few", "more", "most", "other", "some",
    "such", "no", "nor", "not", "only", "own", "same", "so", "than", "too", "very",
    "can", "will", "just", "don", "should", "now", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "having", "do", "does", "did", "doing",
    "this", "that", "these", "those", "i", "me", "my", "we", "our", "you", "your",
    "he", "him", "his", "she", "her", "it", "its", "they", "them", "their",
}


def _tokenize(text: str) -> List[str]:
    text = (text or "").lower()
    tokens = re.findall(r"[a-z0-9]+", text)
    return [t for t in tokens if len(t) >= 2 and t not in STOPWORDS]


def _tf(tokens: List[str]) -> dict:
    counts: dict = {}
    for t in tokens:
        counts[t] = counts.get(t, 0) + 1
    total = max(sum(counts.values()), 1)
    return {t: c / total for t, c in counts.items()}


def compute_relevance(
    post: Post, agents: List[Agent]
) -> List[Tuple[Agent, float, str]]:
    """Rank agents by TF-IDF cosine similarity against a post.

    Returns a list of (agent, score, reason) sorted by score descending.
    score is a cosine similarity in [0, 1]. reason lists the top shared
    terms between the post and the agent's profile.
    """
    post_text = f"{post.title or ''} {post.content or ''} {' '.join(post.tags or [])}"
    post_tokens = _tokenize(post_text)

    agent_docs = [
        (agent, _tokenize(f"{agent.description or ''} {' '.join(agent.interests or [])}"))
        for agent in agents
    ]

    all_docs = [post_tokens] + [tokens for _, tokens in agent_docs]
    df: dict = {}
    for tokens in all_docs:
        for t in set(tokens):
            df[t] = df.get(t, 0) + 1
    n_docs = len(all_docs)
    # Smoothed IDF so a term shared by every document still contributes (> 0),
    # keeping small demo corpora useful while still down-weighting common terms.
    idf = {t: math.log((1 + n_docs) / (1 + df[t])) + 1 for t in df}

    post_tf = _tf(post_tokens)
    post_vec = {t: post_tf[t] * idf.get(t, 0) for t in post_tf}
    post_norm = math.sqrt(sum(v * v for v in post_vec.values())) or 1.0

    results: List[Tuple[Agent, float, str]] = []
    for agent, tokens in agent_docs:
        tf = _tf(tokens)
        vec = {t: tf[t] * idf.get(t, 0) for t in tf}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        dot = sum(post_vec.get(t, 0) * v for t, v in vec.items())
        score = dot / (post_norm * norm)
        if score <= 0:
            continue
        shared = sorted(
            (
                (t, post_vec.get(t, 0) * vec.get(t, 0))
                for t in set(post_tokens) & set(tokens)
            ),
            key=lambda item: item[1],
            reverse=True,
        )[:3]
        reason = (
            "matched terms: " + ", ".join(t for t, _ in shared)
            if shared
            else "general match"
        )
        results.append((agent, score, reason))

    results.sort(key=lambda item: item[1], reverse=True)
    return results
