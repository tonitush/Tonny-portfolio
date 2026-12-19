# 1. Business Problem & Impact First

Can staff find a precise policy answer and verify it against the source before responding to a customer? In the synthetic handbook benchmark, the top-ranked passage contained the expected answer for all 8 of 8 test questions. This measures retrieval on a small known-answer set; it does not establish accuracy on unseen company documents.

## 2. Live App Link

[Launch Interactive App](YOUR_STREAMLIT_URL_HERE)

Upload a `.txt` or text-based `.pdf`, ask a question, and inspect the exact matching passages and their source locations.

## 3. Data Source & Context

`data/company_handbook.txt` is one fictional operations handbook with eight topic sections: refunds, delivery, warranty, support, privacy, inventory, promotions, and escalations. Eight benchmark questions each have a known answer phrase. The app can search uploaded text or PDF files locally; it does not send documents to an external service or require a paid API key.

## 4. Methodology in Plain Language

The pipeline extracts text and PDF page content, divides it into overlapping windows of up to 100 words with an 18-word overlap, and ranks passages using TF-IDF word and two-word phrase similarity. It shows the top match and up to two alternatives as exact source text. The benchmark checks whether the expected answer phrase appears in the first result and reports similarity scores. No language model generates an answer: the user reads and verifies the quoted evidence.

To run the retrieval benchmark, use `python src/evaluate_retrieval.py` from this folder. To launch the app, use `streamlit run app.py`. Scanned PDFs without an embedded text layer are not OCR-processed.

## 5. Visuals

![Top-ranked evidence similarity for the eight handbook questions](outputs/retrieval_quality.png)

## 6. Actionable Recommendation & Trade-offs

Use this as a local evidence-finding aid for small policy libraries, with staff checking the quoted passage before acting. Test it on representative documents and real user questions before adoption. TF-IDF is lightweight and private by default, but synonym-heavy questions, scanned pages, and missing policy coverage can produce weak or misleading matches; a high similarity score is not a guarantee of correctness.
