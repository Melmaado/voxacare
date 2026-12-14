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
    by_name = {t.name: t for t in tools}
    assert set(by_name) == {"lookup_drug_substance", "drug_label"}, by_name
    lookup, label = by_name["lookup_drug_substance"], by_name["drug_label"]
    print(await lookup.ainvoke({"name": "Haldol"}))
    print(await lookup.ainvoke({"name": "traitement"}))
    print(str(await label.ainvoke({"name": "Xanax"}))[:300])
    print(await label.ainvoke({"name": "traitement"}))

asyncio.run(main())