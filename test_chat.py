"""
Minimal test script for Sarvam AI Chat Completions.

This script demonstrates the first working API call to Sarvam AI using Python.
It reads the API key from the .env file (never hardcoded or committed).

Run: python test_chat.py
"""

import os
from sarvamai import SarvamAI

# Load .env file for local development (SARVAM_API_KEY is read from .env)
from dotenv import load_dotenv
load_dotenv()

# Read API key from environment (never hardcode, print or commit it)
api_key = os.environ.get("SARVAM_API_KEY")

if not api_key:
    raise ValueError(
        "SARVAM_API_KEY not found in environment or .env file. "
        "Set SARVAM_API_KEY=sk_... in your .env file."
    )

# Instantiate the SarvamAI client
client = SarvamAI(api_subscription_key=api_key)

# Simple chat completion test
response = client.chat.completions(
    model="sarvam-105b",
    messages=[
        {"role": "user", "content": "Hello! I'm setting up Sarvam AI. Please respond with a brief welcome message."}
    ]
)

print("=" * 60)
print("Sarvam AI Chat Completion Response")
print("=" * 60)
print(f"Model: sarvam-105b")
print(f"Response: {response.choices[0].message.content.strip()}")
print("=" * 60)
print(f"\nUsage: {response.usage}")
print("=" * 60)