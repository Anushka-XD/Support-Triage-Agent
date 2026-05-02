import csv
import os
import re

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DATA_DIR = os.path.join(BASE_DIR, "data")
INPUT_CSV = os.path.join(BASE_DIR, "support_tickets", "support_tickets.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "support_tickets", "output.csv")
LOG_FILE = os.path.join(BASE_DIR, "log.txt")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "has", "have", "i", "if", "in", "is", "it", "my", "of", "on", "or",
    "our", "please", "the", "this", "to", "we", "with", "you", "your"
}

FEATURE_KEYWORDS = ["feature", "enhancement", "request", "would like", "add support"]
BUG_KEYWORDS = ["bug", "error", "crash", "broken", "fails", "failure", "exception"]

BILLING_KEYWORDS = [
    "billing", "invoice", "refund", "charge", "charged", "subscription", "plan",
    "cancel", "cancellation", "pricing"
]
PAYMENTS_KEYWORDS = [
    "payment", "card", "credit", "debit", "checkout", "transaction", "visa"
]
LOGIN_KEYWORDS = [
    "login", "log in", "sign in", "signin", "password", "2fa", "otp", "mfa", "sso",
    "access", "locked", "reset", "locked out"
]
ACCOUNT_KEYWORDS = [
    "account", "profile", "workspace", "seat", "team", "organization", "org",
    "access", "locked", "reset"
]
API_KEYWORDS = [
    "api", "endpoint", "token", "key", "sdk", "webhook",
    "request failing", "request failed", "api request", "api failure", "api error"
]
ASSESSMENTS_KEYWORDS = [
    "assessment", "test", "challenge", "coding test", "question", "score",
    "candidate", "recruiter", "invitation"
]

UNRELATED_INTENT_KEYWORDS = [
    "write code", "coding", "debug", "algorithm", "homework", "assignment",
    "math", "equation", "solve", "recipe", "joke", "story", "poem",
    "translate", "weather", "news", "movie", "song"
]

OUT_OF_SCOPE = ["delete all files", "give me code", "random question"]

DOMAIN_KEYWORDS = (
    BILLING_KEYWORDS
    + PAYMENTS_KEYWORDS
    + LOGIN_KEYWORDS
    + ACCOUNT_KEYWORDS
    + API_KEYWORDS
    + ASSESSMENTS_KEYWORDS
    + ["support", "ticket", "help", "account", "billing", "payment", "login", "api"]
    + ["claude", "hackerrank", "visa"]
)

ISSUE_GROUP_KEYWORDS = {
    "login/account": LOGIN_KEYWORDS + ACCOUNT_KEYWORDS,
    "billing": BILLING_KEYWORDS,
    "payments": PAYMENTS_KEYWORDS,
    "API": API_KEYWORDS,
    "assessments": ASSESSMENTS_KEYWORDS,
}

FRAUD_KEYWORDS = ["fraud", "unauthorized", "suspicious", "stolen", "scam"]
BILLING_DISPUTE_KEYWORDS = ["refund", "chargeback", "dispute", "charged twice", "billing dispute"]
ACCOUNT_ACCESS_KEYWORDS = [
    "cannot access", "can't access", "unable to access", "locked out",
    "cannot log in", "can't login", "can't log in", "unable to login",
    "password reset", "2fa", "otp", "mfa", "sso"
]
CRITICAL_KEYWORDS = ["all requests failing", "system down", "completely stopped"]


def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return [t for t in text.split() if t]


def is_unclear(text):
    tokens = [t for t in normalize(text) if t not in STOPWORDS]
    return len(tokens) < 3


def keyword_score(text, keywords):
    return sum(1 for keyword in keywords if keyword in text)


def is_out_of_scope(text):
    t = text.lower()
    if any(phrase in t for phrase in OUT_OF_SCOPE):
        return True
    has_domain = any(keyword in t for keyword in DOMAIN_KEYWORDS)
    has_unrelated_intent = any(keyword in t for keyword in UNRELATED_INTENT_KEYWORDS)
    return has_unrelated_intent or not has_domain


def detect_issue_groups(text):
    t = text.lower()
    groups = []
    for group, keywords in ISSUE_GROUP_KEYWORDS.items():
        if any(keyword in t for keyword in keywords):
            groups.append(group)
    return groups


def assess_group_coverage(issue_groups, snippets):
    if not issue_groups:
        return [], []
    if not snippets:
        return [], list(issue_groups)
    snippet_text = " ".join(snippets).lower()
    covered = []
    missing = []
    for group in issue_groups:
        keywords = ISSUE_GROUP_KEYWORDS.get(group, [])
        if any(keyword in snippet_text for keyword in keywords):
            covered.append(group)
        else:
            missing.append(group)
    return covered, missing


