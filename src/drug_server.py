from mcp.server.fastmcp import FastMCP
from drugs import lookup_drug, table

mcp = FastMCP("voxacare-drugs")

@mcp.tool()
def lookup_drug_substance(name: str) -> dict:
    """Active substance of a drug named by a caregiver (brand or molecule, e.g. 'Temesta' or 'lorazépam'),
    from the Belgian SAM database. found is false when the name is unknown or ambiguous: never guess then."""
    substance = lookup_drug(name)
    return {"name": name, "found": substance is not None, "substance": substance,
            "source": table()["source"]}

if __name__ == "__main__":
    mcp.run() # stdio: the client starts this process; nothing listens on the network