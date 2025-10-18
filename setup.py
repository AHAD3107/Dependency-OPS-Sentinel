from setuptools import setup, find_packages

setup(
    name="dos",
    version="0.1.0",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "torch>=1.9.0",
        "torch-geometric>=2.0.0",
        "numpy>=1.20.0",
        "pytest>=6.0.0",
    ],
    python_requires=">=3.8",
)

# Also create a pyproject.toml for modern Python packaging
with open("pyproject.toml", "w") as f:
    f.write("""[build-system]
requires = ["setuptools>=42", "wheel"]
build-backend = "setuptools.build_meta"
""")
