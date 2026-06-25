#!/usr/bin/env python3
"""Parse 答案解析/*.md files into structured data.js for the quiz app."""

import re, os, json, sys

INPUT_DIR = "答案解析"
OUTPUT_FILE = "data.js"

# Domain term lists for keyword extraction from explanations
HISTORY_TERMS = [
    "新纪元", "独立自主", "半殖民地半封建社会", "三大改造", "社会主义制度",
    "家庭联产承包责任制", "和平共处五项原则", "十一届三中全会", "改革开放",
    "经济特区", "一五计划", "重工业", "赎买政策", "人民代表大会制度",
    "土地改革", "抗美援朝", "南方谈话", "两弹一星", "原子弹", "氢弹",
    "东方红一号", "邓小平理论", "三个代表", "科学发展观", "中国梦",
    "民族区域自治制度", "一国两制", "求同存异", "万隆会议", "尼克松访华",
    "联合国合法席位", "世贸组织", "WTO", "家庭联产承包", "人民公社化",
    "大跃进", "文化大革命", "四人帮", "共同纲领", "五四宪法",
    "三大改造", "公私合营", "农业合作化", "手工业合作化",
    "武汉长江大桥", "长春第一汽车制造厂", "鞍山钢铁公司",
    "深圳", "上海浦东", "社会主义市场经济体制", "四项基本原则",
    "真理标准", "实践是检验真理的唯一标准", "包干到户", "小岗村",
    "袁隆平", "杂交水稻", "屠呦呦", "青蒿素", "钱学森", "邓稼先",
    "焦裕禄", "雷锋", "王进喜", "彭德怀", "周恩来",
    "中美联合公报", "上海公报", "田中角荣", "尼克松",
]

MORAL_TERMS = [
    "国家性质", "根本法", "人格尊严权", "依法行使权利", "公有制",
    "公平正义", "根本政治制度", "基本政治制度", "宪法", "人权",
    "人民民主专政", "社会主义", "选举权和被选举权", "受教育权",
    "劳动权", "财产权", "人身自由", "通信自由", "通信秘密",
    "依法纳税", "维护国家安全", "维护国家统一", "服兵役",
    "全国人民代表大会", "国务院", "人民法院", "人民检察院",
    "监察委员会", "法律效力", "立法基础", "立法依据",
    "非公有制经济", "国有经济", "集体经济", "个体经济", "私营经济",
    "按劳分配", "多种分配方式并存", "社会主义市场经济",
    "基层群众自治制度", "居民委员会", "村民委员会",
    "法治", "德治", "依法行政", "依法治国", "依宪治国",
    "权利", "义务", "自由", "平等", "公正", "法治社会",
    "协商", "调解", "仲裁", "诉讼", "维权",
    "名誉权", "荣誉权", "肖像权", "姓名权", "隐私权",
    "受教育权", "文化权利", "男女平等", "民族平等",
    "宪法意识", "宪法权威", "宪法宣誓", "宪法日",
]

def match_domain_terms(text, subject_code):
    """Find domain terms that appear in the text."""
    terms = HISTORY_TERMS if subject_code == 'h' else MORAL_TERMS
    found = []
    for term in terms:
        if term in text and term not in found:
            found.append(term)
    # Sort by length descending for highlighting priority
    found.sort(key=len, reverse=True)
    return found[:10]  # limit to top 10

YEAR_MAP = {
    "2022-2023": "2022",
    "2023-2024": "2023",
    "2024-2025": "2024",
}

# Subject detection from filename
def detect_subject(filename):
    if "历史" in filename:
        return "历史", "h"
    if "道德与法治" in filename:
        return "道德与法治", "m"
    return None, None

def detect_year(filename):
    for yr in YEAR_MAP:
        if yr in filename:
            return yr
    return None

def extract_mc_answer(answer_line):
    """Extract just the answer letter from **答案：X...**"""
    m = re.match(r'\*\*答案[：:]\s*([A-D])', answer_line)
    if m:
        return m.group(1)
    return None

def strip_marks(text):
    """Remove markdown bold/italic markers from text."""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    return text

def extract_bold_terms(text):
    """Extract terms wrapped in ** ** from text, excluding structural markers."""
    terms = []
    for m in re.finditer(r'\*\*(.+?)\*\*', text):
        term = m.group(1).strip()
        # Skip structural labels
        if re.match(r'^(答案|解析|参考答案|参考范文|材料[一二三四五六]?)[：:]', term):
            continue
        if len(term) >= 2 and term not in ('（', '）', '、', '。', '的', '了'):
            terms.append(term)
    return list(dict.fromkeys(terms))  # deduplicate, preserve order

