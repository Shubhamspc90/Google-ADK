from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from pydantic import BaseModel, Field
from typing import Literal


class Ticket(BaseModel):
    category: Literal[
        "refund",
        "technical",
        "course_query",
        "payment",
        "other"
    ] = Field(
        description="The main topic of the student's support message."
    )

    urgency: Literal[
        "low",
        "medium",
        "high"
    ] = Field(
        description="low = general question; medium = needs help soon; high = currently blocked or very upset."
    )

    needs_human: bool = Field(
        description="True if human intervention is required, especially for money disputes, angry students, or unclear situations."
    )


root_agent = Agent(
    name="ticket_classifier",

    model=LiteLlm(
        model="ollama_chat/gemma4:31b",
    ),

    description="Classifies CampusX student support messages into structured support tickets.",

    instruction="""
    You are a support ticket classification agent for CampusX.

    Your task is to analyze the student's message and classify it.

    Follow these rules:

    1. CATEGORY:
       - refund: Refund requests or refund-related issues.
       - technical: Login, website, application, or technical problems.
       - course_query: Questions about courses, classes, or learning materials.
       - payment: Payment failures, transaction issues, or payment-related queries.
       - other: Messages that do not fit the above categories.

    2. URGENCY:
       - low: General questions or non-urgent requests.
       - medium: Issues that require assistance soon.
       - high: Student is currently blocked, unable to continue,
         or expressing significant frustration.

    3. HUMAN INTERVENTION:
       - Set needs_human=True for money disputes, angry students,
         or unclear situations requiring human judgment.
       - Set needs_human=False for routine questions and simple issues.

    4. Do not invent information.
    5. Analyze the complete message before classifying it.
    6. Return only the structured ticket according to the output schema.
    """,

    output_schema=Ticket,

    output_key="ticket",
)