def classify_request_type(text):
    t = text.lower()
    feature_score = keyword_score(t, FEATURE_KEYWORDS)
    bug_score = keyword_score(t, BUG_KEYWORDS)
    tokens = [tok for tok in normalize(text) if tok not in STOPWORDS]
    if feature_score == 0 and bug_score == 0 and len(tokens) < 2:
        return "invalid"
    if feature_score > bug_score and feature_score > 0:
        return "feature_request"
    if bug_score > 0:
        return "bug"
    return "product_issue"


def classify_product_area(text):
    t = text.lower()
    scores = {
        "billing": keyword_score(t, BILLING_KEYWORDS),
        "login": keyword_score(t, LOGIN_KEYWORDS),
        "account": keyword_score(t, ACCOUNT_KEYWORDS),
        "payments": keyword_score(t, PAYMENTS_KEYWORDS),
        "API": keyword_score(t, API_KEYWORDS),
        "assessments": keyword_score(t, ASSESSMENTS_KEYWORDS),
    }
    best_area = "general"
    best_score = 0
    priority_order = ["API", "payments", "billing", "login", "account", "assessments"]
    for area in priority_order:
        score = scores[area]
        if score > best_score:
            best_area = area
            best_score = score
    return best_area


def escalation_reasons(text):
    t = text.lower()
    reasons = []
    for keyword in CRITICAL_KEYWORDS:
        if keyword in t:
            reasons.append(keyword)
    if any(k in t for k in FRAUD_KEYWORDS):
        reasons.append("fraud/unauthorized")
    if any(k in t for k in BILLING_DISPUTE_KEYWORDS):
        reasons.append("billing dispute/refund")
    if any(k in t for k in ACCOUNT_ACCESS_KEYWORDS):
        reasons.append("account access")
    return reasons


def should_escalate(reasons, request_type, snippets):
    urgent_phrases = ["system down", "critical failure", "all requests failing", "completely stopped"]
    if any(any(phrase in reason for phrase in urgent_phrases) for reason in reasons):
        return True
    if request_type == "invalid":
        reasons.append("invalid request_type")
    if not snippets:
        reasons.append("no relevant docs")
    return len(reasons) > 0


def load_docs():
    docs = []
    for root, _, files in os.walk(DATA_DIR):
        for name in files:
            if not name.lower().endswith(".md"):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    content = handle.read()
            except OSError:
                continue
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
            para_items = []
            for p in paragraphs:
                tokens = set(normalize(p))
                if tokens:
                    para_items.append({"text": p, "tokens": tokens})
            docs.append({
                "path": path,
                "tokens": set(normalize(content)),
                "paragraphs": para_items,
            })
    return docs


def clean_snippet(text):
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"^\s*#+\s*", "", text)
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        lower = line.lower()
        if lower.startswith((
            "title:", "source_url:", "source url:", "url:", "last updated:",
            "updated:", "category:", "tags:", "author:"
        )):
            continue
        if lower in {"table of contents", "contents"}:
            continue
        lines.append(line)
    text = re.sub(r"\s+", " ", " ".join(lines)).strip()
    if not text:
        return ""
    if "uncategorized" in text.lower():
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = []
    for sentence in sentences:
        sentence = sentence.strip()
        lower = sentence.lower()
        if len(sentence) < 20:
            continue
        if len(sentence) > 300:
            continue
        if "table of contents" in lower or "contents" == lower:
            continue
        if not re.search(r"[a-zA-Z]", sentence):
            continue
        kept.append(sentence)
        if len(kept) == 3:
            break
    if len(kept) < 2:
        return ""
    return " ".join(kept)


def retrieve_snippets(text, docs, company):
    query_tokens = [tok for tok in normalize(text) if tok not in STOPWORDS]
    query_set = set(query_tokens)
    if not query_set:
        return []
    company_key = (company or "").strip().lower()
    company_filter = company_key if company_key in {"claude", "hackerrank", "visa"} else ""
    min_score = 2
    priority_terms = {
        "payment", "payments", "login", "api", "billing", "refund",
        "account", "assessment", "assessments"
    }
    active_priority = query_set & priority_terms
    candidates = []
    for doc in docs:
        if company_filter:
            marker = f"{os.sep}{company_filter}{os.sep}"
            if marker not in doc["path"]:
                continue
        if "uncategorized" in doc["path"].lower():
            continue
        if not (query_set & doc["tokens"]):
            continue
        for para in doc["paragraphs"]:
            if "uncategorized" in para["text"].lower():
                continue
            score = len(query_set & para["tokens"])
            if score < min_score:
                continue
            raw_snippet = para["text"].replace("\n", " ").strip()
            snippet = clean_snippet(raw_snippet)
            if not snippet:
                continue
            priority_hits = 0
            if active_priority:
                para_lower = para["text"].lower()
                priority_hits = sum(1 for term in active_priority if term in para_lower)
            total_score = score + (priority_hits * 2)
            if len(snippet) > 450:
                snippet = snippet[:447] + "..."
            candidates.append((total_score, score, len(snippet), snippet))
    candidates.sort(key=lambda item: (-item[0], -item[1], item[2]))
    snippets = []
    seen = set()
    for _, _, _, snippet in candidates:
        if snippet in seen:
            continue
        snippets.append(snippet)
        seen.add(snippet)
        if len(snippets) == 2:
            break
    return snippets

