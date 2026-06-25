# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository overview

This is a data repository containing scanned Chinese exam papers (`.docx` format) from 洪山区 (Hongshan District) grade 8 (八年级) final exams. Each file corresponds to a specific subject and academic year.

## File naming convention

Files follow the pattern: `洪山区{academic-year}八下期末{subject}试卷.docx`

- **Academic year**: e.g. `2022-2023`, `2023-2024`, `2024-2025`
- **Subjects** (5 per year):
  - 数学 (Math) — largest files, contain images
  - 物理 (Physics)
  - 英语 (English)
  - 历史 (History)
  - 道德与法治 (Moral and Law)

## Image presence by subject

Only **数学 (Math)** papers contain embedded images (7–9 per paper). **历史** and **道德与法治** papers have **zero images** — only text content. The `docProps/thumbnail.jpeg` in every file is a document preview, not exam content.

## Answer explanations

The `答案解析/` directory contains markdown files with complete answer keys and detailed explanations for 历史 and 道德与法治 papers (6 files, 3 years × 2 subjects). Each file covers all MC and non-MC questions with correct answers and knowledge-point explanations.

## Typical tasks

- Extracting text or images from `.docx` files via Python (`python-docx` library) or similar tools
- Batch processing exam content across multiple files
- Comparing or analyzing exam content across years and subjects
- Converting `.docx` content into structured formats (JSON, markdown, CSV)

## Quiz app (`index.html` + `data.js`)

A mobile-friendly single-page quiz app for practicing 历史 and 道德与法治 exam questions.
- Open `index.html` directly in a browser (works offline, no server required)
- **Home screen**: Select subject (历史/道德与法治), filter by year, access 错题本
- **Quiz**: 84 MC questions (tap to answer, see correct/wrong feedback + explanation) + 15 non-MC questions (reveal answers), prev/next navigation, progress tracking
- **错误纠正本 (Error notebook)**: Wrong MC answers auto-saved to localStorage; review, remove individually, or clear all
- **Keyword highlighting**: Domain terms in explanations highlighted in red for quick review
- **Data pipeline**: `parse_data.py` reads `答案解析/*.md` → generates `data.js` (99 questions as structured JSON)
- To regenerate data after editing answer files: `/c/Python314/python parse_data.py`

## Environment

No build system, package manager, or virtual environment is configured. For Python scripting, use `/c/Python314/python` (Python 3.14). Key libraries: `python-docx`, `pillow`, `lxml`.
