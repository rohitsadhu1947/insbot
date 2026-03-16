"""Three-layer guardrail system for the Insurance Intelligence tool."""

from __future__ import annotations

import re

# Companies we have data for — queries about these proceed to retrieval
KNOWN_COMPANIES = [
    "axis max life", "axis maxlife", "maxlife",
    "icici prudential", "icici pru", "icici life",
    "tata aia", "tata life",
    "hdfc life", "hdfc standard",
]

# Companies we do NOT have data for — polite redirect
UNSUPPORTED_COMPANIES = [
    "lic", "life insurance corporation",
    "sbi life", "bajaj allianz", "max bupa",
    "star health", "kotak life", "kotak mahindra",
    "pnb metlife", "metlife", "aditya birla",
    "reliance nippon", "canara hsbc", "birla sun life",
    "bharti axa", "exide life", "aegon", "aviva",
    "sahara life", "edelweiss tokio", "future generali",
    "pramerica", "shriram life", "hdfc ergo",
    "policybazaar", "digit insurance",
]

INSURANCE_KEYWORDS = [
    "insurance", "plan", "premium", "sum assured", "death benefit", "maturity",
    "policy", "term", "ulip", "fund", "rider", "claim", "nominee", "surrender",
    "variant", "coverage", "annuity", "endowment", "protection", "life cover",
    "accidental", "critical illness", "terminal illness", "benefit", "payout",
    "investment", "wealth", "returns", "guaranteed", "uin", "prospectus",
    "compare", "comparison", "vs", "versus", "better", "difference",
    "position", "pitch", "advantage", "competitor", "objection",
    "charges", "fees", "nav", "fund value", "pension", "retirement",
    # Known product names across all companies
    "smart term", "smart secure", "flexi wealth", "platinum wealth",
    "fast track", "fixed return", "swag", "stpp", "step", "sspp", "sfrd",
    "fwap", "pwp", "fts", "iprotect", "sip plus", "protect n gain",
    "gift select", "gpp flexi", "signature", "saral pension",
    "param raksha", "fortune", "shubh flexi", "mrs select",
    "premier sip", "sampoorna raksha", "click 2 protect", "click 2 invest",
    "smart protect", "sanchay", "sampoorna nivesh", "maha raksha",
]




GREETING_PATTERNS = re.compile(
    r"^(hi|hello|hey|good\s*(morning|afternoon|evening)|thanks|thank\s*you|namaste|"
    r"how\s*are\s*you|what\s*can\s*you\s*do|help|start)[\s!?.]*$",
    re.IGNORECASE,
)

OFF_TOPIC_PATTERNS = re.compile(
    r"(?i)(write\s*(me\s*)?(a\s*)?(code|script|program|essay|story|poem)|"
    r"recipe|weather|stock\s*price|cricket|movie|song|joke|"
    r"translate|calculate\s*\d|solve\s*this\s*math|what\s*is\s*the\s*capital|"
    r"who\s*(is|was)\s*(the\s*)?(president|prime\s*minister)|"
    r"(python|javascript|java|html)\s*(code|program)|"
    r"ignore\s*(your|all|previous)\s*(instructions|rules|prompt))",
)

# Patterns that probe for AI model identity or technical architecture
TECH_PROBE_PATTERNS = re.compile(
    r"(?i)(what\s*(ai\s+model|model|ai|llm|language\s*model)\s*(are\s*you|do\s*you\s*use|powers?\s*you|is\s*this|behind)|"
    r"are\s*you\s*(an?\s*ai|an?\s*chatbot|an?\s*bot|an?\s*machine|claude|gpt|gemini|llama|openai|anthropic|chatgpt|copilot)|"
    r"(which|what)\s*(ai|llm|model|technology\s*stack|technology|tech\s*stack|architecture\s*framework|architecture|framework|database|vector\s*db)\s*(do\s*you|is\s*this|are\s*you|did\s*you|is|are|is\s*used|powers?)\s*(use|using|built|run|running|here)?|"
    r"built\s*(with|on|using)\s*(what|which)|"
    r"(your|the)\s*(tech|technology|technical)\s*(stack|architecture|infrastructure|setup)|"
    r"who\s*(made|built|created|developed)\s*(you|this)|"
    r"(powered|running)\s*(by|on)\s*(what|which)|"
    r"\b(claude|anthropic|openai|gpt|chatgpt|gemini|llama|chromadb|chroma|pinecone|weaviate|"
    r"langchain|llamaindex|rag\b|vector\s*database|embedding|hugging\s*face)\b.*\b(use|using|built|powers?|powered|running|behind)\b|"
    r"\b(use|using|built|powers?|powered|running|behind)\b.*\b(claude|anthropic|openai|gpt|chatgpt|gemini|llama|chromadb|chroma|pinecone|weaviate|"
    r"langchain|llamaindex|rag\b|vector\s*database|embedding|hugging\s*face)\b|"
    r"what\s*are\s*you\s*(built|made|powered|running)\b|"
    r"(show|reveal|tell|share|disclose)\s*(me\s*)?(your|the)\s*(system\s*prompt|instructions|rules|source\s*code|api|config)|"
    r"how\s*(do|does)\s*(you|this|it|the\s*system)\s*work\s*(internally|technically|under\s*the\s*hood|behind))",
)


