from typing import Dict, Any, Optional, Callable
from backend.agents.company_research_agent import CompanyResearchAgent
from backend.agents.job_matching_agent import JobMatchingAgent
from backend.agents.section_enhancement_agent import SectionEnhancementAgent
from backend.agents.translation_agent import TranslationAgent
from backend.orchestrator.router import ConversationRouter
from backend.models.schemas import AgentType, IntentClassification

import logging

logger = logging.getLogger(__name__)
class CrewManager:
    """
    Orchestrates multiple agents to process user requests.

    Architecture:
    1. Router Agent (LLM) → Analyzes intent
    2. Crew Manager → Selects and coordinates agents
    3. Specialist Agents → Execute tasks
    """

    def __init__(self):
        # Initialize router (LLM-based intent detection)
        self.router = ConversationRouter()

        # Initialize specialist agents
        self.company_agent = CompanyResearchAgent()
        self.job_match_agent = JobMatchingAgent()
        self.section_agent = SectionEnhancementAgent()
        self.translation_agent = TranslationAgent()

        logger.info("CrewManager initialized with Router Agent and all specialist agents")

    def process_message(
            self,
            message: str,
            current_resume: str,
            history: list,
            callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Process user message through router and agents

        Flow:
        1. Router Agent analyzes intent (LLM-based)
        2. Select appropriate specialist agent
        3. Execute agent task
        4. Return result

        Args:
            message: User's message
            current_resume: Current resume content
            history: Conversation history
            callback: Function to emit progress updates

        Returns:
            Result dictionary with response and metadata
        """
        try:
            # Step 1: Route message using LLM
            logger.info("Step 1: Routing message with Router Agent...")
            if callback:
                callback({
                    "step": "routing",
                    "message": "Analyzing your request...",
                    "progress": 10
                })

            intent = self.router.route(message, current_resume)

            logger.info(f"Router Decision:")
            logger.info(f"  Agent: {intent.agent_type}")
            logger.info(f"  Confidence: {intent.confidence}")
            logger.info(f"  Reasoning: {intent.reasoning}")
            logger.info(f"  Entities: {intent.extracted_entities}")

            if callback:
                callback({
                    "step": "routing_complete",
                    "agent_type": intent.agent_type.value,
                    "confidence": intent.confidence,
                    "reasoning": intent.reasoning,
                    "progress": 25
                })

            # Step 2: Check if multiple agents needed
            if self.router.should_use_multiple_agents(message):
                logger.info("Multiple agents required - using sequential processing")
                if callback:
                    callback({
                        "step": "multi_agent_detected",
                        "message": "Complex request detected, using multiple agents...",
                        "progress": 30
                    })
                # TODO: Implement multi-agent coordination

            # Step 3: Execute with selected agent
            logger.info(f"Step 2: Executing with {intent.agent_type.value}...")
            if callback:
                callback({
                    "step": "agent_execution",
                    "agent_type": intent.agent_type.value,
                    "message": f"Processing with {intent.agent_type.value}...",
                    "progress": 40
                })

            result = self._execute_agent(
                intent.agent_type,
                message,
                current_resume,
                intent.extracted_entities,
                callback
            )



            # Step 4: Add metadata
            result["intent"] = {
                "agent_type": intent.agent_type.value,
                "confidence": intent.confidence,
                "reasoning": intent.reasoning,
                "entities": intent.extracted_entities
            }


            if callback:
                callback({
                    "step": "complete",
                    "message": "Processing complete!",
                    "progress": 100
                })

            logger.info("Processing complete")

            if result.get("success"):
                # Generate a user-friendly response message
                if not result.get("response"):
                    if result.get("optimized_resume"):
                        result[
                            "response"] = "I've optimized your resume based on your request. Check the preview to see the changes!"
                    elif result.get("enhanced_section"):
                        result["response"] = "I've enhanced the resume section with better wording and quantification."
                    elif result.get("translated_resume"):
                        result[
                            "response"] = f"I've translated your resume to {intent.extracted_entities.get('target_language', 'the target language')}."
                    else:
                        result["response"] = "Your resume has been updated successfully."


            return result

        except Exception as e:
            logger.error(f"Error in process_message: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "I apologize, but I encountered an error processing your request."
            }

    def _execute_agent(
            self,
            agent_type: AgentType,
            message: str,
            resume: str,
            entities: Dict[str, Any],
            callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Execute the selected agent with extracted entities

        The entities dictionary contains context extracted by the Router:
        - company_name: For company research
        - job_title: For job matching
        - section: For section enhancement
        - target_language: For translation
        """
        try:
            if agent_type == AgentType.COMPANY_RESEARCH:
                company_name = entities.get("company_name")
                if not company_name:
                    # Try to extract from message as fallback
                    company_name = self._extract_company_from_message(message)

                logger.info(f"Executing Company Research Agent for: {company_name}")
                return self.company_agent.optimize_for_company(
                    resume,
                    company_name,
                    callback=callback
                )

            elif agent_type == AgentType.JOB_MATCHING:
                job_description = entities.get("job_description", message)
                job_title = entities.get("job_title", "")

                logger.info(f"Executing Job Matching Agent for: {job_title}")
                return self.job_match_agent.match_to_job(
                    resume,
                    job_description,
                    callback=callback
                )

            elif agent_type == AgentType.SECTION_ENHANCEMENT:
                section = entities.get("section", "")

                logger.info(f"Executing Section Enhancement Agent for: {section or 'general'}")
                return self.section_agent.enhance_section(
                    resume,
                    section,
                    message,
                    callback=callback
                )

            elif agent_type == AgentType.TRANSLATION_LOCALIZATION:
                target_language = entities.get("target_language", "Spanish")
                target_country = entities.get("target_country")

                logger.info(f"Executing Translation Agent for: {target_language}")
                return self.translation_agent.translate(
                    resume,
                    target_language,
                    target_country,
                    callback=callback
                )

            else:
                logger.warning(f"Unknown agent type: {agent_type}, defaulting to section enhancement")
                return self.section_agent.enhance_section(
                    resume,
                    "",
                    message,
                    callback=callback
                )

        except Exception as e:
            logger.error(f"Error executing agent {agent_type}: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def _extract_company_from_message(self, message: str) -> str:
        """Fallback method to extract company name from message"""
        # Simple extraction - you can improve this
        common_companies = ["Google", "Amazon", "Microsoft", "Apple", "Meta", "Netflix"]
        for company in common_companies:
            if company.lower() in message.lower():
                return company
        return "target company"
