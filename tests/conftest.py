"""Shared pytest fixtures for all tests."""
import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    tmpdir = tempfile.mkdtemp()
    yield Path(tmpdir)
    shutil.rmtree(tmpdir)


@pytest.fixture
def sample_tracker_md(temp_dir):
    """Create a sample tracker.md file with test data."""
    tracker_path = temp_dir / "tracker.md"
    content = """# Job Application Tracker

## Applications

### Acme Corp - Senior Backend Engineer
- **Applied:** 2025-01-10
- **Source:** LinkedIn
- **CV Version:** technical-v2
- **Status:** Applied
- **Job Type:** Backend

### Tech Startup - Full Stack Engineer
- **Applied:** 2025-01-11
- **Source:** Indeed
- **CV Version:** fullstack-v1
- **Status:** Response Received
- **Response Date:** 2025-01-13
- **Job Type:** Fullstack

### BigCo - Staff Engineer
- **Applied:** 2025-01-12
- **Source:** Company Website
- **CV Version:** leadership-v1
- **Status:** Interview Scheduled
- **Response Date:** 2025-01-14
- **Interview Date:** 2025-01-20
- **Job Type:** Backend

### StartupXYZ - Backend Engineer
- **Applied:** 2025-01-05
- **Source:** LinkedIn
- **CV Version:** technical-v2
- **Status:** Offer Received
- **Response Date:** 2025-01-08
- **Interview Date:** 2025-01-15
- **Offer Date:** 2025-01-18
- **Job Type:** Backend
"""
    tracker_path.write_text(content)
    return tracker_path


@pytest.fixture
def sample_job_description():
    """Sample job description text for ATS testing."""
    return """
Senior Backend Engineer

We're looking for a Senior Backend Engineer to join our team.

Requirements:
- 5+ years of experience with Python, Java, or Go
- Strong experience with REST APIs and microservices
- Experience with AWS, Docker, and Kubernetes
- SQL and NoSQL databases (PostgreSQL, MongoDB)
- CI/CD pipelines
- Excellent communication skills

Nice to have:
- Experience with Kafka or RabbitMQ
- GraphQL experience
- Leadership experience

Compensation: $150,000 - $180,000
Location: Remote (US only)
"""


@pytest.fixture
def sample_candidate_profile():
    """Sample candidate profile data."""
    return {
        "candidate": {
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "+1 555 0100",
            "location": "San Francisco, CA",
            "linkedin": "linkedin.com/in/johndoe",
            "github": "github.com/johndoe"
        },
        "summary": "Senior Backend Engineer with 7 years of experience...",
        "skills": {
            "languages": ["Python", "Go", "Java"],
            "frameworks": ["Django", "Flask", "Spring Boot"],
            "databases": ["PostgreSQL", "MongoDB", "Redis"],
            "cloud": ["AWS", "Docker", "Kubernetes"],
            "practices": ["REST APIs", "Microservices", "CI/CD"]
        },
        "experience": [
            {
                "company": "Tech Corp",
                "title": "Senior Backend Engineer",
                "start_date": "2020-01",
                "end_date": "present",
                "duration_years": 5
            },
            {
                "company": "Startup Inc",
                "title": "Backend Engineer",
                "start_date": "2018-01",
                "end_date": "2019-12",
                "duration_years": 2
            }
        ],
        "total_experience_years": 7,
        "education": [
            {
                "degree": "BS",
                "field": "Computer Science",
                "school": "University of California",
                "year": 2017
            }
        ],
        "preferences": {
            "job_types": ["Backend", "Fullstack"],
            "locations": ["Remote", "San Francisco", "New York"],
            "remote": "remote_only",
            "target_salary_min": 140000,
            "target_salary_max": 180000
        }
    }


@pytest.fixture
def mock_analytics_data():
    """Mock analytics data for testing."""
    base_date = datetime(2025, 1, 1)
    return {
        "applications": [
            {
                "company": f"Company{i}",
                "role": "Engineer",
                "applied": (base_date + timedelta(days=i)).strftime("%Y-%m-%d"),
                "source": ["LinkedIn", "Indeed", "Company Website"][i % 3],
                "cv_version": ["technical-v2", "fullstack-v1"][i % 2],
                "status": ["Applied", "Response Received", "Interview"][i % 3],
                "job_type": "Backend"
            }
            for i in range(50)
        ]
    }