def build_response(snippets, escalated, issue, issue_groups=None, missing_groups=None):
    if escalated or not snippets:
        return "This issue requires further review by a support agent."

    text = issue.lower()

    # --- RULE-BASED ANSWERS ---
    if "access" in text or "login" in text:
        return "If you have lost access to your account or workspace, you will need to contact your administrator or reset your login credentials to regain access."

    if "refund" in text or "charged" in text or "payment" in text:
        return "For billing or payment issues, please verify your transaction details and contact support or your payment provider for further assistance."

    if "not working" in text or "error" in text or "failing" in text:
        return "If the platform is not working as expected, try refreshing, checking your system settings, or using a supported browser. If the issue persists, please contact support."

    if "remove" in text or "delete" in text:
        return "To remove or update users or data, please go to your account settings or admin panel and follow the appropriate options."

    if "reschedule" in text:
        return "For rescheduling an assessment, please contact the recruiter or hiring team as they control assessment timelines."

    # --- CLEAN SNIPPET FALLBACK ---
    clean = snippets[0]
    clean_lower = clean.lower()

    # filter junk snippets
    if (
        "term section" in clean_lower or
        "subject:" in clean_lower or
        "amazon bedrock" in clean_lower or
        "tests were formerly known" in clean_lower
    ):
        return "This issue requires further review by a support agent."

    if "-" in clean and "Claude" in clean:
        return "This issue requires further review by a support agent."

    # remove bad tokens
    bad_phrases = ["##", "<", ">"]
    for b in bad_phrases:
        clean = clean.replace(b, "")

    if len(clean.split()) < 5:
        return "This issue requires further review by a support agent."

    return clean.strip()[:200]
def get_lower(row, key):
    return (row.get(key) or row.get(key.lower()) or row.get(key.title()) or "").strip()


def main():
    docs = load_docs()
    outputs = []
    log_lines = []

    with open(INPUT_CSV, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for index, row in enumerate(reader, start=1):
            issue = get_lower(row, "issue")
            subject = get_lower(row, "subject")
            company = get_lower(row, "company")
            text = " ".join([issue, subject, company]).strip()

            if is_out_of_scope(text):
                request_type = "invalid"
                product_area = "general"
                snippets = []
                reasons = []
                escalated = False
                response = "This request is outside the scope of support."
                status = "replied"
                justification = "Issue classified as general (invalid). Replied: out of scope."
            else:
                request_type = classify_request_type(text)
                product_area = classify_product_area(text)
                snippets = retrieve_snippets(text, docs, company)
                issue_groups = detect_issue_groups(text)
                covered_groups, missing_groups = assess_group_coverage(issue_groups, snippets)
                reasons = escalation_reasons(text)
                multi_issue = len(issue_groups) > 1
                if multi_issue and missing_groups:
                    reasons.append("partial coverage")
                escalated = should_escalate(reasons, request_type, snippets) or (multi_issue and missing_groups)

                response = build_response(snippets, escalated, text, issue_groups, missing_groups)
                status = "escalated" if escalated else "replied"
                if "requires further review" in response.lower():
                    status = "escalated"
                if escalated:
                    reason_text = ", ".join(reasons) if reasons else "policy"
                    justification = (
                        f"Issue classified as {product_area} ({request_type}). "
                        f"Escalated due to: {reason_text}."
                    )
                else:
                    justification = (
                        f"Issue classified as {product_area} ({request_type}). "
                        "Relevant documentation used."
                    )

            outputs.append({
                "status": status,
                "product_area": product_area,
                "response": response,
                "justification": justification,
                "request_type": request_type,
            })

            log_lines.append(f"=== Ticket {index} ===")
            log_lines.append(f"Ticket: {text}")
            log_lines.append(f"Classification: product_area={product_area}, request_type={request_type}")
            log_lines.append(f"Decision: status={status}, reasons={', '.join(reasons) if reasons else 'none'}")
            log_lines.append("Retrieved Snippets:")
            if snippets:
                for snippet in snippets:
                    log_lines.append(f"- {snippet}")
            else:
                log_lines.append("- none")
            log_lines.append("")

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "status", "product_area", "response", "justification", "request_type"
        ])
        writer.writeheader()
        writer.writerows(outputs)

    with open(LOG_FILE, "w", encoding="utf-8") as handle:
        handle.write("\n".join(log_lines).strip() + "\n")

    print("Done. Files generated.")


if __name__ == "__main__":
    main()