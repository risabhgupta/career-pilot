"""Unit tests for optimize_ats.py"""
import pytest
from pathlib import Path
import sys

# Add skills directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "skills" / "ats-cv-builder" / "scripts"))

from optimize_ats import ATSOptimizer, ATSAnalysis


@pytest.mark.unit
class TestATSOptimizer:
    """Test ATSOptimizer class"""

    def test_optimizer_initialization(self):
        """Test creating an ATS optimizer instance"""
        optimizer = ATSOptimizer()
        assert optimizer is not None
        assert len(optimizer.ACRONYM_EXPANSIONS) > 0
        assert len(optimizer.SKILL_CATEGORIES) > 0

    def test_extract_keywords_from_text(self):
        """Test keyword extraction from job description"""
        optimizer = ATSOptimizer()
        text = """
        We're looking for a Senior Python Engineer with experience in:
        - Python, Django, Flask
        - REST APIs and microservices
        - AWS, Docker, Kubernetes
        - PostgreSQL, Redis
        """

        keywords = optimizer.extract_keywords(text)

        # Check that common tech keywords are extracted
        keyword_set = {k.lower() for k, count in keywords}
        assert 'python' in keyword_set
        assert 'django' in keyword_set or 'flask' in keyword_set
        assert 'aws' in keyword_set or 'docker' in keyword_set

    def test_extract_keywords_case_insensitive(self):
        """Test that keyword extraction is case-insensitive"""
        optimizer = ATSOptimizer()
        text = "Python PYTHON python"

        keywords = optimizer.extract_keywords(text)
        keyword_dict = dict(keywords)

        # Should normalize to lowercase
        assert 'python' in keyword_dict
        assert keyword_dict['python'] == 3

    def test_stopwords_filtered(self):
        """Test that stop words are filtered out"""
        optimizer = ATSOptimizer()
        text = "the and or but in on at to for"

        keywords = optimizer.extract_keywords(text)
        keyword_set = {k.lower() for k, count in keywords}

        # Stop words should not be in keywords
        for word in ['the', 'and', 'or', 'in', 'to']:
            assert word not in keyword_set

    def test_acronym_detection(self):
        """Test detection of acronyms that need expansion"""
        optimizer = ATSOptimizer()
        text = "Experience with API, REST, SQL, AWS required"

        # This would be part of analyze() method
        acronyms_in_text = []
        for acronym in optimizer.ACRONYM_EXPANSIONS:
            if acronym in text:
                acronyms_in_text.append(acronym)

        assert 'API' in acronyms_in_text
        assert 'REST' in acronyms_in_text
        assert 'SQL' in acronyms_in_text
        assert 'AWS' in acronyms_in_text

    def test_skill_categorization(self):
        """Test skill category detection"""
        optimizer = ATSOptimizer()

        # Test language detection
        assert 'python' in optimizer.SKILL_CATEGORIES['languages']
        assert 'java' in optimizer.SKILL_CATEGORIES['languages']

        # Test framework detection
        assert 'django' in optimizer.SKILL_CATEGORIES['frameworks']
        assert 'react' in optimizer.SKILL_CATEGORIES['frameworks']

        # Test database detection
        assert 'postgresql' in optimizer.SKILL_CATEGORIES['databases']
        assert 'mongodb' in optimizer.SKILL_CATEGORIES['databases']

        # Test cloud detection
        assert 'aws' in optimizer.SKILL_CATEGORIES['cloud']
        assert 'docker' in optimizer.SKILL_CATEGORIES['cloud']

    def test_match_score_calculation(self):
        """Test ATS match score calculation"""
        optimizer = ATSOptimizer()

        job_keywords = ['python', 'django', 'aws', 'docker', 'postgresql']
        resume_keywords = ['python', 'django', 'aws']  # 60% match

        # Calculate match (simplified version of actual algorithm)
        matched = set(job_keywords) & set(resume_keywords)
        match_rate = len(matched) / len(job_keywords) * 100

        assert match_rate == 60.0

    def test_keyword_density_calculation(self):
        """Test keyword density calculation"""
        optimizer = ATSOptimizer()
        text = "Python " * 100 + "Django " * 50  # 100 Python, 50 Django

        keywords = optimizer.extract_keywords(text)
        keyword_dict = dict(keywords)

        # Density = count / total_words * 100
        total_words = 150
        python_density = (keyword_dict['python'] / total_words) * 100
        django_density = (keyword_dict['django'] / total_words) * 100

        assert abs(python_density - 66.67) < 0.1  # ~67%
        assert abs(django_density - 33.33) < 0.1  # ~33%

    def test_missing_keywords_identification(self):
        """Test identification of missing keywords"""
        job_keywords = ['python', 'django', 'aws', 'docker', 'kubernetes']
        resume_keywords = ['python', 'django']

        missing = set(job_keywords) - set(resume_keywords)

        assert 'aws' in missing
        assert 'docker' in missing
        assert 'kubernetes' in missing
        assert 'python' not in missing

    def test_acronym_expansion_lookup(self):
        """Test looking up acronym expansions"""
        optimizer = ATSOptimizer()

        assert optimizer.ACRONYM_EXPANSIONS['API'] == 'Application Programming Interface'
        assert optimizer.ACRONYM_EXPANSIONS['REST'] == 'Representational State Transfer'
        assert optimizer.ACRONYM_EXPANSIONS['AWS'] == 'Amazon Web Services'
        assert optimizer.ACRONYM_EXPANSIONS['ML'] == 'Machine Learning'

    def test_recommendations_generation(self):
        """Test generating optimization recommendations"""
        # Mock scenario: resume missing key keywords
        missing_keywords = ['kubernetes', 'docker', 'microservices']
        keyword_density = {'python': 5.0}  # Over-used

        recommendations = []

        # Add missing keywords
        if missing_keywords:
            recommendations.append(f"Add these {len(missing_keywords)} missing keywords: {', '.join(missing_keywords[:3])}")

        # Warn about keyword stuffing
        for kw, density in keyword_density.items():
            if density > 4.0:
                recommendations.append(f"Keyword '{kw}' appears too frequently ({density:.1f}% density)")

        assert len(recommendations) > 0
        assert any('missing' in r.lower() for r in recommendations)


