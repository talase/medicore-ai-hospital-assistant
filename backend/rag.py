
from pathlib import Path
from sentence_transformers import SentenceTransformer, util
import re

# 1. Locate the knowledge base
PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_FILE = PROJECT_ROOT / "knowledge_base" / "hospital_info.txt"

# 2. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")


# 3. Read the hospital information
def load_knowledge():
    return KNOWLEDGE_FILE.read_text(encoding="utf-8")


# 4. Split the document into smaller chunks
def create_chunks():
    text = load_knowledge()

    chunks = [
        line.strip()
        for line in text.splitlines()
        if line.strip().startswith("-")
    ]

    return chunks


# 4.1 NEW: Create chunks with metadata
def create_metadata_chunks():
    text = load_knowledge()

    metadata_chunks = []
    category = "general"

    for line in text.splitlines():

        line = line.strip()

        if line == "Departments:":
            category = "department"

        elif line == "Doctors:":
            category = "doctor"

        elif line == "Appointments:":
            category = "appointment"

        elif line == "Important limitations:":
            category = "limitation"

        elif line.startswith("-"):
            metadata_chunks.append({
                "category": category,
                "text": line[1:].strip()
            })

    return metadata_chunks


# 5. Generate embeddings for the knowledge base
metadata_chunks = create_metadata_chunks()

chunks = [
    chunk["text"]
    for chunk in metadata_chunks
]

chunk_embeddings = model.encode(
    chunks,
    convert_to_tensor=True
)


def classify_intent(question):

    question = question.lower()

    if any(word in question for word in [
        "insurance", "price", "cost", "opening hours",
        "address", "emergency"
    ]):
        return "limitation"

    elif any(word in question for word in [
        "appointment", "book", "schedule", "availability"
    ]):
        return "appointment"

    elif any(word in question for word in [
        "doctor", "physician", "specialist"
    ]):
        return "doctor"

    elif any(word in question for word in [
        "department", "treat", "specialty"
    ]):
        return "department"

    else:
        return "unknown"



def get_allowed_categories(intent):

    category_mapping = {
        "department": ["department", "doctor"],
        "doctor": ["doctor", "department"],
        "appointment": ["appointment", "doctor", "department"],
        "limitation": ["limitation"],
        "unknown": None
    }

    return category_mapping.get(intent)


# 6. Retrieve relevant information

def retrieve_information(question, max_results=3):

    # 1. Classify the question
    intent = classify_intent(question)

    # 2. Identify allowed categories
    allowed_categories = get_allowed_categories(intent)

    print(f"Detected intent: {intent}")
    print(f"Allowed categories: {allowed_categories}")

    # 3. Generate question embedding
    question_embedding = model.encode(
        question,
        convert_to_tensor=True
    )

    # 4. Calculate similarity
    scores = util.cos_sim(
        question_embedding,
        chunk_embeddings
    )[0]

    # 5. Rank chunks
    ranked_indices = scores.argsort(descending=True)

    results = []

    # 6. Filter results using metadata
    for index in ranked_indices:

        index = index.item()

        score = scores[index].item()
        chunk = metadata_chunks[index]

        if allowed_categories is not None:
            if chunk["category"] not in allowed_categories:
                continue

        if score >= 0.35:

            print(
                f"Similarity: {score:.4f} | "
                f"Category: {chunk['category']} | "
                f"{chunk['text']}"
            )

            results.append(chunk["text"])

        if len(results) >= max_results:
            break

    return results
