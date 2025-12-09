"""
Script to update README.md with tables generated from papers.json.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any

# Define the structure of the README papers section
SECTIONS = {
    "Evaluation & Survey": {
        "pillar": "evaluation-survey",
        "subtopics": ["survey-eval", "survey-uncertainty", "survey-robustness", "survey-trustworthiness"]
    },
    "Uncertainty": {
        "pillar": "uncertainty",
        "subsections": {
            "Uncertainty Estimation": ["uncertainty-estimation"],
            "Calibration": ["calibration"],
            "Ambiguity & Confidence": ["ambiguity", "confidence"],
            "Active Learning": ["active-learning"]
        }
    },
    "Reliability & Trustworthiness": {
        "pillar": "reliability",
        "subsections": {
            "Hallucination & Truthfulness": ["hallucination", "truthfulness"],
            "Reasoning & Test-Time Scaling": ["reasoning", "instruction-rlhf", "fine-tuning"],
            "Prompting, RLHF & Fine-Tuning": ["prompt-engineering", "tools-apis"]
        }
    },
    "Robustness & OOD": {
        "pillar": "robustness",
        "subsections": {
            "Distribution Shift & OOD": ["distribution-shift", "ood"],
            "Invariance & Generalization": ["invariance", "adaptation-generalization"],
            "Adversarial & Attacks": ["adversarial", "attribution", "causality"]
        }
    }
}

def load_papers(json_path: Path) -> List[Dict[str, Any]]:
    if not json_path.exists():
        return []
    try:
        return json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []

def generate_table(papers: List[Dict[str, Any]]) -> str:
    if not papers:
        return "\n*No papers yet.*\n"
    
    # Header
    table = "| Title | Venue | Year | Method | Code |\n"
    table += "| :--- | :---: | :---: | :--- | :---: |\n"
    
    for p in papers:
        title = f"[{p['title']}]({p['link']})"
        venue = p.get('venue', '')
        year = p.get('year', '')
        
        # Method family (take first 2)
        methods = p.get('method_family', [])
        method_str = ", ".join(methods[:2]) if methods else "-"
        
        # Code link
        code = p.get('code', '')
        code_str = f"[Code]({code})" if code else "-"
        
        table += f"| {title} | {venue} | {year} | {method_str} | {code_str} |\n"
    
    return table

def update_readme(readme_path: Path, papers_path: Path):
    content = readme_path.read_text(encoding="utf-8")
    papers = load_papers(papers_path)
    
    # Sort papers by year (desc) then title
    papers.sort(key=lambda x: (-x.get('year', 0), x.get('title', '')))
    
    # Helper to find papers for a section
    def get_papers(pillar: str, subtopics: List[str] = None):
        matches = []
        for p in papers:
            if pillar in p.get('pillars', []):
                if subtopics:
                    # Check if any of the paper's subtopics match the requested subtopics
                    if any(s in p.get('subtopics', []) for s in subtopics):
                        matches.append(p)
                else:
                    matches.append(p)
        return matches

    # Update Evaluation & Survey (Direct section)
    eval_papers = get_papers("evaluation-survey")
    content = replace_section(content, "Evaluation & Survey", generate_table(eval_papers))
    
    # Update nested sections
    for main_section, config in SECTIONS.items():
        if main_section == "Evaluation & Survey":
            continue
            
        pillar = config["pillar"]
        subsections = config.get("subsections", {})
        
        for sub_name, sub_tags in subsections.items():
            sub_papers = get_papers(pillar, sub_tags)
            content = replace_section(content, sub_name, generate_table(sub_papers))
            
    readme_path.write_text(content, encoding="utf-8")
    print(f"Updated {readme_path}")

def replace_section(content: str, header: str, new_content: str) -> str:
    # Regex to find the section and replace content until next header
    # Matches: ## Header \n (content) \n #
    # We need to be careful with header levels. Assuming ## or ###
    
    pattern = re.compile(
        rf"(#+\s+{re.escape(header)}\s*\n)(.*?)(?=\n#+\s+|$)", 
        re.DOTALL
    )
    
    match = pattern.search(content)
    if match:
        # Keep the header, replace the body
        return content[:match.end(1)] + "\n" + new_content + "\n" + content[match.end(2):]
    else:
        print(f"Warning: Section '{header}' not found in README")
        return content

if __name__ == "__main__":
    root_dir = Path(__file__).parent.parent
    readme_file = root_dir / "README.md"
    papers_file = root_dir / "papers.json"
    
    update_readme(readme_file, papers_file)