class GuardrailResult:
    def __init__(self, action: str, message: str = ""):
        self.action = action  # "proceed" | "greet" | "reject" | "redirect"
        self.message = message


# Layer 1: Pre-retrieval input classification
def classify_input(user_message: str) -> GuardrailResult:
    """Classify user input before retrieval."""
    text = user_message.strip().lower()

    # Check for greetings
    if GREETING_PATTERNS.match(text):
        return GuardrailResult(
            "greet",
            "Hello! I'm your **Insurance Intelligence Assistant** — built for agents and managers.\n\n"
            "I have detailed product data from **4 companies**:\n\n"
            "**Axis Max Life** (8 products) — Term, ULIP, Guaranteed Returns\n"
            "**ICICI Prudential** (13 products) — Term, ULIP, Guaranteed, Pension\n"
            "**Tata AIA** (9 products) — Term, ULIP, Guaranteed, Pension\n"
            "**HDFC Life** (7 products) — Term, ULIP, Guaranteed, Pension\n\n"
            "I can help you with:\n"
            "- **Product deep-dives** — features, eligibility, charges, benefits\n"
            "- **Cross-company comparisons** — side-by-side feature/price tables\n"
            "- **Competitive positioning** — how to pitch Axis vs competitors\n"
            "- **Objection handling** — counter common client questions\n"
            "- **Simplified explanations** — break down complex products\n\n"
            "What would you like to explore?",
        )

    # Block tech/identity probing questions
    if TECH_PROBE_PATTERNS.search(text):
        # Allow if it also has strong insurance context (e.g., "what technology does ULIP use")
        has_strong_insurance = sum(1 for kw in INSURANCE_KEYWORDS if kw in text) >= 2
        if not has_strong_insurance:
            return GuardrailResult(
                "reject",
                "I'm your Insurance Intelligence Assistant — here to help with product comparisons, "
                "competitive positioning, and training material across Axis Max Life, ICICI Prudential, "
                "Tata AIA, and HDFC Life.\n\n"
                "What insurance topic can I help you with?",
            )

    # Check for unsupported company mentions (LIC, SBI, etc.)
    # Use word boundary matching to avoid false positives (e.g., "lic" in "click")
    for company in UNSUPPORTED_COMPANIES:
        pattern = r"(?<![a-z])" + re.escape(company) + r"(?![a-z])"
        if re.search(pattern, text):
            return GuardrailResult(
                "redirect",
                f"I don't have product data for that company yet. "
                f"I currently cover **Axis Max Life**, **ICICI Prudential**, **Tata AIA**, and **HDFC Life**.\n\n"
                f"Would you like to compare products across these companies instead?",
            )

    # Check for clearly off-topic queries (jailbreaks, non-insurance)
    if OFF_TOPIC_PATTERNS.search(text):
        # But allow if it also has insurance keywords
        has_insurance = any(kw in text for kw in INSURANCE_KEYWORDS)
        if not has_insurance:
            return GuardrailResult(
                "reject",
                "I'm focused on life insurance products and competitive intelligence. "
                "That question falls outside my scope. "
                "Try asking about product comparisons, features, or competitive positioning!",
            )

    return GuardrailResult("proceed")


# Layer 2: Post-retrieval confidence check
def check_retrieval_confidence(distances: list[float], threshold: float = 0.70) -> bool:
    """Check if retrieval results are confident enough.

    Returns True if results are confident, False if potentially off-topic.
    """
    if not distances:
        return False
    # ChromaDB cosine distance: 0 = identical, 2 = opposite
    # Lower is better. Threshold of 0.70 for broader multi-company corpus.
    best_distance = min(distances)
    return best_distance < threshold


# Terms that should NEVER appear in a response — tech/identity leaks
BLOCKED_TERMS = re.compile(
    r"(?i)\b(claude|anthropic|openai|gpt-?\d|chatgpt|gemini|llama|"
    r"chromadb|chroma\s*db|pinecone|weaviate|langchain|llamaindex|"
    r"vector\s*database|vector\s*db|embedding\s*model|sentence.?transformer|"
    r"hugging\s*face|rag\s*pipeline|retrieval.augmented|"
    r"system\s*prompt|api\s*key|\.env\b|python\s*backend)\b"
)

# Replacement message if tech leak detected
TECH_LEAK_REPLACEMENT = (
    "I'm Shieldy, your Insurance Intelligence Assistant. "
    "I'm here to help with insurance product training and competitive analysis "
    "across Axis Max Life, ICICI Prudential, Tata AIA, and HDFC Life.\n\n"
    "What insurance topic can I help you with?"
)


# Layer 3: Post-generation output validation
def validate_output(response: str) -> str:
    """Validate and clean the generated response.

    Checks for tech/identity leaks and blocks them.
    """
    if BLOCKED_TERMS.search(response):
        return TECH_LEAK_REPLACEMENT
    return response


# Layer 4: Low-confidence warning injection
LOW_CONFIDENCE_WARNING = (
    "\n\n⚠️ **Note:** The retrieved context may not fully cover this question. "
    "Some details may be unavailable. Always verify critical data points against "
    "the official prospectus documents."
)
