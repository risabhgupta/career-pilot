#!/usr/bin/env python3
"""
ATS optimization analyzer and keyword injector.
Parses job descriptions, extracts keywords, and optimizes resumes for ATS matching.

Based on 2025 ATS best practices:
- 98% of Fortune 500 use ATS
- Keywords should appear 2-3x naturally
- Include both acronym and full term (e.g., "SEO (Search Engine Optimization)")
- Place strongest matches in top 1/3 of resume
- Text-based PDF or .docx both parse well in modern ATS; scanned/image PDFs,
  tables, text boxes and multi-column layouts are what break parsers.

Truthfulness: this tool only reports gaps. Add a missing keyword to a resume
ONLY if the candidate really has that skill/experience.
"""

import re
import shutil
import subprocess
import yaml
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
from collections import Counter
from dataclasses import dataclass


@dataclass
class ATSAnalysis:
    """Results of ATS analysis"""
    job_keywords: List[Tuple[str, int]]  # (keyword, count)
    resume_keywords: List[Tuple[str, int]]
    missing_keywords: List[str]
    keyword_density: Dict[str, float]  # keyword -> density (0-100%)
    match_score: float  # 0-100
    recommendations: List[str]
    acronyms_to_expand: List[Tuple[str, str]]  # (acronym, full_term)