def parse_mc(lines, start_idx, subject_code, year, year_short):
    """Parse MC questions in the 一、单项选择题 section only."""
    questions = []
    i = start_idx

    while i < len(lines):
        line = lines[i].strip()

        # Stop if we hit the non-MC section or another major section
        if re.match(r'^## 二、', line):
            break

        # Extract question number from heading
        m = re.match(r'^### (\d+)\.\s*(.+)', line)
        if not m:
            i += 1
            continue

        qnum = int(m.group(1))
        # Only parse questions numbered 1-14 as MC (non-MC starts at 15)
        if qnum > 14:
            break

        qtext = m.group(2).strip()

        # Collect question body until we find options, answer, or next heading
        options_line = None
        answer_line = None
        explanation_lines = []
        body_lines = []  # Capture ①②③④ numbered statements

        i += 1
        while i < len(lines):
            cur = lines[i].strip()
            # Stop at next ### heading, section break, or non-MC section
            if re.match(r'^### \d+\.', cur) or cur == '---':
                break
            if re.match(r'^## ', cur):
                break

            # Capture numbered statement lines (e.g. ①... ②... ③... ④...)
            if re.search(r'[①-⑩]', cur) and not re.match(r'^[A-D]\.', cur) and not re.match(r'\*\*', cur):
                body_lines.append(cur)
                i += 1
                continue

            # Detect options line(s): starts with A.B.C.D. labels separated by full-width or regular spaces
            if re.match(r'^[A-D]\.\s', cur) and ('　' in cur or re.match(r'^[A-D]\.\s', cur)):
                options_line = cur
                # Check if next line(s) continue options (e.g. C. D. on the next line)
                j = i + 1
                while j < len(lines):
                    next_cur = lines[j].strip()
                    if re.match(r'^[C-E]\.\s', next_cur) and ('　' in next_cur or '  ' in next_cur):
                        options_line += '　' + next_cur
                        j += 1
                    else:
                        break
                i = j - 1  # will be incremented by outer loop
            elif re.match(r'\*\*答案[：:]', cur):
                answer_line = cur
            elif re.match(r'\*\*解析[：:]', cur):
                # Start collecting explanation
                explanation_lines.append(re.sub(r'\*\*解析[：:]\s*\*?\s*', '', cur))
                # Continue collecting explanation lines
                j = i + 1
                while j < len(lines):
                    next_line = lines[j].strip()
                    if next_line == '---' or re.match(r'^### \d+\.', next_line) or re.match(r'^## ', next_line):
                        break
                    explanation_lines.append(next_line)
                    j += 1
                i = j
                continue

            i += 1

        # Parse options
        options = []
        if options_line:
            # Split on full-width spaces
            parts = re.split(r'(?:　| {2,})', options_line)
            for part in parts:
                part = part.strip()
                if re.match(r'^[A-D]\.\s', part):
                    # Remove the label and keep the option text
                    opt_text = re.sub(r'^[A-D]\.\s*', '', part).strip()
                    options.append(opt_text)

        # Parse answer
        answer_label = extract_mc_answer(answer_line or "")
        answer_index = ord(answer_label) - ord('A') if answer_label else -1

        # Parse explanation
        explanation = ' '.join(explanation_lines).strip()
        # Remove trailing ** marker if present
        explanation = re.sub(r'\*\*$', '', explanation).strip()

        # Build question object
        qid = f"{subject_code}_{year_short}_{qnum}"
        # Append numbered statement lines (①②③④) to question text
        if body_lines:
            qtext = qtext + "\n" + "\n".join(body_lines)
        # Extract keywords from explanation + question text
        keywords = extract_bold_terms(explanation)
        domain_kw = match_domain_terms(explanation + qtext, subject_code)
        for kw in domain_kw:
            if kw not in keywords:
                keywords.append(kw)

        q_obj = {
            "id": qid,
            "subject": subject_code,
            "year": year,
            "type": "mc",
            "number": qnum,
            "questionText": qtext,
            "options": options,
            "answerIndex": answer_index,
            "answerLabel": answer_label,
            "explanation": strip_marks(explanation),
            "keywords": keywords,
        }
        questions.append(q_obj)

    return questions


