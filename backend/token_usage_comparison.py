"""
token_usage_comparison.py
Run: python token_usage_comparison.py

Simulates token usage for /api/chat with and without MAX_CHUNK_CHARS truncation.
Uses the ~4 chars/token rule of thumb for English prose.
"""

CHARS_PER_TOKEN = 4
TOP_K = 5
MAX_CHUNK_CHARS = 600

SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer the user's question using ONLY "
    "the provided context. If the answer is not in the context, say so."
)
SAMPLE_QUERY = "What is the main topic of the document?"

# Simulated chunk sizes representative of real semantic chunks (in characters)
SAMPLE_CHUNKS = [
    "Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed. "
    "It focuses on developing computer programs that can access data and use it to learn for themselves. "
    "The process begins with observations or data, such as examples, direct experience, or instruction. "
    "Machine learning algorithms include supervised learning, unsupervised learning, and reinforcement learning. "
    "Each approach has its own strengths and is suited to different types of problems and datasets. "
    "Deep learning, a subset of machine learning, uses neural networks with many layers to model complex patterns in data.",

    "Natural language processing (NLP) is a branch of AI that helps computers understand, interpret, and manipulate human language. "
    "NLP draws from many disciplines, including computer science and computational linguistics. "
    "Applications of NLP include sentiment analysis, machine translation, speech recognition, and chatbots. "
    "Transformer models like BERT and GPT have revolutionised NLP by enabling transfer learning on large text corpora. "
    "These models are pre-trained on massive datasets and fine-tuned for specific downstream tasks.",

    "Computer vision is a field of AI that trains computers to interpret and understand the visual world. "
    "Using digital images from cameras and videos and deep learning models, machines can accurately identify and classify objects. "
    "Key tasks include image classification, object detection, semantic segmentation, and image generation. "
    "Convolutional neural networks (CNNs) have been the dominant architecture for computer vision tasks for over a decade.",

    "Reinforcement learning (RL) is an area of machine learning concerned with how agents take actions in an environment to maximise cumulative reward. "
    "Unlike supervised learning, RL does not require labelled input/output pairs. "
    "The agent learns by trial and error, receiving feedback in the form of rewards or penalties. "
    "Notable RL successes include AlphaGo, which defeated world champion Go players, and OpenAI Five, which beat professional Dota 2 teams.",

    "Data preprocessing is a critical step in any machine learning pipeline. "
    "Raw data is often incomplete, inconsistent, or noisy, and must be cleaned before use. "
    "Common preprocessing steps include handling missing values, normalisation, encoding categorical variables, and feature selection. "
    "The quality of the input data directly determines the quality of the model's predictions — garbage in, garbage out.",
]


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // CHARS_PER_TOKEN)


def truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    last_stop = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
    return cut[: last_stop + 1] if last_stop != -1 else cut


def build_prompt(chunks: list[str], query: str) -> str:
    context = "\n\n".join(f"[source_{i+1}.pdf]\n{c}" for i, c in enumerate(chunks))
    return f"Context:\n{context}\n\nQuestion: {query}"


def measure(label: str, chunks: list[str]) -> dict:
    prompt = build_prompt(chunks, SAMPLE_QUERY)
    full_input = SYSTEM_PROMPT + prompt
    tokens = estimate_tokens(full_input)
    avg_chars = sum(len(c) for c in chunks) / len(chunks)
    return {"label": label, "avg_chars": avg_chars, "tokens": tokens}


def main():
    raw_chunks = SAMPLE_CHUNKS[:TOP_K]
    truncated_chunks = [truncate(c, MAX_CHUNK_CHARS) for c in raw_chunks]

    before = measure("Before (no truncation)", raw_chunks)
    after  = measure(f"After  (MAX_CHUNK_CHARS={MAX_CHUNK_CHARS})", truncated_chunks)

    reduction = round((1 - after["tokens"] / before["tokens"]) * 100)

    header = f"{'Version':<40} {'Avg chars/chunk':>16} {'Approx tokens':>14} {'Relative cost':>14}"
    sep    = "-" * len(header)
    print(f"\nToken Usage Comparison  (top_k={TOP_K})\n{sep}\n{header}\n{sep}")
    for r in (before, after):
        print(f"{r['label']:<40} {r['avg_chars']:>16.0f} {r['tokens']:>14,} {'baseline' if r is before else f'~{reduction}% fewer':>14}")
    print(sep)
    print(f"\nToken estimate: ~{CHARS_PER_TOKEN} chars per token (English prose rule of thumb)\n")


if __name__ == "__main__":
    main()
