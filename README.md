# NCERT Dataset Explorer

A small Python script for **Task 02 of [RAG Under Pressure](https://github.com/opencodeiiita/RAGUnderPressure)** (OpenCode'26). It checks that the NCERT Biology collection (`ncert-bio-v1`) is complete and that every physical page can be traced to its official Page ID.

For every chapter listed in `data/manifest.json` it:

- opens the PDF with PyMuPDF and compares the real page count with `physical_page_count`
- checks the PDF against the published SHA-256 checksum
- prints PDF and page totals for Class 11, Class 12 and both together

For the page registry `data/pages.jsonl` it checks that:

- every physical page `1..N` of every chapter appears exactly once
- no two lines share a `page_id`
- every line points to a `document_id` that exists in the manifest

Any problem is named (missing PDF, wrong page count, checksum mismatch, missing or duplicate page, duplicate Page ID) and the script exits with status `1`.

## Setup

Requires **Python 3.12.10**.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Inputs

You need two folders. The script does not include or download any textbook files.

| Option | Folder | Contents |
| --- | --- | --- |
| `--metadata` | the `data/` folder of a RAG Under Pressure clone | `manifest.json` and `pages.jsonl` |
| `--dataset-root` | the folder that **contains** `NCERT_RAG_DATA/` | `NCERT_RAG_DATA/Class_11/...` and `NCERT_RAG_DATA/Class_12/...` from the [Google Drive download](https://drive.google.com/drive/folders/1sBtIGsp5S-QEmpFrGldIeYEYgLQHDP06?usp=sharing) |

The manifest's `relative_path` already starts with `NCERT_RAG_DATA/`, so pass the folder *above* it.

## Run

```sh
python explore_dataset.py --metadata /path/to/RAGUnderPressure/data --dataset-root /path/to/folder-containing-NCERT_RAG_DATA
```

Expected output with the original files:

```text
Dataset version: ncert-bio-v1
Collection     PDFs opened   Pages counted
Class 11             19/19             252
Class 12             13/13             228
Total                32/32             480
Registry lines: 480  Unique Page IDs: 480

No missing PDFs, page-count differences, missing pages or duplicates.
```

### Empty-folder test

```sh
mkdir -p empty/NCERT_RAG_DATA
python explore_dataset.py --metadata /path/to/RAGUnderPressure/data --dataset-root empty
```

Every chapter is reported as missing, with the path where the script expected it, for example:

```text
32 problem(s) found:
  - Missing PDF: kebo101 (The Living World) -> expected at empty/NCERT_RAG_DATA/Class_11/Biology/The Living World.pdf
  ...
```

Keep the PDFs and any extracted text out of Git.
