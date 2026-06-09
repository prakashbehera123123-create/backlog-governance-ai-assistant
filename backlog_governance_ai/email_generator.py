import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from pydantic import BaseModel, Field


load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)


class EmailDraft(BaseModel):
    """Structured email draft returned by the AI Communication Agent."""

    subject: str = Field(description="Professional email subject line.")
    body: str = Field(description="Complete professional backlog follow-up email body.")


# Reusable prompt used by the communication agent for every manager summary.
EMAIL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are an IT Service Governance Analyst.

Generate a professional backlog governance follow-up email using only the
provided manager summary metrics.

Rules:
- Use a formal enterprise tone.
- Mention relevant backlog metrics from the provided summary.
- Encourage review and action from the Service Manager.
- Avoid threatening, blaming, or punitive language.
- Do not hallucinate values, ticket details, dates, names, or attachments.
- If a metric is missing or null, do not mention that metric.
- Return only the structured email draft requested by the schema.
""",
        ),
        (
            "human",
            """
Create one backlog governance email draft for this manager summary:

{manager_summary}

The email body should include:
- Greeting
- Summary of backlog position
- Aging observations
- Request for review and action
- Closing statement
""",
        ),
    ]
)


def _clean_summary(summary: dict[str, Any]) -> dict[str, Any]:
    """Remove empty values so the prompt contains only usable facts."""
    return {
        key: value
        for key, value in summary.items()
        if value is not None and value != "" and key != "report_path"
    }


def _build_llm():
    """Create an OpenAI or Azure OpenAI compatible LangChain chat model."""
    azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME") or os.getenv(
        "AZURE_OPENAI_CHAT_DEPLOYMENT_NAME"
    )

    # Use Azure OpenAI when Azure endpoint and deployment settings are available.
    if azure_endpoint and azure_deployment:
        return AzureChatOpenAI(
            azure_endpoint=azure_endpoint,
            azure_deployment=azure_deployment,
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            temperature=0.1,
        )

    # Use standard OpenAI, or an OpenAI-compatible endpoint through OPENAI_BASE_URL.
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=0.1,
    )


def generate_email(summary: dict) -> EmailDraft:
    """
    Convert one manager summary dictionary into a validated email draft.

    The LangChain structured-output wrapper asks the model to return data that
    matches the EmailDraft Pydantic schema, then validates it before returning.
    """
    cleaned_summary = _clean_summary(summary)
    manager_summary = json.dumps(cleaned_summary, indent=2)

    llm = _build_llm()
    structured_llm = llm.with_structured_output(EmailDraft)
    chain = EMAIL_PROMPT | structured_llm

    return chain.invoke({"manager_summary": manager_summary})


def generate_emails(manager_summaries: list[dict]) -> list[EmailDraft]:
    """Generate validated email drafts for multiple Service Managers."""
    return [generate_email(summary) for summary in manager_summaries]
