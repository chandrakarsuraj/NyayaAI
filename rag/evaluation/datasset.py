from deepeval.synthesizer import Synthesizer

synthesizer = Synthesizer()
goldens = synthesizer.generate_goldens_from_docs(
    document_paths=[
        "data/2026/pdfs/2026_1_1_23_EN.pdf",
        "data/2025/pdfs/2025_1_1_11_EN.pdf",
        "data/2024/pdfs/2024_1_1_10_EN.pdf",
    ],  # Replace with your file
    include_expected_output=True,
)

path = synthesizer.save_as(
    file_type="json",  # or "csv"
    directory="evaluation/goldens",
    file_name="dataset",  # no extension
)
print(goldens)
