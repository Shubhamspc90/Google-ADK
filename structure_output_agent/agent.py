from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from pydantic import BaseModel, Field
from typing import Literal


class Enquiry(BaseModel):
    name: str | None = Field(
        default=None,
        description="Student's full name, properly capitalized."
    )

    email: str | None = Field(
        default=None,
        description="Student's email address exactly as provided."
    )

    interested_in: list[
        Literal["GenAI", "Data Science", "MLOps", "Deep Learning", "Other"]
    ] = Field(
        default_factory=list,
        description="Courses the student is interested in. "
                    "Use an empty list if not mentioned."
    )

    budget_inr: int | None = Field(
        default=None,
        ge=0,
        le=500000,
        description="Student's total budget in INR as a plain integer. "
                    "Convert 15k to 15000. Return null if not mentioned."
    )


root_agent = Agent(
    name="enquiry_agent",

    model=LiteLlm(
        model="ollama_chat/gemma4:31b",
    ),

    description="Extracts student enquiry details into structured data.",

    instruction="""
    Extract student enquiry information from the user's message.

    Rules:
    1. Extract only explicitly provided information.
    2. Never guess or invent missing details.
    3. Leave missing name, email and budget as null.
    4. Leave interested_in as an empty list if no course is mentioned.
    5. Convert budget values such as 15k into 15000.
    6. Map course names to the closest supported category.
    7. Use Other when the course does not match the listed categories.
    """,

    output_schema=Enquiry,
    output_key="enquiry",

    include_contents="none",
)