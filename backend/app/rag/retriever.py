"""Multi-company retriever with product/company detection and metadata filtering."""

from __future__ import annotations

import re
import chromadb
from app.config import CHROMADB_PATH, COLLECTION_NAME, RETRIEVAL_TOP_K, COMPARISON_TOP_K
from app.ingestion.embedder import embed_query


# ── Company detection ──────────────────────────────────────────────────────────
COMPANY_PATTERNS = {
    "axis_maxlife": [
        r"(?i)\baxis\b", r"(?i)\bmax\s*life\b", r"(?i)\bmaxlife\b",
    ],
    "icici_prudential": [
        r"(?i)\bicici\b", r"(?i)\bicici\s*pru\b", r"(?i)\bprudential\b",
    ],
    "tata_aia": [
        r"(?i)\btata\b(?!\s*steel|\s*motors)", r"(?i)\btata\s*aia\b",
    ],
    "hdfc_life": [
        r"(?i)\bhdfc\b(?!\s*bank|\s*ergo)", r"(?i)\bhdfc\s*life\b",
    ],
}

# ── Product name patterns for detection ────────────────────────────────────────
PRODUCT_PATTERNS = {
    # Axis Max Life
    "STPP": [r"(?i)smart\s*term\s*plan\s*plus", r"(?i)\bstpp\b"],
    "STEP": [r"(?i)smart\s*total\s*elite", r"(?i)\bstep\b(?!\s*(by|to|in))"],
    "SSPP": [r"(?i)smart\s*secure\s*plus", r"(?i)\bsspp\b"],
    "SFRD": [r"(?i)smart\s*fixed.?return", r"(?i)\bsfrd\b"],
    "FWAP": [r"(?i)flexi\s*wealth\s*advantage", r"(?i)\bfwap\b"],
    "PWP": [r"(?i)platinum\s*wealth", r"(?i)\bpwp\b"],
    "FTS": [r"(?i)fast\s*track\s*super", r"(?i)\bfts\b"],
    "SWAG": [r"(?i)smart\s*wealth\s*advantage\s*guarantee", r"(?i)\bswag\b"],
    # ICICI Prudential
    "ICICI_ISPP": [r"(?i)iprotect\s*smart\s*plus"],
    "ICICI_ISROP": [r"(?i)iprotect\s*smart\s*rop", r"(?i)iprotect.*return\s*of\s*premium"],
    "ICICI_IC": [r"(?i)iprotect\s*care"],
    "ICICI_SP": [r"(?i)\bsip\s*plus\b"],
    "ICICI_PNG": [r"(?i)protect\s*n\s*gain"],
    "ICICI_GWM": [r"(?i)global\s*wealth\s*multiplier"],
    "ICICI_SNG": [r"(?i)save\s*n\s*grow"],
    "ICICI_GS": [r"(?i)gift\s*select"],
    "ICICI_GPPF": [r"(?i)gpp\s*flexi"],
    "ICICI_GIFT": [r"(?i)guaranteed\s*income\s*for\s*tomorrow"],
    "ICICI_SA": [r"(?i)signature\s*assure"],
    "ICICI_SPEN": [r"(?i)(?:icici|pru).*saral\s*pension"],
    "ICICI_SIGPEN": [r"(?i)signature\s*pension"],
    # Tata AIA
    "TATA_PRLPP": [r"(?i)param\s*raksha", r"(?i)life\s*pro\s*plus"],
    "TATA_FP": [r"(?i)fortune\s*pro\b"],
    "TATA_SFIP": [r"(?i)shubh\s*flexi\s*income"],
    "TATA_MRS": [r"(?i)maha\s*raksha\s*supreme", r"(?i)mrs\s*select"],
    "TATA_FGP": [r"(?i)fortune\s*guarantee\s*plus"],
    "TATA_FGPEN": [r"(?i)fortune\s*guarantee\s*pension"],
    "TATA_SPS": [r"(?i)smart\s*pension\s*secure"],
    "TATA_PSIP": [r"(?i)premier\s*sip"],
    "TATA_SRP": [r"(?i)sampoorna\s*raksha\s*promise"],
    # HDFC Life
    "HDFC_C2PSP": [r"(?i)click\s*2\s*protect\s*supreme", r"(?i)c2p\s*supreme"],
    "HDFC_C2I": [r"(?i)click\s*2\s*invest\b(?!\s*-|\s*classic)"],
    "HDFC_C2ICW": [r"(?i)click\s*2\s*invest.*classic\s*waiver"],
    "HDFC_SPP": [r"(?i)(?:hdfc.*)?smart\s*protect\s*plus"],
    "HDFC_SNP": [r"(?i)sampoorna\s*nivesh"],
    "HDFC_SPLTI": [r"(?i)sanchay\s*plus.*long\s*term"],
    "HDFC_SPEN": [r"(?i)(?:hdfc.*)?smart\s*pension"],
}

