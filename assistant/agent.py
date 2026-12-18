import asyncio
import json
import os
import queue
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from assistant.permissions import ALLOWED_TOOLS, check_permission
from assistant.audio.microphone_listener import MicrophoneListener
from assistant.audio.speech_pipeline import recognized_text_queue
from assistant.speech.stt_worker import STTWorker
from assistant.speech.tts import speak


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

groq_client = Groq(
    api_key=os.environ["GROQ_API_KEY"]
)

MODEL = os.environ["GROQ_MODEL"]


async def main():

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "server"],
        cwd=PROJECT_ROOT,
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("Connected to System MCP Server!")

            # Discover MCP tools
            response = await session.list_tools()

            available_tools = {
                tool.name: tool
                for tool in response.tools
                if tool.name in ALLOWED_TOOLS
            }

            # Convert MCP tools into Groq tool definitions
            groq_tools = []

            for tool in available_tools.values():

                groq_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.input_schema,
                    }
                })

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a Windows System Assistant. "
                        "Use the available tools when needed. "
                        "Never claim to have performed an action "
                        "unless the tool result confirms it. "
                        "Your replies are spoken aloud: answer in one to "
                        "three short plain sentences, with no markdown, "
                        "lists, or emojis. Only call a tool when the user "
                        "clearly asks for something it does. "
                        "To type text into an app, open it with "
                        "launch_application if needed, then call "
                        "type_into_active_window with window_title set to the "
                        "app's window (for example Notepad); your own "
                        "terminal is otherwise the focused window."
                    )
                }
            ]

            mic_listener = MicrophoneListener()
            stt_worker = STTWorker()
            mic_listener.start()
            stt_worker.start()
            print("\nListening... Speak now.")

            try:
                while True:

                    try:
                        user_input = await asyncio.to_thread(
                            recognized_text_queue.get,
                            True,
                            1,
                        )
                    except queue.Empty:
                        continue

                    if not user_input:
                        continue

                    print(f"\nYou (voice): {user_input}")

                    if user_input.lower() in {"exit", "quit", "exit.", "quit."}:
                        break

                    # Keep history bounded (system prompt + recent turns)
                    if len(messages) > 41:
                        del messages[1:len(messages) - 40]
                        while len(messages) > 1 and messages[1]["role"] == "tool":
                            del messages[1]

                    messages.append({
                        "role": "user",
                        "content": user_input
                    })

                    MAX_TOOL_ROUNDS = 5
                    tool_rounds = 0

                    while True:

                        # Ask Groq what to do next
                        try:
                            response = await asyncio.to_thread(
                                groq_client.chat.completions.create,
                                model=MODEL,
                                messages=messages,
                                tools=groq_tools,
                                tool_choice="auto",
                            )
                        except Exception as error:
                            print(f"\nLLM request failed: {error}")
                            await asyncio.to_thread(
                                speak,
                                "Sorry, I couldn't reach the language model.",
                            )
                            break

                        assistant_message = response.choices[0].message

                        # If Groq doesn't request any tools, we have the final answer
                        if not assistant_message.tool_calls:
                            answer = (assistant_message.content or "").strip()
                            if not answer:
                                answer = "Done."
                            messages.append({
                                "role": "assistant",
                                "content": answer
                            })

                            print(f"\nAssistant: {answer}")
                            await asyncio.to_thread(speak, answer)
                            break

                        # Prevent unlimited tool execution
                        if tool_rounds >= MAX_TOOL_ROUNDS:
                            print("\nMaximum tool execution limit reached.")
                            break

                        tool_rounds += 1

                        # Save Groq's tool-call request
                        messages.append(
                            assistant_message.model_dump(exclude_none=True)
                        )

                        # Execute every requested tool
                        for tool_call in assistant_message.tool_calls:

                            tool_name = tool_call.function.name

                            if tool_name not in available_tools:
                                tool_result = "Error: This tool is not allowed."

                            else:
                                try:
                                    arguments = json.loads(
                                        tool_call.function.arguments or "{}"
                                    )

                                    # check_permission may block on input()
                                    allowed, reason = await asyncio.to_thread(
                                        check_permission,
                                        tool_name,
                                        arguments,
                                        user_input,
                                    )

                                    if not allowed:
                                        messages.append({
                                            "role": "tool",
                                            "tool_call_id": tool_call.id,
                                            "content": reason,
                                        })
                                        continue

                                    print(f"\nCalling MCP tool: {tool_name}")

                                    result = await session.call_tool(
                                        tool_name,
                                        arguments=arguments
                                    )

                                    tool_result = "\n".join(
                                        content.text
                                        for content in result.content
                                        if hasattr(content, "text")
                                    )

                                    if not tool_result:
                                        # e.g. image results carry no text
                                        tool_result = (
                                            "Tool completed successfully "
                                            "(non-text result)."
                                        )

                                    if result.is_error:
                                        tool_result = f"Tool execution failed: {tool_result}"

                                except Exception as error:
                                    tool_result = f"Tool execution failed: {error}"

                            # Send the result back to Groq
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": tool_result
                            })
            finally:
                mic_listener.stop()
                stt_worker.stop()


if __name__ == "__main__":
    asyncio.run(main())
