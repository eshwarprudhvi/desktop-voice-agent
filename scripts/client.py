import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# Only allow read-only tools during this testing stage.
SAFE_TOOLS = {
    "system_information",
    "cpu_usage",
    "memory_usage",
    "list_open_windows",
    "mouse_position",
}


async def main():

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "server"],
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("\nConnected to System MCP Server!")

            response = await session.list_tools()

            available_tools = {
                tool.name: tool
                for tool in response.tools
            }

            print("\nAvailable tools:")

            for name, tool in available_tools.items():
                print(f"{name}: {tool.description}")

            print("\nRead-only tools available for testing:")

            for name in SAFE_TOOLS:
                if name in available_tools:
                    print(f"- {name}")

            tool_name = input("\nEnter tool name: ").strip()

            if tool_name not in SAFE_TOOLS:
                print("Tool is not allowed in this testing client.")
                return

            if tool_name not in available_tools:
                print("Tool not found.")
                return

            arguments = input(
                "Enter arguments as JSON (use {} if none): "
            ).strip()

            try:
                parsed_arguments = json.loads(arguments)

                if not isinstance(parsed_arguments, dict):
                    raise ValueError("Arguments must be a JSON object.")

            except (json.JSONDecodeError, ValueError) as error:
                print(f"Invalid arguments: {error}")
                return

            result = await session.call_tool(
                tool_name,
                arguments=parsed_arguments
            )

            print("\nTool Result:")

            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)

            if result.isError:
                print("\nThe tool reported an error.")


if __name__ == "__main__":
    asyncio.run(main())