CATEGORY_PATTERNS = {
    "term": [r"(?i)term\s*(insurance|plan|cover|protection)", r"(?i)life\s*cover",
             r"(?i)death\s*benefit\s*plan"],
    "investment": [r"(?i)invest(ment)?\s*(plan)?", r"(?i)\bulip\b", r"(?i)wealth\s*plan",
                   r"(?i)guaranteed?\s*return", r"(?i)savings?\s*plan",
                   r"(?i)guaranteed?\s*income"],
    "pension": [r"(?i)pension", r"(?i)retirement\s*(plan|income)"],
}

# Triggers that indicate comparison or competitive intelligence queries
COMPARISON_TRIGGERS = re.compile(
    r"(?i)(compar|difference|vs\.?|versus|which.*better|between|"
    r"position|pitch|advantage|competitor|objection|"
    r"how\s*(to|do\s*i)\s*(sell|pitch|position|explain)|"
    r"why\s*(should|is)\s*\w+\s*better|edge\s*over|"
    r"what.*(unique|special|different|stand\s*out))"
)


def detect_products(query: str) -> dict:
    """Detect companies, product codes, and categories mentioned in the query."""
    products = []
    for code, patterns in PRODUCT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, query):
                products.append(code)
                break

    categories = []
    for cat, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, query):
                categories.append(cat)
                break

    companies = []
    for company_key, patterns in COMPANY_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, query):
                companies.append(company_key)
                break

    is_comparison = bool(COMPARISON_TRIGGERS.search(query))

    return {
        "products": products,
        "categories": categories,
        "companies": companies,
        "is_comparison": is_comparison,
    }


def get_collection():
    """Get the ChromaDB collection."""
    client = chromadb.PersistentClient(path=CHROMADB_PATH)
    return client.get_collection(name=COLLECTION_NAME)


def retrieve(query: str, top_k: int = RETRIEVAL_TOP_K) -> dict:
    """Retrieve relevant chunks from ChromaDB with smart filtering.

    Handles:
    - Single product queries
    - Product-vs-product comparisons
    - Cross-company category comparisons
    - Company-specific queries
    - General queries
    """
    collection = get_collection()
    detection = detect_products(query)
    query_embedding = embed_query(query)

    # ── Cross-company comparison (e.g., "compare Axis term plans with ICICI") ──
    if detection["is_comparison"] and len(detection["companies"]) >= 2:
        return _retrieve_cross_company_comparison(
            query_embedding, detection, collection, top_k
        )

    # ── Specific product comparison (e.g., "STPP vs iProtect Smart Plus") ──
    if detection["is_comparison"] and len(detection["products"]) >= 2:
        return _retrieve_product_comparison(
            query_embedding, detection["products"], collection, top_k, detection
        )

    # ── Single company + category (e.g., "ICICI ULIP plans") ──
    if len(detection["companies"]) == 1 and detection["categories"]:
        where_conditions = [
            {"company": detection["companies"][0]},
        ]
        if len(detection["categories"]) == 1:
            where_conditions.append({"product_category": detection["categories"][0]})

        where_filter = {"$and": where_conditions} if len(where_conditions) > 1 else where_conditions[0]
        return _standard_retrieve(query_embedding, where_filter, collection, top_k, detection)

    # ── Single specific product ──
    if len(detection["products"]) == 1 and not detection["is_comparison"]:
        where_filter = {"product_code": detection["products"][0]}
        return _standard_retrieve(query_embedding, where_filter, collection, top_k, detection)

    # ── Single company, general query ──
    if len(detection["companies"]) == 1 and not detection["categories"]:
        where_filter = {"company": detection["companies"][0]}
        return _standard_retrieve(query_embedding, where_filter, collection, top_k, detection)

    # ── Category across all companies (e.g., "compare all term plans") ──
    if detection["is_comparison"] and detection["categories"] and not detection["companies"]:
        return _retrieve_category_comparison(
            query_embedding, detection["categories"][0], collection, top_k, detection
        )

    # ── Category only (no specific company) ──
    if detection["categories"] and not detection["companies"]:
        if len(detection["categories"]) == 1:
            where_filter = {"product_category": detection["categories"][0]}
            return _standard_retrieve(query_embedding, where_filter, collection, top_k, detection)

    # ── Fallback: general semantic search across all companies ──
    return _standard_retrieve(query_embedding, None, collection, top_k, detection)


