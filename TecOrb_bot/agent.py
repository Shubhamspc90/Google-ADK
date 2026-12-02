from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm

root_agent = Agent(
    # model='gemini-3.5-flash',
    # model =LiteLlm(model="openai/gpt-4o"),
    model = LiteLlm(
        model="ollama/gemma4:31b",
        api_base="https://ollama.com"
        ),
    name='root_agent',
    description='A helpful assistant for user questions.',
    instruction='Answer user questions to the best of your knowledge',
    generate_content_config={
        "temperature": 0.7,
        "max_output_tokens": 2048,
        "top_p": 0.95,
    },
)
