#!/usr/bin/env python3
"""
Interactive configuration wizard for career-pilot.
Sets up candidate profile, answer bank, and initial configuration.

Usage:
  python scripts/configure.py --bot career-pilot
  python scripts/configure.py --bot career-pilot --resume path/to/resume.pdf
"""

import argparse
import sys
import os
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import shutil

try:
    import yaml
except ImportError:
    print("Error: pyyaml not installed. Run: pip install pyyaml")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
LOCAL_DIR = ROOT / "local"


class ConfigWizard:
    """Interactive configuration wizard"""

    def __init__(self, bot_id: str, resume_path: Optional[str] = None):
        self.bot_id = bot_id
        self.bot_dir = ROOT / "bots" / bot_id
        self.resume_path = resume_path
        self.config = {}

        if not self.bot_dir.exists():
            print(f"Error: Bot '{bot_id}' not found in bots/ directory")
            sys.exit(1)

        # Load bot definition
        bot_yaml = self.bot_dir / "bot.yaml"
        with open(bot_yaml) as f:
            self.bot_config = yaml.safe_load(f)

        # Ensure local directory exists
        LOCAL_DIR.mkdir(exist_ok=True)

    def run(self):
        """Run the configuration wizard"""
        print("\n" + "="*70)
        print(f"  Configuration Wizard - {self.bot_config['name']}")
        print("="*70)
        print(f"\nBot: {self.bot_config['description']}\n")

        # Check if already configured
        if (LOCAL_DIR / "candidate_profile.yaml").exists():
            response = self.prompt_yes_no(
                "Configuration already exists. Overwrite?",
                default=False
            )
            if not response:
                print("Exiting without changes.")
                return

        # Step-by-step configuration
        print("\n📋 Let's set up your profile...\n")

        self.configure_basic_info()
        self.configure_contact()
        self.configure_summary()
        self.configure_skills()
        self.configure_experience()
        self.configure_education()
        self.configure_preferences()
        self.configure_style()

        # Save configuration
        self.save_candidate_profile()
        self.create_answer_bank()
        self.create_tracker()
        self.copy_config_examples()
        self.create_directories()

        # Generate initial CV
        self.generate_cv()

        print("\n" + "="*70)
        print("✅ Configuration Complete!")
        print("="*70)
        print(f"\nYour files are in: {LOCAL_DIR}/")
        print("\nNext steps:")
        print("1. Review and customize local/candidate_profile.yaml")
        print("2. Fill in local/answer_bank.md with your responses")
        print("3. Review local/cv/cv.docx")
        print("4. Run: python scripts/analytics_engine.py --local-dir local")
        print("\nHappy job hunting! 🚀\n")

    def prompt(self, question: str, default: str = "") -> str:
        """Prompt user for input with optional default"""
        if default:
            response = input(f"{question} [{default}]: ").strip()
            return response if response else default
        else:
            response = input(f"{question}: ").strip()
            while not response:
                print("This field is required.")
                response = input(f"{question}: ").strip()
            return response

    def prompt_yes_no(self, question: str, default: bool = True) -> bool:
        """Prompt user for yes/no with default"""
        default_str = "Y/n" if default else "y/N"
        response = input(f"{question} [{default_str}]: ").strip().lower()

        if not response:
            return default
        return response in ('y', 'yes')

    def prompt_multiline(self, question: str, hint: str = "") -> str:
        """Prompt user for multiline input"""
        print(f"\n{question}")
        if hint:
            print(f"({hint})")
        print("(Enter a blank line to finish)\n")

        lines = []
        while True:
            line = input()
            if not line:
                break
            lines.append(line)

        return "\n".join(lines)

    def prompt_list(self, question: str, hint: str = "") -> List[str]:
        """Prompt user for comma-separated list"""
        response = self.prompt(question, "")
        if hint and not response:
            print(f"Hint: {hint}")
            response = self.prompt(question, "")

        if not response:
            return []

        return [item.strip() for item in response.split(",") if item.strip()]

    def configure_basic_info(self):
        """Configure basic candidate information"""
        print("--- Basic Information ---\n")

        self.config['candidate'] = {
            'name': self.prompt("Full name", "Alex Example"),
            'headline': self.prompt(
                "Professional headline",
                "Senior Software Engineer | Backend & Distributed Systems"
            ),
            'location': self.prompt("Current location", "San Francisco, CA"),
            'relocation': self.prompt(
                "Relocation preferences",
                "Open to relocation (New York, Seattle)"
            ),
        }

    def configure_contact(self):
        """Configure contact information"""
        print("\n--- Contact Information ---\n")

        email = self.prompt("Email address")
        phone = self.prompt("Phone number (with country code)", "+1 555 0100")

        # LinkedIn
        linkedin = self.prompt(
            "LinkedIn profile URL",
            "https://www.linkedin.com/in/yourname"
        )

        # GitHub
        github = self.prompt(
            "GitHub profile URL (optional)",
            "https://github.com/yourname"
        )

        # Website
        website = self.prompt(
            "Personal website (optional)",
            ""
        )

        self.config['candidate']['email'] = email
        self.config['candidate']['phone'] = phone

        links = []
        if linkedin:
            links.append({
                'label': linkedin.split('/')[-1],
                'url': linkedin
            })
        if github:
            links.append({
                'label': github.split('/')[-1],
                'url': github
            })
        if website:
            links.append({
                'label': website.replace('https://', '').replace('http://', ''),
                'url': website
            })

        self.config['candidate']['links'] = links

    def configure_summary(self):
        """Configure professional summary"""
        print("\n--- Professional Summary ---\n")

        summary = self.prompt_multiline(
            "Write a 2-3 sentence professional summary:",
            "Focus on: years of experience, key technologies, notable achievements"
        )

        if not summary:
            # Generate a template
            summary = (
                "Experienced software engineer with X years building scalable systems. "
                "Expert in [technologies] with a track record of [achievements]. "
                "Passionate about [areas of interest]."
            )

        self.config['summary'] = summary

    def configure_skills(self):
        """Configure skills by category"""
        print("\n--- Skills ---\n")
        print("Enter your skills by category (comma-separated)\n")

        categories = [
            ("Languages", "Java, Python, TypeScript, Go"),
            ("Frameworks & Tools", "Spring Boot, React, Docker, Kubernetes"),
            ("Databases", "PostgreSQL, MongoDB, Redis"),
            ("Cloud & DevOps", "AWS, GCP, CI/CD, Terraform"),
        ]

        skills = []
        for category, example in categories:
            items = self.prompt_list(
                f"{category}",
                f"Example: {example}"
            )
            if items:
                skills.append({'category': category, 'items': items})

        # Additional categories
        while self.prompt_yes_no("Add another skill category?", default=False):
            category = self.prompt("Category name")
            items = self.prompt_list(f"{category} skills")
            if items:
                skills.append({'category': category, 'items': items})

        self.config['skills'] = skills

    def configure_experience(self):
        """Configure work experience"""
        print("\n--- Work Experience ---\n")

        experiences = []

        while True:
            print(f"\nExperience #{len(experiences) + 1}")

            title = self.prompt("Job title", "Senior Software Engineer")
            company = self.prompt("Company name")
            location = self.prompt("Location", "San Francisco, CA")

            # Dates
            start = self.prompt(
                "Start date (YYYY-MM)",
                "2020-01"
            )

            is_current = self.prompt_yes_no("Is this your current role?", default=False)
            end = "present" if is_current else self.prompt("End date (YYYY-MM)", "2023-12")

            # Tech stack
            stack = self.prompt(
                "Tech stack (comma-separated)",
                "Java, Spring, Kafka, AWS"
            )

            # Achievements
            print("\nKey achievements (one per line, start with action verb):")
            print("Example: Scaled system to handle 1 billion requests per day")
            print("(Enter a blank line to finish)\n")

            bullets = []
            while True:
                bullet = input("• ")
                if not bullet:
                    break
                bullets.append(bullet)

            if not bullets:
                bullets = [
                    "Led development of key features",
                    "Improved system performance",
                    "Collaborated with cross-functional teams"
                ]

            exp = {
                'title': title,
                'company': company,
                'location': location,
                'start': start,
                'end': end,
                'stack': stack,
                'bullets': bullets
            }

            experiences.append(exp)

            if not self.prompt_yes_no("Add another work experience?", default=True):
                break

        self.config['experience'] = experiences

    def configure_education(self):
        """Configure education"""
        print("\n--- Education ---\n")

        degree = self.prompt(
            "Degree",
            "B.S. Computer Science"
        )

        institution = self.prompt(
            "Institution",
            "University of California"
        )

        location = self.prompt(
            "Location",
            "Berkeley, CA"
        )

        start = self.prompt("Start year (YYYY)", "2014")
        end = self.prompt("End year (YYYY)", "2018")

        self.config['education'] = [{
            'degree': degree,
            'institution': institution,
            'location': location,
            'start': f"{start}-09",
            'end': f"{end}-05"
        }]

        # Awards, certifications, publications
        if self.prompt_yes_no("Add awards/honors?", default=False):
            awards = self.prompt_list("Awards (comma-separated)")
            self.config['awards'] = awards
        else:
            self.config['awards'] = []

        self.config['certifications'] = []
        self.config['publications'] = []

    def configure_preferences(self):
        """Configure job search preferences"""
        print("\n--- Job Search Preferences ---\n")

        target_titles = self.prompt_list(
            "Target job titles",
            "Senior Software Engineer, Staff Engineer, Lead Engineer"
        )

        domains = self.prompt_list(
            "Preferred domains/industries",
            "fintech, e-commerce, SaaS"
        )

        locations = self.prompt_list(
            "Preferred locations",
            "San Francisco, New York, Remote"
        )

        work_mode = self.prompt(
            "Work mode preference (remote/hybrid/onsite)",
            "hybrid"
        )

        # Sponsorship
        needs_sponsorship = self.prompt_yes_no(
            "Do you need visa sponsorship?",
            default=False
        )

        sponsorship_countries = []
        if needs_sponsorship:
            sponsorship_countries = self.prompt_list(
                "Countries where you need sponsorship",
                "United States, Canada"
            )

        # Exclusions
        excluded = self.prompt_list(
            "Companies to exclude (e.g., current employer)",
            ""
        )

        self.config['preferences'] = {
            'target_titles': target_titles,
            'domains': domains,
            'locations': locations,
            'work_mode': work_mode,
            'needs_sponsorship_for': sponsorship_countries,
            'excluded_companies': excluded,
            'per_company_cap': 3
        }

    def configure_style(self):
        """Configure CV style preferences"""
        print("\n--- CV Style Preferences ---\n")

        theme = self.prompt(
            "CV theme (band/minimal)",
            "minimal"
        )

        font = self.prompt(
            "Font (Calibri/Arial/Lato/Georgia)",
            "Calibri"
        )

        page_size = self.prompt(
            "Page size (A4/Letter)",
            "Letter"
        )

        self.config['style'] = {
            'theme': theme,
            'font': font,
            'accent': '0E7C86',
            'primary': '14284B',
            'page_size': page_size
        }

    def save_candidate_profile(self):
        """Save candidate profile to YAML"""
        profile_path = LOCAL_DIR / "candidate_profile.yaml"

        # Add schema version and formatting
        output = {
            'schema_version': '1.0',
            'candidate': self.config['candidate'],
            'summary': self.config['summary'],
            'skills': self.config['skills'],
            'experience': self.config['experience'],
            'education': self.config['education'],
            'awards': self.config.get('awards', []),
            'certifications': self.config.get('certifications', []),
            'publications': self.config.get('publications', []),
            'preferences': self.config['preferences'],
            'style': self.config['style']
        }

        with open(profile_path, 'w') as f:
            f.write("# yaml-language-server: $schema=../schemas/candidate_profile.schema.json\n")
            yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

        print(f"\n✅ Saved: {profile_path}")

    def create_answer_bank(self):
        """Create answer bank template"""
        answer_bank_path = LOCAL_DIR / "answer_bank.md"

        template = f"""# Answer Bank

Auto-populated responses for common application questions.

## Personal Information

- **Legal name:** {self.config['candidate']['name']}
- **Email:** {self.config['candidate']['email']}
- **Phone:** {self.config['candidate']['phone']}
- **Current location:** {self.config['candidate']['location']}

## Work Authorization

- **Authorized to work in US:** [Yes/No]
- **Require sponsorship:** {self.config['preferences'].get('needs_sponsorship_for', [])}
- **Sponsorship timeline:** [H1B/Green Card/N/A]

## Availability

- **Notice period:** [2 weeks / 1 month / Immediately available]
- **Start date:** [Flexible / Specific date]

## Compensation

- **Current salary:** [$XXX,XXX / Prefer not to disclose]
- **Target salary:** [$XXX,XXX - $XXX,XXX]
- **Minimum acceptable:** [$XXX,XXX]

## Work Preferences

- **Work mode:** {self.config['preferences']['work_mode']}
- **Willing to relocate:** {self.config['candidate']['relocation']}
- **Willing to travel:** [0% / 10% / 25% / 50%+]

## Background

- **Years of experience:** [Calculate from your experience section]
- **Have you worked at this company before:** hold until you set policy owner_approved for that employer. Do not default this to No.
- **Compensation on forms:** only after local/comp_policy.yaml has approved: true for that market. Copy bots/career-pilot/config_examples/comp_policy.example.yaml.
- **Why are you looking:** [Be honest but professional]

## References

- **Reference 1:** [Name, Title, Company, Relationship]
- **Reference 2:** [Name, Title, Company, Relationship]
- **Reference 3:** [Name, Title, Company, Relationship]

## Legal & Compliance

- **Non-compete agreement:** [None / Details if applicable]
- **Background check consent:** Yes, with advance notice
- **Drug test consent:** Yes, if required for role
- **Agree to arbitration:** [Review case-by-case]

## Custom Questions

Add your responses to company-specific questions here.

"""

        with open(answer_bank_path, 'w') as f:
            f.write(template)

        print(f"✅ Saved: {answer_bank_path}")

    def create_tracker(self):
        """Create application tracker template"""
        tracker_path = LOCAL_DIR / "tracker.md"

        template = """# Job Application Tracker

| Company | Role | Applied | Status | Source | Resume | Updated |
|---------|------|---------|--------|--------|--------|---------|
| Example Corp | Senior SWE | 2025-01-15 | applied | linkedin | technical-v2 | 2025-01-15 |

## Status Codes

- **applied** - Application submitted
- **screened** - Recruiter screen completed
- **interview** - Technical/hiring manager interview
- **offer** - Offer received
- **accepted** - Offer accepted
- **rejected** - Application rejected
- **declined** - You declined offer
- **ghosted** - No response after 30+ days

## Notes

Add interview dates, feedback, and other notes below:

---

### Example Corp - Senior SWE

**Applied:** 2025-01-15
**Source:** LinkedIn guest search
**Resume:** technical-v2

**Timeline:**
- 2025-01-15: Applied via company ATS
- 2025-01-18: Recruiter screen scheduled
"""

        with open(tracker_path, 'w') as f:
            f.write(template)

        print(f"✅ Saved: {tracker_path}")

    def copy_config_examples(self):
        """Copy configuration example files"""
        config_examples = self.bot_dir / "config_examples"

        if config_examples.exists():
            for example_file in config_examples.glob("*.yaml"):
                dest = LOCAL_DIR / example_file.name.replace(".example", "")
                if not dest.exists():
                    shutil.copy(example_file, dest)
                    print(f"✅ Copied: {dest}")

    def create_directories(self):
        """Create necessary directories"""
        dirs = [
            LOCAL_DIR / "cv",
            LOCAL_DIR / "jobs",
            LOCAL_DIR / "interviews"
        ]

        for d in dirs:
            d.mkdir(exist_ok=True)

        # Create empty files
        (LOCAL_DIR / "referrals.md").touch()
        (LOCAL_DIR / "review_queue.md").touch()

        print(f"✅ Created directories in {LOCAL_DIR}")

    def generate_cv(self):
        """Generate initial CV"""
        cv_builder = ROOT / "skills" / "ats-cv-builder" / "scripts" / "build_cv.py"

        if not cv_builder.exists():
            print("⚠️  CV builder not found, skipping CV generation")
            return

        profile = LOCAL_DIR / "candidate_profile.yaml"
        output = LOCAL_DIR / "cv" / "cv.docx"

        try:
            import subprocess
            result = subprocess.run(
                [sys.executable, str(cv_builder), str(profile), "-o", str(output)],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                print(f"✅ Generated: {output}")
            else:
                print(f"⚠️  CV generation failed: {result.stderr}")
        except Exception as e:
            print(f"⚠️  Could not generate CV: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Interactive configuration wizard for career-pilot"
    )
    parser.add_argument(
        "--bot",
        default="career-pilot",
        help="Bot ID to configure (default: career-pilot)"
    )
    parser.add_argument(
        "--resume",
        help="Path to existing resume (PDF/DOCX) to parse (optional)"
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Use defaults for all prompts (for testing)"
    )

    args = parser.parse_args()

    wizard = ConfigWizard(args.bot, args.resume)
    wizard.run()


if __name__ == "__main__":
    main()
