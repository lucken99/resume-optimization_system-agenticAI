from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from backend.config import get_settings
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class SectionEnhancementAgent:

    def __init__(self):
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            api_key=settings.openai_api_key
        )

        self.agent = Agent(
            role="Resume Section Enhancement Specialist",
            goal="Improve specific resume sections with quantification, action verbs, and impact statements",
            backstory="""You are an expert resume writer who specializes in crafting compelling 
            resume sections. You know how to use strong action verbs, quantify achievements, 
            demonstrate impact, and maintain consistency across the document. You understand 
            what makes different sections (experience, skills, education, summary) effective.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        logger.info("SectionEnhancementAgent initialized")

    def enhance_section(
            self,
            resume: str,
            section_name: str,
            requirements: str = None,
            callback=None
    ) -> Dict[str, Any]:
        """
        Enhance a specific section of the resume

        Args:
            resume: Current resume content
            section_name: Name of section to enhance
            requirements: Additional requirements/instructions
            callback: Function to emit progress updates

        Returns:
            Dictionary with enhanced section
        """
        try:
            logger.info(f"Starting section enhancement for: {section_name or 'general'}")

            if callback:
                callback({
                    "step": "section_analysis",
                    "message": f"🔍 Analyzing {section_name or 'resume'} section..."
                })

            task = Task(
                description=f"""Enhance the '{section_name}' section of this resume:

                {resume}

                Additional requirements: {requirements or "General enhancement"}

                Guidelines:
                1. Use strong action verbs (achieved, developed, led, optimized, etc.)
                2. Add quantification (numbers, percentages, metrics)
                3. Show impact and results (increased by X%, reduced time by Y)
                4. Make it concise and powerful
                5. Ensure consistency with the rest of the resume
                6. Follow best practices for the '{section_name}' section

                Return the enhanced section with explanation of improvements.""",
                agent=self.agent,
                expected_output=f"Enhanced {section_name} section with clear improvements"
            )

            if callback:
                callback({
                    "step": "section_enhancement",
                    "message": f"✨ Enhancing {section_name or 'content'} with metrics and action verbs..."
                })

            crew = Crew(
                agents=[self.agent],
                tasks=[task],
                verbose=True
            )

            result = crew.kickoff()

            logger.info(f"Section enhancement completed for: {section_name or 'general'}")

            if callback:
                callback({
                    "step": "section_complete",
                    "message": f"✅ {section_name or 'Section'} enhanced successfully!"
                })

            return {
                "success": True,
                "enhanced_section": str(result),
                "updated_resume": str(result),
                "response": f"I've enhanced your {section_name or 'resume'} with action verbs and quantifiable metrics!",
                "section_name": section_name,
                "improvements": "Section enhanced with action verbs and quantification"
            }

        except Exception as e:
            logger.error(f"Section enhancement failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def improve_full_resume(
            self,
            resume: str,
            focus_areas: List[str] = None,
            callback=None
    ) -> Dict[str, Any]:
        """Improve the entire resume with focus on specific areas"""

        focus = ", ".join(focus_areas) if focus_areas else "all sections"

        if callback:
            callback({
                "step": "full_resume_analysis",
                "message": f"📊 Analyzing full resume (focusing on: {focus})..."
            })

        task = Task(
            description=f"""Comprehensively improve this resume, focusing on: {focus}

            {resume}

            Apply these improvements:
            1. Strong action verbs throughout
            2. Quantifiable achievements (add metrics where missing)
            3. Impact-driven language
            4. Clear and concise bullet points
            5. Consistent formatting and style
            6. ATS-friendly structure
            7. Compelling summary/objective
            8. Relevant keywords

            Return the fully improved resume.""",
            agent=self.agent,
            expected_output="Comprehensively improved resume"
        )

        if callback:
            callback({
                "step": "full_resume_enhancement",
                "message": "🚀 Applying comprehensive improvements..."
            })

        crew = Crew(
            agents=[self.agent],
            tasks=[task],
            verbose=True
        )

        result = crew.kickoff()

        if callback:
            callback({
                "step": "full_resume_complete",
                "message": "✅ Full resume enhancement complete!"
            })

        return {
            "success": True,
            "improved_resume": str(result),
            "updated_resume": str(result),  # For compatibility
            "improvements": "Full resume enhancement completed"
        }

    def add_quantification(
            self,
            resume: str,
            section: str = None,
            callback=None
    ) -> Dict[str, Any]:
        """Add quantification and metrics to resume"""

        target = f"the {section} section" if section else "all sections"

        if callback:
            callback({
                "step": "quantification_analysis",
                "message": f"🔢 Analyzing {target} for quantification opportunities..."
            })

        task = Task(
            description=f"""Add quantification and metrics to {target}:

            {resume}

            For each achievement or responsibility:
            1. Add specific numbers, percentages, or timeframes
            2. Show scale (team size, budget, users affected)
            3. Demonstrate impact (revenue increase, time saved, efficiency gained)
            4. Use concrete metrics (X% improvement, $Y saved, Z projects)

            Be realistic - suggest plausible metrics based on role and responsibilities.
            Return the resume with added quantification.""",
            agent=self.agent,
            expected_output="Resume with quantified achievements and metrics"
        )

        if callback:
            callback({
                "step": "quantification_adding",
                "message": "📈 Adding metrics and quantifiable achievements..."
            })

        crew = Crew(
            agents=[self.agent],
            tasks=[task],
            verbose=True
        )

        result = crew.kickoff()

        if callback:
            callback({
                "step": "quantification_complete",
                "message": "✅ Quantification added!"
            })

        return {
            "success": True,
            "quantified_resume": str(result),
            "updated_resume": str(result),  # For compatibility
            "improvements": "Added quantification and metrics"
        }