def _standard_retrieve(
    query_embedding: list[float],
    where_filter: dict | None,
    collection,
    top_k: int,
    detection: dict,
) -> dict:
    """Standard retrieval with optional metadata filter."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
    )

    chunks = []
    distances = results["distances"][0] if results["distances"] else []

    for i, doc in enumerate(results["documents"][0]):
        chunks.append({
            "text": doc,
            "metadata": results["metadatas"][0][i],
        })

    return {
        "chunks": chunks,
        "distances": distances,
        "detection": detection,
    }


# Targeted sub-queries for comparison retrieval — these fetch data that
# general comparison queries miss (e.g., charges tables, eligibility tables).
_COMPARISON_SUB_QUERIES = [
    "premium allocation charges fund management charges policy administration charges",
    "eligibility minimum premium entry age sum assured policy term",
    "fund options fund switching investment choices",
]

# Cache for sub-query embeddings (computed once, reused across companies)
_sub_query_embeddings_cache: list[list[float]] | None = None


def _get_sub_query_embeddings() -> list[list[float]]:
    """Get or compute cached embeddings for comparison sub-queries."""
    global _sub_query_embeddings_cache
    if _sub_query_embeddings_cache is None:
        _sub_query_embeddings_cache = [
            embed_query(q) for q in _COMPARISON_SUB_QUERIES
        ]
    return _sub_query_embeddings_cache


def _section_diverse_retrieve(
    query_embedding: list[float],
    where_filter: dict,
    collection,
    per_entity: int,
) -> tuple[list[dict], list[float]]:
    """Retrieve chunks with section diversity using multi-query fusion.

    Broad comparison queries (like "compare ULIP plans") are semantically
    distant from specific data tables (charges, eligibility criteria). To solve
    this, we run MULTIPLE queries:
    1. The user's original query (for general relevance)
    2. Targeted sub-queries for charges, eligibility, and fund data

    Results are de-duplicated and the best chunks per section are selected
    to ensure the LLM has data across all comparison dimensions.
    """
    # Phase 0: Build a candidate pool from multiple query angles
    candidates = {}  # keyed by chunk_id to de-duplicate

    # Primary query
    primary_count = min(per_entity * 2, 15)
    primary_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=primary_count,
        where=where_filter,
    )

    if primary_results["documents"][0]:
        for i, doc in enumerate(primary_results["documents"][0]):
            chunk_id = primary_results["ids"][0][i]
            if chunk_id not in candidates:
                candidates[chunk_id] = {
                    "text": doc,
                    "metadata": primary_results["metadatas"][0][i],
                    "distance": primary_results["distances"][0][i],
                    "section": primary_results["metadatas"][0][i].get("section", ""),
                }

    # Sub-queries for specific data dimensions (embeddings are cached)
    sub_embeddings = _get_sub_query_embeddings()
    for sub_embedding in sub_embeddings:
        sub_results = collection.query(
            query_embeddings=[sub_embedding],
            n_results=5,
            where=where_filter,
        )
        if sub_results["documents"][0]:
            for i, doc in enumerate(sub_results["documents"][0]):
                chunk_id = sub_results["ids"][0][i]
                if chunk_id not in candidates:
                    candidates[chunk_id] = {
                        "text": doc,
                        "metadata": sub_results["metadatas"][0][i],
                        "distance": sub_results["distances"][0][i],
                        "section": sub_results["metadatas"][0][i].get("section", ""),
                    }

    if not candidates:
        return [], []

    # Convert to list, sorted by distance (primary query distance)
    candidate_list = list(candidates.values())

    # Keywords that indicate actual charge/feature data vs narrative text
    _CHARGE_KEYWORDS = [
        "premium allocation", "fund management", "policy admin",
        "administration charge", "mortality charge", "surrender charge",
        "per annum", "p.a.",
    ]

    _ELIGIBILITY_KEYWORDS = [
        "minimum", "maximum", "entry age", "maturity age",
        "premium payment term", "policy term", "sum assured",
    ]

    def _data_score(text: str, keywords: list[str]) -> int:
        text_lower = text.lower()
        return sum(1 for kw in keywords if kw in text_lower)

    # Priority sections — Charges and Eligibility get 2 slots each
    priority_picks = [
        ("Charges", 2),
        ("Eligibility", 2),
        ("Overview", 1),
        ("Benefits", 1),
        ("Funds", 1),
    ]

    selected = []
    used_texts = set()  # avoid duplicate content

    # Phase 1: Pick chunks from each priority section
    for target_section, count in priority_picks:
        section_cands = [
            c for c in candidate_list
            if c["section"] == target_section and id(c) not in {id(s) for s in selected}
        ]

        if not section_cands:
            continue

        # For Charges and Eligibility, sort by data keyword density (more keywords = better)
        if target_section == "Charges":
            section_cands.sort(key=lambda x: -_data_score(x["text"], _CHARGE_KEYWORDS))
        elif target_section == "Eligibility":
            section_cands.sort(key=lambda x: -_data_score(x["text"], _ELIGIBILITY_KEYWORDS))
        else:
            section_cands.sort(key=lambda x: x["distance"])

        picked = 0
        for c in section_cands:
            # Simple dedup: skip if first 100 chars match an already selected chunk
            text_key = c["text"][:100]
            if text_key in used_texts:
                continue
            selected.append(c)
            used_texts.add(text_key)
            picked += 1
            if picked >= count:
                break

    # Phase 2: Fill remaining slots with best-distance candidates
    remaining = per_entity - len(selected)
    if remaining > 0:
        leftover = [c for c in candidate_list if c not in selected]
        leftover.sort(key=lambda x: x["distance"])
        for c in leftover:
            text_key = c["text"][:100]
            if text_key in used_texts:
                continue
            selected.append(c)
            used_texts.add(text_key)
            if len(selected) >= per_entity:
                break

    chunks = [{"text": s["text"], "metadata": s["metadata"]} for s in selected]
    distances = [s["distance"] for s in selected]
    return chunks, distances


def _retrieve_product_comparison(
    query_embedding: list[float],
    product_codes: list[str],
    collection,
    top_k: int,
    detection: dict,
) -> dict:
    """Retrieve balanced, section-diverse results for specific product comparison."""
    comparison_k = max(COMPARISON_TOP_K, top_k)
    per_product = max(comparison_k // len(product_codes), 6)
    all_chunks = []
    all_distances = []

    for code in product_codes:
        chunks, distances = _section_diverse_retrieve(
            query_embedding,
            {"product_code": code},
            collection,
            per_product,
        )
        all_chunks.extend(chunks)
        all_distances.extend(distances)

    return {
        "chunks": all_chunks,
        "distances": all_distances,
        "detection": detection,
    }


def _retrieve_cross_company_comparison(
    query_embedding: list[float],
    detection: dict,
    collection,
    top_k: int,
) -> dict:
    """Retrieve balanced, section-diverse chunks across multiple companies."""
    companies = detection["companies"]
    comparison_k = max(COMPARISON_TOP_K, top_k)
    per_company = max(comparison_k // len(companies), 7)
    all_chunks = []
    all_distances = []

    for company_key in companies:
        where_filter = {"company": company_key}
        if detection["categories"]:
            where_filter = {
                "$and": [
                    {"company": company_key},
                    {"product_category": detection["categories"][0]},
                ]
            }

        chunks, distances = _section_diverse_retrieve(
            query_embedding, where_filter, collection, per_company
        )
        all_chunks.extend(chunks)
        all_distances.extend(distances)

    detection_copy = {**detection, "is_comparison": True}
    return {
        "chunks": all_chunks,
        "distances": all_distances,
        "detection": detection_copy,
    }


def _retrieve_category_comparison(
    query_embedding: list[float],
    category: str,
    collection,
    top_k: int,
    detection: dict,
) -> dict:
    """Retrieve balanced, section-diverse results for a category across ALL known companies."""
    known_companies = ["axis_maxlife", "icici_prudential", "tata_aia", "hdfc_life"]
    comparison_k = max(COMPARISON_TOP_K, top_k)
    per_company = max(comparison_k // len(known_companies), 7)
    all_chunks = []
    all_distances = []

    for company_key in known_companies:
        chunks, distances = _section_diverse_retrieve(
            query_embedding,
            {
                "$and": [
                    {"company": company_key},
                    {"product_category": category},
                ]
            },
            collection,
            per_company,
        )
        all_chunks.extend(chunks)
        all_distances.extend(distances)

    detection_copy = {**detection, "is_comparison": True}
    return {
        "chunks": all_chunks,
        "distances": all_distances,
        "detection": detection_copy,
    }
