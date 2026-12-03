#  ======  ollama do nor support  google search tool ==========

# from google.adk.agents.llm_agent import Agent
# from google.adk.models.lite_llm import LiteLlm
# from google.adk.tools.google_search_tool import google_search


# root_agent = Agent(
#     model = LiteLlm(
#             model="ollama/Qwen2.5",
#             api_base="https://ollama.com"
#         ),
#     name='root_agent',
#     description='A helpful assistant that can search the web.',
#     instruction=('Answer user questions accurately.'
#                  'use Google Search when you need current information'
#                  'or need to verify facts'
#     ),
    # tools=[google_search],
# )  


# =========   this simple chatbot  ==============

from google.adk.agents.llm_agent import Agent

root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="root_agent",
    description="A helpful assistant for user questions.",
    instruction="Answer user questions accurately and clearly.",
)


# ======   This is for tool   ==========
#  ======  need Paid API key ========== 

# from google.adk.agents import Agent
# from google.adk.tools.google_search_tool import google_search

# root_agent = Agent(
#     model="gemini-3.5-flash-lite",
#     name="root_agent",
#     description="A helpful AI assistant that can search the web.",
#     instruction="""
#     You are a helpful AI research assistant.

#     - Answer general questions using your knowledge.
#     - Use Google Search when the user asks for current information,
#       recent updates, news, or facts that need verification.
#     - Provide accurate and relevant answers.
#     - Summarize search results clearly.
#     - Never invent search results or sources.
#     """,
#     tools=[google_search],
# )