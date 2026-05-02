# Support Triage Agent

A terminal-based support triage system built for the **HackerRank Orchestrate May'26 Hackathon**.

The agent processes support tickets across three ecosystems — **HackerRank**, **Claude**, and **Visa** — and generates structured responses using only a local support knowledge base.

---

## Overview

The system reads support tickets from a CSV file, classifies each ticket, retrieves relevant documentation, and produces a safe response or escalates the issue when required.

It is designed to be:

* deterministic
* grounded in provided data
* safe for handling sensitive support queries

---

## Running the Agent

No external dependencies are required.

```bash
python3 code/main.py
```

### Outputs

* `support_tickets/output.csv` → final structured results
* `log.txt` → processing logs for debugging and traceability

---

## Input / Output

### Input

* `support_tickets/support_tickets.csv`

### Output Schema

| Column        | Description                                     |
| ------------- | ----------------------------------------------- |
| status        | replied / escalated                             |
| product_area  | classified domain                               |
| response      | user-facing answer                              |
| justification | explanation of the decision                     |
| request_type  | product_issue / feature_request / bug / invalid |

---

## System Overview

The agent follows a structured pipeline:

1. **Input Processing**
   Combines `issue + subject + company` into a single query.

2. **Classification**
   Determines:

   * request type
   * product area

3. **Retrieval**
   Searches the local support corpus for relevant context.

4. **Decision Layer**
   Decides whether to:

   * respond directly, or
   * escalate to a human

5. **Response Generation**
   Produces a concise, grounded response.

---

## System Design

### Retrieval-Augmented Generation (RAG)

The system implements a lightweight RAG-style pipeline:

* A query is constructed from the ticket text
* Relevant documentation is retrieved from local `.md` files
* Responses are generated using:

  * rule-based templates (for common issues), or
  * retrieved documentation snippets

No external APIs or LLMs are used.
All outputs are grounded in the provided corpus.

---

### Information Retrieval

* Documents are split into paragraph-level chunks
* Token overlap is used for relevance scoring
* Top 1–2 matching snippets are selected

---

### Classification

Rule-based classification using keyword matching.

#### Request Types

* `product_issue`
* `feature_request`
* `bug`
* `invalid`

#### Product Areas

* `billing`
* `login`
* `account`
* `payments`
* `API`
* `assessments`
* `general`

---

### Escalation & Safety

A ticket is escalated if:

* Fraud or unauthorized activity is detected
* Billing disputes or refund requests are involved
* Account access issues occur
* The query is unclear or incomplete
* No relevant documentation is found

---

### Multi-Issue Handling

If a ticket contains multiple concerns:

* Supported parts are answered if safe
* Critical issues trigger escalation

---

## Repository Structure

```text
.
├── code/
│   └── main.py
├── data/
│   ├── hackerrank/
│   ├── claude/
│   └── visa/
├── support_tickets/
│   ├── support_tickets.csv
│   ├── sample_support_tickets.csv
│   └── output.csv
├── log.txt
├── problem_statement.md
├── evaluation_criteria.md
└── README.md
```

---

## Constraints

* Uses only the provided support corpus
* No external API calls
* No hallucinated responses
* Escalates uncertain or sensitive cases

---

## References

* HackerRank Support: https://support.hackerrank.com/
* Claude Help Center: https://support.claude.com/en/
* Visa Support: https://www.visa.co.in/support.html

---

## Summary

This project demonstrates a structured approach to support automation using:

* rule-based classification
* lightweight information retrieval
* retrieval-augmented response generation
* safety-aware escalation logic

All outputs are deterministic and grounded in local data.
