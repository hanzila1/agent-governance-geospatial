from agentmesh.governance import govern, GovernanceDenied

# We have a typical tool an AI agent might call
def database_tool(action, table, query=None):
    if action == "read":
        return {"table": table, "rows": 42, "status": "success"}
    elif action == "drop":
        return {"table": table, "status": "table dropped!"}
    else:
        return {"status": "unknown action"}

# We wrap it with our policy (mocked to use JSON instead of YAML)
safe_db_tool = govern(database_tool, policy="policy.json")

def main():
    print("Agent tries to read users table...")
    try:
        result = safe_db_tool(action="read", table="users")
        print("Success:", result)
    except GovernanceDenied as e:
        print("Blocked:", e)
        
    print("\nAgent goes rogue and tries to drop users table...")
    try:
        result = safe_db_tool(action="drop", table="users")
        print("Success:", result)
    except GovernanceDenied as e:
        print("Blocked ->", e)

if __name__ == "__main__":
    main()
