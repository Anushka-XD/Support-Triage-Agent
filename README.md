# Support Triage Agent (Simple)

This project reads support tickets from a CSV file, finds relevant help docs from the local data folder, and produces a clear response for each ticket. It also decides whether a ticket should be escalated to a human agent.

## What It Does

- Reads support tickets from `../support_tickets/support_tickets.csv`.
- Classifies each ticket by `product_area` and `request_type`.
- Detects out-of-scope requests and replies with a safe message.
- Retrieves relevant doc snippets from `../data/` using keyword matching.
- Generates a short response or escalates if needed.
- Writes results to `../support_tickets/output.csv` and logs to `../log.txt`.

## How It Works (Step by Step)

1. **Load tickets**
	- Combines `issue + subject + company` into one text string.

2. **Out-of-scope detection**
	- If the ticket is unrelated to support (for example, asks for code), it is marked `invalid` and gets a safe reply.

3. **Classification**
	- `request_type`: `product_issue`, `feature_request`, `bug`, or `invalid`.
	- `product_area`: `billing`, `account`, `login`, `payments`, `API`, `assessments`, or `general`.
	- Uses simple keyword rules only (no ML models).

4. **Retrieval**
	- Loads all `.md` docs from `../data/`.
	- Uses keyword overlap to pick the top 1-2 relevant snippets.
	- Filters out weak, generic, or low-quality matches.

5. **Escalation rules**
	- Escalates for fraud, billing disputes/refunds, account access, critical failures, missing docs, or invalid requests.
	- If a ticket has multiple issues and only some are covered, it responds partially and escalates.

6. **Response generation**
	- Creates a short, direct answer (2-3 sentences) using snippet meaning.
	- If snippet quality is weak, it escalates instead of guessing.

## Concepts Used (Simple Explanation)

- **RAG (retrieval-augmented generation)**: This is a simple RAG pipeline. It retrieves relevant text from local docs, then generates a short answer from that text.
- **Keyword rules**: The system matches words like "refund" or "login" to choose categories.
- **Heuristic classification**: Rule-based `request_type` and `product_area` scoring.
- **Retrieval**: It searches local docs for overlapping keywords, then picks the best snippets.
- **Grounded answers**: Responses only come from retrieved snippets; no outside knowledge is used.
- **Safety and escalation**: High-risk cases or missing info go to a human agent.
- **Multi-issue handling**: If a ticket mentions multiple problems, it checks coverage per group.

## Design Details (Interviewer-Friendly)

### Data flow

1. **Input**: Reads `support_tickets.csv` from `../support_tickets/`.
2. **Ticket text**: Joins `issue + subject + company` into one string.
3. **Out-of-scope gate**: If the request is unrelated to support, it returns a safe reply and skips retrieval.
4. **Classification**: Uses keyword scoring to assign `request_type` and `product_area`.
5. **Retrieval**: Loads `.md` docs from `../data/` and filters by company folder when possible.
6. **Snippet cleaning**: Removes headings, urls, and low-quality content.
7. **Escalation**: Uses safety rules (fraud, refund disputes, access issues, critical failures, missing docs).
8. **Response**: Uses a small set of rules for common issues, then a cleaned snippet fallback.
9. **Output**: Writes `output.csv` and `log.txt`.

### Retrieval and relevance

- **Keyword overlap**: Snippets must share at least 2 query keywords.
- **Priority terms**: Login, payment, billing, API, and assessment terms are boosted.
- **Company scoping**: If company is known, it searches only that folder.
- **Noise filtering**: "Uncategorized" docs, urls, headings, and very short snippets are removed.

### Escalation and safety

- **Always escalate** for fraud/unauthorized activity, billing disputes/refunds, account access issues, and critical outages.
- **Escalate** when no strong snippet is found.
- **Status consistency**: If a response says it requires further review, the ticket is marked escalated.

### Multi-issue handling

- Detects multiple issue groups (login/account, billing, payments, API, assessments).
- If only some issues are covered by docs, it gives a partial answer and escalates the rest.

### Determinism

- Fully deterministic, rule-based, and repeatable. No randomization, no external calls.

## How To Run

From the `code/` folder:

```bash
python3 main.py
```

Or from the repo root:

```bash
python3 code/main.py
```

No external dependencies are required.

## Output Files

- `../support_tickets/output.csv` (model predictions)
- `../log.txt` (debug log per ticket)

## Output Columns (output.csv)

- `status`: `replied` or `escalated`
- `product_area`: billing/account/login/payments/API/assessments/general
- `response`: user-facing answer
- `justification`: short reasoning for the decision
- `request_type`: product_issue/feature_request/bug/invalid

## Examples

### Example 1: Login problem

**Input**

Issue: "I cannot access my workspace"

**Output (example)**

status: replied
product_area: login
response: "If you have lost access to your account or workspace, you will need to contact your administrator or reset your login credentials to regain access."

### Example 2: Billing issue

**Input**

Issue: "I was charged twice for my plan"

**Output (example)**

status: escalated
product_area: billing
response: "This issue requires further review by a support agent."
justification: "Issue classified as billing (product_issue). Escalated due to: billing dispute/refund."

### Example 3: Out-of-scope request

**Input**

Issue: "Give me code to solve a problem"

**Output (example)**

status: replied
request_type: invalid
response: "This request is outside the scope of support."

## Notes

- This is a rule-based system only. No embeddings or external APIs are used.
- All answers are grounded in the local docs and filtered for safe output.
