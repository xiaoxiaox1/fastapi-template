#!/usr/bin/env python3
"""
Environment setup script for FastAPI project.
"""

import os
import sys
import shutil
from pathlib import Path


def create_env_file(environment: str):
    """Create environment file for specific environment."""
    env_files = {
        "development": "config/environments/.env.development",
        "production": "config/environments/.env.production",
        "staging": "config/environments/.env.staging",
        "testing": "config/environments/.env.testing",
    }

    if environment not in env_files:
        print(f"Unknown environment: {environment}")
        print(f"Available environments: {', '.join(env_files.keys())}")
        return False

    source = Path(env_files[environment])
    target = Path(".env")

    if not source.exists():
        print(f"Source file {source} does not exist")
        return False

    # Copy base config first
    base_config = Path("config/.env.base")
    if base_config.exists():
        shutil.copy2(base_config, target)
        print(f"Copied base configuration to {target}")

    # Append environment-specific config
    with open(source, "r") as f:
        env_content = f.read()

    with open(target, "a") as f:
        f.write(f"\n# Environment: {environment}\n")
        f.write(env_content)

    print(f"Created {target} for {environment} environment")
    return True


def main():
    """Main setup function."""
    if len(sys.argv) != 2:
        print("Usage: python setup_env.py <environment>")
        print("Environments: development, production, staging, testing")
        sys.exit(1)

    environment = sys.argv[1]

    # Create necessary directories
    directories = ["storage/logs", "storage/uploads", "config/environments"]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {directory}")

    # Create environment file
    if create_env_file(environment):
        print(f"✅ Environment setup complete for {environment}")
    else:
        print(f"❌ Failed to setup environment for {environment}")
        sys.exit(1)


if __name__ == "__main__":
    main()
