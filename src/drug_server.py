from mcp.server.fastmcp import FastMCP
from drugs import lookup_drug, table, fda_label

mcp = FastMCP("voxacare-drugs")

@mcp.tool()
def lookup_drug_substance(name: str) -> dict:
    """Active substance of a drug named by a caregiver (brand or molecule, e.g. 'Temesta' or 'lorazépam'),
    from the Belgian SAM database. found is false when the name is unknown or ambiguous: never guess then."""
    substance = lookup_drug(name)
    return {"name": name, "found": substance is not None, "substance": substance,
            "source": table()["source"]}

@mcp.tool()
def drug_label(name: str) -> dict:
    """Description, indications, contraindications, warnings and side effects of a drug (brand or molecule,
    prescribed or not, e.g. 'Xanax'), from the US FDA label via openFDA. Only the drug name is sent.
    found is false when the drug is unknown or has no label: never guess then."""
    return fda_label(name)


if __name__ == "__main__":
    import truststore
    truststore.inject_into_ssl()
    mcp.run() # stdio: the client starts this process; nothing listens on the network