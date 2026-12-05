# Data statement

## Sources
- **A01-A21 (real, anonymised):** 21 public customer reviews of one Zebronics soundbar on Amazon.in.
  Only the review text and the star rating were kept. Reviewer names, dates, profile details and
  "verified purchase" tags were removed.
- **M01-M06 (synthetic, written by me):** 6 reviews for situations the real reviews did not cover:
  money deducted without an order, "marked delivered" but not received, a stuck refund, a Hinglish
  review with a phone number, a boycott that is not about our business, and a consumer-court threat.
- **S01, S02:** two weekly batches built from A01-A12 and A13-A21.

## Personal data (PII)
- No real customer's personal data is stored in this repository.
- The only PII in the data is the phone number in M04, which is invented.
- The extractor prompt flags PII (`contains_pii`, `pii_types`), and the summary prompt is told never to repeat it.

## Labels
- All review labels (aspects, sentiment, main topic, pain point, needs guidance, PII, about our business)
  were written by me in `data/labels_to_fill.csv`.
- Rule ids were applied from `config/rules.yaml` with an AI assistant. The 8 doubtful ones are marked REVIEW
  in the notes column and were checked by me.
- The S01/S02 summary labels were drafted with AI help from my own labels, then reviewed by me.
- `tools/check_golden.py` validates every expected answer against the Pydantic schemas and business rules.

## Models
Only open-weight models were used (Qwen, DeepSeek-R1-Distill, gpt-oss-20b).
No review text was sent to a closed or proprietary model during evaluation.