class ATSOptimizer:
    """Analyze and optimize resumes for ATS"""

    # Common technical acronyms and their expansions
    ACRONYM_EXPANSIONS = {
        'API': 'Application Programming Interface',
        'REST': 'Representational State Transfer',
        'SQL': 'Structured Query Language',
        'AWS': 'Amazon Web Services',
        'GCP': 'Google Cloud Platform',
        'CI/CD': 'Continuous Integration/Continuous Deployment',
        'SaaS': 'Software as a Service',
        'ML': 'Machine Learning',
        'AI': 'Artificial Intelligence',
        'UI': 'User Interface',
        'UX': 'User Experience',
        'SEO': 'Search Engine Optimization',
        'HTTP': 'Hypertext Transfer Protocol',
        'JSON': 'JavaScript Object Notation',
        'XML': 'Extensible Markup Language',
        'SDK': 'Software Development Kit',
        'IDE': 'Integrated Development Environment',
        'SLA': 'Service Level Agreement',
        'KPI': 'Key Performance Indicator',
        'OOP': 'Object-Oriented Programming',
        'SOLID': 'Single Responsibility, Open-Closed, Liskov Substitution, Interface Segregation, Dependency Inversion',
        'CRUD': 'Create, Read, Update, Delete',
        'JWT': 'JSON Web Token',
        'OAuth': 'Open Authorization',
        'GDPR': 'General Data Protection Regulation',
        'NoSQL': 'Not Only SQL',
        'ETL': 'Extract, Transform, Load',
        'B2B': 'Business-to-Business',
        'B2C': 'Business-to-Consumer',
        'MVP': 'Minimum Viable Product',
        'ROI': 'Return on Investment',
        'P&L': 'Profit and Loss',
    }

    # Skill categories for tech roles
    SKILL_CATEGORIES = {
        'languages': ['python', 'java', 'javascript', 'typescript', 'go', 'rust', 'c++', 'c#', 'ruby', 'php', 'kotlin', 'swift'],
        'frameworks': ['react', 'angular', 'vue', 'django', 'flask', 'spring', 'express', 'fastapi', 'rails', 'laravel'],
        'databases': ['postgresql', 'mysql', 'mongodb', 'redis', 'cassandra', 'dynamodb', 'elasticsearch', 'oracle', 'sql server'],
        'cloud': ['aws', 'azure', 'gcp', 'google cloud', 'kubernetes', 'docker', 'terraform', 'ansible', 'jenkins'],
        'data': ['spark', 'hadoop', 'kafka', 'airflow', 'snowflake', 'bigquery', 'datadog', 'tableau', 'power bi'],
        'ai_ml': ['tensorflow', 'pytorch', 'scikit-learn', 'keras', 'langchain', 'llm', 'genai', 'nlp', 'computer vision'],
        'practices': ['agile', 'scrum', 'kanban', 'tdd', 'bdd', 'ci/cd', 'devops', 'microservices', 'rest api', 'graphql'],
    }

    # Stop words to ignore
    STOP_WORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'been', 'be',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should',
        'could', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those',
        'it', 'its', 'you', 'your', 'we', 'our', 'they', 'their', 'he', 'she',
    }

    # FIX: light lemmatisation so "Designed"/"designing" match "design" and "built" matches "build"
    IRREGULAR = {'built': 'build', 'building': 'build', 'builds': 'build', 'led': 'lead', 'leading': 'lead',
                 'leads': 'lead', 'drove': 'drive', 'driving': 'drive', 'drives': 'drive', 'golang': 'go',
                 'k8s': 'kubernetes', 'postgres': 'postgresql', 'micro-services': 'microservices',
                 'nodejs': 'node.js', 'restful': 'rest'}

    def _norm(self, w: str) -> str:
        w = w.rstrip('.')
        if w in self.IRREGULAR:
            return self.IRREGULAR[w]
        for verb in ('build', 'develop', 'design', 'implement', 'create', 'manage', 'architect', 'scale',
                     'optimize', 'deploy', 'maintain', 'collaborate', 'deliver', 'improve', 'analyze',
                     'solve', 'debug', 'test', 'mentor', 'automate', 'migrate', 'own'):
            if w != verb and re.fullmatch(verb.rstrip('e') + r'(?:e|es|ed|ing|s|d)', w):
                return verb
        return w

    def _tokens(self, text: str) -> List[str]:
        # FIX: keep tech tokens the old regex dropped or split: c++, c#, ci/cd, node.js, .net, 2-letter
        # terms (go, ml, ai); trailing sentence dots are stripped in _norm().
        raw = re.findall(r'(?<![\w])(?:c\+\+|c#|ci/cd|\.net|[a-z][a-z0-9+#\-\.]*[a-z0-9+#]|[a-z]{2})(?![\w])',
                         text.lower())
        return [self._norm(w) for w in raw]

    def extract_keywords(self, text: str, min_freq: int = 2) -> List[Tuple[str, int]]:
        """Extract keywords and phrases from text"""
        words = self._tokens(text)
        # FIX: "go" is only the language when written as Golang / "Go" in a tech context,
        # not "Go to homepage" (a 404 page scored 0/100 because of that).
        if not re.search(r'\bGolang\b|\bGo\b(?=\s*(?:,|/|\(|\)|and\b|or\b|developer|engineer|programming|services?\b|microservices))'
                         r'|(?:\bin|\bwith|,|/)\s*Go\b', text):
            words = [w for w in words if w != 'go']

        # Count unigrams, bigrams, trigrams
        candidates = []

        # Unigrams (single words)
        for word in words:
            if word not in self.STOP_WORDS and (len(word) > 2 or self._is_relevant_keyword(word)):
                candidates.append(word)

        # Bigrams (two words)
        for i in range(len(words) - 1):
            if words[i] not in self.STOP_WORDS or words[i+1] not in self.STOP_WORDS:
                bigram = f"{words[i]} {words[i+1]}"
                candidates.append(bigram)

        # Trigrams (three words)
        for i in range(len(words) - 2):
            trigram = f"{words[i]} {words[i+1]} {words[i+2]}"
            candidates.append(trigram)

        # Count frequencies
        counter = Counter(candidates)

        # Filter by minimum frequency and relevance
        keywords = [(kw, count) for kw, count in counter.most_common()
                   if count >= min_freq and self._is_relevant_keyword(kw)]

        return sorted(keywords, key=lambda x: x[1], reverse=True)

    def _is_relevant_keyword(self, keyword: str) -> bool:
        """Check if keyword is relevant (technical term, skill, action verb)"""
        # Check if it's a known skill
        for category_skills in self.SKILL_CATEGORIES.values():
            if keyword in category_skills:
                return True

        # Check if it's a known acronym (FIX: case-insensitive so OAuth/SaaS/NoSQL match)
        if keyword.lower() in {a.lower() for a in self.ACRONYM_EXPANSIONS}:
            return True
        if keyword == 'go':
            return True

        # Check if it matches technical patterns
        # FIX: fullmatch on single tokens. re.match() anchored only at the start, so any
        # trigram beginning with "x-based" ("container-based deployment docker") passed.
        # (The old "N years" pattern could never match: the tokenizer drops numbers.)
        technical_patterns = [
            r'[a-z]+\-driven',   # "data-driven", "event-driven"
            r'[a-z]+\-based',    # "cloud-based", "web-based"
        ]

        for pattern in technical_patterns:
            if re.fullmatch(pattern, keyword):
                return True

        # Check if it's an action verb (common in requirements)
        action_verbs = {
            'build', 'develop', 'design', 'implement', 'create', 'lead', 'manage',
            'architect', 'scale', 'optimize', 'deploy', 'maintain', 'collaborate',
            'deliver', 'drive', 'improve', 'analyze', 'solve', 'debug', 'test'
        }

        if keyword in action_verbs:
            return True

        return False

    def analyze_match(self, job_description: str, resume_text: str) -> ATSAnalysis:
        """Analyze how well resume matches job description for ATS"""

        job_keywords = self.extract_keywords(job_description, min_freq=1)
        resume_keywords = self.extract_keywords(resume_text, min_freq=1)

        job_kw_set = {kw for kw, _ in job_keywords}
        resume_kw_set = {kw for kw, _ in resume_keywords}

        # Find missing keywords
        missing = sorted(job_kw_set - resume_kw_set, key=lambda k: next((c for kw, c in job_keywords if kw == k), 0), reverse=True)

        # Calculate keyword density
        resume_kw_dict = dict(resume_keywords)
        keyword_density = {}

        for kw, job_count in job_keywords[:30]:  # Top 30 keywords
            resume_count = resume_kw_dict.get(kw, 0)
            # Target: 2-3 occurrences for important keywords
            if resume_count == 0:
                density = 0.0
            elif resume_count < 2:
                density = 33.0  # Under-represented
            elif resume_count <= 3:
                density = 100.0  # Optimal
            else:
                density = 66.0  # Over-represented (may look keyword-stuffed)

            keyword_density[kw] = density

        # Calculate overall match score
        # Based on: keyword coverage, keyword density, missing critical keywords
        # FIX: frequency-weighted coverage. The old score subtracted 5 points for each of the
        # top-10 missing keywords on top of the coverage ratio, double-counting the same gap
        # (a resume covering 9 of 16 keywords scored 21/100).
        job_weights = dict(job_keywords)
        total_w = sum(job_weights.values())
        matched_w = sum(c for kw, c in job_weights.items() if kw in resume_kw_set)
        match_score = round(matched_w / total_w * 100, 1) if total_w else 0.0

        # Find acronyms to expand
        acronyms_to_expand = []
        for acronym, expansion in self.ACRONYM_EXPANSIONS.items():
            # FIX: only worth adding when the JD itself uses the spelled-out form, so the
            # ATS can match either spelling. Otherwise "expand API/REST/SQL" is noise.
            if expansion.lower() not in job_description.lower():
                continue
            # FIX: whole-word, case-sensitive match. Substring matching flagged "AI" in
            # "maintain", "ML" in "HTML", "UI" in "build" and "IDE" in "provide".
            if re.search(r'(?<![\w/])' + re.escape(acronym) + r'(?![\w/])', resume_text):
                # Check if expansion is already present
                if expansion.lower() not in resume_text.lower():
                    acronyms_to_expand.append((acronym, expansion))

        # Generate recommendations
        if len(job_keywords) < 5:
            # FIX: guard against empty, expired or 404 job pages
            recommendations = [f"⚠️ Only {len(job_keywords)} keywords found in the job description - "
                               "check it is the real posting (not a 404/expired page) before trusting the score"]
            return ATSAnalysis(job_keywords[:30], resume_keywords[:30], missing[:20], keyword_density,
                               match_score, recommendations, [])
        recommendations = self._generate_recommendations(
            job_keywords, resume_keywords, missing, keyword_density,
            match_score, acronyms_to_expand
        )

        return ATSAnalysis(
            job_keywords=job_keywords[:30],
            resume_keywords=resume_keywords[:30],
            missing_keywords=missing[:20],
            keyword_density=keyword_density,
            match_score=match_score,
            recommendations=recommendations,
            acronyms_to_expand=acronyms_to_expand
        )

    def _generate_recommendations(self, job_kw, resume_kw, missing, density,
                                 score, acronyms) -> List[str]:
        """Generate actionable ATS optimization recommendations"""
        recs = []

        # Overall score assessment
        if score >= 80:
            recs.append(f"✅ Excellent ATS match ({score:.0f}/100) - resume aligns well with job requirements")
        elif score >= 60:
            recs.append(f"⚠️ Good ATS match ({score:.0f}/100) - some improvements recommended")
        else:
            recs.append(f"❌ Low ATS match ({score:.0f}/100) - significant optimization needed")

        # Missing critical keywords
        if missing[:5]:
            recs.append(f"🔴 Top JD keywords missing (add only where truthful): {', '.join(missing[:5])}")

        if missing[5:10]:
            recs.append(f"🟡 Also missing (add only where truthful): {', '.join(missing[5:10])}")

        # Keyword density issues
        under_represented = [kw for kw, d in density.items() if 0 < d < 50]
        if under_represented[:5]:
            recs.append(f"📊 Increase frequency (aim for 2-3x): {', '.join(under_represented[:5])}")

        # FIX: was "0 < d < 70", which also listed the under-represented keywords as "stuffed"
        over_represented = [kw for kw, d in density.items() if d == 66.0]
        if over_represented:
            recs.append(f"⚠️ May appear keyword-stuffed (reduce): {', '.join(over_represented[:3])}")

        # Acronym expansion
        if acronyms[:5]:
            recs.append(f"🔤 Expand acronyms for ATS: {', '.join(f'{a} ({e})' for a, e in acronyms[:5])}")

        # Skill categories
        job_set = {kw for kw, _ in job_kw}
        resume_set = {kw for kw, _ in resume_kw}

        for category, skills in self.SKILL_CATEGORIES.items():
            # FIX: exact keyword match ('java' was found inside 'javascript', 'go' inside 'good')
            job_skills = [s for s in skills if s in job_set]
            resume_skills = [s for s in skills if s in resume_set]
            missing_skills = set(job_skills) - set(resume_skills)

            if missing_skills and len(job_skills) > 2:
                recs.append(f"💡 {category} skills in the JD but not the resume (add only if true): "
                            f"{', '.join(sorted(missing_skills)[:3])}")

        # Formatting recommendations
        recs.append("📄 Use a text-based PDF or .docx (no scans, text boxes, tables or multi-column layout)")
        recs.append("📐 Use standard section headers: 'Work Experience', 'Education', 'Skills'")
        recs.append("📍 Place strongest keyword matches in top 1/3 of resume")

        return recs

    def generate_skills_section(self, job_description: str,
                               candidate_skills: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Generate optimized skills section based on job requirements"""
        job_text = job_description.lower()

        # Extract skills by category
        matched_skills = {}

        for category, skill_list in self.SKILL_CATEGORIES.items():
            matched = []
            for skill in skill_list:
                # Check if skill is in job description
                if re.search(r'(?<![\w])' + re.escape(skill) + r'(?![\w])', job_text):
                    # Check if candidate has this skill
                    for cand_category in candidate_skills:
                        if skill.title() in cand_category.get('items', []) or \
                           skill.upper() in cand_category.get('items', []) or \
                           skill in [item.lower() for item in cand_category.get('items', [])]:
                            matched.append(skill.title())
                            break

            if matched:
                matched_skills[category.replace('_', ' ').title()] = matched

        return matched_skills

    def optimize_resume_text(self, resume_text: str, missing_keywords: List[str],
                            max_additions: int = 10) -> str:
        """Suggest where to naturally inject missing keywords"""
        suggestions = []

        for kw in missing_keywords[:max_additions]:
            # Find contextually appropriate places to add keyword
            suggestions.append({
                'keyword': kw,
                # FIX: the old example ("Implemented {kw} to improve system reliability") invited
                # inventing experience. Only reword true facts.
                'suggestion': (f"If the candidate genuinely has '{kw}' experience, name it in the bullet "
                               f"that already describes that work or in Skills. Otherwise leave it out."),
            })

        return suggestions


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Analyze and optimize resume for ATS')
    parser.add_argument('resume_file', help='Path to resume text file or YAML profile')
    parser.add_argument('--job-description', '-j', help='Path to job description text file')
    parser.add_argument('--job-url', help='URL of job posting (will fetch description)')
    parser.add_argument('--output', '-o', help='Output file for analysis report')

    args = parser.parse_args()

    optimizer = ATSOptimizer()

    # Load resume
    resume_path = Path(args.resume_file)
    if resume_path.suffix in ['.yaml', '.yml']:
        with open(resume_path) as f:
            profile = yaml.safe_load(f)
        # Extract text from profile
        resume_text = profile.get('summary', '')
        for exp in profile.get('experience', []):
            resume_text += ' ' + ' '.join(exp.get('bullets', []))
        for skill_cat in profile.get('skills', []):
            resume_text += ' ' + ' '.join(skill_cat.get('items', []))
    elif resume_path.suffix.lower() == '.pdf':
        # FIX: PDFs crashed with UnicodeDecodeError; extract text the way an ATS would
        if not shutil.which('pdftotext'):
            print("Error: pdftotext (poppler-utils) is needed to read PDF resumes")
            return
        resume_text = subprocess.run(['pdftotext', '-layout', str(resume_path), '-'],
                                     capture_output=True, text=True, check=True).stdout
    elif resume_path.suffix.lower() == '.docx':
        try:
            import docx  # python-docx
        except ImportError:
            print("Error: python-docx is needed to read .docx resumes")
            return
        d = docx.Document(str(resume_path))
        resume_text = '\n'.join(p.text for p in d.paragraphs)
        for t in d.tables:
            for row in t.rows:
                resume_text += '\n' + ' '.join(c.text for c in row.cells)
    else:
        with open(resume_path, encoding='utf-8', errors='replace') as f:
            resume_text = f.read()

    # Load job description
    if args.job_description:
        with open(args.job_description, encoding='utf-8', errors='replace') as f:
            job_desc = f.read()
        if args.job_description.lower().endswith(('.html', '.htm')) or '<html' in job_desc[:2000].lower():
            # FIX: strip tags/scripts so markup words don't become "keywords"
            job_desc = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', job_desc)
            job_desc = re.sub(r'(?s)<[^>]+>', ' ', job_desc)
            job_desc = re.sub(r'&[a-z#0-9]+;', ' ', job_desc)
    elif args.job_url:
        # TODO: Fetch job description from URL
        print("URL fetching not yet implemented")
        return
    else:
        print("Error: Provide either --job-description or --job-url")
        return

    # Analyze
    analysis = optimizer.analyze_match(job_desc, resume_text)

    # Generate report
    report = f"""# ATS Optimization Analysis
Match Score: {analysis.match_score:.0f}/100

## Top Job Keywords
{chr(10).join(f'- {kw} ({count}x)' for kw, count in analysis.job_keywords[:15])}

## Missing Keywords (High Priority)
{chr(10).join(f'- {kw}' for kw in analysis.missing_keywords[:10])}

## Keyword Density Analysis
{chr(10).join(f'- {kw}: {density:.0f}% optimal' for kw, density in sorted(analysis.keyword_density.items(), key=lambda x: x[1])[:10])}

## Acronyms to Expand
{chr(10).join(f'- {a} → {a} ({e})' for a, e in analysis.acronyms_to_expand[:10])}

## Recommendations
{chr(10).join(f'{i+1}. {rec}' for i, rec in enumerate(analysis.recommendations))}
"""

    print(report)

    if args.output:
        with open(args.output, 'w') as f:
            f.write(report)
        print(f"\nReport saved to {args.output}")


if __name__ == '__main__':
    main()