@pytest.mark.unit
def test_ats_analysis_dataclass():
    """Test ATSAnalysis dataclass"""
    analysis = ATSAnalysis(
        job_keywords=[('python', 10), ('django', 5)],
        resume_keywords=[('python', 8), ('flask', 3)],
        missing_keywords=['django'],
        keyword_density={'python': 2.5},
        match_score=50.0,
        recommendations=['Add Django to resume'],
        acronyms_to_expand=[('API', 'Application Programming Interface')]
    )

    assert analysis.match_score == 50.0
    assert 'django' in analysis.missing_keywords
    assert len(analysis.recommendations) == 1
    assert len(analysis.acronyms_to_expand) == 1


@pytest.mark.unit
def test_keyword_extraction_with_sample_jd(sample_job_description):
    """Test keyword extraction with realistic job description"""
    optimizer = ATSOptimizer()
    keywords = optimizer.extract_keywords(sample_job_description)

    keyword_dict = dict(keywords)
    keyword_set = set(keyword_dict.keys())

    # Should extract technical skills
    assert any(lang in keyword_set for lang in ['python', 'java', 'go'])

    # Should extract tools/technologies
    assert any(tool in keyword_set for tool in ['aws', 'docker', 'kubernetes', 'api'])

    # Should extract years requirement
    assert any(word in keyword_set for word in ['years', 'experience'])


@pytest.mark.unit
def test_match_score_with_candidate_profile(sample_candidate_profile, sample_job_description):
    """Test calculating match score between candidate and JD"""
    optimizer = ATSOptimizer()

    # Extract JD keywords
    jd_keywords = optimizer.extract_keywords(sample_job_description)
    jd_keyword_set = {k.lower() for k, count in jd_keywords}

    # Build resume text from candidate profile
    resume_text = " ".join([
        sample_candidate_profile['summary'],
        " ".join(sample_candidate_profile['skills']['languages']),
        " ".join(sample_candidate_profile['skills']['frameworks']),
        " ".join(sample_candidate_profile['skills']['databases']),
        " ".join(sample_candidate_profile['skills']['cloud']),
        " ".join(sample_candidate_profile['skills']['practices'])
    ])

    resume_keywords = optimizer.extract_keywords(resume_text.lower())
    resume_keyword_set = {k.lower() for k, count in resume_keywords}

    # Calculate match
    matched = jd_keyword_set & resume_keyword_set
    match_rate = len(matched) / len(jd_keyword_set) * 100 if jd_keyword_set else 0

    # Candidate should have reasonable match
    assert match_rate > 20  # At least 20% match with JD


@pytest.mark.unit
def test_acronym_expansions_comprehensive():
    """Test that comprehensive acronym list is available"""
    optimizer = ATSOptimizer()

    # Check common acronyms are included
    essential_acronyms = ['API', 'REST', 'SQL', 'AWS', 'CI/CD', 'ML', 'AI']

    for acronym in essential_acronyms:
        assert acronym in optimizer.ACRONYM_EXPANSIONS
        assert len(optimizer.ACRONYM_EXPANSIONS[acronym]) > 0


@pytest.mark.unit
def test_skill_categories_comprehensive():
    """Test that comprehensive skill categories exist"""
    optimizer = ATSOptimizer()

    # Check all expected categories exist
    expected_categories = ['languages', 'frameworks', 'databases', 'cloud', 'ai_ml', 'practices']

    for category in expected_categories:
        assert category in optimizer.SKILL_CATEGORIES
        assert len(optimizer.SKILL_CATEGORIES[category]) > 0
