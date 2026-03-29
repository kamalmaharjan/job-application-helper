from langchain_ollama import OllamaLLM

class AIClient:
    """A class to handle interactions with the AI model."""

    def __init__(self, model_name, system_prompt=None):
        self.model_name: str = model_name
        self.llm = OllamaLLM(model=self.model_name)
        self.system_prompt = system_prompt

    def ask(self, prompt, system_prompt=None):
        """Asks a question to the LLM and returns the response. Optionally prepends a system prompt."""
        sys_prompt = system_prompt if system_prompt is not None else self.system_prompt
        if sys_prompt:
            full_prompt = f"[SYSTEM]\n{sys_prompt}\n[USER]\n{prompt}"
        else:
            full_prompt = prompt
        return self.llm.invoke(full_prompt)
    