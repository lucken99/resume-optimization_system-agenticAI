import logging
from typing import Dict, Any
from crewai import Agent, Crew, Task
from langchain_openai import ChatOpenAI

from backend.config import get_settings

logger = logging.getLogger(__name__)

class TranslationAgent:
    """
    Agent responsible for translating resumes while maintaining
    professional quality and cultural context.

    Key features:
    - Translate to target language
    - Adapts cultural context (dates, formatting)
    - Maintains professional tone
    - Researches local hiring conventions
    """

    def __init__(self):
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            api_key=settings.openai_api_key
        )

        logger.info("TranslationAgent initialized")

    def create_agent(self) -> Agent:
        """Create the translation agent"""
        return Agent(
            role="Professional Resume Translator & Cultural Adapter",
            goal="Translate resumes accurately while adopting to cultural and professional"
                 "norms of target country",
            backstory="""Your are an expert translator specializing in professional documents.
            You know how resumes are structured in different countries (US, UK, Europe, Asia, etc.) and adapt
            formatting, date formats, and terminology accordingly.
            
            For example:
            - US: MM/DD/YYYY, emphasize achievements
            - Europe: DD/MM/YYYY, formal tone, photo sometimes included
            - Asia: Age, marital status may be relevant
            
            You maintain professional tone and ensure nothing is lost in translation. """,
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )

    def translate(
        self,
        resume_text: str,
        target_language: str,
        target_country: str = None,
        callback=None
    ) -> Dict[str, Any]:
        """
        Translate and localize resume

        Args:
            resume_text: Original resume content
            target_language: Target language (e.g., "Spanish", "French")
            target_country: Target country for cultural adaptation (e.g., "Spain", "Mexico")
            callback: Function to emit progress updates

        Returns:
            Dictionary with translated resume and metadata
        """
        try:
            logger.info(f"Starting translation to {target_language}")
            if callback:
                callback({
                    "step": "translation_research",
                    "message": f"Researching {target_country or target_language} resume conventions..."
                })
            agent = self.create_agent()

            # Task 1: Research cultural conventions
            research_task = Task(
                description=f"""Research professional resume conventions for {target_country or target_language}.
                Focus on:
                1. Standard resume format and structure
                2. Date formats and conventions
                3. What information is typically included/excluded
                4. Professional terminology preferences
                5. Cultural sensitivities
                
                Provide a brief guide.""",
                agent=agent,
                expected_output="Cultural convention guide"
            )

            if callback:
                callback({
                    "step": "translating",
                    "message": f"Translating resume to {target_language}..."
                })

            # Task 2: Translate Resume
            translation_task = Task(
                description=f"""Translate the following resume to {target_language}.
                
                Guidelines:
                1. Maintain professional tone and quality
                2. Adapt dates and formatting to {target_country or target_language} standards
                3. Use culturally appropriate terminology
                4. Keep the structure professional and readable
                5. Preserve the impact of achievements
                6. Do NOT translate proper nouns (names, companies, universities)
                
                Resume:
                {resume_text}
                
                Provide the complete translated resume.""",
                agent=agent,
                expected_output="Fully translated resume",
                context=[research_task]
            )

            # Execute
            crew = Crew(
                agents=[agent],
                tasks=[research_task, translation_task],
                verbose=True
            )

            result = crew.kickoff()

            logger.info("Translation completed successfully")

            if callback:
                callback({
                    "step": "translation_complete",
                    "message": "Translation Completed!"
                })

            return {
                "success": True,
                "translated_resume": result,
                "target_language": target_language,
                "target_country": target_country,
                "details": {
                    "original_length": len(resume_text),
                    "translated_length": len(str(result))
                }
            }

        except Exception as e:
            logger.error(f"Translation failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }