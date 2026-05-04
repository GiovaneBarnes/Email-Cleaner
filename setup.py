"""Setup configuration for email-cleaner package."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="email-cleaner",
    version="0.1.0",
    author="Giovane Barnes",
    description="Safe, scalable AI-powered email cleanup agent",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/giovanebarnes/Email-Cleaner",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Communications :: Email",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    install_requires=[],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=3.0.0",
        ],
        "gmail": [
            "google-auth-oauthlib>=0.6.0",
            "google-auth-httplib2>=0.1.0",
            "google-api-python-client>=2.0.0",
        ],
        "outlook": [
            "azure-identity>=1.12.0",
            "msgraph-core>=0.2.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "email-cleaner=email_cleaner.cli:main",
        ],
    },
)