def parse_non_mc(lines, start_idx, subject_code, year, year_short):
    """Parse non-MC section starting at ## 二、..."""
    questions = []
    i = start_idx

    # Find each ### N. heading in this section
    while i < len(lines):
        line = lines[i].strip()

        # Stop if we hit a new major section
        if re.match(r'^## ', line) and not re.match(r'^## 二、', line):
            break

        m = re.match(r'^### (\d+)\.\s*(.+)', line)
        if not m:
            i += 1
            continue

        qnum = int(m.group(1))
        title_raw = m.group(2).strip()
        title = re.sub(r'^（\d+分）', '', title_raw).strip()

        # Collect all content for this question until next ### or ##
        content_lines = []
        i += 1
        while i < len(lines):
            cur = lines[i].strip()
            if re.match(r'^### \d+\.', cur) or (re.match(r'^## ', cur) and not re.match(r'^## 二、', cur)):
                break
            content_lines.append(cur)
            i += 1

        # Parse content: extract materials, sub-questions, answers, explanations
        materials = []
        sub_questions = []
        current_sub = None
        collecting_answer = False
        collecting_explanation = False

        for cl in content_lines:
            # Detect material line: **材料：** or **材料一：**
            mat_m = re.match(r'\*\*材料[一二三四五六]?[：:]\*\*\s*(.+)', cl)
            if mat_m:
                materials.append(mat_m.group(1).strip())
                continue

            # Detect sub-question: **(1) text**
            sub_m = re.match(r'\*\*\((\d+)\)\s*(.+?)\*\*\s*$', cl)
            # Also try: **(1) text** with no end marker on same line
            if not sub_m:
                sub_m = re.match(r'\*\*\((\d+)\)\s*(.+)\*\*', cl)
            if sub_m:
                if current_sub:
                    sub_questions.append(current_sub)
                current_sub = {
                    "subId": f"{subject_code}_{year_short}_{qnum}_{sub_m.group(1)}",
                    "label": f"({sub_m.group(1)})",
                    "text": sub_m.group(2).strip(),
                    "answer": "",
                    "explanation": "",
                    "keywords": [],
                }
                collecting_answer = False
                collecting_explanation = False
                continue

            # Catch any remaining text before the first sub-question or answer
            # This handles essay questions (e.g., 以...为主题，写一篇...)
            if current_sub is None and cl and not cl.startswith('**') and not cl.startswith('---'):
                # Check if this looks like question content (not material)
                if re.search(r'(?:以.+为主题|请|要求|结合所学|写一[篇则]|论述|简述|分析|谈谈)', cl):
                    current_sub = {
                        "subId": f"{subject_code}_{year_short}_{qnum}_1",
                        "label": "",
                        "text": cl,
                        "answer": "",
                        "explanation": "",
                        "keywords": [],
                    }
                    collecting_answer = False
                    collecting_explanation = False
                continue

            # Detect answer/reference answer
            if current_sub and (re.match(r'\*\*参考答案[：:]', cl) or re.match(r'\*\*参考范文[：:]', cl)):
                answer_text = re.sub(r'\*\*(?:参考答案|参考范文)[：:]\*\*\s*', '', cl)
                current_sub["answer"] = answer_text.strip()
                collecting_answer = True
                collecting_explanation = False
                continue

            # Detect explanation
            if current_sub and re.match(r'\*\*解析[：:]', cl):
                exp_text = re.sub(r'\*\*解析[：:]\*\*\s*', '', cl)
                current_sub["explanation"] = exp_text.strip()
                collecting_answer = False
                collecting_explanation = True
                continue

            # Collect continuation lines
            if collecting_answer and current_sub and cl and not cl.startswith('**'):
                current_sub["answer"] += "\n" + cl
                continue

            if collecting_explanation and current_sub and cl and not cl.startswith('**'):
                current_sub["explanation"] += "\n" + cl
                continue

            # Collect continuation for essay text (not yet in answer/explanation phase)
            if current_sub and not collecting_answer and not collecting_explanation and cl and not cl.startswith('**'):
                current_sub["text"] += "\n" + cl
                continue

        # Save last sub-question
        if current_sub:
            sub_questions.append(current_sub)

        # Extract keywords BEFORE stripping marks, then strip
        for sq in sub_questions:
            # Extract keywords from raw text (with ** markers)
            sq["keywords"] = extract_bold_terms(sq["explanation"])
            for kw in extract_bold_terms(sq["answer"]):
                if kw not in sq["keywords"]:
                    sq["keywords"].append(kw)
            # Add domain terms from combined text
            domain_kw = match_domain_terms(sq["explanation"] + sq["answer"] + sq["text"], subject_code)
            for kw in domain_kw:
                if kw not in sq["keywords"]:
                    sq["keywords"].append(kw)
            # Now strip marks
            sq["answer"] = strip_marks(sq["answer"]).strip()
            sq["explanation"] = strip_marks(sq["explanation"]).strip()
            # Remove trailing --- separators
            sq["explanation"] = re.sub(r'\n*---\s*$', '', sq["explanation"]).strip()

        q_obj = {
            "id": f"{subject_code}_{year_short}_{qnum}",
            "subject": subject_code,
            "year": year,
            "type": "non-mc",
            "number": qnum,
            "title": title,
            "materials": "\n".join(materials) if materials else "",
            "subQuestions": sub_questions,
        }
        questions.append(q_obj)

    return questions


