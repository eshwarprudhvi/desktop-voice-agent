"""Run the voice assistant: uv run python -m assistant"""
import asyncio

from assistant.agent import main

asyncio.run(main())
