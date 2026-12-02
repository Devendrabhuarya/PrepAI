# PrepPilot AI — Evaluation Plan

Use this plan to turn the project into a demonstrable AI engineering portfolio piece. Results should come from actual runs, not estimates.

## 1. Retrieval test set

Create 20–40 questions spanning the bundled subjects. For each question, manually label the expected source document (and page or section where feasible). Measure:

- **Hit@k:** Did at least one expected source appear in the top-k retrieved passages?
- **Recall@k:** What fraction of relevant labelled passages were retrieved in the top-k?
- **MRR:** How highly was the first relevant passage ranked?
- **Retrieval latency:** Time from query to retrieved chunks.

Start by evaluating `k = 3` and `k = 5`. Record embedding model, chunk size, overlap, and corpus version.

## 2. Answer-evaluation set

For 10–20 questions, prepare multiple candidate answers: strong, partially correct, incorrect, too vague, and technically correct but differently worded. Have a human provide reference scores and expected missing concepts. Compare model scores and feedback to the human labels. Report agreement and examples of disagreement rather than only one aggregate number.

## 3. Citation checks

For each answer, check whether each cited source exists, whether its page is correct, and whether the cited text supports the explanation. An LLM-generated answer can be fluent but still unsupported; citations are not proof by themselves.

## 4. Adaptation policy tests

Unit-test all score bands, mastery bands, and difficulty boundaries. Example cases:

| Score | Mastery | Difficulty | Expected next action |
|---:|---:|---|---|
| 3 | 0.75 | Intermediate | Targeted review |
| 6 | 0.50 | Beginner | Similar difficulty |
| 9 | 0.80 | Intermediate | Increase difficulty |
| 9 | 0.90 | Advanced | Advanced practice |

## 5. Comparison baselines

When the MVP is stable, compare:

1. Keyword search only.
2. Vector search only.
3. Hybrid retrieval (keyword + vector) and optionally reranking.

Keep the questions, documents, top-k, and model fixed while comparing retrieval quality and latency. Include failed cases in the report.
