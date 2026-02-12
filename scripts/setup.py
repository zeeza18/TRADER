#!/usr/bin/env python3
"""Setup script to initialize the trading system."""

import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str) -> bool:
    """Run a command and return success status."""
    print(f"\n{'='*50}")
    print(f"🔧 {description}")
    print(f"{'='*50}")

    try:
        subprocess.run(cmd, check=True)
        print(f"✅ {description} - Complete")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed: {e}")
        return False


def main():
    """Run setup tasks."""
    print("\n" + "="*60)
    print("   AGENTIC TRADER - Setup Script")
    print("="*60)

    project_root = Path(__file__).parent.parent

    # 1. Install dependencies
    if not run_command(
        [sys.executable, "-m", "pip", "install", "-e", ".[dev]"],
        "Installing dependencies"
    ):
        print("\n⚠️  Failed to install dependencies. Please check your Python environment.")
        return 1

    # 2. Install playwright browsers
    run_command(
        [sys.executable, "-m", "playwright", "install", "chromium"],
        "Installing Playwright browsers"
    )

    # 3. Create data directories
    print("\n📁 Creating directories...")
    dirs = [
        project_root / "data",
        project_root / "data" / "paper_trading",
        project_root / "logs",
        project_root / "models",
        project_root / "reports",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {d}")

    # 4. Copy .env.example to .env if not exists
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    if not env_file.exists() and env_example.exists():
        import shutil
        shutil.copy(env_example, env_file)
        print("\n📝 Created .env file from .env.example")
        print("   ⚠️  Please edit .env and add your API keys!")

    # 5. Verify critical imports
    print("\n🔍 Verifying imports...")
    try:
        import pandas
        import numpy
        print("  ✓ pandas, numpy")
    except ImportError as e:
        print(f"  ✗ Data libraries: {e}")

    try:
        import openai
        import google.generativeai
        print("  ✓ AI libraries (OpenAI, Gemini)")
    except ImportError as e:
        print(f"  ✗ AI libraries: {e}")

    try:
        import yfinance
        print("  ✓ yfinance")
    except ImportError as e:
        print(f"  ✗ yfinance: {e}")

    print("\n" + "="*60)
    print("   ✅ Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Edit .env and add your API keys")
    print("  2. Run: python -m src.main test")
    print("  3. Run: python -m src.main run --paper")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
