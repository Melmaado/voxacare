import asyncio
import sys
from pathlib import Path
from langchain_mcp_adapters.client import MultiServerMCPClient

SERVER = Path(__file__).parent.parent / "src" / "drug_server.py"

async def main():
    client = MultiServerMCPClient(
        {"drugs": {"command": sys.executable, "args": [str(SERVER)], "transport": "stdio"}})
    tools = await client.get_tools()
    print("tools:", [t.name for t in tools])
    [tool] = tools
    print(await tool.ainvoke({"name": "Haldol"}))
    print(await tool.ainvoke({"name": "traitement"}))

asyncio.run(main())