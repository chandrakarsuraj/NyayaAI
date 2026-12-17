from langmem import create_search_memory_tool

memory_search_tool = create_search_memory_tool(
    namespace=("memories", "{user_id}"),
    name="search_user_memory",
    description=(
        "Search the current user's long-term memories, "
        "including profile, semantic, episodic and procedural memories. "
        "Use when personal history or preferences are relevant."
    ),
)
