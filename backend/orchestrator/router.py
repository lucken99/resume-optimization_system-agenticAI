from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from backend.models.schemas import AgentType, IntentClassification
from backend.config import get_settings
import json
import logging

logger = logging.getLogger(__name__)


class ConversationRouter:
    """
    LLM-based intelligent router for resume optimization.

    Concept: Instead of keyword matching, use an LLM to understand
    user intent in natural language and extract relevant entities.

    Benefits:
    - Understands context and nuance
    - Extracts entities automatically
    - Handles ambiguous requests
    - Provides reasoning for debugging
    """

    def __init__(self):
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=0.3,
            api_key=settings.openai_api_key
        )

        self.routing_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an intelligent router for a resume optimization system.
Analyze the user's message and determine which agent should handle it.

Available Agents:
1. COMPANY_RESEARCH: For optimizing resume for specific companies, researching company culture
   - Extract: company_name

2. JOB_MATCHING: For matching resume to job descriptions, analyzing skill gaps
   - Extract: job_title, job_description

3. SECTION_ENHANCEMENT: For improving specific resume sections, adding metrics, action verbs
   - Extract: section (e.g., "experience", "skills", "education")

4. TRANSLATION_LOCALIZATION: For translating resumes to other languages or localizing for different countries
   - Extract: target_language, target_country

Return a JSON with:
{{
  "agent_type": "company_research|job_matching|section_enhancement|translation_localization",
  "confidence": 0.0-1.0,
  "reasoning": "brief explanation",
  "extracted_entities": {{
    "company_name": "...", 
    "job_title": "...", 
    "section": "...",
    "target_language": "...",
    "target_country": "...",
    etc
  }}
}}

Examples:
- "Optimize for Google" → company_research, entities: {{"company_name": "Google"}}
- "Match to senior engineer job" → job_matching, entities: {{"job_title": "senior engineer"}}
- "Improve my experience section" → section_enhancement, entities: {{"section": "experience"}}
- "Translate to Spanish" → translation_localization, entities: {{"target_language": "Spanish"}}
"""),
            ("user", "User message: {message}\n\nCurrent resume context: {resume_summary}")
        ])

    def route(self, message: str, resume_context: str = "") -> IntentClassification:
        """
        Route user message to appropriate agent using LLM

        This is the "brain" of the system - it understands what the user wants
        and directs them to the right specialist agent.
        """
        try:
            resume_summary = resume_context[:500] if resume_context else "No resume uploaded yet"

            logger.info(f"Routing message: {message[:100]}...")

            response = self.llm.invoke(
                self.routing_prompt.format_messages(
                    message=message,
                    resume_summary=resume_summary
                )
            )

            result = json.loads(response.content)

            logger.info(f"Router result: {result}")

            return IntentClassification(
                agent_type=AgentType(result["agent_type"]),
                confidence=result["confidence"],
                reasoning=result["reasoning"],
                extracted_entities=result.get("extracted_entities", {})
            )

        except Exception as e:
            logger.error(f"Routing error: {e}", exc_info=True)
            # Default to section enhancement for ambiguous cases
            return IntentClassification(
                agent_type=AgentType.SECTION_ENHANCEMENT,
                confidence=0.5,
                reasoning="Default routing due to classification error",
                extracted_entities={}
            )

    def should_use_multiple_agents(self, message: str) -> bool:
        """
        Determine if request requires multiple agents

        Example: "Optimize for Google and translate to Spanish"
        → Needs both COMPANY_RESEARCH and TRANSLATION
        """
        multi_agent_keywords = [
            "and then", "after that", "also", "additionally",
            "both", "multiple", "several", "various", "and also"
        ]
        return any(keyword in message.lower() for keyword in multi_agent_keywords)