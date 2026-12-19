"""Installer for the imio.secretfield package."""

from setuptools import setup

long_description = "\n\n".join(
    [
        open("README.rst").read(),
        open("CONTRIBUTORS.rst").read(),
        open("CHANGES.rst").read(),
    ]
)


setup(
    name="imio.secretfield",
    version="1.0.0a3.dev0",
    description="Secret field for Plone: credentials that no form, view, API or export gives back",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    # Get more from https://pypi.org/classifiers/
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Web Environment",
        "Framework :: Plone",
        "Framework :: Plone :: Addon",
        "Framework :: Plone :: 6.2",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Operating System :: OS Independent",
    ],
    keywords="Python Plone CMS security",
    author="iMio",
    author_email="support@imio.be",
    url="https://github.com/IMIO/imio.secretfield",
    project_urls={
        "Source": "https://github.com/IMIO/imio.secretfield",
        "Tracker": "https://github.com/IMIO/imio.secretfield/issues",
    },
    license_expression="GPL-2.0-only",
    include_package_data=True,
    zip_safe=False,
    python_requires=">=3.12",
    install_requires=[
        "plone.app.registry",
        "plone.dexterity",
        "plone.registry",
        "plone.resource",
        "plone.rest",
        "plone.restapi",
        "plone.rfc822",
        "plone.supermodel",
        "z3c.form",
        "Zope",
    ],
    extras_require={
        "test": [
            "lxml",
            "plone.api",
            "plone.app.dexterity",
            "plone.app.testing",
            "plone.app.z3cform",
            "plone.testing",
            "Products.CMFDiffTool",
            "Products.GenericSetup",
            "requests",
        ],
    },
    entry_points="""
    [z3c.autoinclude.plugin]
    target = plone
    """,
)
