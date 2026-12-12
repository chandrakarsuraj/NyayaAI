from langmem import ReflectionExecutor


class MemoryService:

    def __init__(self, memory_manager, store):
        self.executor = ReflectionExecutor(
            memory_manager,
            store=store,
        )

    def submit(self, messages: list, config: dict):
        return self.executor.submit(
            {"messages": messages},
            config=config,
            after_seconds=30,
        )