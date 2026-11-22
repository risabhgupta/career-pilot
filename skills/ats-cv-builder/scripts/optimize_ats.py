#!/usr/bin/env python3
"""
ATS optimization analyzer and keyword injector.
Parses job descriptions, extracts keywords, and optimizes resumes for ATS matching.

Based on 2025 ATS best practices:
- 98% of Fortune 500 use ATS
- Keywords should appear 2-3x naturally
- Include both acronym and full term (e.g., "SEO (Search Engine Optimization)")
- Place strongest matches in top 1/3 of resume
- .docx format preferred over PDF
"""

import re
import yaml
from pathlib import Path
from typing import Dict, List, Set, Tuple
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

    def extract_keywords(self, text: str, min_freq: int = 2) -> List[Tuple[str, int]]:
        """Extract keywords and phrases from text"""
        # Normalize text
        text = text.lower()

        # Extract 1-3 word phrases
        words = re.findall(r'\b[a-z][a-z0-9+#\-\.]*\b', text)

        # Count unigrams, bigrams, trigrams
        candidates = []

        # Unigrams (single words)
        for word in words:
            if word not in self.STOP_WORDS and len(word) > 2:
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

        # Check if it's a known acronym
        if keyword.upper() in self.ACRONYM_EXPANSIONS:
            return True

        # Check if it matches technical patterns
        technical_patterns = [
            r'\d+\+?\s*years?',  # "5 years", "3+ years"
            r'[a-z]+\-driven',   # "data-driven", "test-driven"
            r'[a-z]+\-based',    # "cloud-based", "web-based"
            r'[a-z]+\-focused',  # "customer-focused"
        ]

        for pattern in technical_patterns:
            if re.match(pattern, keyword):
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
        matched_count = len(job_kw_set & resume_kw_set)
        coverage = (matched_count / len(job_kw_set) * 100) if job_kw_set else 0

        # Penalize for missing high-frequency job keywords
        critical_missing = [kw for kw in missing[:10] if kw in job_kw_set]
        coverage_penalty = len(critical_missing) * 5

        match_score = max(0, min(100, coverage - coverage_penalty))

        # Find acronyms to expand
        acronyms_to_expand = []
        for acronym, expansion in self.ACRONYM_EXPANSIONS.items():
            if acronym.lower() in resume_text.lower():
                # Check if expansion is already present
                if expansion.lower() not in resume_text.lower():
                    acronyms_to_expand.append((acronym, expansion))

        # Generate recommendations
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
            recs.append(f"🔴 CRITICAL: Add these high-priority keywords: {', '.join(missing[:5])}")

        if missing[5:10]:
            recs.append(f"🟡 IMPORTANT: Consider adding: {', '.join(missing[5:10])}")

        # Keyword density issues
        under_represented = [kw for kw, d in density.items() if 0 < d < 50]
        if under_represented[:5]:
            recs.append(f"📊 Increase frequency (aim for 2-3x): {', '.join(under_represented[:5])}")

        over_represented = [kw for kw, d in density.items() if d < 70 and density[kw] > 0]
        if over_represented:
            recs.append(f"⚠️ May appear keyword-stuffed (reduce): {', '.join(over_represented[:3])}")

        # Acronym expansion
        if acronyms[:5]:
            recs.append(f"🔤 Expand acronyms for ATS: {', '.join(f'{a} ({e})' for a, e in acronyms[:5])}")

        # Skill categories
        job_text = ' '.join(kw for kw, _ in job_kw).lower()
        resume_text = ' '.join(kw for kw, _ in resume_kw).lower()

        for category, skills in self.SKILL_CATEGORIES.items():
            job_skills = [s for s in skills if s in job_text]
            resume_skills = [s for s in skills if s in resume_text]
            missing_skills = set(job_skills) - set(resume_skills)

            if missing_skills and len(job_skills) > 2:
                recs.append(f"💡 Add {category} skills: {', '.join(list(missing_skills)[:3])}")

        # Formatting recommendations
        recs.append("📄 Ensure .docx format (ATS reads better than PDF)")
        recs.append("📐 Use standard section headers: 'Work Experience', 'Education', 'Skills'")
        recs.append("📍 Place strongest keyword matches in top 1/3 of resume")

        return recs

    def generate_skills_section(self, job_description: str,
                               candidate_skills: List[Dict[str, any]]) -> Dict[str, List[str]]:
        """Generate optimized skills section based on job requirements"""
        job_text = job_description.lower()

        # Extract skills by category
        matched_skills = {}

        for category, skill_list in self.SKILL_CATEGORIES.items():
            matched = []
            for skill in skill_list:
                # Check if skill is in job description
                if skill in job_text:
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
                'suggestion': f"Add '{kw}' naturally in relevant experience bullets or skills section",
                'example': f"Example: 'Implemented {kw} to improve system reliability'"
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
    else:
        with open(resume_path) as f:
            resume_text = f.read()

    # Load job description
    if args.job_description:
        with open(args.job_description) as f:
            job_desc = f.read()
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
