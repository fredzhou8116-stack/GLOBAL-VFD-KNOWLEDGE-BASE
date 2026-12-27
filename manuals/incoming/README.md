# Incoming VFD manuals

Place source PDF manuals here to start the automated processing workflow.

For the current sample pipeline, use:
- Brand: INVT
- Series: GD200A
- Model: GD200A
- Manual: GD200A V3.0 PDF

When a PDF is added to this directory and pushed to `main`, GitHub Actions automatically:
1. Parses every PDF page and extracts tables.
2. Extracts parameter candidates and records the source SHA-256 and page numbers.
3. Runs the read-only candidate audit.
4. Publishes a review package as a GitHub Actions artifact.

Safety:
- Candidate extraction is not technical approval.
- No candidate is automatically approved.
- No production parameter database is written.
- Official source/version verification and human review remain required.


Pipeline verification: updates to this folder can trigger the review-only processing workflow.
