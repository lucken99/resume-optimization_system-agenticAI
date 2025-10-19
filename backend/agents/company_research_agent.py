from crewai import Agent, Task, Crew
from crewai_tools import SerperDevTool, ScrapeWebsiteTool
from langchain_openai import ChatOpenAI
from backend.config import get_settings
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class CompanyResearchAgent:

    def __init__(self):
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            api_key=settings.openai_api_key
        )

        # Initialize tools
        self.search_tool = SerperDevTool()
        self.scrape_tool = ScrapeWebsiteTool()

        # Create the agent
        self.agent = Agent(
            role="Company Research Specialist",
            goal="Research target companies and optimize resumes to match company culture and values",
            backstory="""You are an expert at researching companies, understanding their culture, 
            values, and hiring patterns. You analyze company websites, news, and job postings to 
            provide insights that help candidates tailor their resumes effectively.""",
            llm=self.llm,
            tools=[self.search_tool, self.scrape_tool],
            verbose=True,
            allow_delegation=False
        )

        logger.info("CompanyResearchAgent initialized")

    def optimize_for_company(
            self,
            resume: str,
            company_name: str,
            context: Dict[str, Any] = None,
            callback=None
    ) -> Dict[str, Any]:
        """
        Optimize resume for a specific company

        Args:
            resume: Current resume content
            company_name: Target company name
            context: Additional context
            callback: Function to emit progress updates

        Returns:
            Dictionary with optimized resume and metadata
        """
        try:
            logger.info(f"Starting company optimization for: {company_name}")

            # Step 1: Research phase
            if callback:
                callback({
                    "step": "company_research",
                    "message": f"🔍 Researching {company_name} culture and values..."
                })

            # Research task
            research_task = Task(
                description=f"""Research {company_name} thoroughly:
                1. Company culture and values
                2. Recent news and achievements
                3. Hiring patterns and preferences
                4. Key technologies and methodologies used
                5. Leadership style and company mission

                Provide a comprehensive report with actionable insights.""",
                agent=self.agent,
                expected_output="Detailed company research report with culture, values, and hiring insights"
            )

            # Step 2: Optimization phase
            if callback:
                callback({
                    "step": "company_optimization",
                    "message": f"✍️ Optimizing resume for {company_name}..."
                })

            # Optimization task
            optimization_task = Task(
                description=f"""Based on the research about {company_name}, optimize this resume:

                {resume}

                Requirements:
                1. Align language with company values and culture
                2. Emphasize relevant skills and experiences
                3. Adjust tone to match company's communication style
                4. Highlight achievements that resonate with company mission
                5. Reorder sections if beneficial for this specific company

                Return the optimized resume with clear explanations of changes made.""",
                agent=self.agent,
                expected_output="Optimized resume tailored for the company with change explanations",
                context=[research_task]
            )

            # Create and execute crew
            crew = Crew(
                agents=[self.agent],
                tasks=[research_task, optimization_task],
                verbose=True
            )

            result = crew.kickoff()

            logger.info(f"Company optimization completed for: {company_name}")

            if callback:
                callback({
                    "step": "company_complete",
                    "message": f"✅ Resume optimized for {company_name}!"
                })

            return {
                "success": True,
                "optimized_resume": str(result),
                "updated_resume": str(result),
                "response": f"I've optimized your resume for {company_name}. Check the preview for the updated version!",
                "company_insights": f"Research completed for {company_name}",
                "changes_made": "Resume optimized for company culture and values"
            }

        except Exception as e:
            logger.error(f"Company optimization failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def get_company_insights(self, company_name: str, callback=None) -> Dict[str, Any]:
        """Get insights about a specific company"""

        if callback:
            callback({
                "step": "insights_research",
                "message": f"Gathering insights about {company_name}..."
            })

        task = Task(
            description=f"""Provide comprehensive insights about {company_name}:
            - Company culture and work environment
            - Core values and mission
            - Recent achievements and news
            - Technologies and tools they use
            - Interview process characteristics
            - What they look for in candidates""",
            agent=self.agent,
            expected_output="Structured company insights report"
        )

        crew = Crew(
            agents=[self.agent],
            tasks=[task],
            verbose=True
        )

        result = crew.kickoff()

        if callback:
            callback({
                "step": "insights_complete",
                "message": "Insights gathered!"
            })

        return {
            "success": True,
            "company_name": company_name,
            "insights": str(result)
        }