def parse_file(filepath):
    """Parse a single markdown file, return list of question objects."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')

    basename = os.path.basename(filepath)
    subject, code = detect_subject(basename)
    year = detect_year(basename)
    year_short = YEAR_MAP.get(year, "")

    if not subject:
        print(f"  WARNING: Could not detect subject from {basename}")
        return []

    all_questions = []

    # Find sections
    mc_start = -1
    non_mc_start = -1

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('## 一、单项选择题'):
            mc_start = i
        elif stripped.startswith('## 二、') and ('非选择题' in stripped or '材料分析' in stripped or '非选择' in stripped):
            non_mc_start = i

    if mc_start >= 0:
        mc_questions = parse_mc(lines, mc_start, code, year, year_short)
        all_questions.extend(mc_questions)

    if non_mc_start >= 0:
        non_mc_questions = parse_non_mc(lines, non_mc_start, code, year, year_short)
        all_questions.extend(non_mc_questions)

    return all_questions


def main():
    # Force UTF-8 output on Windows
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    if not os.path.isdir(INPUT_DIR):
        print(f"ERROR: Input directory '{INPUT_DIR}' not found.")
        sys.exit(1)

    files = sorted([
        f for f in os.listdir(INPUT_DIR)
        if f.endswith('.md')
    ])

    print(f"Found {len(files)} markdown files to parse.")

    all_questions = []
    for fname in files:
        fpath = os.path.join(INPUT_DIR, fname)
        print(f"  Parsing: {fname}")
        questions = parse_file(fpath)
        print(f"    → {len(questions)} questions extracted")
        all_questions.extend(questions)

    # Count by type
    mc_count = sum(1 for q in all_questions if q["type"] == "mc")
    non_mc_count = sum(1 for q in all_questions if q["type"] == "non-mc")

    print(f"\nTotal: {len(all_questions)} questions ({mc_count} MC, {non_mc_count} non-MC)")

    # Build output
    output = f"""// Auto-generated by parse_data.py
// Source: {len(files)} markdown files in {INPUT_DIR}/
// {mc_count} multiple-choice + {non_mc_count} non-multiple-choice = {len(all_questions)} questions total

const QUESTION_BANK = {{
  "metadata": {{
    "subjects": ["历史", "道德与法治"],
    "years": ["2022-2023", "2023-2024", "2024-2025"],
    "totalQuestions": {len(all_questions)}
  }},
  "questions": {json.dumps(all_questions, ensure_ascii=False, indent=2)}
}};
"""

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(output)

    print(f"\nWrote {OUTPUT_FILE} ({len(output)} bytes)")

    # Validation
    errors = []
    for q in all_questions:
        if q["type"] == "mc":
            if q["answerIndex"] < 0 or q["answerIndex"] >= len(q["options"]):
                errors.append(f"  {q['id']}: invalid answerIndex {q['answerIndex']} (options={len(q['options'])})")
            if len(q["options"]) != 4:
                errors.append(f"  {q['id']}: expected 4 options, got {len(q['options'])}")
            if not q["explanation"]:
                errors.append(f"  {q['id']}: missing explanation")

    if errors:
        print(f"\n[!] {len(errors)} validation issues:")
        for e in errors:
            print(e)
    else:
        print("✓ All questions validated successfully.")


if __name__ == '__main__':
    main()
