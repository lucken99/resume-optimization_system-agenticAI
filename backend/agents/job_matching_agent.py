from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from backend.config import get_settings
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class JobMatchingAgent:

    def __init__(self):
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            api_key=settings.openai_api_key
        )

        self.agent = Agent(
            role="Job Description Matching Specialist",
            goal="Analyze job descriptions and optimize resumes for maximum relevance and match",
            backstory="""You are an expert at analyzing job descriptions and restructuring 
            resumes to highlight the most relevant experiences and skills. You understand ATS 
            systems, keyword optimization, and how to present experience in ways that directly 
            address job requirements.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        logger.info("JobMatchingAgent initialized")

    def match_to_job(
            self,
            resume: str,
            job_description: str,
            context: Dict[str, Any] = None,
            callback=None
    ) -> Dict[str, Any]:
        """
        Match and optimize resume for specific job description

        Args:
            resume: Current resume content
            job_description: Target job description
            context: Additional context
            callback: Function to emit progress updates

        Returns:
            Dictionary with optimized resume and match analysis
        """
        try:
            logger.info("Starting job matching process")

            # Step 1: Analysis phase
            if callback:
                callback({
                    "step": "job_analysis",
                    "message": "📋 Analyzing job description requirements..."
                })

            # Analysis task
            analysis_task = Task(
                description=f"""Analyze this job description in detail:

                {job_description}

                Extract:
                1. Required skills and qualifications
                2. Preferred skills and nice-to-haves
                3. Key responsibilities
                4. Important keywords and phrases
                5. Technical requirements
                6. Soft skills mentioned

                Create a comprehensive analysis.""",
                agent=self.agent,
                expected_output="Detailed job description analysis with extracted requirements"
            )

            # Step 2: Matching phase
            if callback:
                callback({
                    "step": "job_matching",
                    "message": "🎯 Calculating match score and identifying gaps..."
                })

            # Matching task
            matching_task = Task(
                description=f"""Compare this resume against the job requirements:

                {resume}

                Provide:
                1. Match score (0-100)
                2. Matching skills and experiences
                3. Skill gaps and missing qualifications
                4. Recommendations for improvement""",
                agent=self.agent,
                expected_output="Match analysis with score and gap identification",
                context=[analysis_task]
            )

            # Step 3: Optimization phase
            if callback:
                callback({
                    "step": "job_optimization",
                    "message": "✨ Optimizing resume for job requirements..."
                })

            # Optimization task
            optimization_task = Task(
                description=f"""Optimize the resume for this job description:

                Requirements:
                1. Reorder sections to highlight relevant experience
                2. Add keywords naturally from job description
                3. Quantify achievements where possible
                4. Emphasize matching skills prominently
                5. Reframe experiences to align with job requirements
                6. Ensure ATS-friendly formatting

                Return the optimized resume.""",
                agent=self.agent,
                expected_output="Fully optimized resume tailored to job description",
                context=[analysis_task, matching_task]
            )

            crew = Crew(
                agents=[self.agent],
                tasks=[analysis_task, matching_task, optimization_task],
                verbose=True
            )

            result = crew.kickoff()

            logger.info("Job matching completed successfully")

            if callback:
                callback({
                    "step": "job_complete",
                    "message": "✅ Resume optimized for job description!"
                })

            return {
                "success": True,
                "optimized_resume": str(result),
                "updated_resume": str(result),
                "response": "I've optimized your resume to match the job requirements. The resume now highlights relevant skills and experiences!",
                "match_analysis": "Job matching analysis completed",
                "changes_made": "Resume restructured and optimized for job requirements"
            }

        except Exception as e:
            logger.error(f"Job matching failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def calculate_match_score(
            self,
            resume: str,
            job_description: str,
            callback=None
    ) -> Dict[str, Any]:
        """Calculate match score between resume and job"""

        if callback:
            callback({
                "step": "score_calculation",
                "message": "Calculating match score..."
            })

        task = Task(
            description=f"""Calculate detailed match score:

            Resume: {resume[:1000]}...
            Job Description: {job_description[:1000]}...

            Provide:
            1. Overall match score (0-100)
            2. Skills match breakdown
            3. Experience relevance score
            4. Top 5 matching points
            5. Top 5 areas for improvement
            6. Missing critical requirements""",
            agent=self.agent,
            expected_output="Comprehensive match score report"
        )

        crew = Crew(
            agents=[self.agent],
            tasks=[task],
            verbose=True
        )

        result = crew.kickoff()

        if callback:
            callback({
                "step": "score_complete",
                "message": "Match score calculated!"
            })

        return {
            "success": True,
            "match_report": str(result)
        }