from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm

root_agent = Agent(
    model=LiteLlm(
        model="ollama_chat/gemma4:31b",
    ),    
    name='TecOrb_Assistant',
    description='A helpful assistant for user questions.',
    instruction='Answer user questions to the best of your knowledge',
)